import jinja2, json, sys

env = jinja2.Environment(trim_blocks=True, lstrip_blocks=True)
env.globals['raise_exception'] = lambda m: (_ for _ in ()).throw(Exception(m))
tpl = env.from_string(open('chat_template.jinja').read())

def render(messages, tools=None, enable_thinking=True, preserve_thinking=True, tool_call_format='xml'):
    return tpl.render(
        messages=messages,
        tools=tools,
        enable_thinking=enable_thinking,
        preserve_thinking=preserve_thinking,
        tool_call_format=tool_call_format,
        add_generation_prompt=True,
    )

if __name__ == '__main__':
    messages = [{"role": "user", "content": "What's the weather like in Yokohama right now? Use the tool if needed."}]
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
    print(render(messages, tools=tools))
