"""Day 072 補足: verbatim/cleanの差がフィラー語入り音声で実際に出るかを確認する。

FLEURSのテスト音声(ニュース調の朗読)にはフィラー語が無く、Step Aでは
verbatim/cleanが完全に同一の出力になった。モデルカードのverbatim/clean例で
使われているbcn_weather.mp3(フィラー語"uh"入りの天気予報、スペイン語+英語)で
同じ比較を行い、実際にフィラー語が除去されるかを確認する。
"""
import json
import time

import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

MODEL_ID = "CohereLabs/cohere-transcribe-2.0"
processor = AutoProcessor.from_pretrained(MODEL_ID)
model = AutoModelForSpeechSeq2Seq.from_pretrained(MODEL_ID, dtype=torch.float32)
model.eval()

path = "audio/bcn_weather.mp3"
result = {}
for mode in ("verbatim", "clean"):
    t0 = time.time()
    inputs = processor.apply_transcription_request(
        path, language="en", transcript_mode=mode
    ).to(model.device, dtype=model.dtype)
    with torch.no_grad():
        outputs = model.generate(**inputs)
    text = processor.decode(
        outputs, skip_special_tokens=True, audio_chunk_index=inputs["audio_chunk_index"]
    )[0]
    elapsed = time.time() - t0
    print(f"mode={mode} time={elapsed:.2f}s")
    print(f"  -> {text}")
    result[mode] = {"text": text, "infer_time_s": elapsed}

with open("results_filler.json", "w", encoding="utf-8") as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
print("DONE")
