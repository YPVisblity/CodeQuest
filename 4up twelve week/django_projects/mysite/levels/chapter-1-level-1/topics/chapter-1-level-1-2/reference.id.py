# chapter-1-level-1-2 學號後三碼模式參考答案：每個學號後三碼各編一份 references/chapter-1-level-1-2/<後三碼>.pkl
# 系統會把下面的 student_id = "student_id" 換成學號後三碼，例如 student_id = "023"
# 用 python build_references.py chapter-1-level-1-2 預先編好 001～060；其他後三碼在學生第一次提交時自動編
# 有這個檔時，這一題不再使用 reference.0.py / reference.1.py；刪掉這個檔就回到單雙數 A/B 卷
import pybryt

# %%
student_id = "student_id"
sno = int(student_id[-3:])

def introduce(name, age, weight):
    return f"我叫{name}，學號後三碼{sno}，今年{age}歲，體重{weight}公斤"

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
sno_check = ("你的 sno", sno)
case1 = ("小華 10 歲", introduce("小華", 10, 32.5))
case2 = ("阿明 25 歲", introduce("阿明", 25, 68.0))
case3 = ("小美 8 歲", introduce("小美", 8, 24.3))

# %%
# 每份參考答案只給一個學號後三碼用，所以提示可以直接寫出這位學生的正確答案
pybryt.Value(sno_check, name="sno 是你的學號後三碼", success_message="通過",
             failure_message=f'sno 應該是你的學號後三碼：請寫 sno = int("{student_id}")')
pybryt.Value(case1, name="型別轉換與字串組合正確", success_message="通過",
             failure_message=f"introduce(\"小華\", 10, 32.5) 應回傳「{case1[1]}」")
pybryt.Value(case2, name="不同數值測試正確", success_message="通過",
             failure_message=f"introduce(\"阿明\", 25, 68.0) 應回傳「{case2[1]}」")
pybryt.Value(case3, name="邊界數值測試正確", success_message="通過",
             failure_message=f"introduce(\"小美\", 8, 24.3) 應回傳「{case3[1]}」")
