"""answer_key.json を generate_tasks.py とは別の方法(複素数の乗算による回転)で計算し直して照合する。"""
import json
def rot(P,c,k): c=complex(*c); return [((p-c)*k)+c for p in P]
def refl_x(P,a): return [complex(2*a-p.real,p.imag) for p in P]
def refl_y(P,b): return [complex(p.real,2*b-p.imag) for p in P]
def diag(P): return [complex(p.imag,p.real) for p in P]
def tr(P,d): return [p+complex(*d) for p in P]
C=lambda L:[complex(*p) for p in L]
S=lambda P:sorted((round(p.real),round(p.imag)) for p in P)
key={t["id"]:t for t in json.load(open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"..","answer_key.json")))}
O=lambda i,P:sorted(set(S(P))&set(map(tuple,key[i]["other_shape"])))
mine={
1:S(rot(C(key[1]["shape"]),(2,1),-1j)),
2:S(tr(C(key[2]["shape"]),(4,-3))),
3:S(refl_x(C(key[3]["shape"]),3)),
4:S(refl_y(C(key[4]["shape"]),2)),
5:S(tr(diag(C(key[5]["shape"])),(1,2))),
6:S(rot(rot(C(key[6]["shape"]),(4,2),-1),(4,2),1j)),
7:O(7,rot(C(key[7]["shape"]),(1,0),-1j)),
8:O(8,tr(C(key[8]["shape"]),(2,0))),
9:S(tr(diag(rot(C(key[9]["shape"]),(1,1),-1j)),(-2,3))),
10:O(10,tr(rot(C(key[10]["shape"]),(1,1),1j),(3,0))),
}
ok=0
for i in range(1,11):
    gt=sorted(map(tuple,key[i]["answer"])); m=mine[i]==gt; ok+=m
    print(i, "OK" if m else f"MISMATCH key={gt} mine={mine[i]}")
print(f"independent check: {ok}/10")
