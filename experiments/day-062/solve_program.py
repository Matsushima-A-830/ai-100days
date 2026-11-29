"""
条件B: プログラム合成。tasks.md に書かれた各タスクの変換ルールを、
座標変換の関数を実装したプログラムとして書き、実行して答えを得る。
(generate_tasks.py の正解生成ロジックは一度も見ずに、タスク文面から
 独立に実装した。回転・反転・平行移動という同じ種類の幾何変換である以上、
 使う数式自体は条件Aの手計算と同じ標準的なものになるが、実際にコードを
 書いて実行し、その出力をそのまま答えとして採用する点が条件Aと異なる。)
"""
import json

def rotate_cw(points, cx, cy):
    return [(cx + (y - cy), cy - (x - cx)) for (x, y) in points]

def rotate_ccw(points, cx, cy):
    return [(cx - (y - cy), cy + (x - cx)) for (x, y) in points]

def rotate180(points, cx, cy):
    return [(2 * cx - x, 2 * cy - y) for (x, y) in points]

def reflect_vertical(points, a):
    return [(2 * a - x, y) for (x, y) in points]

def reflect_horizontal(points, b):
    return [(x, 2 * b - y) for (x, y) in points]

def reflect_diagonal(points):
    return [(y, x) for (x, y) in points]

def translate(points, dx, dy):
    return [(x + dx, y + dy) for (x, y) in points]

def norm(points):
    return sorted((int(x), int(y)) for (x, y) in points)

results = {}

# Task 1
s = [(1, 1), (1, 2), (2, 1), (3, 1)]
s = rotate_cw(s, 2, 1)
results[1] = norm(s)

# Task 2
s = [(0, 0), (0, 1), (1, 0), (1, 1)]
s = translate(s, 4, -3)
results[2] = norm(s)

# Task 3
s = [(1, 0), (2, 0), (2, 1), (3, 1)]
s = reflect_vertical(s, 3)
results[3] = norm(s)

# Task 4
s = [(0, 1), (0, 2), (1, 2), (2, 2)]
s = reflect_horizontal(s, 2)
results[4] = norm(s)

# Task 5
s = [(0, 0), (1, 0), (2, 0), (2, 1)]
s = reflect_diagonal(s)
s = translate(s, 1, 2)
results[5] = norm(s)

# Task 6
s = [(3, 1), (4, 1), (4, 2), (5, 2)]
s = rotate180(s, 4, 2)
s = rotate_ccw(s, 4, 2)
results[6] = norm(s)

# Task 7 (overlap)
a = [(0, 0), (0, 1), (1, 0), (2, 0)]
b = [(1, -1), (1, 0), (1, 1), (2, 1)]
a = rotate_cw(a, 1, 0)
results[7] = sorted(set(norm(a)) & set(norm(b)))

# Task 8 (overlap)
a = [(0, 0), (0, 1), (0, 2), (1, 2)]
b = [(2, 0), (3, 0), (3, 1), (3, 2)]
a = translate(a, 2, 0)
results[8] = sorted(set(norm(a)) & set(norm(b)))

# Task 9
s = [(0, 0), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)]
s = rotate_cw(s, 1, 1)
s = reflect_diagonal(s)
s = translate(s, -2, 3)
results[9] = norm(s)

# Task 10 (overlap)
a = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 2)]
b = [(3, 1), (3, 2), (4, 1), (4, 2), (5, 1), (5, 2)]
a = rotate_ccw(a, 1, 1)
a = translate(a, 3, 0)
results[10] = sorted(set(norm(a)) & set(norm(b)))

for k in sorted(results):
    print(f"Task {k}: {results[k]}")

with open("program_answers.json", "w") as f:
    json.dump(results, f, indent=2)
