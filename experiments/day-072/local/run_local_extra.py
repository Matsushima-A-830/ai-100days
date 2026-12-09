"""Day 072 ローカル追試(Ryzen 7 7700 + RTX 5060 Ti 16GB)。

1. Step C(短尺クリップ)の切り出し位置の確認: 元スクリプトは音声の先頭(0秒)から切り出していたため、
   各クリップに実際に含まれる発話の長さを RMS エネルギーで計測する。
2. 発話開始位置から 1/2/3/4/6 秒を切り出し、language=None(自動)と明示指定を比較する(4サンプル)。
3. GPU(cuda, bfloat16, モデルカード Quick Start の device_map="auto")で同じ音声を推論し、
   CPU(float32)の出力との一致・推論時間・VRAM を記録する。

実行(experiments/day-072 で):
  python local/run_local_extra.py [--device cpu|cuda]
"""
import argparse
import json
import time

import numpy as np
import soundfile as sf
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

ap = argparse.ArgumentParser()
ap.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
ap.add_argument("--out", default=None)
args = ap.parse_args()

MODEL_ID = "CohereLabs/cohere-transcribe-2.0"
SAMPLES = {
    "ja_short": ("audio/ja_jp-1744__row_000641.wav", "ja"),
    "ja_long": ("audio/ja_jp-1961__row_000592.wav", "ja"),
    "en_short": ("audio/en_us-1671__row_000110.wav", "en"),
    "en_long": ("audio/en_us-1852__row_000300.wav", "en"),
}
SR_FRAME = 160  # 10ms @16kHz


def rms_frames(audio):
    return np.array([np.sqrt(np.mean(audio[i:i + SR_FRAME] ** 2)) for i in range(0, len(audio) - SR_FRAME + 1, SR_FRAME)])


def onset_and_threshold(audio, sr):
    # run_asr.py と同じ推定式
    rms = rms_frames(audio)
    noise_floor = np.median(rms[: int(0.2 * sr / SR_FRAME)])
    thr = max(noise_floor * 5, rms.max() * 0.08)
    onset = next(i for i, v in enumerate(rms) if v > thr)
    return onset * SR_FRAME / sr, thr, rms


t0 = time.time()
processor = AutoProcessor.from_pretrained(MODEL_ID)
if args.device == "cuda":
    model = AutoModelForSpeechSeq2Seq.from_pretrained(MODEL_ID, device_map="auto", dtype=torch.bfloat16)
else:
    model = AutoModelForSpeechSeq2Seq.from_pretrained(MODEL_ID, dtype=torch.float32)
model.eval()
print(f"device={args.device} dtype={model.dtype} load={time.time() - t0:.1f}s torch_threads={torch.get_num_threads()}", flush=True)


def transcribe(path, lang, mode="verbatim"):
    if args.device == "cuda":
        torch.cuda.synchronize()
    t = time.perf_counter()
    inputs = processor.apply_transcription_request(path, language=lang, transcript_mode=mode).to(model.device, dtype=model.dtype)
    with torch.no_grad():
        out = model.generate(**inputs)
    text = processor.decode(out, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"])[0]
    if args.device == "cuda":
        torch.cuda.synchronize()
    return text, time.perf_counter() - t


res = {"device": args.device, "dtype": str(model.dtype)}

# warm-up(GPU の初回カーネル起動を計測から除く)
transcribe(SAMPLES["en_short"][0], "en")

print("\n=== 1. speech actually contained in the original Step C clips (ja_short, cut from 0s) ===", flush=True)
audio, sr = sf.read(SAMPLES["ja_short"][0])
onset, thr, rms = onset_and_threshold(audio, sr)
print(f"ja_short speech onset={onset:.2f}s threshold={thr:.5f}", flush=True)
res["orig_clips"] = []
for clip_s in (2.0, 3.5):
    n = int(clip_s * SR_FRAME * 100)
    r = rms[: n // SR_FRAME]
    voiced = int((r > thr).sum()) * 0.01
    print(f"clip 0-{clip_s}s: max_rms={r.max():.5f} (thr {thr:.5f}) frames_above_thr={voiced:.2f}s speech_after_onset={max(0.0, clip_s - onset):.2f}s", flush=True)
    res["orig_clips"].append({"clip_s": clip_s, "max_rms": float(r.max()), "threshold": float(thr), "voiced_s": voiced, "speech_after_onset_s": max(0.0, clip_s - onset)})

print("\n=== 2. onset-aligned short clips: auto vs explicit ===", flush=True)
res["aligned_clips"] = []
for key, (path, lang) in SAMPLES.items():
    audio, sr = sf.read(path)
    onset, _, _ = onset_and_threshold(audio, sr)
    start = max(0, int((onset - 0.1) * sr))  # 発話開始の 0.1 秒手前から
    for dur in (1.0, 2.0, 3.0, 4.0, 6.0):
        clip = audio[start:start + int(dur * sr)]
        sf.write("audio/_tmp_aligned.wav", clip, sr)
        auto, ta = transcribe("audio/_tmp_aligned.wav", None)
        expl, te = transcribe("audio/_tmp_aligned.wav", lang)
        same = auto == expl
        print(f"[{key} start={start / sr:.2f}s dur={dur}s] same={same}\n  auto: {auto}\n  {lang}:   {expl}", flush=True)
        res["aligned_clips"].append({"key": key, "start_s": start / sr, "dur_s": dur, "auto": auto, "explicit": expl, "same": same})

print("\n=== 3. full-length samples (verbatim, explicit lang) + filler sample (verbatim/clean) ===", flush=True)
if args.device == "cuda":
    torch.cuda.reset_peak_memory_stats()
res["full"] = {}
for key, (path, lang) in SAMPLES.items():
    times = []
    for _ in range(3):
        text, t = transcribe(path, lang)
        times.append(t)
    dur = len(sf.read(path)[0]) / 16000
    print(f"[{key}] dur={dur:.2f}s times={[round(x, 2) for x in times]} -> {text}", flush=True)
    res["full"][key] = {"duration_s": dur, "text": text, "times_s": times}
for mode in ("verbatim", "clean"):
    text, t = transcribe("audio/bcn_weather.mp3", "en", mode)
    print(f"[bcn_weather {mode}] {t:.2f}s -> {text}", flush=True)
    res["full"][f"bcn_{mode}"] = {"text": text, "times_s": [t]}
if args.device == "cuda":
    peak = torch.cuda.max_memory_allocated() / 2**20
    print(f"cuda max_memory_allocated={peak:.0f} MiB", flush=True)
    res["cuda_peak_mib"] = peak

out = args.out or f"local/extra_{args.device}.json"
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print("DONE", flush=True)
