"""Minimal tool-using agent, instrumented with Future AGI's OTel SDK.

No paid API keys: the "LLM" is a small open model (Qwen2.5-0.5B-Instruct,
Apache-2.0) run locally on CPU via transformers. The agent answers a
short arithmetic word problem by calling a local calculator tool, then
a unit-conversion tool, over two steps.
"""
import json
import os
import re
import time

from fi_instrumentation import register, using_session
from fi_instrumentation.fi_types import FiSpanKindValues, ProjectType, SpanAttributes
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"

trace_provider = register(
    project_name=os.environ.get("FI_PROJECT_NAME", "day-089-toy-agent"),
    project_type=ProjectType.OBSERVE,
)
tracer = trace_provider.get_tracer(__name__)


def calculator(expression: str) -> float:
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expression):
        raise ValueError(f"unsafe expression: {expression}")
    return eval(expression, {"__builtins__": {}})  # noqa: S307 - input is regex-checked


def km_to_miles(km: float) -> float:
    return round(km * 0.621371, 2)


TOOLS = {"calculator": calculator, "km_to_miles": km_to_miles}


def load_model():
    tok = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, dtype="auto")
    return tok, model


def ask_model(tok, model, system: str, user: str, span_name: str) -> str:
    with tracer.start_as_current_span(span_name) as span:
        span.set_attribute("fi.span.kind", "LLM")
        span.set_attribute("llm.model_name", MODEL_NAME)
        span.set_attribute("input.value", user)
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        prompt = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = tok(prompt, return_tensors="pt")
        t0 = time.time()
        out = model.generate(**inputs, max_new_tokens=120, do_sample=False)
        latency = time.time() - t0
        text = tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
        span.set_attribute("output.value", text)
        span.set_attribute("llm.latency_s", latency)
        return text


def run_agent(tok, model, task: str):
    with tracer.start_as_current_span("toy_agent_run") as root:
        root.set_attribute("fi.span.kind", "AGENT")
        root.set_attribute("input.value", task)

        plan = ask_model(
            tok, model,
            system=(
                "You are a tool-using agent. Tools: calculator(expression), "
                "km_to_miles(km). Reply with ONLY one JSON object: "
                '{"tool": "<name>", "args": {...}}'
            ),
            user=task,
            span_name="plan_step",
        )
        match = re.search(r"\{.*\}", plan, re.S)
        if not match:
            root.set_attribute("output.value", f"PARSE_FAILED: {plan!r}")
            return {"ok": False, "raw": plan}
        try:
            call = json.loads(match.group(0))
            tool_name = call["tool"]
            args = call["args"]
            with tracer.start_as_current_span(f"tool:{tool_name}") as tspan:
                tspan.set_attribute("fi.span.kind", "TOOL")
                tspan.set_attribute("input.value", json.dumps(args))
                result = TOOLS[tool_name](**args)
                tspan.set_attribute("output.value", str(result))
        except Exception as exc:  # noqa: BLE001
            root.set_attribute("output.value", f"TOOL_CALL_FAILED: {exc}")
            return {"ok": False, "raw": plan, "error": str(exc)}

        summary = ask_model(
            tok, model,
            system="Answer the user's question in one short sentence using this computed result.",
            user=f"Question: {task}\nComputed result: {result}",
            span_name="summarize_step",
        )
        root.set_attribute("output.value", summary)
        return {"ok": True, "tool": tool_name, "args": args, "result": result, "summary": summary}


if __name__ == "__main__":
    tasks = [
        "A train travels 182 km. 15 of those km are through a tunnel. "
        "How many km does it travel outside the tunnel, converted to miles?",
        "What is (12 * 7) - 9, as a plain number?",
    ]
    tok, model = load_model()
    results = []
    with using_session(session_id="day-089-toy-agent-session"):
        for t in tasks:
            r = run_agent(tok, model, t)
            print(json.dumps(r, ensure_ascii=False, indent=2))
            results.append(r)
    with open("agent_run_results.json", "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
