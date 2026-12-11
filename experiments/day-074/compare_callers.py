"""grep(正規表現)で見つけた呼び出し行を ast で「呼び出し元関数」単位にまとめ、
graphify callers の結果と突き合わせる。
usage: python compare_callers.py <repo_root> <graphify実行ファイル> NAME [NAME...]
"""
import ast, re, subprocess, sys
from pathlib import Path

root, exe, names = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]


def enclosing(path, lineno, _cache={}):
    if path not in _cache:
        tree = ast.parse(path.read_text())
        spans = [(n.lineno, n.end_lineno, n.name) for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        _cache[path] = spans
    best = None
    for s, e, name in _cache[path]:
        if s <= lineno <= e and (best is None or s > best[0]):
            best = (s, e, name)
    return best[2] if best else "<module>"


for name in names:
    pat = re.compile(rf"(^|[^A-Za-z0-9_.]){re.escape(name)}\(")
    grep_callers = set()
    for p in root.rglob("*.py"):
        for i, line in enumerate(p.read_text().splitlines(), 1):
            s = line.lstrip()
            if s.startswith("#") or s.startswith(f"def {name}("):
                continue
            if pat.search(line):
                grep_callers.add((str(p.relative_to(root)), enclosing(p, i)))
    out = subprocess.run([exe, "callers", name], cwd=root, capture_output=True, text=True).stdout
    g_callers = set()
    for line in out.splitlines():
        m = re.match(r"^(\S+\.py):\d+\s+(\S+)$", line)
        if m:
            g_callers.add((m.group(1), m.group(2).strip(".").rstrip("()").lstrip(".")))
    both = grep_callers & g_callers
    print(f"{name}: grep呼び出し元関数={len(grep_callers)} graphify={len(g_callers)} 一致={len(both)} "
          f"graphifyのみ={len(g_callers - grep_callers)} grepのみ={len(grep_callers - g_callers)}")
    for x in sorted(grep_callers - g_callers)[:5]:
        print("   grepのみ:", x)
    for x in sorted(g_callers - grep_callers)[:5]:
        print("   graphifyのみ:", x)
