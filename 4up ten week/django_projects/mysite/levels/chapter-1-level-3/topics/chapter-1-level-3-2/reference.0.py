# chapter-1-level-3-2 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-1-level-3-2 編成 references/chapter-1-level-3-2.0.pkl
import pybryt

def matrix_sum(matrix):
    total = 0
    for row in matrix:
        for number in row:
            total += number
    return total

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("2x2 矩陣", matrix_sum([[1, 2], [3, 4]]))
case2 = ("2x3 矩陣", matrix_sum([[5, 0, 2], [1, 3, 4]]))
case3 = ("單欄矩陣", matrix_sum([[10], [20], [30]]))

# %%
pybryt.Value(case1, name="二乘二矩陣加總正確", success_message="通過", failure_message="「2x2 矩陣」的結果不正確")
pybryt.Value(case2, name="二乘三矩陣加總正確", success_message="通過", failure_message="「2x3 矩陣」的結果不正確")
pybryt.Value(case3, name="單欄矩陣加總正確", success_message="通過", failure_message="「單欄矩陣」的結果不正確")
