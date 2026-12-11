"""graph.json の calls/inherits/uses/indirect_call エッジを人間が読める形で一覧化する。"""
import json, sys
g = json.load(open(sys.argv[1]))
lab = {n["id"]: f'{n["label"]}' for n in g["nodes"]}
skip = {"contains", "method", "imports", "imports_from"}
for e in sorted(g["links"], key=lambda e: (e["relation"], e["confidence"], lab[e["source"]])):
    if e["relation"] in skip:
        continue
    print(f'{e["relation"]:14} {e["confidence"]:9} {e.get("confidence_score",""):<4} '
          f'{lab[e["source"]]} -> {lab[e["target"]]}  ({e.get("source_file")}:{e.get("source_location")}) {e.get("context","")}')
