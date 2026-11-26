import pybryt

student_id = "student_id"      # 系統會換成每位學生的學號後三碼，例如 "123"
sno = int(student_id[-3:])

def f(x, y):
    return x * y + sno

# %%
# 測試呼叫：檢查點寫成 (說明, 結果)，才不會和其他相同的值混在一起
sno_check = ("sno", sno)
r1 = ("f(3, 4)", f(3, 4))
r2 = ("f(10, 5)", f(10, 5))
r3 = ("f(0, 7)", f(0, 7))

# %%
# 檢查點：每位學生一份參考答案，所以提示可以直接寫出這位學生的正確答案
pybryt.Value(sno_check, name="sno 是你的學號後三碼", success_message="通過",
             failure_message=f'sno 應該是你的學號後三碼：sno = int("{student_id}")')
pybryt.Value(r1, name="f(3, 4)", success_message="通過",
             failure_message=f"f(3, 4) 應回傳 3×4+{sno} = {3 * 4 + sno}")
pybryt.Value(r2, name="f(10, 5)", success_message="通過",
             failure_message=f"f(10, 5) 應回傳 10×5+{sno} = {10 * 5 + sno}")
pybryt.Value(r3, name="f(0, 7)", success_message="通過",
             failure_message=f"f(0, 7) 應回傳 0×7+{sno} = {sno}")
