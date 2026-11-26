# chapter-1-level-1-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-1-level-1-1 編成 references/chapter-1-level-1-1.0.pkl
import pybryt

# %%
def value(x, y):
    if x <= 0 or y <= 0:
        return "ERROR"
    return x * y

# %% tests
result1 = value(26, 6)
result2 = value(10, 3)
result3 = value(7, 8)
# 這三題的答案都是 "ERROR"，前面加上說明文字，才分得出是哪一種情況答對
result4 = ("數量為 0", value(5, 0))
result5 = ("數量為負數", value(5, -3))
result6 = ("單價為 0", value(0, 6))

# %%
pybryt.Value(result1, name="蘋果價格計算正確", success_message="通過", failure_message="value(26, 6) 應回傳 156")
pybryt.Value(result2, name="第二組乘法計算正確", success_message="通過", failure_message="value(10, 3) 應回傳 30")
pybryt.Value(result3, name="第三組乘法計算正確", success_message="通過", failure_message="value(7, 8) 應回傳 56")
pybryt.Value(result4, name="正確處理數量為零", success_message="通過", failure_message='value(5, 0) 應回傳 "ERROR" 而非 0')
pybryt.Value(result5, name="正確處理負數情況", success_message="通過", failure_message='value(5, -3) 應回傳 "ERROR" 而非負數')
pybryt.Value(result6, name="正確處理單價為零", success_message="通過", failure_message='value(0, 6) 應回傳 "ERROR" 而非 0')
