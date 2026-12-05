#!/usr/bin/env python3
"""Localize the diagnostics UI and report output for Klystral."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def replace_all(text: str, replacements: dict[str, str]) -> str:
    ordered = sorted(replacements, key=len, reverse=True)
    for _ in range(3):
        before = text
        for old in ordered:
            text = text.replace(old, replacements[old])
        if text == before:
            break
    return text


REPORT_TRANSLATIONS = {
    "期望输出": "Target output",
    "最长帧间隔": "Longest frame interval",
    "卡顿每分钟": "Stutters per minute",
    "记录不完整：": "Incomplete recording:",
    "记录不完整:": "Incomplete recording:",
    "最长间隔": "Longest interval",
    "次数，用户标记": "times; user markers",
    "次数": "Count",
    "期望帧率": "Target frame rate",
    "指标（B 相对 A）": "Metrics (B compared with A)",
    "每秒送显帧数与 1% low": "Frames presented per second and 1% low",
    "逐帧间隔": "Per-frame interval",
    "真实帧": "Real frames",
    "生成帧": "Generated frames",
    "卡顿事件（按严重程度）": "Stutter events (by severity)",
    "额外时间": "Excess time",
    "GPU 阶段耗时（ms）": "GPU stage time (ms)",
    "CPU 阶段耗时（ms）": "CPU stage time (ms)",
    "设置变化": "Settings changes",
    "显示端（DXGI 统计）": "Display (DXGI statistics)",
    " 帧, input interval": " frames; input interval",
    "帧interval取每次 Present 调用的时刻(与 RTSS/PresentMon Same的软件Present口径), 不是屏幕实际显示时刻; “Present→上屏”来自 DXGI 帧统计, 是近似Value. stutters: 帧interval超过targetinterval 1.5 倍且多 4 ms 以上; Attribution比较这一帧在“Input→处理→GPU ready→Present”各段比平时多花的Time. 全部数据见 report.json 与 frames.csv. ":
        "Frame intervals use the time of each Present call (the software-present timing used by RTSS/PresentMon), not the time pixels appear on screen. Present-to-scanout comes from DXGI frame statistics and is approximate. A stutter is an interval more than 1.5x the target plus 4 ms. Attribution compares the extra time spent in each Input → processing → GPU-ready → Present stage against normal. See report.json and frames.csv for all data.",
    "帧间隔取每次 Present 调用的时刻（与 RTSS/PresentMon 相同的软件送显口径），不是屏幕实际显示时刻；“送显→上屏”来自 DXGI 帧统计，是近似值。卡顿：帧间隔超过期望间隔 1.5 倍且多 4 ms 以上；归因比较这一帧在“到达→处理→GPU 就绪→送显”各段比平时多花的时间。全部数据见 report.json 与 frames.csv。":
        "Frame intervals use the time of each Present call (the software-present timing used by RTSS/PresentMon), not the time pixels appear on screen. Present-to-scanout comes from DXGI frame statistics and is approximate. A stutter is an interval more than 1.5x the target plus 4 ms. Attribution compares the extra time spent in each Input → processing → GPU-ready → Present stage against normal. See report.json and frames.csv for all data.",
    "性能诊断 report files": "Performance diagnostics report files",
    "Veyra 性能诊断摘要": "Klystral Performance Diagnostics Summary",
    "Veyra 性能诊断报告": "Klystral Performance Diagnostics Report",
    "Veyra 性能诊断对比": "Klystral Performance Diagnostics Comparison",
    "Veyra 诊断对比": "Klystral Diagnostics Comparison",
    "正在分析…": "Analyzing…",
    "主要发现": "Key findings",
    "关键指标（稳定段）": "Key metrics (steady-state segment)",
    "送显帧数（真实/生成）": "Presented frames (real/generated)",
    "帧间隔 P50/P95/P99/最大 ms": "Frame interval P50/P95/P99/max (ms)",
    "1% low（P99 换算 / 最慢 1% 平均）": "1% low (P99-derived / slowest 1% average)",
    "0.1% low（P99.9 / 最慢 0.1% 平均）": "0.1% low (P99.9 / slowest 0.1% average)",
    "卡顿（>1.5×/2×/3× 期望间隔、>50/100 ms）": "Stutters (interval >1.5x/2x/3x target, >50/100 ms)",
    "节拍不均（偏离期望 >25%）": "Irregular pacing (over 25% from target)",
    "到达→送显 P50/P95 ms": "Input-to-present P50/P95 (ms)",
    "到达→开始处理 P95 ms": "Input-to-processing-start P95 (ms)",
    "开始处理→GPU 就绪 P95 ms": "Processing-start-to-GPU-ready P95 (ms)",
    "送显调用 P95/最大 ms": "Present-call P95/max (ms)",
    "晚于期限比例（>0.5 ms）": "Deadline-miss share (>0.5 ms)",
    "送显→上屏 P50（DXGI 统计） ms": "Present-to-scanout P50 (DXGI stats, ms)",
    "刷新率 / 可变刷新生效秒数": "Refresh rate / VRR-active seconds",
    "按设置版本（记录期间改过设置）": "By settings revision (settings changed during recording)",
    "卡顿归因（额外时间占比）": "Stutter attribution (share of excess time)",
    "前 10 个卡顿事件": "Top 10 stutter events",
    "GPU 阶段（P50 / P95 / 最大 ms）": "GPU stages (P50 / P95 / max ms)",
    "CPU 阶段（P50 / P95 / 最大 ms）": "CPU stages (P50 / P95 / max ms)",
    "引擎循环各段（每圈一次；controlAndSchedule 含等待）：": "Engine-loop phases (one sample per iteration; controlAndSchedule includes waiting):",
    "观察到的倍数 ": "Observed multiplier ",
    "生成帧丢弃 ": "Discarded generated frames ",
    "评估前跳过 ": "Skipped before evaluation ",
    "补帧 GPU P95 中位 ": "Frame-generation GPU P95 median ",
    "到达间隔 P50/SD/P99 ": "Input interval P50/SD/P99 ",
    "时钟漂移 ": "Clock drift ",
    "系统采样（每秒）": "System sampling (per second)",
    "系统 CPU 平均/P90 ": "System CPU mean/P90 ",
    "Veyra CPU 平均 ": "Klystral CPU mean ",
    "GPU 最忙引擎平均 ": "Busiest GPU engine mean ",
    "Veyra ": "Klystral ",
    "其他进程 P90 ": "Other processes P90 ",
    "峰值 ": "peak ",
    "NVIDIA 频率平均 ": "NVIDIA clock mean ",
    "功耗平均 ": "power mean ",
    "温度最高 ": "max temperature ",
    "降频原因 ": "Clock-limit reason ",
    "界面线程最长间隔 ": "Longest UI-thread gap ",
    "记录期间的设置变化": "Settings changes during recording",
    "用户标记": "User markers",
    "前 5 秒最长间隔 ": "Worst interval in the prior 5 s ",
    "日志错误（前几条）": "Log errors (first few)",
    "文件：": "Files: ",
    "证据：": "Evidence: ",
    "建议：": "Advice: ",
    "开发：": "Developer note: ",
    "无差异": "No differences",
    "（无差异）": "(No differences)",
    "环境差异": "Environment differences",
    "偏好设置差异": "Preference differences",
    "界面设置差异": "UI setting differences",
    "target输出 ": "Target output ",
    "最长帧interval": "Longest frame interval",
    "stutters每分钟 ": "stutters per minute ",
    "记录不完整:": "Incomplete recording:",
    "Top 10 stutter events\n\n| Time | 最长interval ms": "Top 10 stutter events\n\n| Time | Longest interval (ms)",
    " 次, User markers ": " times; user markers ",
    " 次, " : " times, ",
    " 次\\n": " times\\n",
    " 次\"": " times\"",
    " 次)": " samples)",
    " 评估 ": " evaluated ",
    " 对, Frame-generation": " pairs; frame-generation",
    " 对, ": " pairs, ",
    " 帧, Input interval": " frames; input interval",
    " 跳过 ": " skipped ",
    "全部Metric": "all metrics",
    "逐帧": "per-frame",
    "图表": "charts",
    "原始记录": "raw recording",
    "日志片段": "log excerpts",
    "Environment快照": "environment snapshot",
    "没有发现. ": "No findings. ",
    "关键Metric": "Key metrics",
    "Average帧率": "Average frame rate",
    "slowest 1% Average": "Slowest 1% average",
    "1% low(P99)": "1% low (P99)",
    "target帧率": "Target frame rate",
    "stutters/分钟": "Stutters per minute",
    "Present调用 P95": "Present call P95",
    "Present→上屏 P50": "Present-to-scanout P50",
    "系统 CPU Average": "System CPU average",
    "每sPresentFrames与 1% low": "Frames presented per second and 1% low",
    "每sFrames": "Frames per second",
    "(P99, 10 s)": "(P99, 10 s)",
    "slowest 1% Average(10 s)": "slowest 1% average (10 s)",
    "设置变化": "Settings changes",
    "逐帧interval": "Per-frame interval",
    "real帧": "Real frames",
    "generated帧": "Generated frames",
    "已抽样显示 ": "Sampled points: ",
    "System sampling(%)": "System sampling (%)",
    "系统 CPU": "System CPU",
    "其他进程 GPU": "Other-process GPU",
    "GPU 最忙引擎": "Busiest GPU engine",
    "stutters事件(按High程度)": "Stutter events (by severity)",
    "最长interval": "Longest interval",
    "额外Time": "Excess time",
    "GPU Stage耗时(ms)": "GPU stage time (ms)",
    "CPU Stage耗时(ms)": "CPU stage time (ms)",
    "<th>设置</th>": "<th>Setting</th>",
    "显示端(DXGI 统计)": "Display (DXGI statistics)",
    "<h2>说明</h2>": "<h2>Notes</h2>",
    "帧interval取每次 Present 调用的时刻(与 RTSS/PresentMon 相同的软件Present口径), 不Yes屏幕实际显示时刻; “Present→上屏”来自 DXGI 帧统计, Yes近似Value. stutters: 帧interval超过targetinterval 1.5 倍且多 4 ms 以上; Attribution比较这一帧在“Input→处理→GPU ready→Present”各段比平时多花的Time. 全部数据见 report.json 与 frames.csv.":
        "Frame intervals use the time of each Present call (the software-present timing used by RTSS/PresentMon), not the time pixels appear on screen. Present-to-scanout comes from DXGI frame statistics and is approximate. A stutter is an interval more than 1.5x the target plus 4 ms. Attribution compares the extra time spent in each Input → processing → GPU-ready → Present stage against normal. See report.json and frames.csv for all data.",
    "Metric(B 相对 A)": "Metrics (B compared with A)",
    "B 更好": "B is better",
    "B 更差": "B is worse",
    "相同": "Same",
    "名称": "Name",
    "变化": "Change",
    "结论": "Conclusion",
    "Revision: ": "Version: ",
    "；记录 ": "; Duration ",
    " 秒; Source ": " s; Source ",
    "; 记录 ": "; Duration ",
    " · 记录 ": " · Duration ",
    " 帧)": " frames)",
    "Input ": "input ",
    "时间 ": "Time ",
    "说明": "Notes",
    "指标": "Metric",
    "值": "Value",
    "版本": "Revision",
    "时间段": "Interval",
    "帧数": "Frames",
    "倍数": "Multiplier",
    "卡顿": "stutters",
    "时间": "Time",
    "次数": "Count",
    "归因": "Attribution",
    "阶段": "Stage",
    "标记": "Markers",
    "最大": "max",
    "平均": "Average",
    "最慢": "slowest",
    "真实": "real",
    "生成": "generated",
    "输入": "Input",
    "来源": "Source",
    "到达": "Input",
    "送显": "Present",
    "开始处理": "processing start",
    "就绪": "ready",
    "期望": "target",
    "间隔": "interval",
    "节拍": "pacing",
    "秒": "s",
    "用户": "user",
    "补帧": "Frame generation",
    "丢弃原因 ": "Discard reason ",
    "日志：": "Log: ",
    "准入 ": "admitted ",
    "对，拒绝 ": " pairs; rejected ",
    "输入 ": "input ",
    "类型 ": "Type ",
    "接受 ": "accepted ",
    "系统采样": "System sampling",
    "环境": "Environment",
    "之前": "Before",
    "之后": "After",
    "重建": "Pipeline reset",
    "严重": "High",
    "注意": "Medium",
    "通过": "Pass",
    "提示": "Info",
    "无": "None",
    "（": "(",
    "）": ")",
    "：": ": ",
    "；": "; ",
    "，": ", ",
    "。": ". ",
    "、": ", ",
}

# FrameAnalysis builds report prose separately from the report templates. Keep
# the generated JSON, Markdown, HTML and comparison labels in English too.
ANALYSIS_TRANSLATIONS = {
    "NVIDIA Smooth Motion 正作用于 Veyra": "NVIDIA Smooth Motion is active in Klystral",
    "在 NVIDIA App → 图形 → 程序设置里对 Veyra（veyra_qml_ui.exe）关闭 Smooth Motion。": "In NVIDIA App > Graphics > Program settings, disable Smooth Motion for Klystral (Klystral.Player.exe).",
    "驱动帧生成模块 NvPresent64.dll 已加载到 Veyra 进程": "Driver frame-generation module NvPresent64.dll is loaded in the Klystral process",
    "；每秒 Present ": "; Present calls per second: ",
    " 次、DXGI 计数 ": "; DXGI count: ",
    "GamePP（游加加）": "GamePP",
    " 注入了 Veyra": " is injecting into Klystral",
    "关闭它，或在它的设置里把 veyra_qml_ui.exe 加入排除列表。": "Close it or add Klystral.Player.exe to its exclusion list.",
    " 已加载": " is loaded",
    "；卡顿中 ": "; hitch excess time: ",
    "% 的额外时间花在送显调用上": "% spent in Present calls",
    "驱动可能强制关闭了垂直同步（会撕裂）": "The driver may have forced V-Sync off (which can cause tearing)",
    "NVIDIA 控制面板 → 管理 3D 设置 → 程序设置：veyra_qml_ui.exe 的“垂直同步”改为“使用 3D 应用程序设置”。": "In NVIDIA Control Panel > Manage 3D settings > Program settings, set V-Sync for Klystral.Player.exe to Use the 3D application setting.",
    "送显到上屏的中位时间 ": "Median present-to-scanout time ",
    " ms（固定刷新下正常应接近一个刷新周期）": " ms (normally close to one refresh interval at a fixed refresh rate)",
    "显示器的可变刷新正在跟随 Veyra": "Display VRR is following Klystral",
    "若画面闪烁或果冻感：在 NVIDIA 控制面板对 Veyra 设“显示器技术：固定刷新”，或在 Veyra 里开启可变刷新开关让送显匹配。": "If the image flickers or judders, set Monitor Technology to Fixed Refresh for Klystral in NVIDIA Control Panel, or enable variable refresh in Klystral so presentation can match the display.",
    "可变刷新生效 ": "VRR active for ",
    " 秒": " s",
    "卡顿按固定周期出现（约每 ": "Hitches repeat periodically (about every ",
    " 秒）": " s)",
    "通常是输出帧率与屏幕刷新率不成整数倍造成的拍频：让输出帧率等于刷新率或其整数分之一，或开启可变刷新。": "This is often a beat between output and display rates. Match the output rate to the refresh rate or an integer fraction of it, or enable variable refresh.",
    " 次卡顿，间隔中位 ": " hitches; median interval ",
    " 秒（离散 ": " s (coefficient of variation ",
    "；刷新 ": "; refresh ",
    " Hz，输出 ": " Hz, output ",
    "采集卡送帧时间不均匀": "Capture card frame delivery is uneven",
    "换 USB 口（直连机身 USB 3）或换线、关闭 USB 选择性暂停；换别的采集卡对比。": "Try a direct USB 3 port or another cable, disable USB selective suspend, and compare with another capture card.",
    "到达间隔中位 ": "Input interval median ",
    " ms、标准差 ": " ms, standard deviation ",
    " ms、P99 ": " ms, P99 ",
    "采集卡时钟与系统时钟漂移": "Capture card clock drift from the system clock",
    "长时间运行后若帧率减半，拔插采集卡即可恢复；可向采集卡厂商反馈。": "If the frame rate halves after long use, reconnect the capture card; report persistent drift to its manufacturer.",
    "设备时间戳相对系统时钟漂移约 ": "Device timestamps drift from the system clock by about ",
    "去重判定不稳定": "Frame deduplication is inconsistent",
    "30 帧游戏可改用“60→30”；或把采集格式改为 NV12/P010 再试自动去重。": "For 30 fps games, try 60-to-30 mode; or switch capture format to NV12/P010 and try automatic deduplication again.",
    "去重丢掉 ": "Deduplication skipped ",
    "% 的输入帧（30 帧内容稳定时应接近 50%）": "% of input frames (near 50% is expected for stable 30 fps content)",
    "补帧超出 GPU 预算": "Frame generation exceeds the GPU budget",
    "降低补帧档位（VFG 高→中）或倍数，或少开一层 NR、把内部处理分辨率降到 1080p/自动。": "Lower frame-generation quality (VFG High to Medium) or its multiplier, disable an NR layer, or reduce internal processing resolution to 1080p/Auto.",
    "生成帧被丢弃 ": "Generated frames discarded ",
    "%，评估前跳过的补帧 ": "%; frame-generation frames skipped before evaluation ",
    "，补帧对被拒 ": "; frame pairs rejected ",
    "，补帧 GPU P95 ": "; frame-generation GPU P95 ",
    " ms（源间隔 ": " ms (source interval ",
    "；卡顿约每 ": "; hitches recur about every ",
    " 秒一串（补帧被拒后定期重试）": " s (periodic retries after frame-generation rejection)",
    "卡顿主要发生在 GPU 处理": "Hitches are mainly during GPU processing",
    "降低增强档位或分辨率；看报告里“GPU 阶段”哪个耗时最高。": "Lower enhancement quality or resolution; check which GPU stage takes the most time in the report.",
    "卡顿额外时间的 ": "Hitch excess time: ",
    "% 在 GPU 处理阶段": "% in GPU processing",
    "别的程序在大量使用 GPU": "Other programs are using significant GPU resources",
    "关闭或暂停这些程序（游戏、录屏、壁纸等）后再看；同机玩游戏时可限制游戏帧率。": "Close or pause those programs (games, capture, wallpapers) and check again; cap the game's frame rate when using Klystral alongside a game.",
    "其他进程 GPU 占用 P90 ": "Other-process GPU use P90 ",
    "，主要是 ": ", mainly ",
    "GPU 被限制频率（电源/功耗/温度）": "GPU clocks are limited (power or temperature)",
    "笔记本请接电源；Windows 电源模式选“最佳性能”；检查散热。": "Connect laptops to power, set Windows power mode to Best performance, and check cooling.",
    "正在使用电池；": "Running on battery; ",
    "节能模式开启；": "Power saver is enabled; ",
    "功耗限制 ": "Power limit ",
    " 秒、温度限制 ": " s, thermal limit ",
    " 秒（共 ": " s (total ",
    "CPU 不足或引擎线程被拖住": "CPU capacity is limited or an engine thread is delayed",
    "关闭后台占用 CPU 的程序；同机玩游戏时 CPU 可能被游戏占满。": "Close CPU-heavy background programs; a game running at the same time may saturate the CPU.",
    "系统 CPU 占用 P90 ": "System CPU use P90 ",
    "%，引擎卡顿记录 ": "%; engine stalls recorded ",
    " 次，卡顿额外时间的 ": "; hitch excess time: ",
    "% 在引擎排队": "% in the engine queue",
    "记录期间多次改设置或跳转，每次都会重建一次": "Settings changes or seeks caused repeated pipeline rebuilds",
    "这类停顿是正常的重建过程；比较流畅度时请在不改设置的一段里看。": "These pauses are expected during rebuilds. Compare smoothness during a segment without settings changes.",
    "重建 ": "Rebuilds: ",
    " 次（每分钟 ": " (per minute: ",
    "画面由系统合成（窗口模式）": "The desktop compositor is composing the image (windowed mode)",
    "全屏播放可减少一帧左右的显示延迟，并避免窗口下补帧被合成器丢帧。": "Fullscreen playback can reduce display latency by about one frame and prevent the compositor from dropping generated frames.",
    "合成方式为“composed”的时间占 ": "Time spent in composed mode: ",
    "启动或首次开启效果时编译耗时很长": "Startup or first-use shader compilation took a long time",
    "首次运行或驱动更新后会重新编译着色器，等一次跑完即可；每次都很慢请检查驱动的着色器缓存设置。": "Shaders are recompiled on first run and after driver updates. Let this finish once; if it is slow every time, check the driver's shader-cache settings.",
    "单次创建/编译最长 ": "Longest device/pipeline creation or compilation: ",
    "显存紧张": "Video memory is constrained",
    "降低处理分辨率或补帧档位，关闭同时运行的游戏或其他占显存的程序。": "Reduce processing resolution or frame-generation quality, and close games or other memory-heavy programs.",
    "Veyra 显存最高 ": "Klystral peak video memory ",
    " MiB，预算 ": " MiB; budget ",
    "“1% low”读数在台阶式跳动，帧时间分布本身稳定": "The 1% low value changes in steps while frame-time distribution stays stable",
    "界面的 1% low 是最近 10 秒帧间隔的第 99 百分位；长间隔次数刚好跨过门槛时读数会成台阶跳，不代表变卡。": "The UI's 1% low is derived from the 99th percentile of frame intervals over the last 10 seconds. It can jump when a long interval crosses the threshold; this does not by itself mean playback became less smooth.",
    "10 秒窗口的 P99 读数波动 ": "P99 variation in the 10-second window: ",
    "%，最慢 1% 平均只波动 ": "%; slowest 1% average varies by only ",
    "记录不完整": "Recording is incomplete",
    "数据仍可分析；如反复出现，请缩短诊断时长。": "The data can still be analyzed. If this recurs, shorten the diagnostic recording.",
    "记录未正常结束（程序退出或崩溃）": "Recording did not end normally (the app exited or crashed)",
    "丢失 ": "Lost ",
    " 条事件": " events",
    "整体流畅": "Playback looks smooth overall",
    "这段记录里没有发现明显问题。": "No obvious issue was found in this recording.",
    "平均 ": "Average ",
    " fps，最慢 1% 平均 ": " fps; slowest 1% average ",
    " fps，卡顿每分钟 ": " fps; hitches per minute ",
    " 次": " times",
    "卡顿主要发生在：": "Hitches are mainly attributed to: ",
    "请把这个诊断包发给开发者以便定位。": "Share this diagnostic bundle with the developer to help investigate.",
    "卡顿每分钟 ": "Hitches per minute: ",
    "% 的额外时间在这一阶段": "% of excess time in this stage",
    " (主)": " (primary)",
    " fps · 最慢1%平均 ": " fps · slowest 1% average ",
    " · 卡顿 ": " · hitches ",
    "平均帧率": "Average FPS",
    "最慢 1% 平均": "Slowest 1% average",
    "卡顿/分钟": "Hitches per minute",
    "最长帧间隔 ms": "Longest frame interval (ms)",
    "帧间隔 P99 ms": "Frame interval P99 (ms)",
    "节拍不均比例": "Irregular pacing share",
    "到达→送显 P50 ms": "Input-to-present P50 (ms)",
    "到达→送显 P95 ms": "Input-to-present P95 (ms)",
    "生成帧丢弃比例": "Generated-frame discard share",
    "送显→上屏 P50 ms": "Present-to-scanout P50 (ms)",
    "系统 CPU 平均 %": "System CPU mean (%)",
    "Veyra GPU 占用平均 %": "Klystral GPU use mean (%)",
    "输入断档（采集/解码没按时送来新画面）": "Input gap (capture/decode did not deliver a frame on time)",
    "引擎排队（CPU 侧处理晚了）": "Engine queue (CPU processing was late)",
    "GPU 处理超时": "GPU processing over budget",
    "送显调用阻塞（驱动/系统/叠加层）": "Present call blocked (driver, system or overlay)",
    "节拍等待": "Pacing wait",
    "生成帧被跳过或丢弃（补帧没赶上）": "Generated frame skipped or discarded (frame generation fell behind)",
    "重建（改设置/切换/跳转）": "Pipeline rebuild (settings change, mode switch or seek)",
    "未能归因": "Unattributed",
}


def update(root: Path, apply: bool) -> list[str]:
    changes: list[str] = []
    catalog_path = root / "i18n/catalog.json"
    perf_path = root / "src/ui/PerfDiagnostics.cpp"
    report_path = root / "src/diagnostics/FrameReport.cpp"
    analyzer_path = root / "apps/frame-analyzer/main.cpp"
    analysis_path = root / "src/diagnostics/FrameAnalysis.cpp"
    analysis_internal_path = root / "src/diagnostics/FrameAnalysisInternal.h"
    header_path = root / "include/veyra/ui/PerfDiagnostics.h"
    analysis_header_path = root / "include/veyra/diagnostics/FrameAnalysis.h"
    system_path = root / "src/ui/PerfDiagnosticsSystem.cpp"
    capture_path = root / "src/source/CaptureCardSource.cpp"
    qml_dialog_path = root / "qml/Veyra/PerfDiagnosticsDialog.qml"
    docs_path = root / "docs/PERF_DIAGNOSTICS.md"
    qml_test_path = root / "tests/qml/quick/tst_perf_diagnostics.qml"
    unit_test_path = root / "tests/unit/FrameAnalysisTests.cpp"
    for path in (catalog_path, perf_path, report_path, analyzer_path, analysis_path, analysis_internal_path, header_path,
                 analysis_header_path, system_path, capture_path, qml_dialog_path, docs_path, qml_test_path, unit_test_path):
        if not path.is_file():
            raise SystemExit(f"Required diagnostics file missing: {path.relative_to(root)}")

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    translations = {
        entry["zh"]: entry["en"]
        for entry in catalog["entries"]
        if entry.get("src") == "src/ui/PerfDiagnostics.cpp" and entry.get("zh") and entry.get("en")
    }
    perf = perf_path.read_text(encoding="utf-8")
    perf_updated = replace_all(perf, translations)
    perf_updated = perf_updated.replace('tr("正在分析…")', 'tr("Analyzing…")')
    perf_updated = perf_updated.replace('if (v.isBool()) return v.boolean() ? "是" : "否";',
                                        'if (v.isBool()) return v.boolean() ? "Yes" : "No";')
    perf_updated = perf_updated.replace('QStringLiteral("诊断")', 'QStringLiteral("Diagnostics")')
    perf_updated = perf_updated.replace('QStringLiteral("Veyra诊断_%1")', 'QStringLiteral("Klystral-Diagnostics_%1")')
    perf_updated = perf_updated.replace('QStringLiteral("Veyra诊断_%1-%2")', 'QStringLiteral("Klystral-Diagnostics_%1-%2")')
    perf_updated = perf_updated.replace("[app] Veyra QML session started", "[app] Klystral QML session started")
    perf_updated = perf_updated.replace('QStringLiteral("veyra-log.txt")', 'QStringLiteral("klystral-log.txt")')
    perf_updated = perf_updated.replace('QStringLiteral("veyra-log-head.txt")', 'QStringLiteral("klystral-log-head.txt")')
    perf_updated = perf_updated.replace('QStringLiteral("veyra-diagnostic-%1-partial.zip")', 'QStringLiteral("klystral-diagnostic-%1-partial.zip")')
    perf_updated = perf_updated.replace("veyra_frame_analyzer.exe", "Klystral.FrameAnalyzer.exe")
    perf_updated = perf_updated.replace("veyra_qml_ui.exe", "Klystral.Player.exe")
    if perf_updated != perf:
        changes.append("localized diagnostics UI and folder names")

    report = report_path.read_text(encoding="utf-8")
    report_updated = replace_all(report, REPORT_TRANSLATIONS)
    report_updated = report_updated.replace('if (v.isBool()) return v.boolean() ? "是" : "否";',
                                            'if (v.isBool()) return v.boolean() ? "Yes" : "No";')
    report_updated = report_updated.replace("zh-CN", "en-US").replace("Veyra", "Klystral")
    report_updated = report_updated.replace("; Duration ", "; recorded for ")
    report_updated = report_updated.replace("; Source ", "; source: ")
    report_updated = report_updated.replace('<< "(input "', '<< " (input rate "')
    report_updated = report_updated.replace("Incomplete recording:partial=", "Incomplete recording: partial=")
    report_updated = report_updated.replace(", Clock drift ", ", clock drift ")
    report_updated = report_updated.replace('<< "  pairs; rejected "', '<< " pairs; rejected "')
    report_updated = report_updated.replace('report.json(all metrics), frames.csv(per-frame), report.html(charts), raw/(raw recording, System sampling, log excerpts, environment snapshot).',
                                            'report.json (all metrics), frames.csv (per-frame data), report.html (charts), and raw/ (recording data, system samples, log excerpts, environment snapshot).')
    report_updated = report_updated.replace('<< "(" << n(out["realPresents"]', '<< " (" << n(out["realPresents"]')
    report_updated = report_updated.replace('<< "(" << f1(fg["discardedGeneratedShare"]', '<< " (" << f1(fg["discardedGeneratedShare"]')
    report_updated = report_updated.replace('<< "(" << f1(fg["skippedShare"]', '<< " (" << f1(fg["skippedShare"]')
    report_updated = report_updated.replace(' + "(" + n(d["n"]', ' + " (" + n(d["n"]')
    report_updated = report_updated.replace(" · Duration ", " · recorded for ")
    if report_updated != report:
        changes.append("localized diagnostics summary, HTML report and comparison")

    analyzer = analyzer_path.read_text(encoding="utf-8")
    analyzer_updated = analyzer.replace("Veyra 性能诊断", "Klystral performance diagnostics")
    analyzer_updated = analyzer_updated.replace("Veyra诊断_*.zip", "Klystral-Diagnostics_*.zip")
    analyzer_updated = analyzer_updated.replace('L"Veyra诊断对比"', 'L"Klystral-Diagnostics-Comparison"')
    analyzer_updated = analyzer_updated.replace("veyra_frame_analyzer", "Klystral.FrameAnalyzer")
    analyzer_updated = analyzer_updated.replace("VeyraAnalyze-", "KlystralAnalyze-")
    if analyzer_updated != analyzer:
        changes.append("renamed the diagnostics comparison output")

    analysis = analysis_path.read_text(encoding="utf-8")
    old_log_lookup = '        if (fs::exists(raw / "veyra-log.txt")) in.logFile = raw / "veyra-log.txt";'
    old_head_lookup = '        if (fs::exists(raw / "veyra-log-head.txt")) in.logHeadFile = raw / "veyra-log-head.txt";'
    new_log_lookup = ('        if (fs::exists(raw / "klystral-log.txt")) in.logFile = raw / "klystral-log.txt";\n'
                      '        else if (fs::exists(raw / "veyra-log.txt")) in.logFile = raw / "veyra-log.txt";')
    new_head_lookup = ('        if (fs::exists(raw / "klystral-log-head.txt")) in.logHeadFile = raw / "klystral-log-head.txt";\n'
                       '        else if (fs::exists(raw / "veyra-log-head.txt")) in.logHeadFile = raw / "veyra-log-head.txt";')
    analysis_updated = replace_all(analysis, ANALYSIS_TRANSLATIONS)
    analysis_updated = analysis_updated.replace('fmt(hitchesPerMin, 1) + " times"', 'fmt(hitchesPerMin, 1)')
    analysis_updated = analysis_updated.replace('fmt(s["hitches"].number(), 0) + " times"', 'fmt(s["hitches"].number(), 0)')
    analysis_updated = analysis_updated.replace('fmt(hitchesPerMin, 1) + ""', 'fmt(hitchesPerMin, 1)')
    analysis_updated = analysis_updated.replace('fmt(s["hitches"].number(), 0) + ""', 'fmt(s["hitches"].number(), 0)')
    for old, new in (("（", "("), ("）", ")"), ("，", ", "), ("；", "; "), ("、", ", "), ("。", ". ")):
        analysis_updated = analysis_updated.replace(old, new)
    analysis_updated = analysis_updated.replace(old_log_lookup, new_log_lookup).replace(old_head_lookup, new_head_lookup)
    analysis_updated = analysis_updated.replace("veyra_qml_ui.exe", "Klystral.Player.exe")
    analysis_updated = analysis_updated.replace("veyra_frame_analyzer", "Klystral.FrameAnalyzer")
    analysis_updated = analysis_updated.replace("otherVeyraInstances", "otherPlayerInstances")
    if analysis_updated != analysis:
        changes.append("translated generated diagnostic findings and read Klystral logs with legacy archive support")

    analysis_internal = analysis_internal_path.read_text(encoding="utf-8")
    analysis_internal_updated = replace_all(analysis_internal, ANALYSIS_TRANSLATIONS)
    analysis_internal_updated = analysis_internal_updated.replace("veyra_qml_ui.exe", "Klystral.Player.exe")
    if analysis_internal_updated != analysis_internal:
        changes.append("translated diagnostic hitch-cause labels")

    header = header_path.read_text(encoding="utf-8")
    header_updated = header.replace("性能诊断", "performance diagnostics").replace("Veyra诊断_", "Klystral-Diagnostics_")
    header_updated = header_updated.replace("veyra_frame_analyzer.exe", "Klystral.FrameAnalyzer.exe")
    if header_updated != header:
        changes.append("updated diagnostics source documentation")

    qml_test = qml_test_path.read_text(encoding="utf-8")
    qml_test_updated = qml_test.replace("\\Videos\\Veyra\\诊断", "\\Videos\\Klystral\\Diagnostics")
    qml_test_updated = qml_test_updated.replace("Veyra诊断_", "Klystral-Diagnostics_")
    unit_test = unit_test_path.read_text(encoding="utf-8")
    unit_test_updated = unit_test.replace('"veyra-log.txt"', '"klystral-log.txt"')
    system = system_path.read_text(encoding="utf-8")
    system_updated = system.replace('L"veyra_qml_ui.exe"', 'L"Klystral.Player.exe"')
    system_updated = system_updated.replace("otherVeyra", "otherPlayer")
    capture = capture_path.read_text(encoding="utf-8")
    capture_updated = capture.replace('L"veyra_qml_ui.exe"', 'L"Klystral.Player.exe"')
    qml_dialog = qml_dialog_path.read_text(encoding="utf-8")
    qml_dialog_updated = qml_dialog.replace("veyra_frame_analyzer.exe", "Klystral.FrameAnalyzer.exe")
    analysis_header = analysis_header_path.read_text(encoding="utf-8")
    analysis_header_updated = analysis_header.replace("veyra_frame_analyzer.exe", "Klystral.FrameAnalyzer.exe")

    docs = """# Performance diagnostics\n\nFrom **Settings → About → Performance diagnostics**, record a 3, 5 or 10 minute session while playing or capturing normally. Press **Ctrl+Alt+M** when a stutter occurs. You can stop early; the analyzer handles partial recordings.\n\nThe report includes input and presented-frame timing, settings changes, system load, user markers, and log excerpts related to that session. Display scanout and end-to-end latency are approximate unless a supported external measurement is available. Klystral does not upload the report. Review it before sharing: process names, hardware and driver details, and settings are included; media files and full source paths are not.\n\n- `report.html` shows hitch timing, frame intervals and software-observed causes.\n- `SUMMARY.md` and `report.json` provide readable and structured metrics.\n- `frames.csv` and `raw/` retain per-frame data and the original diagnostic record.\n\nUse the bundled `veyra_frame_analyzer.exe` to re-analyze a diagnostics folder, ZIP, legacy frame CSV or playback log. Example:\n\n```powershell\n.\\veyra_frame_analyzer.exe analyze .\\Klystral-Diagnostics.zip --out .\\analysis\n```\n\nFor version comparisons, use the same footage, capture format, frame-generation mode and display-sync settings. Compare the warm-up period separately from steady playback.\n"""
    docs = docs.replace("veyra_frame_analyzer.exe", "Klystral.FrameAnalyzer.exe")

    outputs = {
        perf_path: (perf, perf_updated),
        report_path: (report, report_updated),
        analyzer_path: (analyzer, analyzer_updated),
        analysis_path: (analysis, analysis_updated),
        analysis_internal_path: (analysis_internal, analysis_internal_updated),
        header_path: (header, header_updated),
        analysis_header_path: (analysis_header, analysis_header_updated),
        system_path: (system, system_updated),
        capture_path: (capture, capture_updated),
        qml_dialog_path: (qml_dialog, qml_dialog_updated),
        docs_path: (docs_path.read_text(encoding="utf-8"), docs),
        qml_test_path: (qml_test, qml_test_updated),
        unit_test_path: (unit_test, unit_test_updated),
    }
    for path, (before, after) in outputs.items():
        if apply:
            path.write_text(after, encoding="utf-8", newline="\n")
        elif before != after:
            raise SystemExit(f"Klystral diagnostics localization is not applied: {path.relative_to(root)}")

    for path, content in ((perf_path, perf_updated), (report_path, report_updated), (analyzer_path, analyzer_updated),
                          (analysis_path, analysis_updated), (analysis_internal_path, analysis_internal_updated)):
        for line_no, line in enumerate(content.splitlines(), 1):
            if re.search(r"[\u3400-\u9fff]", line) and not line.lstrip().startswith("//"):
                raise SystemExit(f"Chinese remains in user-facing diagnostics source {path.relative_to(root)}:{line_no}")
    if ("Veyra" in report_updated or "Veyra诊断" in perf_updated
            or any(name in content for content in (perf_updated, analyzer_updated, analysis_updated, system_updated, capture_updated, qml_dialog_updated)
                   for name in ("veyra_qml_ui.exe", "veyra_frame_analyzer.exe"))):
        raise SystemExit("Veyra diagnostics branding remains in user-facing diagnostics output")
    return changes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--apply", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    changes = update(args.root.resolve(), args.apply)
    print("Klystral diagnostics localization " + ("applied" if args.apply else "verified") + ": " + "; ".join(changes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
