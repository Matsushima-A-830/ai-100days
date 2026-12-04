#!/usr/bin/env python3
"""Build a self-authored synthetic test video + SRT for the autoclip zero-key experiment.
Each line of script.txt becomes one TTS segment; segments are concatenated into
one narration track and one matching SRT (used instead of local Whisper transcription,
since we already know the exact text/timing we generated it with).
"""
import subprocess
import json
from pathlib import Path

HERE = Path(__file__).parent
LINES = [l.strip() for l in (HERE / "script.txt").read_text().splitlines() if l.strip()]
SEG_DIR = HERE / "segments"
SEG_DIR.mkdir(exist_ok=True)

def ffprobe_duration(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "json", str(path)
    ])
    return float(json.loads(out)["format"]["duration"])

def srt_ts(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

cursor = 0.0
srt_entries = []
wav_list_path = HERE / "concat_list.txt"
wav_lines = []

for i, line in enumerate(LINES, start=1):
    wav_path = SEG_DIR / f"seg{i:02d}.wav"
    subprocess.run([
        "espeak-ng", "-v", "en-us", "-s", "165", "-w", str(wav_path), line
    ], check=True)
    dur = ffprobe_duration(wav_path)
    gap = 0.35
    start = cursor
    end = cursor + dur
    srt_entries.append((start, end, line))
    cursor = end + gap
    wav_lines.append(f"file '{wav_path.name}'")
    # add a short silence after each segment for breathing room
    silence_path = SEG_DIR / f"seg{i:02d}_gap.wav"
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"anullsrc=r=22050:cl=mono",
        "-t", str(gap), str(silence_path)
    ], check=True, capture_output=True)
    wav_lines.append(f"file '{silence_path.name}'")

(SEG_DIR / "concat_list.txt").write_text("\n".join(wav_lines) + "\n")

narration_path = HERE / "narration.wav"
subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0",
    "-i", str(SEG_DIR / "concat_list.txt"),
    str(narration_path)
], check=True, capture_output=True)

total_dur = ffprobe_duration(narration_path)
print(f"narration duration: {total_dur:.2f}s, segments: {len(LINES)}")

srt_path = HERE / "talk.srt"
with open(srt_path, "w") as f:
    for idx, (start, end, text) in enumerate(srt_entries, start=1):
        f.write(f"{idx}\n{srt_ts(start)} --> {srt_ts(end)}\n{text}\n\n")

print("wrote", srt_path)
for s, e, t in srt_entries:
    print(f"  [{s:6.2f} - {e:6.2f}] {t[:60]}")
