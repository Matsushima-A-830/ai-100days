import os
import resource
import sys
import time
from llama_cpp import Llama

MODEL_PATH = sys.argv[1]
N_PREDICT = 128
N_PROMPT_TOKENS = 512

llm = Llama(model_path=MODEL_PATH, n_ctx=2048, n_threads=int(os.environ.get("NT", "4")), verbose=True)

prompt = "Explain how a transformer language model works, in detail, covering attention, positional encoding, and training. " * 8
tokens = llm.tokenize(prompt.encode("utf-8"))
tokens = tokens[:N_PROMPT_TOKENS]
print(f"prompt tokens used: {len(tokens)}", file=sys.stderr)

t0 = time.time()
out = llm.create_completion(prompt=llm.detokenize(tokens).decode("utf-8", errors="ignore"), max_tokens=N_PREDICT, temperature=0.0)
t1 = time.time()

text = out["choices"][0]["text"]
completion_tokens = out["usage"]["completion_tokens"]
prompt_tokens = out["usage"]["prompt_tokens"]
total_time = t1 - t0

print(f"\n=== bench.py summary ===")
print(f"prompt_tokens={prompt_tokens} completion_tokens={completion_tokens} wall_time_s={total_time:.2f}")
print(f"overall tok/s (completion_tokens/wall_time) = {completion_tokens/total_time:.2f}")
print(f"generated text (first 200 chars): {text[:200]!r}")
print(f"peak RSS (ru_maxrss, KB on Linux) = {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}")

