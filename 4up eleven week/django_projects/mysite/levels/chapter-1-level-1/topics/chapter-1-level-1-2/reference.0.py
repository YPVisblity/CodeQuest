# chapter-1-level-1-2 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-1-level-1-2 編成 references/chapter-1-level-1-2.0.pkl
import pybryt

def introduce(name, age, weight):
    return '我叫' + name + '，今年' + str(age) + '歲，體重' + str(weight) + '公斤'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("小華 10 歲", introduce("小華", 10, 32.5))
case2 = ("阿明 25 歲", introduce("阿明", 25, 68.0))
case3 = ("小美 8 歲", introduce("小美", 8, 24.3))

# %%
pybryt.Value(case1, name="型別轉換與字串組合正確", success_message="通過", failure_message="「小華 10 歲」的結果不正確")
pybryt.Value(case2, name="不同數值測試正確", success_message="通過", failure_message="「阿明 25 歲」的結果不正確")
pybryt.Value(case3, name="邊界數值測試正確", success_message="通過", failure_message="「小美 8 歲」的結果不正確")
