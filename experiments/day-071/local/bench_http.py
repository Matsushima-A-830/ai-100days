import json, random, sys, urllib.request
URL = "http://127.0.0.1:%s/v1/chat/completions" % (sys.argv[1] if len(sys.argv) > 1 else "8080")
tag = sys.argv[2] if len(sys.argv) > 2 else "run"
def call(content, max_tokens):
    body = json.dumps({"model": "Meta-Llama-3-8B-Instruct-Q4_K_M",
        "messages": [{"role": "user", "content": content}],
        "max_tokens": max_tokens, "temperature": 0.2, "stream": False}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=900))
P = "Write a short Python function that checks whether a given integer is prime, and explain how it works in two sentences."
out = {"gen": [], "prompt": []}
for i in range(3):
    r = call(P, 128); t = r["timings"]
    out["gen"].append({k: t.get(k) for k in ("prompt_n","cache_n","predicted_n","predicted_per_second")})
    if i == 0: out["sample_text"] = r["choices"][0]["message"]["content"]
words = "apple river stone cloud garden window silver market forest candle bridge mountain ocean letter mirror engine paper shadow harbor meadow lantern velvet thunder orchard compass".split()
for i in range(3):
    rnd = random.Random(f"{tag}-{i}")
    text = " ".join(rnd.choice(words) for _ in range(1000))
    r = call("Summarize the following list of words in one sentence: " + text, 8); t = r["timings"]
    out["prompt"].append({k: t.get(k) for k in ("prompt_n","cache_n","prompt_per_second")})
print(json.dumps(out, indent=1))
