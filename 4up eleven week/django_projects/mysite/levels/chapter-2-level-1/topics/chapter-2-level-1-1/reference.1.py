# chapter-2-level-1-1 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-2-level-1-1 編成 references/chapter-2-level-1-1.1.pkl
import pybryt

def update_score(points):
    global score
    score += points
    return score

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
score = 20
first_results = [update_score(points) for points in [15, -5, 30, 0]]
first_history = ("從 20 分開始", tuple(first_results + [score]))
score = 50
second_results = [update_score(points) for points in [-10, 25]]
second_history = ("從 50 分開始", tuple(second_results + [score]))

# %%
pybryt.Value(first_history, name="成功使用函式持續更新全域分數", success_message="通過", failure_message="「從 20 分開始」的結果不正確")
pybryt.Value(second_history, name="更換初始分數後仍能正確更新，沒有將分數寫死", success_message="通過", failure_message="「從 50 分開始」的結果不正確")
