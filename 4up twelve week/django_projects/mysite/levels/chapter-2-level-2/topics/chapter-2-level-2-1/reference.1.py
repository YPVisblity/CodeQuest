# chapter-2-level-2-1 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-2-level-2-1 編成 references/chapter-2-level-2-1.1.pkl
import pybryt
import numpy as np

def safe_divide(a, b):
    try:
        return a / b
    except:
        return 'ERROR'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
zero_divisor = ("除數為 0", safe_divide(24, 0))
wrong_type = ("除數是字串", safe_divide(24, "3"))
valid_division = ("正常除法", safe_divide(24, 3))

# %%
pybryt.Value(zero_divisor, name="正確處理除數為零", success_message="通過", failure_message="「除數為 0」的結果不正確")
pybryt.Value(wrong_type, name="正確處理型別錯誤", success_message="通過", failure_message="「除數是字串」的結果不正確")
pybryt.Value(valid_division, name="a除以b正確", success_message="通過", failure_message="「正常除法」的結果不正確")
