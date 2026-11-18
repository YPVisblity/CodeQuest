# chapter-3-bonus-1-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-3-bonus-1-1 編成 references/chapter-3-bonus-1-1.0.pkl
import pybryt

def summarize_log(filename):
    try:
        with open(filename, encoding="utf-8") as f:
            lines = f.readlines()
    except FileNotFoundError:
        return "Error:找不到檔案"

    count = 0
    total = 0
    best = None
    best_score = None
    bad_lines = 0
    for line in lines:
        line = line.strip()
        if line == "":
            continue
        try:
            name, score = line.split(",")
            score = int(score)
        except ValueError:
            bad_lines += 1
            continue
        count += 1
        total += score
        if best_score is None or score > best_score:
            best = name.strip()
            best_score = score
    return {"count": count, "total": total, "best": best, "bad_lines": bad_lines}

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    base = Path(folder)
    missing_file = ("檔案不存在", summarize_log(str(base / "missing.txt")))
    (base / "mixed.txt").write_text("ARIA,85\nNOVA, 92\n\nBOLT,abc\nECHO\nZED,70\n", encoding="utf-8")
    mixed_log = ("有空白行和壞資料", summarize_log(str(base / "mixed.txt")))
    (base / "tie.txt").write_text("  KAI , 60  \nLUNA,60\nMAX,-5\nREX,1,2\nIVY,3.5\n", encoding="utf-8")
    tie_and_bad = ("同分、前後空白和壞資料", summarize_log(str(base / "tie.txt")))
    (base / "negative.txt").write_text("A,-10\nB,-3\nC,-7\n", encoding="utf-8")
    all_negative = ("全部是負分", summarize_log(str(base / "negative.txt")))
    (base / "invalid.txt").write_text("\n   \nX,\nY,abc\n", encoding="utf-8")
    no_valid = ("沒有有效資料", summarize_log(str(base / "invalid.txt")))

# %%
pybryt.Value(missing_file, name="正確處理找不到檔案的情況", success_message="通過", failure_message="「檔案不存在」的結果不正確")
pybryt.Value(mixed_log, name="正確略過空白行並統計有效資料與壞資料", success_message="通過", failure_message="「有空白行和壞資料」的結果不正確")
pybryt.Value(tie_and_bad, name="正確處理前後空白、同分與多種壞資料", success_message="通過", failure_message="「同分、前後空白和壞資料」的結果不正確")
pybryt.Value(all_negative, name="全部為負分時仍能找出最高分", success_message="通過", failure_message="「全部是負分」的結果不正確")
pybryt.Value(no_valid, name="沒有有效資料時正確回傳 best 為 None", success_message="通過", failure_message="「沒有有效資料」的結果不正確")
