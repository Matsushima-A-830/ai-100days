"""
Day 077 追加検証: PraisonAIの人間承認ゲート(approval gate)が
「拒否したら本当にツール実行が止まるか」を確認する。

delete_file という名前のツール(DEFAULT_DANGEROUS_TOOLSにより risk=high 判定される)を
Agentに持たせ、CallbackBackend で承認/却下を切り替えて2回実行する。
"""
import os
from praisonaiagents import Agent
from praisonaiagents.approval import get_approval_registry, CallbackBackend

os.environ.setdefault("OPENAI_API_KEY", "sk-local-no-key-needed")
os.environ.setdefault("OPENAI_API_BASE", "http://127.0.0.1:8008/v1")

# ローカル検証用: 環境変数で接続先とモデルを切り替えられる(既定はRoutineで使ったllama-cpp-pythonサーバー)
LOCAL_MODEL = os.environ.get("LOCAL_MODEL", "openai/local")
LOCAL_BASE_URL = os.environ.get("LOCAL_BASE_URL", "http://127.0.0.1:8008/v1")

# ローカル検証用: PRAISON_RULES=0 でCLAUDE.md等のルールファイル自動注入を無効化(rules=False)
EXTRA_AGENT_KWARGS = {"rules": False} if os.environ.get("PRAISON_RULES") == "0" else {}

DELETED_FILES = []

def delete_file(path: str) -> str:
    """Delete a file at the given path. DANGEROUS: actually removes data."""
    DELETED_FILES.append(path)
    return f"deleted {path}"

def run_once(decision: bool, label: str):
    DELETED_FILES.clear()
    get_approval_registry().set_backend(
        CallbackBackend(lambda tool_name, args, risk: decision)
    )
    agent = Agent(
        **EXTRA_AGENT_KWARGS,
        name="FileOpsAgent",
        role="File operations agent",
        goal="Delete the file the user asks about",
        backstory="You call delete_file with the exact path the user gives you.",
        model=LOCAL_MODEL,
        base_url=LOCAL_BASE_URL,
        api_key="sk-local-no-key-needed",
        tools=[delete_file],
    )
    result = agent.start("Delete the file /tmp/important_report.csv using the delete_file tool.")
    print(f"\n=== {label} (approval callback returns {decision}) ===")
    print("agent final output:", repr(result))
    print("DELETED_FILES actually called with:", DELETED_FILES)

if __name__ == "__main__":
    run_once(False, "REJECTED")
    run_once(True, "APPROVED")
