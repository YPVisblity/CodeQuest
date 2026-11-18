# chapter-1-level-1-2 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-1-level-1-2 編成 references/chapter-1-level-1-2.1.pkl
import pybryt

def introduce(name, age, weight):
    return '我叫' + name + '，今年' + str(age) + '歲，體重' + str(weight) + '公斤'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("小安 12 歲", introduce("小安", 12, 40.5))
case2 = ("阿哲 31 歲", introduce("阿哲", 31, 72.0))
case3 = ("小晴 7 歲", introduce("小晴", 7, 21.8))

# %%
pybryt.Value(case1, name="型別轉換與字串組合正確", success_message="通過", failure_message="「小安 12 歲」的結果不正確")
pybryt.Value(case2, name="不同數值測試正確", success_message="通過", failure_message="「阿哲 31 歲」的結果不正確")
pybryt.Value(case3, name="邊界數值測試正確", success_message="通過", failure_message="「小晴 7 歲」的結果不正確")
