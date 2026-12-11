"""同じ構造理解タスクについて、エージェントが読むテキスト量を比較する。
 A: grep -rn の出力だけ
 B: grep でヒットしたファイルを丸ごと読む(素朴なエージェントの探索)
 C: graphify の terse コマンド出力
 D: graphify query(MCP query_graph と同じBFS、既定 budget=2000)
トークンは graphify benchmark と同じく概算(文字数/4)。
usage: python measure_tokens.py <repo_root> <graphify実行ファイル>
"""
import subprocess, sys
from pathlib import Path

root, exe = Path(sys.argv[1]), sys.argv[2]
TASKS = [
    ("normalize_idの呼び出し元", "normalize_id", ["callers", "normalize_id"], "who calls normalize_id"),
    ("save_manifestの呼び出し元", "save_manifest", ["callers", "save_manifest"], "who calls save_manifest"),
    ("run_benchmark→_estimate_tokensの経路", "_estimate_tokens", ["chain", "run_benchmark", "_estimate_tokens"],
     "how does run_benchmark reach _estimate_tokens"),
]
tok = lambda s: len(s) // 4
run = lambda cmd: subprocess.run(cmd, cwd=root, capture_output=True, text=True).stdout
print(f"{'task':40} {'A grep':>8} {'B grep+read':>12} {'C terse':>8} {'D query':>8}  (tokens≈chars/4)")
for title, word, terse, q in TASKS:
    g = run(["grep", "-rn", "--include=*.py", word, "graphify"])
    files = sorted({l.split(":", 1)[0] for l in g.splitlines()})
    b = g + "".join((root / f).read_text() for f in files)
    c = run([exe, *terse])
    d = run([exe, "query", q])
    print(f"{title:40} {tok(g):>8,} {tok(b):>12,} {tok(c):>8,} {tok(d):>8,}  files_hit={len(files)}")
