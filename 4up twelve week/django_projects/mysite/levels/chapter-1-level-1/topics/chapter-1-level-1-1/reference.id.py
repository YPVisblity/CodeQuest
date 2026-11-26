# chapter-1-level-1-1 學號後三碼模式參考答案：每個學號後三碼各編一份 references/chapter-1-level-1-1/<後三碼>.pkl
# 系統會把下面的 student_id = "student_id" 換成學號後三碼，例如 student_id = "023"
# 用 python build_references.py chapter-1-level-1-1 預先編好 001～060；其他後三碼在學生第一次提交時自動編
# 有這個檔時，這一題不再使用 reference.0.py / reference.1.py；刪掉這個檔就回到單雙數 A/B 卷
import pybryt

# %%
student_id = "student_id"
sno = int(student_id[-3:])      # 運費 = 學號後三碼

def value(x, y):
    if x <= 0 or y <= 0:
        return "ERROR"
    return x * y + sno

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
sno_check = ("你的 sno", sno)
result1 = value(26, 6)
result2 = value(10, 3)
result3 = value(7, 8)
result4 = ("數量為 0", value(5, 0))
result5 = ("數量為負數", value(5, -3))
result6 = ("單價為 0", value(0, 6))

# %%
# 每份參考答案只給一個學號後三碼用，所以提示可以直接寫出這位學生的正確答案
pybryt.Value(sno_check, name="sno 是你的學號後三碼", success_message="通過",
             failure_message=f'sno 應該是你的學號後三碼：請寫 sno = int("{student_id}")')
pybryt.Value(result1, name="蘋果價格計算正確", success_message="通過",
             failure_message=f"value(26, 6) 應回傳 26×6+{sno} = {26 * 6 + sno}")
pybryt.Value(result2, name="第二組計算正確", success_message="通過",
             failure_message=f"value(10, 3) 應回傳 10×3+{sno} = {10 * 3 + sno}")
pybryt.Value(result3, name="第三組計算正確", success_message="通過",
             failure_message=f"value(7, 8) 應回傳 7×8+{sno} = {7 * 8 + sno}")
pybryt.Value(result4, name="正確處理數量為零", success_message="通過", failure_message='value(5, 0) 應回傳 "ERROR"')
pybryt.Value(result5, name="正確處理負數情況", success_message="通過", failure_message='value(5, -3) 應回傳 "ERROR"')
pybryt.Value(result6, name="正確處理單價為零", success_message="通過", failure_message='value(0, 6) 應回傳 "ERROR"')
