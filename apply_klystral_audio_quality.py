#!/usr/bin/env python3
"""Add a linked soft-knee output peak limiter and regression checks."""
from __future__ import annotations

import argparse
from pathlib import Path


OLD_LIMITER = '''inline void limitPcmPeaks(float* samples,size_t frames,unsigned channels){
    for(size_t i=0;i<frames*channels;++i)
        samples[i]=std::isfinite(samples[i])?std::clamp(samples[i],-1.0f,1.0f):0.0f;
}'''

NEW_LIMITER = '''// KLYSTRAL_LINKED_SOFT_KNEE_LIMITER
// Linked 5% soft knee keeps boosted multichannel audio below full scale
// while preserving the balance between channels in every frame. Quiet samples
// pass through exactly without a second memory pass. This is a peak guard, not
// loudness normalisation.
inline void limitPcmPeaks(float* samples,size_t frames,unsigned channels){
    constexpr float knee=0.95f;
    constexpr float ceilingRoom=1.0f-knee;
    for(size_t frame=0;frame<frames;++frame){
        float peak=0;
        bool nonFinite=false;
        for(unsigned channel=0;channel<channels;++channel){
            const float value=samples[frame*channels+channel];
            if(std::isfinite(value))peak=std::max(peak,std::abs(value));
            else nonFinite=true;
        }
        if(peak<=knee&&!nonFinite)continue;
        float reduction=1.0f;
        if(peak>knee){
            const float excess=peak-knee;
            const float limited=knee+excess/(1.0f+excess/ceilingRoom);
            reduction=limited/peak;
        }
        for(unsigned channel=0;channel<channels;++channel){
            float& value=samples[frame*channels+channel];
            value=std::isfinite(value)?value*reduction:0.0f;
        }
    }
}'''

OLD_POSITIVE = '''        limitPcmPeaks(hot.data(),240,channels);
        for(float p:hot)require(p==1,"positive peaks bounded");'''
NEW_POSITIVE = '''        limitPcmPeaks(hot.data(),240,channels);
        for(float p:hot)require(p>0.99f&&p<1.0f,"positive peaks use the soft knee below full scale");'''
OLD_NEGATIVE = '''        limitPcmPeaks(hot.data(),240,channels);for(float p:hot)require(p==-1,"negative peaks bounded");'''
NEW_NEGATIVE = '''        limitPcmPeaks(hot.data(),240,channels);for(float p:hot)require(p<-0.99f&&p>-1.0f,"negative peaks use the soft knee below full scale");'''
OLD_INVALID = '''    limitPcmPeaks(invalid.data(),2,2);require(invalid==std::array<float,4>{0,0,-1,1},"peak guard sanitises non-finite samples");'''
NEW_INVALID = '''    limitPcmPeaks(invalid.data(),2,2);
    require(invalid[0]==0&&invalid[1]==0&&invalid[2]<-0.99f&&invalid[2]>-1.0f&&
            invalid[3]>0.99f&&invalid[3]<1.0f,"peak guard sanitises non-finite samples and limits finite peaks");
    std::array<float,2> linked{2.0f,0.5f};
    limitPcmPeaks(linked.data(),1,2);
    require(std::abs(linked[0]/linked[1]-4.0f)<0.0001f,"multichannel limiting preserves channel balance");
    std::array<float,2> quiet{0.25f,-0.5f},quietBefore=quiet;
    limitPcmPeaks(quiet.data(),1,2);
    require(quiet==quietBefore,"signals below the soft knee pass unchanged");'''

HEALTH_PATCHES = (
    (
        "include/veyra/ui/QmlPlayerBridge.h",
        "    Q_PROPERTY(bool audioSkewKnown READ audioSkewKnown NOTIFY telemetryChanged)",
        "    Q_PROPERTY(bool audioSkewKnown READ audioSkewKnown NOTIFY telemetryChanged)\n"
        "    Q_PROPERTY(qulonglong captureAudioUnderruns READ captureAudioUnderruns NOTIFY telemetryChanged)\n"
        "    Q_PROPERTY(qulonglong captureAudioResets READ captureAudioResets NOTIFY telemetryChanged)\n"
        "    Q_PROPERTY(qulonglong captureAudioEndpointRetries READ captureAudioEndpointRetries NOTIFY telemetryChanged)\n"
        "    // KLYSTRAL_AUDIO_HEALTH_PROPERTIES",
        "KLYSTRAL_AUDIO_HEALTH_PROPERTIES",
    ),
    (
        "include/veyra/ui/QmlPlayerBridge.h",
        "    bool audioSkewKnown() const;",
        "    bool audioSkewKnown() const;\n"
        "    qulonglong captureAudioUnderruns() const;\n"
        "    qulonglong captureAudioResets() const;\n"
        "    qulonglong captureAudioEndpointRetries() const;\n"
        "    // KLYSTRAL_AUDIO_HEALTH_GETTERS",
        "KLYSTRAL_AUDIO_HEALTH_GETTERS",
    ),
    (
        "src/ui/bridge/View.cpp",
        "bool QmlPlayerBridge::audioSkewKnown() const {\n"
        "    const auto& skew = impl_->snapshot.captureAudio.skewMs;\n"
        "    return audioSyncLive() && skew.has_value() && std::isfinite(*skew) && std::abs(*skew) < 5000.0;\n"
        "}",
        "bool QmlPlayerBridge::audioSkewKnown() const {\n"
        "    const auto& skew = impl_->snapshot.captureAudio.skewMs;\n"
        "    return audioSyncLive() && skew.has_value() && std::isfinite(*skew) && std::abs(*skew) < 5000.0;\n"
        "}\n"
        "qulonglong QmlPlayerBridge::captureAudioUnderruns() const { return qulonglong(impl_->snapshot.captureAudio.underruns); }\n"
        "qulonglong QmlPlayerBridge::captureAudioResets() const { return qulonglong(impl_->snapshot.captureAudio.resets); }\n"
        "qulonglong QmlPlayerBridge::captureAudioEndpointRetries() const { return qulonglong(impl_->snapshot.captureAudio.endpointRetries); }\n"
        "// KLYSTRAL_AUDIO_HEALTH_GETTERS",
        "KLYSTRAL_AUDIO_HEALTH_GETTERS",
    ),
    (
        "qml/Veyra/SettingsPage.qml",
        "                    VGroup {\n"
        "                        VRow {\n"
        "                            label: qsTr(\"\u8F93\u51FA\u8BBE\u5907\u4E0E\u4E0B\u6DF7\")\n"
        "                            hint: veyra.audioOutputStatus\n"
        "                            VButton { text: qsTr(\"\u97F3\u9891\u8BBE\u7F6E…\"); onClicked: veyra.openAudioDialog() }\n"
        "                        }\n"
        "                    }",
        "                    VGroup {\n"
        "                        VRow {\n"
        "                            label: qsTr(\"\u8F93\u51FA\u8BBE\u5907\u4E0E\u4E0B\u6DF7\")\n"
        "                            hint: veyra.audioOutputStatus\n"
        "                            VButton { text: qsTr(\"\u97F3\u9891\u8BBE\u7F6E…\"); onClicked: veyra.openAudioDialog() }\n"
        "                        }\n"
        "                    }\n"
        "                    VGroup {\n"
        "                        VH2 { text: \"Live audio health\" }\n"
        "                        VRow {\n"
        "                            label: \"Capture A/V offset\"\n"
        "                            hint: veyra.audioSkewKnown ? \"Measured capture audio/video skew\" : \"No live capture sync measurement is available\"\n"
        "                            Text { text: veyra.audioSkewKnown ? veyra.audioSkewMs.toFixed(2) + \" ms\" : \"Not measured\"; color: veyra.audioSkewKnown && Math.abs(veyra.audioSkewMs) > 20 ? Theme.warn : Theme.t1; font.family: Theme.fontMono }\n"
        "                        }\n"
        "                        VRow { label: \"Capture underruns\"; hint: \"Cumulative live capture audio gaps for this session\"; value: String(veyra.captureAudioUnderruns) }\n"
        "                        VRow { label: \"Capture recoveries\"; hint: \"Audio clock resets and endpoint retries\"; value: String(veyra.captureAudioResets + veyra.captureAudioEndpointRetries) }\n"
        "                        VRow { label: \"Output fallback\"; hint: veyra.audioOutputFallback ? \"Selected endpoint unavailable; using Windows default\" : \"Using selected endpoint\"; value: veyra.audioOutputFallback ? \"Fallback\" : \"Normal\" }\n"
        "                        VButton { text: \"Refresh audio devices\"; onClicked: veyra.refreshAudioDevices() }\n"
        "                    }\n"
        "                    // KLYSTRAL_AUDIO_HEALTH_UI",
        "KLYSTRAL_AUDIO_HEALTH_UI",
    ),
)


def update(text: str, old: str, new: str, marker: str) -> str:
    if marker in text:
        return text
    if text.count(old) != 1:
        raise RuntimeError(f"expected one upstream anchor for {marker}")
    return text.replace(old, new, 1)


def run(root: Path, check: bool) -> int:
    patches = (
        ("include/veyra/sink/AudioGain.h", OLD_LIMITER, NEW_LIMITER, "KLYSTRAL_LINKED_SOFT_KNEE_LIMITER"),
        ("tests/unit/AudioGainTests.cpp", OLD_POSITIVE, NEW_POSITIVE, "soft knee below full scale"),
        ("tests/unit/AudioGainTests.cpp", OLD_NEGATIVE, NEW_NEGATIVE, "negative peaks use the soft knee"),
        ("tests/unit/AudioGainTests.cpp", OLD_INVALID, NEW_INVALID, "multichannel limiting preserves channel balance"),
    )
    errors = []
    for relative, old, new, marker in patches:
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        updated = update(text, old, new, marker)
        if updated == text and marker not in text:
            errors.append(f"patch was not applied: {marker}")
        if not check and updated != text:
            original = path.read_bytes()
            newline = "\r\n" if b"\r\n" in original else "\n"
            path.write_bytes(updated.replace("\r\n", "\n").replace("\n", newline).encode("utf-8"))
        if marker not in updated:
            errors.append(f"patch output missing: {marker}")
    for relative, old, new, marker in HEALTH_PATCHES:
        path = root / relative
        if not path.is_file():
            errors.append(f"missing source file: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        updated = update(text, old, new, marker)
        if updated == text and marker not in text:
            errors.append(f"patch was not applied: {marker}")
        if not check and updated != text:
            original = path.read_bytes()
            newline = "\r\n" if b"\r\n" in original else "\n"
            path.write_bytes(updated.replace("\r\n", "\n").replace("\n", newline).encode("utf-8"))
        if marker not in updated:
            errors.append(f"patch output missing: {marker}")
    if errors:
        for error in errors:
            print("FAIL  " + error)
        return 2
    print("PASS  linked soft-knee audio peak limiter patch")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    return run(args.root.resolve(), args.check)


if __name__ == "__main__":
    raise SystemExit(main())
