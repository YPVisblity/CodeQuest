"""學號後三碼模式：每個學號後三碼各編一份 PyBryt 參考檔（.pkl）。

做法跟「學號模式」一樣：老師的參考答案裡寫一行

    student_id = "student_id"

系統替每個學號後三碼把它換成例如 student_id = "023"，再各自編譯成 023.pkl。
老師的程式再自己取用，例如 sno = int(student_id[-3:])。

- 關卡題目：levels/.../<題目>/reference.id.py → references/<題目>/<後三碼>.pkl
- 群組作業：上傳的參考 Notebook → assignment_uploads/sno/<作業編號>/<後三碼>.pkl
預先編好的範圍（預設 001～060）以外的學生，第一次批改時才編譯，編好後存起來給之後用。
"""
import copy
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import nbformat

PLACEHOLDER_TEXT = 'student_id = "student_id"'
PLACEHOLDER_RE = re.compile(r"""\bstudent_id\s*=\s*(["'])student_id\1""")
DEFAULT_ID_RANGE = "1-60"
COMMAND = "compile_sno_references"
COMPILE_TIMEOUT_SECONDS = 120   # 子程序的基本時限；每多編一份再加幾秒


def id3n_label(id3n):
    """學號後三碼的 3 位數字串：23 → "023"。"""
    return f"{int(id3n) % 1000:03d}"


def has_placeholder(source):
    return bool(PLACEHOLDER_RE.search(source or ""))


def apply_student_id(source, id3n):
    """把 student_id = "student_id" 換成這位學生的學號後三碼，例如 student_id = "023"。"""
    return PLACEHOLDER_RE.sub(f'student_id = "{id3n_label(id3n)}"', source or "")


def notebook_has_placeholder(notebook):
    return any(cell.cell_type == "code" and has_placeholder(cell.source) for cell in notebook.cells)


def notebook_for_id(notebook, id3n):
    notebook = copy.deepcopy(notebook)
    for cell in notebook.cells:
        if cell.cell_type == "code":
            cell.source = apply_student_id(cell.source, id3n)
    return notebook


def parse_id_range(text):
    """"1-60"、"1-60,75"、"5" → 排序好的學號後三碼清單（0～999）；格式不對時丟出 ValueError。"""
    ids = set()
    for part in (text or "").replace("，", ",").replace("～", "-").replace("~", "-").split(","):
        part = part.strip()
        if not part:
            continue
        match = re.fullmatch(r"(\d{1,3})\s*-\s*(\d{1,3})", part)
        if match:
            start, end = int(match.group(1)), int(match.group(2))
            if start > end:
                raise ValueError(f"「{part}」的起點比終點大")
            ids.update(range(start, end + 1))
        elif part.isdigit() and len(part) <= 3:
            ids.add(int(part))
        else:
            raise ValueError(f"看不懂「{part}」，請寫成 1-60 或 1-60,75 這種格式（數字 0～999）")
    return sorted(ids)


def reference_path(out_dir, id3n):
    return Path(out_dir) / f"{id3n_label(id3n)}.pkl"


def load_source_notebook(source_path):
    """reference.id.py（用 "# %%" 分格）或 .ipynb → Notebook。"""
    path = Path(source_path)
    if path.suffix.lower() == ".py":
        from .py2ipynb import build_notebook, decode_source
        return build_notebook([(path.name, decode_source(path.read_bytes()))])
    return nbformat.read(str(path), as_version=4)


def compile_for_id(notebook, id3n, name):
    """在目前的行程裡，用這個學號後三碼編出一份參考答案（會執行老師的程式）。"""
    import pybryt

    reference = pybryt.ReferenceImplementation.compile(notebook_for_id(notebook, id3n), name=f"{name}.{id3n_label(id3n)}")
    if isinstance(reference, list):
        raise ValueError(f"產生了 {len(reference)} 個參考答案，一題只能有一個")
    if not isinstance(reference, pybryt.ReferenceImplementation) or not reference.annotations:
        raise ValueError("參考答案裡沒有任何 pybryt.Value 等檢查點")
    return reference


def dump_atomic(reference, path):
    """先寫暫存檔再改名：兩位同後三碼的學生同時第一次批改時，也不會讀到寫一半的檔案。"""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    os.close(fd)
    try:
        reference.dump(temporary)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def compile_ids(source_path, out_dir, ids, name):
    """在目前的行程裡替每個學號後三碼各編一份（build_references.py 和子程序用）。"""
    notebook = load_source_notebook(source_path)
    for id3n in ids:
        dump_atomic(compile_for_id(notebook, id3n, name), reference_path(out_dir, id3n))


def compile_ids_in_subprocess(source_path, out_dir, ids, name, cwd):
    """在子程序裡編譯（網站用）：老師的程式卡住或出錯時，不會拖垮網站。失敗時丟出 ValueError。"""
    from django.conf import settings

    ids = list(ids)
    timeout = COMPILE_TIMEOUT_SECONDS + 5 * len(ids)
    try:
        result = subprocess.run(
            [sys.executable, str(Path(settings.BASE_DIR) / "manage.py"), COMMAND,
             str(source_path), str(out_dir), ",".join(str(id3n) for id3n in ids), name],
            cwd=str(cwd), capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError(f"參考答案編譯超過 {timeout} 秒，請檢查是否有無窮迴圈或在等待 input()。") from exc
    missing = [id3n_label(id3n) for id3n in ids if not reference_path(out_dir, id3n).exists()]
    if result.returncode or missing:
        lines = (result.stderr or result.stdout).strip().splitlines()
        detail = lines[-1][:500] if lines else "沒有產生參考檔。"
        raise ValueError("參考答案編譯失敗：" + detail)
