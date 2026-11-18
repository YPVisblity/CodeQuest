# chapter-1-level-2-2 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-1-level-2-2 編成 references/chapter-1-level-2-2.1.pkl
import pybryt

def grade(score):
    if score >= 90:
        return 'A'
    elif score >= 80:
        return 'B'
    elif score >= 70:
        return 'C'
    elif score >= 60:
        return 'D'
    else:
        return 'F'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
grades = ("各分數的等級", [grade(score) for score in [100, 90, 89, 80, 79, 70, 69, 60, 59, 0]])

# %%
pybryt.Value(grades, name="所有分數的等級都判斷正確", success_message="通過", failure_message="「各分數的等級」的結果不正確")
