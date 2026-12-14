"""
Day 077 ローカル検証: async_execution=True の2タスクが並列に起動するかを、process別に確かめる。

workflow.py では urgency_task が一度も起動しなかった(問題4)。
process="workflow" は開始タスクから next_tasks を1本ずつたどるため、
どのタスクからも指されていない urgency_task には到達しないのではないか、という仮説を確かめる。

  A: process="workflow"   sentiment(async) / urgency(async) -> summary
  B: process="sequential" 同じ3タスク
  C: process="workflow"   sentiment の next_tasks に urgency を入れ、urgency -> summary とつなぐ

使い方(Ollama):
  LOCAL_BASE_URL=http://127.0.0.1:11434/v1 LOCAL_MODEL=openai/qwen2.5:3b-instruct python parallel_check.py
"""
import asyncio
import os
import time

os.environ.setdefault("OPENAI_API_KEY", "sk-local-no-key-needed")

from praisonaiagents import Agent, Task, PraisonAIAgents  # noqa: E402

LOCAL_MODEL = os.environ.get("LOCAL_MODEL", "openai/local")
LOCAL_BASE_URL = os.environ.get("LOCAL_BASE_URL", "http://127.0.0.1:8008/v1")
TICKET = "My internet connection keeps dropping every 10 minutes since yesterday's router firmware update."


def agent(name, role):
    return Agent(name=name, role=role, goal=role, backstory="Answer in one word.",
                 model=LOCAL_MODEL, base_url=LOCAL_BASE_URL, api_key="sk-local-no-key-needed",
                 rules=False, output="silent")


def build(variant):
    s = Task(name="sentiment_task", description=f"Sentiment of this ticket in one word: {TICKET}",
             expected_output="One word", agent=agent("S", "Sentiment analyst"), async_execution=True,
             next_tasks=["urgency_task"] if variant == "C" else ["summary_task"])
    u = Task(name="urgency_task", description=f"Urgency (low/medium/high) of this ticket in one word: {TICKET}",
             expected_output="One word", agent=agent("U", "Urgency analyst"), async_execution=True,
             next_tasks=["summary_task"])
    m = Task(name="summary_task", description="Summarize the analysis above in one line.",
             expected_output="One line", agent=agent("M", "Summarizer"))
    process = "sequential" if variant == "B" else "workflow"
    return PraisonAIAgents(agents=[s.agent, u.agent, m.agent], tasks=[s, u, m], process=process), [s, u, m]


async def main():
    for variant in ("A", "B", "C"):
        team, tasks = build(variant)
        t0 = time.time()
        await team.astart()
        print(f"variant {variant} ({'sequential' if variant == 'B' else 'workflow'}) {time.time() - t0:.1f}s")
        for t in tasks:
            out = getattr(t.result, "raw", None) if getattr(t, "result", None) else None
            print(f"  [{t.name}] status={t.status} output={out!r}")


if __name__ == "__main__":
    asyncio.run(main())
