# Day 062 視覚推論タスク(8問)
座標系: 標準的な数学座標(x軸は右方向, y軸は上方向)。各タスクについて、与えられた初期図形(セル座標の集合)に変換ルールを順に適用した最終的なセル座標の集合(または重なるセルの集合)を答えてください。

## Task 1 (transform)
- 図形(shape)の初期セル座標: [(1, 1), (1, 2), (2, 1), (3, 1)]
- 変換ルール:
  1. rotate 90° clockwise about the point (2, 1)
- 問い: 変換後の図形のセル座標の集合は何か?

## Task 2 (transform)
- 図形(shape)の初期セル座標: [(0, 0), (0, 1), (1, 0), (1, 1)]
- 変換ルール:
  1. translate by (dx=4, dy=-3)
- 問い: 変換後の図形のセル座標の集合は何か?

## Task 3 (transform)
- 図形(shape)の初期セル座標: [(1, 0), (2, 0), (2, 1), (3, 1)]
- 変換ルール:
  1. reflect across the vertical line x = 3
- 問い: 変換後の図形のセル座標の集合は何か?

## Task 4 (transform)
- 図形(shape)の初期セル座標: [(0, 1), (0, 2), (1, 2), (2, 2)]
- 変換ルール:
  1. reflect across the horizontal line y = 2
- 問い: 変換後の図形のセル座標の集合は何か?

## Task 5 (transform)
- 図形(shape)の初期セル座標: [(0, 0), (1, 0), (2, 0), (2, 1)]
- 変換ルール:
  1. reflect across the diagonal line y = x
  2. then translate the result by (dx=1, dy=2)
- 問い: 変換後の図形のセル座標の集合は何か?

## Task 6 (transform)
- 図形(shape)の初期セル座標: [(3, 1), (4, 1), (4, 2), (5, 2)]
- 変換ルール:
  1. rotate 180° about the point (4, 2)
  2. then rotate the result 90° counter-clockwise about the point (4, 2)
- 問い: 変換後の図形のセル座標の集合は何か?

## Task 7 (overlap)
- 図形(shape)の初期セル座標: [(0, 0), (0, 1), (1, 0), (2, 0)]
- 固定された別図形(other_shape)のセル座標: [(1, -1), (1, 0), (1, 1), (2, 1)]
- 変換ルール:
  1. rotate shape A 90° clockwise about the point (1, 0)
  2. then list which cells of the rotated shape A overlap with shape B (fixed, not transformed)
- 問い: 変換後の図形とother_shapeが重なるセルはどこか(重ならない場合は「なし」)?

## Task 8 (overlap)
- 図形(shape)の初期セル座標: [(0, 0), (0, 1), (0, 2), (1, 2)]
- 固定された別図形(other_shape)のセル座標: [(2, 0), (3, 0), (3, 1), (3, 2)]
- 変換ルール:
  1. translate shape A by (dx=2, dy=0)
  2. then list which cells of the translated shape A overlap with shape B (fixed, not transformed)
- 問い: 変換後の図形とother_shapeが重なるセルはどこか(重ならない場合は「なし」)?

## Task 9 (transform)
- 図形(shape)の初期セル座標: [(0, 0), (1, 0), (1, 2), (2, 0), (2, 1), (2, 2)]
- 変換ルール:
  1. rotate 90° clockwise about the point (1, 1)
  2. then reflect the result across the diagonal line y = x
  3. then translate the result by (dx=-2, dy=3)
- 問い: 変換後の図形のセル座標の集合は何か?

## Task 10 (overlap)
- 図形(shape)の初期セル座標: [(0, 0), (0, 1), (0, 2), (1, 0), (1, 2), (2, 0), (2, 2)]
- 固定された別図形(other_shape)のセル座標: [(3, 1), (3, 2), (4, 1), (4, 2), (5, 1), (5, 2)]
- 変換ルール:
  1. rotate shape A 90° counter-clockwise about the point (1, 1)
  2. then translate the result by (dx=3, dy=0)
  3. then list which cells of the transformed shape A overlap with shape B (fixed, not transformed)
- 問い: 変換後の図形とother_shapeが重なるセルはどこか(重ならない場合は「なし」)?
