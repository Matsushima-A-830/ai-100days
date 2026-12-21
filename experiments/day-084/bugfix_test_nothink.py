import time
from llama_cpp import Llama
from render_prompt import render

llm = Llama(model_path="models/Nanbeige4.3-3B-Q4_K_M.gguf", n_ctx=4096, n_threads=4, verbose=False)
task = open('bugfix_task.txt').read()
messages = [{"role": "user", "content": task}]
prompt = render(messages, tools=None, enable_thinking=False, preserve_thinking=False)

t0 = time.time()
out = llm(prompt, max_tokens=512, temperature=0.6, top_p=0.95, top_k=20, stop=["<|im_end|>"])
elapsed = time.time() - t0
text = out["choices"][0]["text"]
ctoks = out["usage"]["completion_tokens"]
print("ELAPSED_SEC:", round(elapsed, 1))
print("COMPLETION_TOKENS:", ctoks)
print("TOK_PER_SEC:", round(ctoks/elapsed, 2))
print("---OUTPUT---")
print(text)
