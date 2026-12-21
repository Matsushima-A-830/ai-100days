import time, json
from llama_cpp import Llama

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

t0 = time.time()
resp = llm.create_chat_completion(
    messages=messages,
    tools=tools,
    tool_choice="auto",
    temperature=1.0, top_p=0.95, top_k=20,
    max_tokens=1024,
    chat_template_kwargs={"enable_thinking": True, "preserve_thinking": True, "tool_call_format": "xml"},
)
elapsed = time.time() - t0
print("ELAPSED:", elapsed)
print(json.dumps(resp, ensure_ascii=False, indent=2))
