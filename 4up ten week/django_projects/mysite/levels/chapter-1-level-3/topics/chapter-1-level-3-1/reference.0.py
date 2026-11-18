# chapter-1-level-3-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-1-level-3-1 編成 references/chapter-1-level-3-1.0.pkl
import pybryt
import numpy as np
import pybryt

def matrix_add(A, B):
    rows = len(A)
    cols = len(A[0])
    result = []
    for i in range(rows):
        row = []
        for j in range(cols):
            row.append(A[i][j] + B[i][j])
        result.append(row)
    return result

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("第一組矩陣", matrix_add([[1, 2], [3, 4]], [[5, 6], [7, 8]]))
case2 = ("第二組矩陣", matrix_add([[2, 1], [0, 3]], [[1, 4], [5, 2]]))

# %%
pybryt.Value(case1, name="矩陣相加成功", success_message="通過", failure_message="「第一組矩陣」的結果不正確")
pybryt.Value(case2, name="不同數值測試成功", success_message="通過", failure_message="「第二組矩陣」的結果不正確")
