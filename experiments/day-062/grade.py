import json

with open("answer_key.json") as f:
    key = json.load(f)
with open("program_answers.json") as f:
    program_answers = {int(k): [tuple(p) for p in v] for k, v in json.load(f).items()}

# direct_answers.md の答えをここに手入力で写す(direct_answers.md の「答え」行をそのまま転記)
direct_answers = {
    1: [(2, 2), (3, 2), (2, 1), (2, 0)],
    2: [(4, -3), (4, -2), (5, -3), (5, -2)],
    3: [(5, 0), (4, 0), (4, 1), (3, 1)],
    4: [(0, 3), (0, 2), (1, 2), (2, 2)],
    5: [(1, 2), (1, 3), (1, 4), (2, 4)],
    6: [(3, 3), (3, 2), (4, 2), (4, 1)],
    7: [(1, -1), (1, 0), (1, 1), (2, 1)],
    8: [(2, 0), (3, 2)],
    9: [(0, 3), (-1, 3), (-1, 5), (-2, 3), (-2, 4), (-2, 5)],
    10: [(3, 1), (3, 2), (5, 1), (5, 2)],
}

def norm(points):
    return sorted(tuple(p) for p in points)

rows = []
a_correct = 0
b_correct = 0
for t in key:
    tid = t["id"]
    gt = norm(t["answer"])
    a = norm(direct_answers[tid])
    b = norm(program_answers[tid])
    a_ok = (a == gt)
    b_ok = (b == gt)
    a_correct += a_ok
    b_correct += b_ok
    rows.append((tid, t["type"], gt, a, a_ok, b, b_ok))

print(f"{'Task':<5}{'type':<10}{'ground_truth':<35}{'A(direct)':<35}{'A_ok':<6}{'B(program)':<35}{'B_ok'}")
for r in rows:
    print(f"{r[0]:<5}{r[1]:<10}{str(r[2]):<35}{str(r[3]):<35}{str(r[4]):<6}{str(r[5]):<35}{str(r[6])}")

print()
n = len(key)
print(f"Condition A (direct answer) accuracy: {a_correct}/{n}")
print(f"Condition B (program synthesis) accuracy: {b_correct}/{n}")
