import time, json, sys
from llama_cpp import Llama
from render_prompt import render

model_path = sys.argv[1]
label = sys.argv[2]

llm = Llama(model_path=model_path, n_ctx=4096, n_threads=4, verbose=False)
task = open('bugfix_task.txt').read()
messages = [{"role": "user", "content": task}]

try:
    prompt = render(messages, tools=None, enable_thinking=True, preserve_thinking=True)
except Exception:
    # Fallback: use llama-cpp-python's own chat handler for non-nanbeige models
    prompt = None

t0 = time.time()
if prompt is not None:
    out = llm(prompt, max_tokens=1024, temperature=0.6, top_p=0.95, top_k=20, stop=["<|im_end|>"])
    text = out["choices"][0]["text"]
    ctoks = out["usage"]["completion_tokens"]
else:
    resp = llm.create_chat_completion(messages=messages, max_tokens=1024, temperature=0.6)
    text = resp["choices"][0]["message"]["content"]
    ctoks = resp["usage"]["completion_tokens"]
elapsed = time.time() - t0

print(f"=== {label} ===")
print("ELAPSED_SEC:", round(elapsed, 1))
print("COMPLETION_TOKENS:", ctoks)
print("TOK_PER_SEC:", round(ctoks/elapsed, 2))
print("---OUTPUT---")
print(text)
