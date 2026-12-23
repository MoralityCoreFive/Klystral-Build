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
    "\u671F\u671B\u8F93\u51FA": "Target output",
    "\u6700\u957F\u5E27\u95F4\u9694": "Longest frame interval",
    "\u5361\u987F\u6BCF\u5206\u949F": "Stutters per minute",
    "\u8BB0\u5F55\u4E0D\u5B8C\u6574：": "Incomplete recording:",
    "\u8BB0\u5F55\u4E0D\u5B8C\u6574:": "Incomplete recording:",
    "\u6700\u957F\u95F4\u9694": "Longest interval",
    "\u6B21\u6570，\u7528\u6237\u6807\u8BB0": "times; user markers",
    "\u6B21\u6570": "Count",
    "\u671F\u671B\u5E27\u7387": "Target frame rate",
    "\u6307\u6807（B \u76F8\u5BF9 A）": "Metrics (B compared with A)",
    "\u6BCF\u79D2\u9001\u663E\u5E27\u6570\u4E0E 1% low": "Frames presented per second and 1% low",
    "\u9010\u5E27\u95F4\u9694": "Per-frame interval",
    "\u771F\u5B9E\u5E27": "Real frames",
    "\u751F\u6210\u5E27": "Generated frames",
    "\u5361\u987F\u4E8B\u4EF6（\u6309\u4E25\u91CD\u7A0B\u5EA6）": "Stutter events (by severity)",
    "\u989D\u5916\u65F6\u95F4": "Excess time",
    "GPU \u9636\u6BB5\u8017\u65F6（ms）": "GPU stage time (ms)",
    "CPU \u9636\u6BB5\u8017\u65F6（ms）": "CPU stage time (ms)",
    "\u8BBE\u7F6E\u53D8\u5316": "Settings changes",
    "\u663E\u793A\u7AEF（DXGI \u7EDF\u8BA1）": "Display (DXGI statistics)",
    " \u5E27, input interval": " frames; input interval",
    "\u5E27interval\u53D6\u6BCF\u6B21 Present \u8C03\u7528\u7684\u65F6\u523B(\u4E0E RTSS/PresentMon Same\u7684\u8F6F\u4EF6Present\u53E3\u5F84), \u4E0D\u662F\u5C4F\u5E55\u5B9E\u9645\u663E\u793A\u65F6\u523B; “Present→\u4E0A\u5C4F”\u6765\u81EA DXGI \u5E27\u7EDF\u8BA1, \u662F\u8FD1\u4F3CValue. stutters: \u5E27interval\u8D85\u8FC7targetinterval 1.5 \u500D\u4E14\u591A 4 ms \u4EE5\u4E0A; Attribution\u6BD4\u8F83\u8FD9\u4E00\u5E27\u5728“Input→\u5904\u7406→GPU ready→Present”\u5404\u6BB5\u6BD4\u5E73\u65F6\u591A\u82B1\u7684Time. \u5168\u90E8\u6570\u636E\u89C1 report.json \u4E0E frames.csv. ":
        "Frame intervals use the time of each Present call (the software-present timing used by RTSS/PresentMon), not the time pixels appear on screen. Present-to-scanout comes from DXGI frame statistics and is approximate. A stutter is an interval more than 1.5x the target plus 4 ms. Attribution compares the extra time spent in each Input → processing → GPU-ready → Present stage against normal. See report.json and frames.csv for all data.",
    "\u5E27\u95F4\u9694\u53D6\u6BCF\u6B21 Present \u8C03\u7528\u7684\u65F6\u523B（\u4E0E RTSS/PresentMon \u76F8\u540C\u7684\u8F6F\u4EF6\u9001\u663E\u53E3\u5F84），\u4E0D\u662F\u5C4F\u5E55\u5B9E\u9645\u663E\u793A\u65F6\u523B；“\u9001\u663E→\u4E0A\u5C4F”\u6765\u81EA DXGI \u5E27\u7EDF\u8BA1，\u662F\u8FD1\u4F3C\u503C。\u5361\u987F：\u5E27\u95F4\u9694\u8D85\u8FC7\u671F\u671B\u95F4\u9694 1.5 \u500D\u4E14\u591A 4 ms \u4EE5\u4E0A；\u5F52\u56E0\u6BD4\u8F83\u8FD9\u4E00\u5E27\u5728“\u5230\u8FBE→\u5904\u7406→GPU \u5C31\u7EEA→\u9001\u663E”\u5404\u6BB5\u6BD4\u5E73\u65F6\u591A\u82B1\u7684\u65F6\u95F4。\u5168\u90E8\u6570\u636E\u89C1 report.json \u4E0E frames.csv。":
        "Frame intervals use the time of each Present call (the software-present timing used by RTSS/PresentMon), not the time pixels appear on screen. Present-to-scanout comes from DXGI frame statistics and is approximate. A stutter is an interval more than 1.5x the target plus 4 ms. Attribution compares the extra time spent in each Input → processing → GPU-ready → Present stage against normal. See report.json and frames.csv for all data.",
    "\u6027\u80FD\u8BCA\u65AD report files": "Performance diagnostics report files",
    "Veyra \u6027\u80FD\u8BCA\u65AD\u6458\u8981": "Klystral Performance Diagnostics Summary",
    "Veyra \u6027\u80FD\u8BCA\u65AD\u62A5\u544A": "Klystral Performance Diagnostics Report",
    "Veyra \u6027\u80FD\u8BCA\u65AD\u5BF9\u6BD4": "Klystral Performance Diagnostics Comparison",
    "Veyra \u8BCA\u65AD\u5BF9\u6BD4": "Klystral Diagnostics Comparison",
    "\u6B63\u5728\u5206\u6790…": "Analyzing…",
    "\u4E3B\u8981\u53D1\u73B0": "Key findings",
    "\u5173\u952E\u6307\u6807（\u7A33\u5B9A\u6BB5）": "Key metrics (steady-state segment)",
    "\u9001\u663E\u5E27\u6570（\u771F\u5B9E/\u751F\u6210）": "Presented frames (real/generated)",
    "\u5E27\u95F4\u9694 P50/P95/P99/\u6700\u5927 ms": "Frame interval P50/P95/P99/max (ms)",
    "1% low（P99 \u6362\u7B97 / \u6700\u6162 1% \u5E73\u5747）": "1% low (P99-derived / slowest 1% average)",
    "0.1% low（P99.9 / \u6700\u6162 0.1% \u5E73\u5747）": "0.1% low (P99.9 / slowest 0.1% average)",
    "\u5361\u987F（>1.5×/2×/3× \u671F\u671B\u95F4\u9694、>50/100 ms）": "Stutters (interval >1.5x/2x/3x target, >50/100 ms)",
    "\u8282\u62CD\u4E0D\u5747（\u504F\u79BB\u671F\u671B >25%）": "Irregular pacing (over 25% from target)",
    "\u5230\u8FBE→\u9001\u663E P50/P95 ms": "Input-to-present P50/P95 (ms)",
    "\u5230\u8FBE→\u5F00\u59CB\u5904\u7406 P95 ms": "Input-to-processing-start P95 (ms)",
    "\u5F00\u59CB\u5904\u7406→GPU \u5C31\u7EEA P95 ms": "Processing-start-to-GPU-ready P95 (ms)",
    "\u9001\u663E\u8C03\u7528 P95/\u6700\u5927 ms": "Present-call P95/max (ms)",
    "\u665A\u4E8E\u671F\u9650\u6BD4\u4F8B（>0.5 ms）": "Deadline-miss share (>0.5 ms)",
    "\u9001\u663E→\u4E0A\u5C4F P50（DXGI \u7EDF\u8BA1） ms": "Present-to-scanout P50 (DXGI stats, ms)",
    "\u5237\u65B0\u7387 / \u53EF\u53D8\u5237\u65B0\u751F\u6548\u79D2\u6570": "Refresh rate / VRR-active seconds",
    "\u6309\u8BBE\u7F6E\u7248\u672C（\u8BB0\u5F55\u671F\u95F4\u6539\u8FC7\u8BBE\u7F6E）": "By settings revision (settings changed during recording)",
    "\u5361\u987F\u5F52\u56E0（\u989D\u5916\u65F6\u95F4\u5360\u6BD4）": "Stutter attribution (share of excess time)",
    "\u524D 10 \u4E2A\u5361\u987F\u4E8B\u4EF6": "Top 10 stutter events",
    "GPU \u9636\u6BB5（P50 / P95 / \u6700\u5927 ms）": "GPU stages (P50 / P95 / max ms)",
    "CPU \u9636\u6BB5（P50 / P95 / \u6700\u5927 ms）": "CPU stages (P50 / P95 / max ms)",
    "\u5F15\u64CE\u5FAA\u73AF\u5404\u6BB5（\u6BCF\u5708\u4E00\u6B21；controlAndSchedule \u542B\u7B49\u5F85）：": "Engine-loop phases (one sample per iteration; controlAndSchedule includes waiting):",
    "\u89C2\u5BDF\u5230\u7684\u500D\u6570 ": "Observed multiplier ",
    "\u751F\u6210\u5E27\u4E22\u5F03 ": "Discarded generated frames ",
    "\u8BC4\u4F30\u524D\u8DF3\u8FC7 ": "Skipped before evaluation ",
    "\u8865\u5E27 GPU P95 \u4E2D\u4F4D ": "Frame-generation GPU P95 median ",
    "\u5230\u8FBE\u95F4\u9694 P50/SD/P99 ": "Input interval P50/SD/P99 ",
    "\u65F6\u949F\u6F02\u79FB ": "Clock drift ",
    "\u7CFB\u7EDF\u91C7\u6837（\u6BCF\u79D2）": "System sampling (per second)",
    "\u7CFB\u7EDF CPU \u5E73\u5747/P90 ": "System CPU mean/P90 ",
    "Veyra CPU \u5E73\u5747 ": "Klystral CPU mean ",
    "GPU \u6700\u5FD9\u5F15\u64CE\u5E73\u5747 ": "Busiest GPU engine mean ",
    "Veyra ": "Klystral ",
    "\u5176\u4ED6\u8FDB\u7A0B P90 ": "Other processes P90 ",
    "\u5CF0\u503C ": "peak ",
    "NVIDIA \u9891\u7387\u5E73\u5747 ": "NVIDIA clock mean ",
    "\u529F\u8017\u5E73\u5747 ": "power mean ",
    "\u6E29\u5EA6\u6700\u9AD8 ": "max temperature ",
    "\u964D\u9891\u539F\u56E0 ": "Clock-limit reason ",
    "\u754C\u9762\u7EBF\u7A0B\u6700\u957F\u95F4\u9694 ": "Longest UI-thread gap ",
    "\u8BB0\u5F55\u671F\u95F4\u7684\u8BBE\u7F6E\u53D8\u5316": "Settings changes during recording",
    "\u7528\u6237\u6807\u8BB0": "User markers",
    "\u524D 5 \u79D2\u6700\u957F\u95F4\u9694 ": "Worst interval in the prior 5 s ",
    "\u65E5\u5FD7\u9519\u8BEF（\u524D\u51E0\u6761）": "Log errors (first few)",
    "\u6587\u4EF6：": "Files: ",
    "\u8BC1\u636E：": "Evidence: ",
    "\u5EFA\u8BAE：": "Advice: ",
    "\u5F00\u53D1：": "Developer note: ",
    "\u65E0\u5DEE\u5F02": "No differences",
    "（\u65E0\u5DEE\u5F02）": "(No differences)",
    "\u73AF\u5883\u5DEE\u5F02": "Environment differences",
    "\u504F\u597D\u8BBE\u7F6E\u5DEE\u5F02": "Preference differences",
    "\u754C\u9762\u8BBE\u7F6E\u5DEE\u5F02": "UI setting differences",
    "target\u8F93\u51FA ": "Target output ",
    "\u6700\u957F\u5E27interval": "Longest frame interval",
    "stutters\u6BCF\u5206\u949F ": "stutters per minute ",
    "\u8BB0\u5F55\u4E0D\u5B8C\u6574:": "Incomplete recording:",
    "Top 10 stutter events\n\n| Time | \u6700\u957Finterval ms": "Top 10 stutter events\n\n| Time | Longest interval (ms)",
    " \u6B21, User markers ": " times; user markers ",
    " \u6B21, " : " times, ",
    " \u6B21\\n": " times\\n",
    " \u6B21\"": " times\"",
    " \u6B21)": " samples)",
    " \u8BC4\u4F30 ": " evaluated ",
    " \u5BF9, Frame-generation": " pairs; frame-generation",
    " \u5BF9, ": " pairs, ",
    " \u5E27, Input interval": " frames; input interval",
    " \u8DF3\u8FC7 ": " skipped ",
    "\u5168\u90E8Metric": "all metrics",
    "\u9010\u5E27": "per-frame",
    "\u56FE\u8868": "charts",
    "\u539F\u59CB\u8BB0\u5F55": "raw recording",
    "\u65E5\u5FD7\u7247\u6BB5": "log excerpts",
    "Environment\u5FEB\u7167": "environment snapshot",
    "\u6CA1\u6709\u53D1\u73B0. ": "No findings. ",
    "\u5173\u952EMetric": "Key metrics",
    "Average\u5E27\u7387": "Average frame rate",
    "slowest 1% Average": "Slowest 1% average",
    "1% low(P99)": "1% low (P99)",
    "target\u5E27\u7387": "Target frame rate",
    "stutters/\u5206\u949F": "Stutters per minute",
    "Present\u8C03\u7528 P95": "Present call P95",
    "Present→\u4E0A\u5C4F P50": "Present-to-scanout P50",
    "\u7CFB\u7EDF CPU Average": "System CPU average",
    "\u6BCFsPresentFrames\u4E0E 1% low": "Frames presented per second and 1% low",
    "\u6BCFsFrames": "Frames per second",
    "(P99, 10 s)": "(P99, 10 s)",
    "slowest 1% Average(10 s)": "slowest 1% average (10 s)",
    "\u8BBE\u7F6E\u53D8\u5316": "Settings changes",
    "\u9010\u5E27interval": "Per-frame interval",
    "real\u5E27": "Real frames",
    "generated\u5E27": "Generated frames",
    "\u5DF2\u62BD\u6837\u663E\u793A ": "Sampled points: ",
    "System sampling(%)": "System sampling (%)",
    "\u7CFB\u7EDF CPU": "System CPU",
    "\u5176\u4ED6\u8FDB\u7A0B GPU": "Other-process GPU",
    "GPU \u6700\u5FD9\u5F15\u64CE": "Busiest GPU engine",
    "stutters\u4E8B\u4EF6(\u6309High\u7A0B\u5EA6)": "Stutter events (by severity)",
    "\u6700\u957Finterval": "Longest interval",
    "\u989D\u5916Time": "Excess time",
    "GPU Stage\u8017\u65F6(ms)": "GPU stage time (ms)",
    "CPU Stage\u8017\u65F6(ms)": "CPU stage time (ms)",
    "<th>\u8BBE\u7F6E</th>": "<th>Setting</th>",
    "\u663E\u793A\u7AEF(DXGI \u7EDF\u8BA1)": "Display (DXGI statistics)",
    "<h2>\u8BF4\u660E</h2>": "<h2>Notes</h2>",
    "\u5E27interval\u53D6\u6BCF\u6B21 Present \u8C03\u7528\u7684\u65F6\u523B(\u4E0E RTSS/PresentMon \u76F8\u540C\u7684\u8F6F\u4EF6Present\u53E3\u5F84), \u4E0DYes\u5C4F\u5E55\u5B9E\u9645\u663E\u793A\u65F6\u523B; “Present→\u4E0A\u5C4F”\u6765\u81EA DXGI \u5E27\u7EDF\u8BA1, Yes\u8FD1\u4F3CValue. stutters: \u5E27interval\u8D85\u8FC7targetinterval 1.5 \u500D\u4E14\u591A 4 ms \u4EE5\u4E0A; Attribution\u6BD4\u8F83\u8FD9\u4E00\u5E27\u5728“Input→\u5904\u7406→GPU ready→Present”\u5404\u6BB5\u6BD4\u5E73\u65F6\u591A\u82B1\u7684Time. \u5168\u90E8\u6570\u636E\u89C1 report.json \u4E0E frames.csv.":
        "Frame intervals use the time of each Present call (the software-present timing used by RTSS/PresentMon), not the time pixels appear on screen. Present-to-scanout comes from DXGI frame statistics and is approximate. A stutter is an interval more than 1.5x the target plus 4 ms. Attribution compares the extra time spent in each Input → processing → GPU-ready → Present stage against normal. See report.json and frames.csv for all data.",
    "Metric(B \u76F8\u5BF9 A)": "Metrics (B compared with A)",
    "B \u66F4\u597D": "B is better",
    "B \u66F4\u5DEE": "B is worse",
    "\u76F8\u540C": "Same",
    "\u540D\u79F0": "Name",
    "\u53D8\u5316": "Change",
    "\u7ED3\u8BBA": "Conclusion",
    "Revision: ": "Version: ",
    "；\u8BB0\u5F55 ": "; Duration ",
    " \u79D2; Source ": " s; Source ",
    "; \u8BB0\u5F55 ": "; Duration ",
    " · \u8BB0\u5F55 ": " · Duration ",
    " \u5E27)": " frames)",
    "Input ": "input ",
    "\u65F6\u95F4 ": "Time ",
    "\u8BF4\u660E": "Notes",
    "\u6307\u6807": "Metric",
    "\u503C": "Value",
    "\u7248\u672C": "Revision",
    "\u65F6\u95F4\u6BB5": "Interval",
    "\u5E27\u6570": "Frames",
    "\u500D\u6570": "Multiplier",
    "\u5361\u987F": "stutters",
    "\u65F6\u95F4": "Time",
    "\u6B21\u6570": "Count",
    "\u5F52\u56E0": "Attribution",
    "\u9636\u6BB5": "Stage",
    "\u6807\u8BB0": "Markers",
    "\u6700\u5927": "max",
    "\u5E73\u5747": "Average",
    "\u6700\u6162": "slowest",
    "\u771F\u5B9E": "real",
    "\u751F\u6210": "generated",
    "\u8F93\u5165": "Input",
    "\u6765\u6E90": "Source",
    "\u5230\u8FBE": "Input",
    "\u9001\u663E": "Present",
    "\u5F00\u59CB\u5904\u7406": "processing start",
    "\u5C31\u7EEA": "ready",
    "\u671F\u671B": "target",
    "\u95F4\u9694": "interval",
    "\u8282\u62CD": "pacing",
    "\u79D2": "s",
    "\u7528\u6237": "user",
    "\u8865\u5E27": "Frame generation",
    "\u4E22\u5F03\u539F\u56E0 ": "Discard reason ",
    "\u65E5\u5FD7：": "Log: ",
    "\u51C6\u5165 ": "admitted ",
    "\u5BF9，\u62D2\u7EDD ": " pairs; rejected ",
    "\u8F93\u5165 ": "input ",
    "\u7C7B\u578B ": "Type ",
    "\u63A5\u53D7 ": "accepted ",
    "\u7CFB\u7EDF\u91C7\u6837": "System sampling",
    "\u73AF\u5883": "Environment",
    "\u4E4B\u524D": "Before",
    "\u4E4B\u540E": "After",
    "\u91CD\u5EFA": "Pipeline reset",
    "\u4E25\u91CD": "High",
    "\u6CE8\u610F": "Medium",
    "\u901A\u8FC7": "Pass",
    "\u63D0\u793A": "Info",
    "\u65E0": "None",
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
    "NVIDIA Smooth Motion \u6B63\u4F5C\u7528\u4E8E Veyra": "NVIDIA Smooth Motion is active in Klystral",
    "\u5728 NVIDIA App → \u56FE\u5F62 → \u7A0B\u5E8F\u8BBE\u7F6E\u91CC\u5BF9 Veyra（veyra_qml_ui.exe）\u5173\u95ED Smooth Motion。": "In NVIDIA App > Graphics > Program settings, disable Smooth Motion for Klystral (Klystral.Player.exe).",
    "\u9A71\u52A8\u5E27\u751F\u6210\u6A21\u5757 NvPresent64.dll \u5DF2\u52A0\u8F7D\u5230 Veyra \u8FDB\u7A0B": "Driver frame-generation module NvPresent64.dll is loaded in the Klystral process",
    "；\u6BCF\u79D2 Present ": "; Present calls per second: ",
    " \u6B21、DXGI \u8BA1\u6570 ": "; DXGI count: ",
    "GamePP（\u6E38\u52A0\u52A0）": "GamePP",
    " \u6CE8\u5165\u4E86 Veyra": " is injecting into Klystral",
    "\u5173\u95ED\u5B83，\u6216\u5728\u5B83\u7684\u8BBE\u7F6E\u91CC\u628A veyra_qml_ui.exe \u52A0\u5165\u6392\u9664\u5217\u8868。": "Close it or add Klystral.Player.exe to its exclusion list.",
    " \u5DF2\u52A0\u8F7D": " is loaded",
    "；\u5361\u987F\u4E2D ": "; hitch excess time: ",
    "% \u7684\u989D\u5916\u65F6\u95F4\u82B1\u5728\u9001\u663E\u8C03\u7528\u4E0A": "% spent in Present calls",
    "\u9A71\u52A8\u53EF\u80FD\u5F3A\u5236\u5173\u95ED\u4E86\u5782\u76F4\u540C\u6B65（\u4F1A\u6495\u88C2）": "The driver may have forced V-Sync off (which can cause tearing)",
    "NVIDIA \u63A7\u5236\u9762\u677F → \u7BA1\u7406 3D \u8BBE\u7F6E → \u7A0B\u5E8F\u8BBE\u7F6E：veyra_qml_ui.exe \u7684“\u5782\u76F4\u540C\u6B65”\u6539\u4E3A“\u4F7F\u7528 3D \u5E94\u7528\u7A0B\u5E8F\u8BBE\u7F6E”。": "In NVIDIA Control Panel > Manage 3D settings > Program settings, set V-Sync for Klystral.Player.exe to Use the 3D application setting.",
    "\u9001\u663E\u5230\u4E0A\u5C4F\u7684\u4E2D\u4F4D\u65F6\u95F4 ": "Median present-to-scanout time ",
    " ms（\u56FA\u5B9A\u5237\u65B0\u4E0B\u6B63\u5E38\u5E94\u63A5\u8FD1\u4E00\u4E2A\u5237\u65B0\u5468\u671F）": " ms (normally close to one refresh interval at a fixed refresh rate)",
    "\u663E\u793A\u5668\u7684\u53EF\u53D8\u5237\u65B0\u6B63\u5728\u8DDF\u968F Veyra": "Display VRR is following Klystral",
    "\u82E5\u753B\u9762\u95EA\u70C1\u6216\u679C\u51BB\u611F：\u5728 NVIDIA \u63A7\u5236\u9762\u677F\u5BF9 Veyra \u8BBE“\u663E\u793A\u5668\u6280\u672F：\u56FA\u5B9A\u5237\u65B0”，\u6216\u5728 Veyra \u91CC\u5F00\u542F\u53EF\u53D8\u5237\u65B0\u5F00\u5173\u8BA9\u9001\u663E\u5339\u914D。": "If the image flickers or judders, set Monitor Technology to Fixed Refresh for Klystral in NVIDIA Control Panel, or enable variable refresh in Klystral so presentation can match the display.",
    "\u53EF\u53D8\u5237\u65B0\u751F\u6548 ": "VRR active for ",
    " \u79D2": " s",
    "\u5361\u987F\u6309\u56FA\u5B9A\u5468\u671F\u51FA\u73B0（\u7EA6\u6BCF ": "Hitches repeat periodically (about every ",
    " \u79D2）": " s)",
    "\u901A\u5E38\u662F\u8F93\u51FA\u5E27\u7387\u4E0E\u5C4F\u5E55\u5237\u65B0\u7387\u4E0D\u6210\u6574\u6570\u500D\u9020\u6210\u7684\u62CD\u9891：\u8BA9\u8F93\u51FA\u5E27\u7387\u7B49\u4E8E\u5237\u65B0\u7387\u6216\u5176\u6574\u6570\u5206\u4E4B\u4E00，\u6216\u5F00\u542F\u53EF\u53D8\u5237\u65B0。": "This is often a beat between output and display rates. Match the output rate to the refresh rate or an integer fraction of it, or enable variable refresh.",
    " \u6B21\u5361\u987F，\u95F4\u9694\u4E2D\u4F4D ": " hitches; median interval ",
    " \u79D2（\u79BB\u6563 ": " s (coefficient of variation ",
    "；\u5237\u65B0 ": "; refresh ",
    " Hz，\u8F93\u51FA ": " Hz, output ",
    "\u91C7\u96C6\u5361\u9001\u5E27\u65F6\u95F4\u4E0D\u5747\u5300": "Capture card frame delivery is uneven",
    "\u6362 USB \u53E3（\u76F4\u8FDE\u673A\u8EAB USB 3）\u6216\u6362\u7EBF、\u5173\u95ED USB \u9009\u62E9\u6027\u6682\u505C；\u6362\u522B\u7684\u91C7\u96C6\u5361\u5BF9\u6BD4。": "Try a direct USB 3 port or another cable, disable USB selective suspend, and compare with another capture card.",
    "\u5230\u8FBE\u95F4\u9694\u4E2D\u4F4D ": "Input interval median ",
    " ms、\u6807\u51C6\u5DEE ": " ms, standard deviation ",
    " ms、P99 ": " ms, P99 ",
    "\u91C7\u96C6\u5361\u65F6\u949F\u4E0E\u7CFB\u7EDF\u65F6\u949F\u6F02\u79FB": "Capture card clock drift from the system clock",
    "\u957F\u65F6\u95F4\u8FD0\u884C\u540E\u82E5\u5E27\u7387\u51CF\u534A，\u62D4\u63D2\u91C7\u96C6\u5361\u5373\u53EF\u6062\u590D；\u53EF\u5411\u91C7\u96C6\u5361\u5382\u5546\u53CD\u9988。": "If the frame rate halves after long use, reconnect the capture card; report persistent drift to its manufacturer.",
    "\u8BBE\u5907\u65F6\u95F4\u6233\u76F8\u5BF9\u7CFB\u7EDF\u65F6\u949F\u6F02\u79FB\u7EA6 ": "Device timestamps drift from the system clock by about ",
    "\u53BB\u91CD\u5224\u5B9A\u4E0D\u7A33\u5B9A": "Frame deduplication is inconsistent",
    "30 \u5E27\u6E38\u620F\u53EF\u6539\u7528“60→30”；\u6216\u628A\u91C7\u96C6\u683C\u5F0F\u6539\u4E3A NV12/P010 \u518D\u8BD5\u81EA\u52A8\u53BB\u91CD。": "For 30 fps games, try 60-to-30 mode; or switch capture format to NV12/P010 and try automatic deduplication again.",
    "\u53BB\u91CD\u4E22\u6389 ": "Deduplication skipped ",
    "% \u7684\u8F93\u5165\u5E27（30 \u5E27\u5185\u5BB9\u7A33\u5B9A\u65F6\u5E94\u63A5\u8FD1 50%）": "% of input frames (near 50% is expected for stable 30 fps content)",
    "\u8865\u5E27\u8D85\u51FA GPU \u9884\u7B97": "Frame generation exceeds the GPU budget",
    "\u964D\u4F4E\u8865\u5E27\u6863\u4F4D（VFG \u9AD8→\u4E2D）\u6216\u500D\u6570，\u6216\u5C11\u5F00\u4E00\u5C42 NR、\u628A\u5185\u90E8\u5904\u7406\u5206\u8FA8\u7387\u964D\u5230 1080p/\u81EA\u52A8。": "Lower frame-generation quality (VFG High to Medium) or its multiplier, disable an NR layer, or reduce internal processing resolution to 1080p/Auto.",
    "\u751F\u6210\u5E27\u88AB\u4E22\u5F03 ": "Generated frames discarded ",
    "%，\u8BC4\u4F30\u524D\u8DF3\u8FC7\u7684\u8865\u5E27 ": "%; frame-generation frames skipped before evaluation ",
    "，\u8865\u5E27\u5BF9\u88AB\u62D2 ": "; frame pairs rejected ",
    "，\u8865\u5E27 GPU P95 ": "; frame-generation GPU P95 ",
    " ms（\u6E90\u95F4\u9694 ": " ms (source interval ",
    "；\u5361\u987F\u7EA6\u6BCF ": "; hitches recur about every ",
    " \u79D2\u4E00\u4E32（\u8865\u5E27\u88AB\u62D2\u540E\u5B9A\u671F\u91CD\u8BD5）": " s (periodic retries after frame-generation rejection)",
    "\u5361\u987F\u4E3B\u8981\u53D1\u751F\u5728 GPU \u5904\u7406": "Hitches are mainly during GPU processing",
    "\u964D\u4F4E\u589E\u5F3A\u6863\u4F4D\u6216\u5206\u8FA8\u7387；\u770B\u62A5\u544A\u91CC“GPU \u9636\u6BB5”\u54EA\u4E2A\u8017\u65F6\u6700\u9AD8。": "Lower enhancement quality or resolution; check which GPU stage takes the most time in the report.",
    "\u5361\u987F\u989D\u5916\u65F6\u95F4\u7684 ": "Hitch excess time: ",
    "% \u5728 GPU \u5904\u7406\u9636\u6BB5": "% in GPU processing",
    "\u522B\u7684\u7A0B\u5E8F\u5728\u5927\u91CF\u4F7F\u7528 GPU": "Other programs are using significant GPU resources",
    "\u5173\u95ED\u6216\u6682\u505C\u8FD9\u4E9B\u7A0B\u5E8F（\u6E38\u620F、\u5F55\u5C4F、\u58C1\u7EB8\u7B49）\u540E\u518D\u770B；\u540C\u673A\u73A9\u6E38\u620F\u65F6\u53EF\u9650\u5236\u6E38\u620F\u5E27\u7387。": "Close or pause those programs (games, capture, wallpapers) and check again; cap the game's frame rate when using Klystral alongside a game.",
    "\u5176\u4ED6\u8FDB\u7A0B GPU \u5360\u7528 P90 ": "Other-process GPU use P90 ",
    "，\u4E3B\u8981\u662F ": ", mainly ",
    "GPU \u88AB\u9650\u5236\u9891\u7387（\u7535\u6E90/\u529F\u8017/\u6E29\u5EA6）": "GPU clocks are limited (power or temperature)",
    "\u7B14\u8BB0\u672C\u8BF7\u63A5\u7535\u6E90；Windows \u7535\u6E90\u6A21\u5F0F\u9009“\u6700\u4F73\u6027\u80FD”；\u68C0\u67E5\u6563\u70ED。": "Connect laptops to power, set Windows power mode to Best performance, and check cooling.",
    "\u6B63\u5728\u4F7F\u7528\u7535\u6C60；": "Running on battery; ",
    "\u8282\u80FD\u6A21\u5F0F\u5F00\u542F；": "Power saver is enabled; ",
    "\u529F\u8017\u9650\u5236 ": "Power limit ",
    " \u79D2、\u6E29\u5EA6\u9650\u5236 ": " s, thermal limit ",
    " \u79D2（\u5171 ": " s (total ",
    "CPU \u4E0D\u8DB3\u6216\u5F15\u64CE\u7EBF\u7A0B\u88AB\u62D6\u4F4F": "CPU capacity is limited or an engine thread is delayed",
    "\u5173\u95ED\u540E\u53F0\u5360\u7528 CPU \u7684\u7A0B\u5E8F；\u540C\u673A\u73A9\u6E38\u620F\u65F6 CPU \u53EF\u80FD\u88AB\u6E38\u620F\u5360\u6EE1。": "Close CPU-heavy background programs; a game running at the same time may saturate the CPU.",
    "\u7CFB\u7EDF CPU \u5360\u7528 P90 ": "System CPU use P90 ",
    "%，\u5F15\u64CE\u5361\u987F\u8BB0\u5F55 ": "%; engine stalls recorded ",
    " \u6B21，\u5361\u987F\u989D\u5916\u65F6\u95F4\u7684 ": "; hitch excess time: ",
    "% \u5728\u5F15\u64CE\u6392\u961F": "% in the engine queue",
    "\u8BB0\u5F55\u671F\u95F4\u591A\u6B21\u6539\u8BBE\u7F6E\u6216\u8DF3\u8F6C，\u6BCF\u6B21\u90FD\u4F1A\u91CD\u5EFA\u4E00\u6B21": "Settings changes or seeks caused repeated pipeline rebuilds",
    "\u8FD9\u7C7B\u505C\u987F\u662F\u6B63\u5E38\u7684\u91CD\u5EFA\u8FC7\u7A0B；\u6BD4\u8F83\u6D41\u7545\u5EA6\u65F6\u8BF7\u5728\u4E0D\u6539\u8BBE\u7F6E\u7684\u4E00\u6BB5\u91CC\u770B。": "These pauses are expected during rebuilds. Compare smoothness during a segment without settings changes.",
    "\u91CD\u5EFA ": "Rebuilds: ",
    " \u6B21（\u6BCF\u5206\u949F ": " (per minute: ",
    "\u753B\u9762\u7531\u7CFB\u7EDF\u5408\u6210（\u7A97\u53E3\u6A21\u5F0F）": "The desktop compositor is composing the image (windowed mode)",
    "\u5168\u5C4F\u64AD\u653E\u53EF\u51CF\u5C11\u4E00\u5E27\u5DE6\u53F3\u7684\u663E\u793A\u5EF6\u8FDF，\u5E76\u907F\u514D\u7A97\u53E3\u4E0B\u8865\u5E27\u88AB\u5408\u6210\u5668\u4E22\u5E27。": "Fullscreen playback can reduce display latency by about one frame and prevent the compositor from dropping generated frames.",
    "\u5408\u6210\u65B9\u5F0F\u4E3A“composed”\u7684\u65F6\u95F4\u5360 ": "Time spent in composed mode: ",
    "\u542F\u52A8\u6216\u9996\u6B21\u5F00\u542F\u6548\u679C\u65F6\u7F16\u8BD1\u8017\u65F6\u5F88\u957F": "Startup or first-use shader compilation took a long time",
    "\u9996\u6B21\u8FD0\u884C\u6216\u9A71\u52A8\u66F4\u65B0\u540E\u4F1A\u91CD\u65B0\u7F16\u8BD1\u7740\u8272\u5668，\u7B49\u4E00\u6B21\u8DD1\u5B8C\u5373\u53EF；\u6BCF\u6B21\u90FD\u5F88\u6162\u8BF7\u68C0\u67E5\u9A71\u52A8\u7684\u7740\u8272\u5668\u7F13\u5B58\u8BBE\u7F6E。": "Shaders are recompiled on first run and after driver updates. Let this finish once; if it is slow every time, check the driver's shader-cache settings.",
    "\u5355\u6B21\u521B\u5EFA/\u7F16\u8BD1\u6700\u957F ": "Longest device/pipeline creation or compilation: ",
    "\u663E\u5B58\u7D27\u5F20": "Video memory is constrained",
    "\u964D\u4F4E\u5904\u7406\u5206\u8FA8\u7387\u6216\u8865\u5E27\u6863\u4F4D，\u5173\u95ED\u540C\u65F6\u8FD0\u884C\u7684\u6E38\u620F\u6216\u5176\u4ED6\u5360\u663E\u5B58\u7684\u7A0B\u5E8F。": "Reduce processing resolution or frame-generation quality, and close games or other memory-heavy programs.",
    "Veyra \u663E\u5B58\u6700\u9AD8 ": "Klystral peak video memory ",
    " MiB，\u9884\u7B97 ": " MiB; budget ",
    "“1% low”\u8BFB\u6570\u5728\u53F0\u9636\u5F0F\u8DF3\u52A8，\u5E27\u65F6\u95F4\u5206\u5E03\u672C\u8EAB\u7A33\u5B9A": "The 1% low value changes in steps while frame-time distribution stays stable",
    "\u754C\u9762\u7684 1% low \u662F\u6700\u8FD1 10 \u79D2\u5E27\u95F4\u9694\u7684\u7B2C 99 \u767E\u5206\u4F4D；\u957F\u95F4\u9694\u6B21\u6570\u521A\u597D\u8DE8\u8FC7\u95E8\u69DB\u65F6\u8BFB\u6570\u4F1A\u6210\u53F0\u9636\u8DF3，\u4E0D\u4EE3\u8868\u53D8\u5361。": "The UI's 1% low is derived from the 99th percentile of frame intervals over the last 10 seconds. It can jump when a long interval crosses the threshold; this does not by itself mean playback became less smooth.",
    "10 \u79D2\u7A97\u53E3\u7684 P99 \u8BFB\u6570\u6CE2\u52A8 ": "P99 variation in the 10-second window: ",
    "%，\u6700\u6162 1% \u5E73\u5747\u53EA\u6CE2\u52A8 ": "%; slowest 1% average varies by only ",
    "\u8BB0\u5F55\u4E0D\u5B8C\u6574": "Recording is incomplete",
    "\u6570\u636E\u4ECD\u53EF\u5206\u6790；\u5982\u53CD\u590D\u51FA\u73B0，\u8BF7\u7F29\u77ED\u8BCA\u65AD\u65F6\u957F。": "The data can still be analyzed. If this recurs, shorten the diagnostic recording.",
    "\u8BB0\u5F55\u672A\u6B63\u5E38\u7ED3\u675F（\u7A0B\u5E8F\u9000\u51FA\u6216\u5D29\u6E83）": "Recording did not end normally (the app exited or crashed)",
    "\u4E22\u5931 ": "Lost ",
    " \u6761\u4E8B\u4EF6": " events",
    "\u6574\u4F53\u6D41\u7545": "Playback looks smooth overall",
    "\u8FD9\u6BB5\u8BB0\u5F55\u91CC\u6CA1\u6709\u53D1\u73B0\u660E\u663E\u95EE\u9898。": "No obvious issue was found in this recording.",
    "\u5E73\u5747 ": "Average ",
    " fps，\u6700\u6162 1% \u5E73\u5747 ": " fps; slowest 1% average ",
    " fps，\u5361\u987F\u6BCF\u5206\u949F ": " fps; hitches per minute ",
    " \u6B21": " times",
    "\u5361\u987F\u4E3B\u8981\u53D1\u751F\u5728：": "Hitches are mainly attributed to: ",
    "\u8BF7\u628A\u8FD9\u4E2A\u8BCA\u65AD\u5305\u53D1\u7ED9\u5F00\u53D1\u8005\u4EE5\u4FBF\u5B9A\u4F4D。": "Share this diagnostic bundle with the developer to help investigate.",
    "\u5361\u987F\u6BCF\u5206\u949F ": "Hitches per minute: ",
    "% \u7684\u989D\u5916\u65F6\u95F4\u5728\u8FD9\u4E00\u9636\u6BB5": "% of excess time in this stage",
    " (\u4E3B)": " (primary)",
    " fps · \u6700\u61621%\u5E73\u5747 ": " fps · slowest 1% average ",
    " · \u5361\u987F ": " · hitches ",
    "\u5E73\u5747\u5E27\u7387": "Average FPS",
    "\u6700\u6162 1% \u5E73\u5747": "Slowest 1% average",
    "\u5361\u987F/\u5206\u949F": "Hitches per minute",
    "\u6700\u957F\u5E27\u95F4\u9694 ms": "Longest frame interval (ms)",
    "\u5E27\u95F4\u9694 P99 ms": "Frame interval P99 (ms)",
    "\u8282\u62CD\u4E0D\u5747\u6BD4\u4F8B": "Irregular pacing share",
    "\u5230\u8FBE→\u9001\u663E P50 ms": "Input-to-present P50 (ms)",
    "\u5230\u8FBE→\u9001\u663E P95 ms": "Input-to-present P95 (ms)",
    "\u751F\u6210\u5E27\u4E22\u5F03\u6BD4\u4F8B": "Generated-frame discard share",
    "\u9001\u663E→\u4E0A\u5C4F P50 ms": "Present-to-scanout P50 (ms)",
    "\u7CFB\u7EDF CPU \u5E73\u5747 %": "System CPU mean (%)",
    "Veyra GPU \u5360\u7528\u5E73\u5747 %": "Klystral GPU use mean (%)",
    "\u8F93\u5165\u65AD\u6863（\u91C7\u96C6/\u89E3\u7801\u6CA1\u6309\u65F6\u9001\u6765\u65B0\u753B\u9762）": "Input gap (capture/decode did not deliver a frame on time)",
    "\u5F15\u64CE\u6392\u961F（CPU \u4FA7\u5904\u7406\u665A\u4E86）": "Engine queue (CPU processing was late)",
    "GPU \u5904\u7406\u8D85\u65F6": "GPU processing over budget",
    "\u9001\u663E\u8C03\u7528\u963B\u585E（\u9A71\u52A8/\u7CFB\u7EDF/\u53E0\u52A0\u5C42）": "Present call blocked (driver, system or overlay)",
    "\u8282\u62CD\u7B49\u5F85": "Pacing wait",
    "\u751F\u6210\u5E27\u88AB\u8DF3\u8FC7\u6216\u4E22\u5F03（\u8865\u5E27\u6CA1\u8D76\u4E0A）": "Generated frame skipped or discarded (frame generation fell behind)",
    "\u91CD\u5EFA（\u6539\u8BBE\u7F6E/\u5207\u6362/\u8DF3\u8F6C）": "Pipeline rebuild (settings change, mode switch or seek)",
    "\u672A\u80FD\u5F52\u56E0": "Unattributed",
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
    perf_updated = perf_updated.replace('tr("\u6B63\u5728\u5206\u6790…")', 'tr("Analyzing…")')
    perf_updated = perf_updated.replace('if (v.isBool()) return v.boolean() ? "\u662F" : "\u5426";',
                                        'if (v.isBool()) return v.boolean() ? "Yes" : "No";')
    perf_updated = perf_updated.replace('QStringLiteral("\u8BCA\u65AD")', 'QStringLiteral("Diagnostics")')
    perf_updated = perf_updated.replace('QStringLiteral("Veyra\u8BCA\u65AD_%1")', 'QStringLiteral("Klystral-Diagnostics_%1")')
    perf_updated = perf_updated.replace('QStringLiteral("Veyra\u8BCA\u65AD_%1-%2")', 'QStringLiteral("Klystral-Diagnostics_%1-%2")')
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
    report_updated = report_updated.replace('if (v.isBool()) return v.boolean() ? "\u662F" : "\u5426";',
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
    analyzer_updated = analyzer.replace("Veyra \u6027\u80FD\u8BCA\u65AD", "Klystral performance diagnostics")
    analyzer_updated = analyzer_updated.replace("Veyra\u8BCA\u65AD_*.zip", "Klystral-Diagnostics_*.zip")
    analyzer_updated = analyzer_updated.replace('L"Veyra\u8BCA\u65AD\u5BF9\u6BD4"', 'L"Klystral-Diagnostics-Comparison"')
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
    header_updated = header.replace("\u6027\u80FD\u8BCA\u65AD", "performance diagnostics").replace("Veyra\u8BCA\u65AD_", "Klystral-Diagnostics_")
    header_updated = header_updated.replace("veyra_frame_analyzer.exe", "Klystral.FrameAnalyzer.exe")
    if header_updated != header:
        changes.append("updated diagnostics source documentation")

    qml_test = qml_test_path.read_text(encoding="utf-8")
    qml_test_updated = qml_test.replace("\\Videos\\Veyra\\\u8BCA\u65AD", "\\Videos\\Klystral\\Diagnostics")
    qml_test_updated = qml_test_updated.replace("Veyra\u8BCA\u65AD_", "Klystral-Diagnostics_")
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
    if ("Veyra" in report_updated or "Veyra\u8BCA\u65AD" in perf_updated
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
