"""
Day 062: VBVR-Pro-Bench (arXiv:2611.34813) の縮小再現用タスク生成スクリプト。

8問の「初期図形(座標集合) + 変換ルール(自然文)」を tasks.md に書き出す。
正解(ground truth)は answer_key.json に別ファイルとして保存し、
「直接回答」条件(condition A)を記録する際には絶対に開かない。

座標系: 標準的な数学座標(x右, y上)。原点(0,0)。グリッドは特に制限しないが
図形は概ね 0〜10 の範囲に収める。

変換の種類:
- rotate_cw / rotate_ccw: 中心点 (cx, cy) の周りに90度刻みで回転
- reflect_vertical: 直線 x = a による反転
- reflect_horizontal: 直線 y = b による反転
- reflect_diagonal: 直線 y = x による反転(45度の線で折り返す)
- translate: (dx, dy) 平行移動
各タスクは1〜2個の変換を順番に適用する合成変換。
タスク7・8は「変換後の図形が別の図形と重なるか(重なるセルはどこか)」を問う判定問題。
"""
import json

def rotate_cw(points, cx, cy):
    # 90度時計回り: (x,y) -> (cx + (y-cy), cy - (x-cx))
    return [(cx + (y - cy), cy - (x - cx)) for (x, y) in points]

def rotate_ccw(points, cx, cy):
    # 90度反時計回り: (x,y) -> (cx - (y-cy), cy + (x-cx))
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

tasks = []

# Task 1: 単純な回転のみ
shape1 = [(1, 1), (2, 1), (3, 1), (1, 2)]  # L字
r1 = norm(rotate_cw(shape1, 2, 1))
tasks.append({
    "id": 1,
    "type": "transform",
    "shape": shape1,
    "steps": ["rotate 90° clockwise about the point (2, 1)"],
    "answer": r1,
})

# Task 2: 単純な平行移動
shape2 = [(0, 0), (1, 0), (0, 1), (1, 1)]  # 2x2 正方形
r2 = norm(translate(shape2, 4, -3))
tasks.append({
    "id": 2,
    "type": "transform",
    "shape": shape2,
    "steps": ["translate by (dx=4, dy=-3)"],
    "answer": r2,
})

# Task 3: 垂直線での反転
shape3 = [(1, 0), (2, 0), (2, 1), (3, 1)]  # 階段状
r3 = norm(reflect_vertical(shape3, 3))
tasks.append({
    "id": 3,
    "type": "transform",
    "shape": shape3,
    "steps": ["reflect across the vertical line x = 3"],
    "answer": r3,
})

# Task 4: 水平線での反転
shape4 = [(0, 1), (0, 2), (1, 2), (2, 2)]
r4 = norm(reflect_horizontal(shape4, 2))
tasks.append({
    "id": 4,
    "type": "transform",
    "shape": shape4,
    "steps": ["reflect across the horizontal line y = 2"],
    "answer": r4,
})

# Task 5: 対角線反転 + 平行移動の合成(2ステップ)
shape5 = [(0, 0), (1, 0), (2, 0), (2, 1)]
step1 = reflect_diagonal(shape5)
step2 = translate(step1, 1, 2)
r5 = norm(step2)
tasks.append({
    "id": 5,
    "type": "transform",
    "shape": shape5,
    "steps": [
        "reflect across the diagonal line y = x",
        "then translate the result by (dx=1, dy=2)",
    ],
    "answer": r5,
})

# Task 6: 180度回転 + 反時計回り90度回転の合成(2ステップ)
shape6 = [(3, 1), (4, 1), (4, 2), (5, 2)]
step1 = rotate180(shape6, 4, 2)
step2 = rotate_ccw(step1, 4, 2)
r6 = norm(step2)
tasks.append({
    "id": 6,
    "type": "transform",
    "shape": shape6,
    "steps": [
        "rotate 180° about the point (4, 2)",
        "then rotate the result 90° counter-clockwise about the point (4, 2)",
    ],
    "answer": r6,
})

# Task 7: 回転後に別図形との重なりを判定
shapeA7 = [(0, 0), (1, 0), (2, 0), (0, 1)]
shapeB7 = [(1, -1), (1, 0), (1, 1), (2, 1)]
moved7 = norm(rotate_cw(shapeA7, 1, 0))
overlap7 = sorted(set(moved7) & set(norm(shapeB7)))
tasks.append({
    "id": 7,
    "type": "overlap",
    "shape": shapeA7,
    "other_shape": shapeB7,
    "steps": ["rotate shape A 90° clockwise about the point (1, 0)",
              "then list which cells of the rotated shape A overlap with shape B (fixed, not transformed)"],
    "answer": overlap7,
})

# Task 8: 平行移動後に別図形との重なりを判定(重ならないケースを含めてもよい)
shapeA8 = [(0, 0), (0, 1), (0, 2), (1, 2)]
shapeB8 = [(2, 0), (3, 0), (3, 1), (3, 2)]
moved8 = norm(translate(shapeA8, 2, 0))
overlap8 = sorted(set(moved8) & set(norm(shapeB8)))
tasks.append({
    "id": 8,
    "type": "overlap",
    "shape": shapeA8,
    "other_shape": shapeB8,
    "steps": ["translate shape A by (dx=2, dy=0)",
              "then list which cells of the translated shape A overlap with shape B (fixed, not transformed)"],
    "answer": overlap8,
})

# Task 9: 3ステップの合成変換 + やや大きい図形(6セル)
shape9 = [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2), (1, 2)]  # U字に近い形
step1 = rotate_cw(shape9, 1, 1)
step2 = reflect_diagonal(step1)
step3 = translate(step2, -2, 3)
r9 = norm(step3)
tasks.append({
    "id": 9,
    "type": "transform",
    "shape": shape9,
    "steps": [
        "rotate 90° clockwise about the point (1, 1)",
        "then reflect the result across the diagonal line y = x",
        "then translate the result by (dx=-2, dy=3)",
    ],
    "answer": r9,
})

# Task 10: 3ステップの合成変換後に、やや大きい別図形との重なりを判定(7セル vs 6セル)
shapeA10 = [(0, 0), (1, 0), (2, 0), (0, 1), (0, 2), (1, 2), (2, 2)]  # Cの字に近い形(7セル)
shapeB10 = [(3, 1), (3, 2), (4, 1), (4, 2), (5, 1), (5, 2)]  # 2x3の矩形(6セル)
step1 = rotate_ccw(shapeA10, 1, 1)
step2 = translate(step1, 3, 0)
moved10 = norm(step2)
overlap10 = sorted(set(moved10) & set(norm(shapeB10)))
tasks.append({
    "id": 10,
    "type": "overlap",
    "shape": shapeA10,
    "other_shape": shapeB10,
    "steps": [
        "rotate shape A 90° counter-clockwise about the point (1, 1)",
        "then translate the result by (dx=3, dy=0)",
        "then list which cells of the transformed shape A overlap with shape B (fixed, not transformed)",
    ],
    "answer": overlap10,
})

with open("answer_key.json", "w") as f:
    json.dump(tasks, f, indent=2, ensure_ascii=False)

lines = []
lines.append("# Day 062 視覚推論タスク(8問)\n")
lines.append(
    "座標系: 標準的な数学座標(x軸は右方向, y軸は上方向)。"
    "各タスクについて、与えられた初期図形(セル座標の集合)に変換ルールを順に適用した"
    "最終的なセル座標の集合(または重なるセルの集合)を答えてください。\n"
)
for t in tasks:
    lines.append(f"\n## Task {t['id']} ({t['type']})\n")
    lines.append(f"- 図形(shape)の初期セル座標: {sorted(t['shape'])}\n")
    if t["type"] == "overlap":
        lines.append(f"- 固定された別図形(other_shape)のセル座標: {sorted(t['other_shape'])}\n")
    lines.append("- 変換ルール:\n")
    for i, s in enumerate(t["steps"], 1):
        lines.append(f"  {i}. {s}\n")
    if t["type"] == "transform":
        lines.append("- 問い: 変換後の図形のセル座標の集合は何か?\n")
    else:
        lines.append("- 問い: 変換後の図形とother_shapeが重なるセルはどこか(重ならない場合は「なし」)?\n")

with open("tasks.md", "w") as f:
    f.writelines(lines)

print("wrote tasks.md and answer_key.json, %d tasks" % len(tasks))
