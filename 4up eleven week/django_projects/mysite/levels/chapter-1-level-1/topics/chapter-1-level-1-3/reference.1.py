# chapter-1-level-1-3 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-1-level-1-3 編成 references/chapter-1-level-1-3.1.pkl
import pybryt

def split_bill(price, quantity, people):
    if people <= 0:
        return 'ERROR'
    total = price * quantity
    return round(total / people, 2)

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("72.4 元 2 份 4 人分", split_bill(72.4, 2, 4))
case2 = ("250 元 3 份 7 人分", split_bill(250, 3, 7))
case3 = ("19.9 元 5 份 3 人分", split_bill(19.9, 5, 3))
case4 = ("人數為 0", split_bill(19.9, 5, 0))

# %%
pybryt.Value(case1, name="計算與四捨五入正確", success_message="通過", failure_message="「72.4 元 2 份 4 人分」的結果不正確")
pybryt.Value(case2, name="不同數值測試正確", success_message="通過", failure_message="「250 元 3 份 7 人分」的結果不正確")
pybryt.Value(case3, name="小數精度處理正確", success_message="通過", failure_message="「19.9 元 5 份 3 人分」的結果不正確")
pybryt.Value(case4, name="正確處理 people 為0的情況", success_message="通過", failure_message="「人數為 0」的結果不正確")
