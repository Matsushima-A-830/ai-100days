import cactus, time, json

files = {
    "ja_short": "experiments/day-073/audio/ja_jp-1744__row_000641.wav",
    "ja_long": "experiments/day-073/audio/ja_jp-1961__row_000592.wav",
    "en_short": "experiments/day-073/audio/en_us-1671__row_000110.wav",
    "en_long": "experiments/day-073/audio/en_us-1852__row_000300.wav",
}

results = {}
t0 = time.time()
w = cactus.Whistle()
load_time = time.time() - t0
print("load_time", load_time)

for label, path in files.items():
    for lang in (None, "en" if "en" in label else "ja" if "ja" in label else None):
        t1 = time.time()
        try:
            r = w.transcribe(path, language=lang)
            dt = time.time() - t1
            print(label, "lang=", lang, "->", json.dumps(r, ensure_ascii=False)[:300])
            results.setdefault(label, {})[str(lang)] = {"result": r, "elapsed_s": dt}
        except Exception as e:
            print(label, "lang=", lang, "ERROR:", repr(e))
            results.setdefault(label, {})[str(lang)] = {"error": repr(e)}

results["load_time_s"] = load_time
with open("experiments/day-073/local/whistle_results.json", "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
