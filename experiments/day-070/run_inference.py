import time
import sys
from llama_cpp import Llama

model_path = sys.argv[1] if len(sys.argv) > 1 else "model/UD-IQ1_S/Qwen4-35B-A3B-UD-IQ1_S-00001-of-00002.gguf"
n_ctx = int(sys.argv[2]) if len(sys.argv) > 2 else 4096

print(f"loading {model_path} with n_ctx={n_ctx}", flush=True)
t0 = time.time()
llm = Llama(model_path=model_path, n_ctx=n_ctx, n_threads=4, verbose=True)
t1 = time.time()
print(f"LOAD_TIME_SEC={t1 - t0:.1f}", flush=True)

messages = [
    {"role": "user", "content": "Write a Python function that checks whether a given integer is prime, and explain how it works in two sentences."}
]
t2 = time.time()
out = llm.create_chat_completion(messages=messages, max_tokens=200, temperature=0.2)
t3 = time.time()

text = out["choices"][0]["message"]["content"]
usage = out["usage"]
elapsed = t3 - t2
tok_per_sec = usage["completion_tokens"] / elapsed if elapsed > 0 else 0

print("=== OUTPUT ===", flush=True)
print(text, flush=True)
print("=== STATS ===", flush=True)
print(f"PROMPT_TOKENS={usage['prompt_tokens']}", flush=True)
print(f"COMPLETION_TOKENS={usage['completion_tokens']}", flush=True)
print(f"GEN_TIME_SEC={elapsed:.1f}", flush=True)
print(f"TOKENS_PER_SEC={tok_per_sec:.2f}", flush=True)
