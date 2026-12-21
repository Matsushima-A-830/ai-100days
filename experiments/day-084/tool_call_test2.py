import time, json
from llama_cpp import Llama
from render_prompt import render

llm = Llama(model_path="models/Nanbeige4.3-3B-Q4_K_M.gguf", n_ctx=4096, n_threads=4, verbose=False)

tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "Get the current weather for a city",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "City name"}},
            "required": ["city"],
        },
    },
}]
messages = [{"role": "user", "content": "What's the weather like in Yokohama right now? Use the tool if needed."}]
prompt = render(messages, tools=tools, enable_thinking=True, preserve_thinking=True, tool_call_format="xml")

t0 = time.time()
out = llm(prompt, max_tokens=1024, temperature=1.0, top_p=0.95, top_k=20, stop=["<|im_end|>"])
elapsed = time.time() - t0
print("ELAPSED_SEC:", round(elapsed, 1))
text = out["choices"][0]["text"]
print("COMPLETION_TOKENS:", out["usage"]["completion_tokens"])
print("---OUTPUT---")
print(text)
