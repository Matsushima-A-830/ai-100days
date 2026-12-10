import cactus, time, json

@cactus.tool
def get_weather(city: str):
    "Get the current weather for a city."
    return {"city": city, "temp_c": 27, "sky": "clear"}

results = {}
queries = [
    ("en_weather", "What's the weather in Lagos?"),
    ("ja_weather", "東京の天気を教えてください。"),
    ("en_plain", "Please just say hello in one short sentence."),
    ("ja_plain", "こんにちはと一言だけ返してください。"),
]

for label, query in queries:
    with cactus.Cactus(tools=[get_weather]) as agent:
        t1 = time.time()
        r = agent.run(query)
        dt = time.time() - t1
        print(label, query, "->", json.dumps(r, ensure_ascii=False))
        results[label] = {"query": query, "result": r, "elapsed_s": dt}

with open("experiments/day-073/local/needle_results_fresh.json", "w") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
