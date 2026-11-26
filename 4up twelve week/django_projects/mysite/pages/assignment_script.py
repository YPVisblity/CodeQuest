"""
群組作業的「test.py 自行判分」模式。

作業沒有 PyBryt 參考檔、只有 test.py 時使用。系統不會先執行學生的程式，而是：
    1. 把學生的程式存成 <工作資料夾>/<學號>.py
    2. 在一個全新的 Python kernel 裡執行 test.py（可用 "# %%" 分成多格）
    3. test.py 自己決定怎麼執行學生的程式（例如用 subprocess 跑一次或多次）、怎麼檢查結果，
       最後把每個評分項目放進 CQ_RESULTS

test.py 可以直接使用這些變數：
    CQ_STUDENT_ID   學號（上傳的檔名開頭像學號時用檔名，否則用帳號）
    CQ_STUDENT_ID3N 學號後三碼的整數（CBF114023 → 23），出個人化測資用；學號結尾不是 3 位數字時用 CQ_USER_ID 除以 1000 的餘數
    CQ_USER_ID      學生在網站資料庫的編號
    CQ_STUDENT_PY   學生程式的完整路徑
    CQ_WORK_DIR     這次批改專用的暫存資料夾（批改完會刪除），也是執行時的工作目錄
    CQ_CACHE_DIR    這份作業所有學生共用、不會刪除的資料夾（例如放網頁快取）
    CQ_RESULTS      空的 list，請放入各評分項目：
                    {"name": 項目名稱, "passed": True/False, "message": 說明, "score": 得分, "full": 配分}
                    score / full 可省略（只判斷通過與否）
    CQ_INVALID      （選用）設成一段文字表示這次批改無效，例如連不上對方網站；結果會標成未完成
"""
import json
import os
import re
import tempfile
from pathlib import Path

import nbformat
from nbconvert.preprocessors import ExecutePreprocessor

from .py2ipynb import source_to_cells

TEST_SCRIPT_CELL_TIMEOUT_SECONDS = 1200   # test.py 每一格的執行上限；裡面可能會執行學生程式好幾次
LOG_LIMIT = 100_000                        # 詳細紀錄最多保留的字數

STUDENT_ID_RE = re.compile(r"[A-Za-z]+\d+")
ID3N_RE = re.compile(r"(\d{3})$")
SOURCE_NAME_KEY = "codequest_source_name"  # 記在 Notebook metadata 裡的原始上傳檔名


def detect_student_id(filename, fallback):
    """檔名開頭像學號（英文字母加數字，例如 CBF114023.py）就用它，否則用 fallback。"""
    match = STUDENT_ID_RE.match(Path(filename or "").stem)
    return match.group(0) if match else fallback


def student_id3n(student_id, fallback):
    """學號後三碼的整數（CBF114023 → 23）；結尾不是 3 位數字（例如 teacher、kiotime）時回傳 fallback。"""
    match = ID3N_RE.search(student_id or "")
    return int(match.group(1)) if match else fallback


def student_source(notebook):
    """把 Notebook 的程式碼儲存格接回一份 .py；IPython 專用的 % 和 ! 指令在一般 Python 不能執行，改成註解。"""
    cells = []
    for cell in notebook.cells:
        if cell.cell_type != "code":
            continue
        lines = [
            "# " + line if line.lstrip().startswith(("%", "!")) else line
            for line in cell.source.splitlines()
        ]
        cells.append("\n".join(lines))
    return "\n\n".join(cells).rstrip("\n") + "\n"


def _cell_text(cell):
    parts = []
    for output in cell.get("outputs", []):
        if output.output_type == "stream":
            parts.append(output.text)
        elif output.output_type == "error":
            parts.append(f"{output.ename}: {output.evalue}\n")
        elif "text/plain" in output.get("data", {}):
            parts.append(output.data["text/plain"] + "\n")
    return "".join(parts)


def _normalize(raw, errors, log, student_id):
    feedback, score, full, scored = [], 0.0, 0.0, True
    for item in raw.get("results") or []:
        if not isinstance(item, dict):
            continue
        entry = {
            "name": str(item.get("name") or "檢查點"),
            "passed": None if item.get("passed") is None else bool(item.get("passed")),
            "message": str(item.get("message") or ""),
        }
        if isinstance(item.get("score"), (int, float)) and isinstance(item.get("full"), (int, float)):
            entry["score"], entry["full"] = item["score"], item["full"]
            score, full = score + item["score"], full + item["full"]
        else:
            scored = False
        feedback.append(entry)

    invalid = raw.get("invalid")
    messages = []
    if invalid:
        messages.append(f"本次批改無效，請稍後重新批改：{invalid}")
    if not feedback:
        messages.append("test.py 沒有回報任何評分項目（CQ_RESULTS 是空的）。")
    elif scored:
        messages.append(f"總分 {score:g} / {full:g}")
    if errors:
        messages.append("test.py 執行時發生錯誤：\n" + "\n".join(errors[:5]))

    result = {
        "filename": f"{student_id}.py",
        "level": "test.py",
        "passed": None if (invalid or not feedback) else all(item["passed"] is True for item in feedback),
        "steps": None,
        "messages": "\n".join(messages),
        "feedback": feedback,
        "log": log[:LOG_LIMIT],
    }
    if feedback and scored:
        result["score"], result["full"] = round(score, 2), round(full, 2)
    return result


def run_test_script(notebook_path, test_code, student_id, user_id, cache_dir,
                    timeout=TEST_SCRIPT_CELL_TIMEOUT_SECONDS):
    """執行 test.py 批改一份學生作業，回傳和 PyBryt 批改相同格式的結果（另外多了 score、full、log）。"""
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    os.environ.setdefault("PYTHONUTF8", "1")
    notebook = nbformat.read(str(notebook_path), as_version=4)
    student_id = detect_student_id(notebook.metadata.get(SOURCE_NAME_KEY), student_id)
    file_stem = re.sub(r"[^\w.-]", "_", student_id) or "student"
    cache_dir = Path(cache_dir)
    cache_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="cq_grade_", ignore_cleanup_errors=True) as folder:
        work_dir = Path(folder)
        student_py = work_dir / f"{file_stem}.py"
        student_py.write_text(student_source(notebook), encoding="utf-8")
        result_path = work_dir / "_cq_result.json"

        prelude = "\n".join([
            f"CQ_STUDENT_ID = {student_id!r}",
            f"CQ_STUDENT_ID3N = {student_id3n(student_id, user_id % 1000)!r}",
            f"CQ_USER_ID = {user_id!r}",
            f"CQ_STUDENT_PY = {str(student_py)!r}",
            f"CQ_WORK_DIR = {str(work_dir)!r}",
            f"CQ_CACHE_DIR = {str(cache_dir)!r}",
            "CQ_RESULTS = []",
        ])
        collector = "\n".join([
            "import json as _cq_json",
            f"with open({str(result_path)!r}, 'w', encoding='utf-8') as _cq_file:",
            "    _cq_json.dump({'results': CQ_RESULTS, 'invalid': globals().get('CQ_INVALID')},",
            "                  _cq_file, ensure_ascii=False, default=str)",
        ])
        test_cells = source_to_cells(test_code)
        runner = nbformat.v4.new_notebook(cells=[
            nbformat.v4.new_code_cell(prelude), *test_cells, nbformat.v4.new_code_cell(collector),
        ])
        ExecutePreprocessor(timeout=timeout, kernel_name="python3", allow_errors=True).preprocess(
            runner, {"metadata": {"path": str(work_dir)}}
        )

        executed = runner.cells[1:-1]
        errors = [
            f"{output.ename}: {output.evalue}"
            for cell in executed for output in cell.get("outputs", []) if output.output_type == "error"
        ]
        log = "".join(_cell_text(cell) for cell in executed)
        try:
            raw = json.loads(result_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            raw = {"results": [], "invalid": "test.py 沒有執行到最後（可能是 kernel 中斷或 CQ_RESULTS 被改成不能儲存的內容）"}
    return _normalize(raw, errors, log, student_id)
