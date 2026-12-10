import cactus, time, json

files = {
    "shapes": "experiments/day-073/images/shapes.png",
    "text_scene": "experiments/day-073/images/text_scene.png",
}

results = {}
t0 = time.time()
m = cactus.Mirage()
load_time = time.time() - t0
print("load_time", load_time)

for label, path in files.items():
    t1 = time.time()
    try:
        r = m.describe(path)
        dt = time.time() - t1
        print(label, "->", json.dumps(r, ensure_ascii=False)[:500])
        results[label] = {"result": r, "elapsed_s": dt}
    except Exception as e:
        print(label, "ERROR:", repr(e))
        results[label] = {"error": repr(e)}

results["load_time_s"] = load_time
with open("experiments/day-073/local/mirage_results.json", "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
