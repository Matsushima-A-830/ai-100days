"""Ollama(GPU)で bench.py と同じプロンプト・生成128トークンを測る。usage: python ollama_bench.py <model> [runs]"""
import json, sys, urllib.request
model = sys.argv[1]; runs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
prompt = "Explain how a transformer language model works, in detail, covering attention, positional encoding, and training. " * 8
def call(p, n):
    body = json.dumps({"model": model, "prompt": p, "stream": False, "raw": True,
                       "options": {"temperature": 0, "num_predict": n, "num_ctx": 2048, "seed": 0}}).encode()
    req = urllib.request.Request("http://localhost:11434/api/generate", body, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))
call("hi", 1)  # warm-up(ロード時間を除外)
for i in range(runs):
    r = call(prompt, 128)
    pe = r["prompt_eval_count"] / (r["prompt_eval_duration"] / 1e9)
    ev = r["eval_count"] / (r["eval_duration"] / 1e9)
    print(f"{model} run{i+1}: prompt_eval {r['prompt_eval_count']} tok {pe:.1f} tok/s | eval {r['eval_count']} tok {ev:.2f} tok/s")
