"""Day 072: CohereLabs/cohere-transcribe-2.0 の検証スクリプト。

実行:
  .venv-asr/bin/python run_asr.py > results_raw.txt 2>&1

このスクリプトは experiments/day-072/results.md に記録する全ての実測結果を生成する。
"""
import json
import time
import sys

import numpy as np
import soundfile as sf

print("=== import torch / transformers ===", flush=True)
t0 = time.time()
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor
import transformers

print(f"transformers version: {transformers.__version__}", flush=True)
print(f"torch version: {torch.__version__}", flush=True)
print(f"import time: {time.time() - t0:.1f}s", flush=True)

MODEL_ID = "CohereLabs/cohere-transcribe-2.0"

print("\n=== loading processor/model ===", flush=True)
t0 = time.time()
processor = AutoProcessor.from_pretrained(MODEL_ID)
model = AutoModelForSpeechSeq2Seq.from_pretrained(MODEL_ID, dtype=torch.float32)
model.eval()
load_time = time.time() - t0
print(f"model+processor load time (CPU): {load_time:.1f}s", flush=True)
print(f"model device: {next(model.parameters()).device}", flush=True)
print(f"model num params: {sum(p.numel() for p in model.parameters()) / 1e9:.3f}B", flush=True)

AUDIO_DIR = "audio"
SAMPLES = {
    "ja_short": f"{AUDIO_DIR}/ja_jp-1744__row_000641.wav",
    "ja_long": f"{AUDIO_DIR}/ja_jp-1961__row_000592.wav",
    "en_short": f"{AUDIO_DIR}/en_us-1671__row_000110.wav",
    "en_long": f"{AUDIO_DIR}/en_us-1852__row_000300.wav",
}

REFERENCES = {
    "ja_short": "ロスビー数が小さいほど磁気反転に関して星の活性が低下するわけです",
    "ja_long": "社会化の重要性を示すために用いられる最も一般的な方法の1つは 育児放棄 不運 または故意の虐待によって 成長過程で大人によって社会への適応が阻まれた子供たちの数少ない不幸な事例を取りあげることです",
}

results = {}

print("\n=== Step A: verbatim vs clean transcription (ja/en) ===", flush=True)
for key, path in SAMPLES.items():
    lang = "ja" if key.startswith("ja") else "en"
    audio, sr = sf.read(path)
    duration = len(audio) / sr
    entry = {"path": path, "duration_s": duration, "sr": sr}
    for mode in ("verbatim", "clean"):
        t0 = time.time()
        inputs = processor.apply_transcription_request(
            path, language=lang, transcript_mode=mode
        ).to(model.device, dtype=model.dtype)
        with torch.no_grad():
            outputs = model.generate(**inputs)
        text = processor.decode(
            outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"]
        )[0]
        elapsed = time.time() - t0
        entry[mode] = {"text": text, "infer_time_s": elapsed}
        print(f"[{key}] mode={mode} time={elapsed:.2f}s", flush=True)
        print(f"  -> {text}", flush=True)
    results[key] = entry

print("\n=== Step B: word-level timestamps (return_alignment_logits) ===", flush=True)
for key in ("ja_short", "en_short", "ja_long"):
    path = SAMPLES[key]
    lang = "ja" if key.startswith("ja") else "en"
    t0 = time.time()
    inputs = processor.apply_transcription_request(
        path, language=lang, transcript_mode="verbatim"
    ).to(model.device, dtype=model.dtype)
    with torch.no_grad():
        outputs = model.generate(**inputs, return_alignment_logits=True)
    transcripts = processor.decode(outputs.sequences, skip_special_tokens=True)
    timestamps = processor.align_word_timestamps(
        transcripts,
        outputs.alignment_logits,
        inputs["attention_mask"],
        language=lang,
        audio_chunk_index=inputs["audio_chunk_index"],
    )
    elapsed = time.time() - t0
    chunks = timestamps[0]["chunks"]
    print(f"[{key}] timestamp inference time={elapsed:.2f}s, n_words={len(chunks)}", flush=True)
    for w in chunks[:8]:
        print(f"  {w}", flush=True)
    results[key]["timestamps"] = {"infer_time_s": elapsed, "chunks": chunks}

    # energy-based speech-onset estimate for the first word, to sanity-check the model's timestamp
    audio, sr = sf.read(path)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    frame = 160  # 10ms at 16kHz
    rms = np.array([
        np.sqrt(np.mean(audio[i:i + frame] ** 2)) if i + frame <= len(audio) else 0.0
        for i in range(0, len(audio), frame)
    ])
    noise_floor = np.median(rms[: int(0.2 * sr / frame)]) if len(rms) > 0 else 0.0
    threshold = max(noise_floor * 5, rms.max() * 0.08)
    onset_frame = next((i for i, v in enumerate(rms) if v > threshold), None)
    onset_s = onset_frame * frame / sr if onset_frame is not None else None
    results[key]["timestamps"]["energy_onset_s"] = onset_s
    print(f"  energy-based speech onset estimate: {onset_s}", flush=True)

print("\n=== Step C: short-clip (<4s) auto language detection ===", flush=True)
# model card: on clips under 4s, language=None detection is less reliable.
# Build a <4s clip by trimming the ja_short sample to its first ~2.2s (still mid-word audio but short).
path = SAMPLES["ja_short"]
audio, sr = sf.read(path)
for clip_s in (2.0, 3.5, 10.02):
    n = min(int(clip_s * sr), len(audio))
    clip = audio[:n]
    sf.write("audio/_tmp_clip.wav", clip, sr)
    for lang_arg, label in ((None, "auto"), ("ja", "explicit-ja")):
        t0 = time.time()
        inputs = processor.apply_transcription_request(
            "audio/_tmp_clip.wav", language=lang_arg, transcript_mode="verbatim"
        ).to(model.device, dtype=model.dtype)
        with torch.no_grad():
            outputs = model.generate(**inputs)
        text = processor.decode(
            outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"]
        )[0]
        elapsed = time.time() - t0
        print(f"[clip={clip_s}s lang={label}] time={elapsed:.2f}s -> {text}", flush=True)
        results.setdefault("short_clip_lang_detect", []).append(
            {"clip_s": clip_s, "lang_arg": label, "text": text, "infer_time_s": elapsed}
        )

print("\n=== Step D: official quick-start sanity check (remote URL) ===", flush=True)
try:
    audio_url = "https://huggingface.co/datasets/hf-internal-testing/dummy-audio-samples/resolve/main/fleurs_en_us_test_0346.wav"
    t0 = time.time()
    inputs = processor.apply_transcription_request(audio_url, language="en").to(
        model.device, dtype=model.dtype
    )
    with torch.no_grad():
        outputs = model.generate(**inputs)
    text = processor.decode(
        outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"]
    )[0]
    elapsed = time.time() - t0
    print(f"quick-start sanity check time={elapsed:.2f}s -> {text}", flush=True)
    results["quickstart_sanity"] = {"text": text, "infer_time_s": elapsed}
except Exception as e:
    print(f"quick-start sanity check FAILED: {e!r}", flush=True)
    results["quickstart_sanity"] = {"error": repr(e)}

print("\n=== writing results.json ===", flush=True)
with open("results_raw.json", "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)

print("DONE", flush=True)
