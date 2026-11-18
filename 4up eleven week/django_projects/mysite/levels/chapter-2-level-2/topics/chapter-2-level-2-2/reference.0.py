# chapter-2-level-2-2 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-2-level-2-2 編成 references/chapter-2-level-2-2.0.pkl
import pybryt

def read_score(filename):
    try:
        with open(filename) as f:
            content = f.read().strip()
        return int(content)
    except FileNotFoundError:
        return 'Error:找不到檔案'
    except ValueError:
        return 'Error:格式錯誤'
import os

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as folder:
    base = Path(folder)
    missing_file = ("檔案不存在", read_score(str(base / "missing.txt")))
    (base / "bad.txt").write_text("abc", encoding="utf-8")
    invalid_content = ("內容不是數字", read_score(str(base / "bad.txt")))
    (base / "good1.txt").write_text("6464", encoding="utf-8")
    valid_file1 = ("內容是 6464", read_score(str(base / "good1.txt")))
    (base / "good2.txt").write_text("87", encoding="utf-8")
    valid_file2 = ("內容是 87", read_score(str(base / "good2.txt")))

# %%
pybryt.Value(missing_file, name="正確捕捉 FileNotFoundError", success_message="通過", failure_message="「檔案不存在」的結果不正確")
pybryt.Value(invalid_content, name="正確捕捉 ValueError", success_message="通過", failure_message="「內容不是數字」的結果不正確")
pybryt.Value(valid_file1, name="正確讀取並轉換分數", success_message="通過", failure_message="「內容是 6464」的結果不正確")
pybryt.Value(valid_file2, name="不同檔案也能正確讀取", success_message="通過", failure_message="「內容是 87」的結果不正確")
