# chapter-1-level-1-4 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-1-level-1-4 編成 references/chapter-1-level-1-4.0.pkl
import pybryt

def swap_values(a, b):
    a, b = (b, a)
    return (a, b)

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
numbers = ("兩個正數", swap_values(1, 2))
negative = ("一正一負", swap_values(100, -50))
strings = ("兩個字串", swap_values("蘋果", "香蕉"))

# %%
pybryt.Value(numbers, name="數值交換正確", success_message="通過", failure_message="「兩個正數」的結果不正確")
pybryt.Value(negative, name="正負數交換正確", success_message="通過", failure_message="「一正一負」的結果不正確")
pybryt.Value(strings, name="字串交換正確", success_message="通過", failure_message="「兩個字串」的結果不正確")
