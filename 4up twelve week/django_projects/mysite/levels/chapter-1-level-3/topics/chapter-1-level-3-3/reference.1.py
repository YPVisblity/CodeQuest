# chapter-1-level-3-3 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-1-level-3-3 編成 references/chapter-1-level-3-3.1.pkl
import pybryt

def matrix_max(matrix):
    max_value = matrix[0][0]
    for row in matrix:
        for number in row:
            if number > max_value:
                max_value = number
    return max_value

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("正數矩陣", matrix_max([[6, 2], [9, 5]]))
case2 = ("負數矩陣", matrix_max([[-8, -3], [-4, -12]]))
case3 = ("單欄矩陣", matrix_max([[14], [3], [9]]))

# %%
pybryt.Value(case1, name="正數矩陣最大值正確", success_message="通過", failure_message="「正數矩陣」的結果不正確")
pybryt.Value(case2, name="負數矩陣最大值正確", success_message="通過", failure_message="「負數矩陣」的結果不正確")
pybryt.Value(case3, name="單欄矩陣最大值正確", success_message="通過", failure_message="「單欄矩陣」的結果不正確")
