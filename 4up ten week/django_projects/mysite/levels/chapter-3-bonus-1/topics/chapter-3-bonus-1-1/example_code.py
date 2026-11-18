# 範例：建立一份任務日誌檔，並示範逐行讀取（已完成，供參考）
import os
import tempfile

sample_log_path = os.path.join(tempfile.mkdtemp(prefix="mission_log_"), "mission_log.txt")
with open(sample_log_path, "w", encoding="utf-8") as f:
    f.write("ARIA,85\nNOVA, 92\n\nBOLT,abc\nECHO\nZED,70\n")

# 逐行讀取：每一行結尾都帶著換行字元，記得先 strip()
with open(sample_log_path, encoding="utf-8") as f:
    for line_no, line in enumerate(f, 1):
        print(line_no, repr(line.strip()))

# 小提示：切開後數量不對、或轉不成整數時，Python 都會丟出 ValueError
try:
    name, score = "ECHO".split(",")
except ValueError as e:
    print("拆解失敗：", e)
