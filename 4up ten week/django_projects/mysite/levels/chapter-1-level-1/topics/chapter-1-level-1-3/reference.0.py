# chapter-1-level-1-3 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-1-level-1-3 編成 references/chapter-1-level-1-3.0.pkl
import pybryt

def split_bill(price, quantity, people):
    if people <= 0:
        return 'ERROR'
    total = price * quantity
    return round(total / people, 2)

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("45.6 元 3 份 3 人分", split_bill(45.6, 3, 3))
case2 = ("100 元 7 份 4 人分", split_bill(100, 7, 4))
case3 = ("58.9 元 2 份 5 人分", split_bill(58.9, 2, 5))
case4 = ("人數為 0", split_bill(58.9, 2, 0))

# %%
pybryt.Value(case1, name="計算與四捨五入正確", success_message="通過", failure_message="「45.6 元 3 份 3 人分」的結果不正確")
pybryt.Value(case2, name="不同數值測試正確", success_message="通過", failure_message="「100 元 7 份 4 人分」的結果不正確")
pybryt.Value(case3, name="小數精度處理正確", success_message="通過", failure_message="「58.9 元 2 份 5 人分」的結果不正確")
pybryt.Value(case4, name="正確處理 people 為0的情況", success_message="通過", failure_message="「人數為 0」的結果不正確")
