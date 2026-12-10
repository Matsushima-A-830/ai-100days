import cactus, time, json, os

os.environ.setdefault("CACTUS_TELEMETRY", "0")
results = {}

# cold timing already happened; measure warm per-call latency across 3 trials each
@cactus.tool
def get_weather(city: str):
    "Get the current weather for a city."
    return {"city": city, "temp_c": 27, "sky": "clear"}

t0 = time.time()
with cactus.Cactus(tools=[get_weather]) as agent:
    needle_load = time.time() - t0
    times = []
    for _ in range(3):
        t1 = time.time()
        agent.run("What's the weather in Lagos?")
        times.append(time.time() - t1)
results["needle"] = {"load_s": needle_load, "run_s_trials": times}

t0 = time.time()
w = cactus.Whistle()
whistle_load = time.time() - t0
times = []
for _ in range(3):
    t1 = time.time()
    w.transcribe("experiments/day-073/audio/en_us-1671__row_000110.wav")
    times.append(time.time() - t1)
results["whistle"] = {"load_s": whistle_load, "transcribe_10s_clip_s_trials": times}

t0 = time.time()
m = cactus.Mirage()
mirage_load = time.time() - t0
times = []
for _ in range(3):
    t1 = time.time()
    m.describe("experiments/day-073/images/shapes.png")
    times.append(time.time() - t1)
results["mirage"] = {"load_s": mirage_load, "describe_s_trials": times}

with open("experiments/day-073/local/timing_results.json", "w") as f:
    json.dump(results, f, indent=2)
print(json.dumps(results, indent=2))
