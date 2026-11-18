# chapter-1-level-2-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-1-level-2-1 編成 references/chapter-1-level-2-1.0.pkl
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
case1 = ("身高 1.78 體重 70", basic(1.78, 70))
case2 = ("身高 1.60 體重 40", basic(1.60, 40))
case3 = ("身高 1.60 體重 80", basic(1.60, 80))

# %%
pybryt.Value(case1, name="正常", success_message="通過", failure_message="「身高 1.78 體重 70」的結果不正確")
pybryt.Value(case2, name="過輕", success_message="通過", failure_message="「身高 1.60 體重 40」的結果不正確")
pybryt.Value(case3, name="過重", success_message="通過", failure_message="「身高 1.60 體重 80」的結果不正確")
