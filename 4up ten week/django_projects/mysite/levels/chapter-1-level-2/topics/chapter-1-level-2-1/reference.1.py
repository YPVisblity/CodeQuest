# chapter-1-level-2-1 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-1-level-2-1 編成 references/chapter-1-level-2-1.1.pkl
import pybryt
import math

def basic(height, weight):
    bmi = weight / pow(height, 2)
    if bmi < 18.5:
        return '過輕'
    elif bmi >= 24:
        return '過重'
    else:
        return '正常'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("身高 1.70 體重 65", basic(1.70, 65))
case2 = ("身高 1.75 體重 50", basic(1.75, 50))
case3 = ("身高 1.55 體重 70", basic(1.55, 70))

# %%
pybryt.Value(case1, name="正常", success_message="通過", failure_message="「身高 1.70 體重 65」的結果不正確")
pybryt.Value(case2, name="過輕", success_message="通過", failure_message="「身高 1.75 體重 50」的結果不正確")
pybryt.Value(case3, name="過重", success_message="通過", failure_message="「身高 1.55 體重 70」的結果不正確")
