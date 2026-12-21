import time, json
from llama_cpp import Llama

llm = Llama(model_path="models/qwen2.5-3b-instruct-q4_k_m.gguf", n_ctx=4096, n_threads=4, verbose=False)

# Test 1: tool call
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
t0 = time.time()
resp = llm.create_chat_completion(messages=messages, tools=tools, tool_choice="auto", max_tokens=512, temperature=0.6)
e1 = time.time() - t0
print("=== Qwen2.5-3B-Instruct: tool call test ===")
print("ELAPSED_SEC:", round(e1, 1), "COMPLETION_TOKENS:", resp["usage"]["completion_tokens"], "TOK_PER_SEC:", round(resp["usage"]["completion_tokens"]/e1, 2))
print(json.dumps(resp["choices"][0]["message"], ensure_ascii=False, indent=2))

# Test 2: bugfix
task = open('bugfix_task.txt').read()
messages2 = [{"role": "user", "content": task}]
t0 = time.time()
resp2 = llm.create_chat_completion(messages=messages2, max_tokens=512, temperature=0.6)
e2 = time.time() - t0
print("=== Qwen2.5-3B-Instruct: bugfix test ===")
print("ELAPSED_SEC:", round(e2, 1), "COMPLETION_TOKENS:", resp2["usage"]["completion_tokens"], "TOK_PER_SEC:", round(resp2["usage"]["completion_tokens"]/e2, 2))
print(resp2["choices"][0]["message"]["content"])
