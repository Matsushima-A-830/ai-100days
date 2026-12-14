"""
Day 077: PraisonAI (praisonaiagents) を完全オフライン(クラウドAPIキー不使用)で検証する。

ローカル推論バックエンド:
  本来の計画(today.md)は Ollama だったが、Routine実行環境のネットワークポリシーで
  ollama.com への接続が拒否された(403)ため、Routine内ではllama-cpp-pythonの
  OpenAI互換サーバー(ローカルGGUFモデル、Hugging Face Hub経由でDL)で代替している。
  詳細は results.md を参照。

ワークフロー: 並列実行(async_execution) -> ルーティング(decision) -> ループ(decisionの自己ループ)
  1. sentiment_task / urgency_task (parallel): チケットの感情とエスカレ必要度を並列分析
  2. triage_task (decision): 1の結果をもとに billing / technical に振り分け
  3. billing_task / technical_task: 振り分け結果に応じて片方だけ下書き作成
  4. review_task (decision): 下書きが合格(pass)か要修正(revise)かを判定
  5. refine_task: revise の場合は RefinerAgent が書き直し、review_task に戻る
     (AgentTeam(max_iter=...) が無限ループを防ぐガード)
"""
import asyncio
import os
import sys
import time

os.environ.setdefault("OPENAI_API_KEY", "sk-local-no-key-needed")
os.environ.setdefault("OPENAI_API_BASE", "http://127.0.0.1:8008/v1")

from praisonaiagents import Agent, Task, PraisonAIAgents  # noqa: E402

# ローカル検証用: 環境変数で接続先とモデルを切り替えられる(既定はRoutineで使ったllama-cpp-pythonサーバー)
# 例: LOCAL_BASE_URL=http://127.0.0.1:11434/v1 LOCAL_MODEL=openai/qwen2.5:3b-instruct (Ollama)
LOCAL_MODEL = os.environ.get("LOCAL_MODEL", "openai/local")
LOCAL_BASE_URL = os.environ.get("LOCAL_BASE_URL", "http://127.0.0.1:8008/v1")


# ローカル検証用: PRAISON_RULES=0 でCLAUDE.md等のルールファイル自動注入を無効化(rules=False)
EXTRA_AGENT_KWARGS = {"rules": False} if os.environ.get("PRAISON_RULES") == "0" else {}


def make_agent(name, role, goal, backstory):
    return Agent(
        **EXTRA_AGENT_KWARGS,
        name=name,
        role=role,
        goal=goal,
        backstory=backstory,
        model=LOCAL_MODEL,
        base_url=LOCAL_BASE_URL,
        api_key="sk-local-no-key-needed",
        output="verbose",
    )


sentiment_agent = make_agent(
    "SentimentAgent",
    "Sentiment analyst",
    "Classify the emotional tone of a support ticket",
    "You output one word: angry, neutral, or happy.",
)
urgency_agent = make_agent(
    "UrgencyAgent",
    "Urgency analyst",
    "Classify how urgent a support ticket is",
    "You output one word: low, medium, or high.",
)
triage_agent = make_agent(
    "TriageAgent",
    "Support ticket triage specialist",
    "Classify an incoming support ticket as billing or technical",
    "You read the ticket and the sentiment/urgency analysis, then output only billing or technical.",
)
billing_agent = make_agent(
    "BillingAgent",
    "Billing support specialist",
    "Write a short reply resolving a billing complaint",
    "You handle refunds, invoices, and payment issues politely and concisely.",
)
technical_agent = make_agent(
    "TechnicalAgent",
    "Technical support specialist",
    "Write a short reply resolving a technical complaint",
    "You handle bugs, errors, and outages with concrete troubleshooting steps.",
)
reviewer_agent = make_agent(
    "ReviewerAgent",
    "QA reviewer",
    "Check if a draft reply is polite, concrete and under 60 words",
    "You output pass if the draft is good, otherwise revise.",
)
refiner_agent = make_agent(
    "RefinerAgent",
    "Reply editor",
    "Rewrite a draft reply using reviewer feedback",
    "You take a draft and feedback, and output an improved, shorter draft reply only.",
)

TICKET = (
    "My internet connection keeps dropping every 10 minutes since yesterday's "
    "router firmware update. This is extremely frustrating."
)

sentiment_task = Task(
    name="sentiment_task",
    description=f"Classify the sentiment of this ticket in one word (angry/neutral/happy): {TICKET}",
    expected_output="One word",
    agent=sentiment_agent,
    async_execution=True,
    next_tasks=["triage_task"],
)
urgency_task = Task(
    name="urgency_task",
    description=f"Classify the urgency of this ticket in one word (low/medium/high): {TICKET}",
    expected_output="One word",
    agent=urgency_agent,
    async_execution=True,
    next_tasks=["triage_task"],
)
triage_task = Task(
    name="triage_task",
    description=(
        f"Ticket: {TICKET}\n"
        "Using the sentiment and urgency analysis above, classify this ticket as "
        "'billing' or 'technical'. Respond with the single word billing or technical."
    ),
    expected_output="One word: billing or technical",
    agent=triage_agent,
    task_type="decision",
    condition={
        "billing": ["billing_task"],
        "technical": ["technical_task"],
    },
)
billing_task = Task(
    name="billing_task",
    description=f"Write a short reply (<60 words) to this billing ticket: {TICKET}",
    expected_output="A short reply",
    agent=billing_agent,
    next_tasks=["review_task"],
)
technical_task = Task(
    name="technical_task",
    description=f"Write a short reply (<60 words) to this technical ticket: {TICKET}",
    expected_output="A short reply",
    agent=technical_agent,
    next_tasks=["review_task"],
)
review_task = Task(
    name="review_task",
    description=(
        "Review the draft reply above. If it is polite, concrete and under 60 words, "
        "respond with pass. Otherwise respond with revise and one short sentence of feedback."
    ),
    expected_output="pass, or revise plus feedback",
    agent=reviewer_agent,
    task_type="decision",
    condition={
        "pass": [],
        "revise": ["refine_task"],
    },
)
refine_task = Task(
    name="refine_task",
    description="Rewrite the draft reply above using the reviewer's feedback. Output only the improved reply.",
    expected_output="An improved reply",
    agent=refiner_agent,
    next_tasks=["review_task"],
)

ALL_TASKS = [
    sentiment_task,
    urgency_task,
    triage_task,
    billing_task,
    technical_task,
    review_task,
    refine_task,
]


async def main():
    t0 = time.time()
    workflow = PraisonAIAgents(
        agents=[
            sentiment_agent,
            urgency_agent,
            triage_agent,
            billing_agent,
            technical_agent,
            reviewer_agent,
            refiner_agent,
        ],
        tasks=ALL_TASKS,
        process="workflow",
    )
    result = await workflow.astart()
    elapsed = time.time() - t0
    print("\n" + "=" * 60)
    print(f"WORKFLOW FINISHED in {elapsed:.1f}s")
    print("=" * 60)
    print(result)

    print("\n--- per-task status/output ---")
    for t in ALL_TASKS:
        status = getattr(t, "status", "?")
        out = getattr(t.result, "raw", None) if getattr(t, "result", None) else None
        print(f"[{t.name}] status={status} output={out!r}")
    return result


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"WORKFLOW FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        raise
