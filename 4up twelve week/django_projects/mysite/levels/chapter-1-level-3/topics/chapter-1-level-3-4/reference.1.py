# chapter-1-level-3-4 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-1-level-3-4 編成 references/chapter-1-level-3-4.1.pkl
import pybryt

def generate_arithmetic_sequence(a, d, n):
    sequence = []
    for i in range(n):
        term = a + i * d
        sequence.append(term)
    return sequence

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
positive_difference = ("公差為正", generate_arithmetic_sequence(5, 4, 6))
negative_difference = ("公差為負", generate_arithmetic_sequence(20, -3, 5))

# %%
pybryt.Value(positive_difference, name="正公差等差數列正確", success_message="通過", failure_message="「公差為正」的結果不正確")
pybryt.Value(negative_difference, name="不同首項與負公差也能正確產生數列", success_message="通過", failure_message="「公差為負」的結果不正確")
