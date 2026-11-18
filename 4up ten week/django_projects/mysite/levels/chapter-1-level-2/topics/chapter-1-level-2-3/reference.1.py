# chapter-1-level-2-3 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-1-level-2-3 編成 references/chapter-1-level-2-3.1.pkl
import pybryt

def is_leap_year(year):
    if year % 400 == 0:
        return True
    elif year % 100 == 0:
        return False
    elif year % 4 == 0:
        return True
    else:
        return False

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
leap_years = ("各年份是否為閏年", [is_leap_year(year) for year in [2400, 1800, 2028, 2019, 2200, 1996, 2001]])

# %%
pybryt.Value(leap_years, name="所有年份都判斷正確", success_message="通過", failure_message="「各年份是否為閏年」的結果不正確")
