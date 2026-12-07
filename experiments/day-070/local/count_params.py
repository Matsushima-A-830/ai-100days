import sys, re, collections
from gguf import GGUFReader
tot = collections.Counter(); n=0
for p in sys.argv[1:]:
    r = GGUFReader(p)
    if n == 0:
        for k,f in r.fields.items():
            if k.startswith("qwen4exp.") or k in ("general.architecture","general.size_label","general.basename"):
                v = f.parts[f.data[0]] if f.data else None
                try: v = bytes(v).decode() if f.types and f.types[0].name=="STRING" else v.tolist()
                except Exception: pass
                print(k, v)
    n += 1
    for t in r.tensors:
        name = t.name
        cnt = int(t.n_elements)
        if "_exps" in name: cat = "routed experts (*_exps)"
        elif "_shexp" in name: cat = "shared expert (*_shexp)"
        elif name.startswith("token_embd"): cat = "token_embd"
        elif name.startswith("output"): cat = "output/head"
        elif name.startswith("blk."):
            cat = "blk other: " + re.sub(r"blk\.\d+\.", "", name).rsplit(".",1)[0]
        else: cat = "other: " + name
        tot[cat] += cnt
s = sum(tot.values())
print(f"TOTAL {s/1e9:.3f} B")
for k,v in tot.most_common(): print(f"{v/1e9:9.3f} B  {k}")
