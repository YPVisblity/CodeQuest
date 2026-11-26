import json
import re
from pathlib import Path

# 一題可以有好幾組測資：reference.0.py、reference.1.py ...，批改時用「學號後三碼 % 組數」決定用哪一組。
# 每個檔案是完整的參考答案（參考解 + 測試呼叫 + pybryt.Value 檢查點），用 "# %%" 分格，
# 其中標成 "# %% tests" 的那一格是測試呼叫，批改時會接在學生的程式後面。
#
# 題目資料夾裡有 reference.id.py 時，這一題改成「學號後三碼模式」：參考答案裡的 student_id = "student_id"
# 會換成每位學生的學號後三碼，各編一份 references/<題目>/<後三碼>.pkl（見 pages/sno_reference.py）；
# 這時 reference.N.py 和 description.N.md 等單雙數 A/B 卷的檔案都不會用到。
VARIANT_FILE = re.compile(r"^reference\.(\d+)\.py$")
ID_REFERENCE_FILE = "reference.id.py"
CELL_MARK = re.compile(r"^#[ \t]?%%(.*)$", re.MULTILINE)


def split_reference(source):
    """把 reference.*.py 拆成 (參考解, 測試呼叫)：測試呼叫是 "# %% tests" 那一格（沒有時是 None），其餘各格合起來是參考解。"""
    parts = CELL_MARK.split(source.replace("\r\n", "\n"))
    solution, tests = [parts[0]], None
    for mark, body in zip(parts[1::2], parts[2::2]):
        if mark.strip().lower() == "tests":
            tests = body.strip("\n") + "\n"
        else:
            solution.append(body)
    return "\n".join(part.strip("\n") for part in solution if part.strip()) + "\n", tests


def tests_from_reference(source):
    """取出 reference.N.py 裡 "# %% tests" 那一格的內容，沒有這一格回傳 None。"""
    return split_reference(source)[1]


def load_sno_reference(topic_dir):
    """學號後三碼模式：回傳 (reference.id.py 的路徑, 它的測試呼叫)；沒有這個檔（或檔案有問題）回傳 (None, None)。"""
    path = Path(topic_dir) / ID_REFERENCE_FILE
    if not path.exists():
        return None, None
    tests = tests_from_reference(path.read_text(encoding="utf-8-sig"))
    if tests is None:
        print(f'警告：{path} 缺少 "# %% tests" 那一格，這一題先不使用學號後三碼模式。')
        return None, None
    # 用絕對路徑：當場編譯時子程序的工作目錄是題目資料夾，相對路徑會找不到
    return str(path.resolve()), tests


def variant_reference_files(topic_dir):
    """回傳 [reference.0.py, reference.1.py, ...]（依編號排序）；編號必須從 0 連續，否則視為設定錯誤。"""
    files = {}
    for path in Path(topic_dir).iterdir():
        match = VARIANT_FILE.match(path.name)
        if match:
            files[int(match.group(1))] = path
    if sorted(files) != list(range(len(files))):
        raise ValueError(f"{topic_dir} 的 reference.N.py 編號要從 0 開始連續，目前有：{sorted(files)}")
    return [files[index] for index in range(len(files))]


def load_test_variants(topic_dir):
    """讀出每一組的測試呼叫；這一題沒有分組（或檔案有問題）時回傳空串列，改用原本的 test.py。"""
    try:
        variants = []
        for path in variant_reference_files(topic_dir):
            tests = tests_from_reference(path.read_text(encoding="utf-8-sig"))
            if tests is None:
                raise ValueError(f'{path} 缺少 "# %% tests" 那一格')
            variants.append(tests)
        return variants
    except ValueError as error:
        print(f"警告：{error}，這一題先不使用分組測資。")
        return []


# 第 N 組專用的題目文字；沒有這個檔的欄位，第 N 組沿用共用的 description.md / starter.py / example_code.py
TEXT_VARIANT_FILES = {
    "description": "description.{}.md",
    "starter_code": "starter.{}.py",
    "example_code": "example_code.{}.py",
}


def load_text_variants(topic_dir, count):
    """回傳 [第 0 組要換掉的欄位, 第 1 組要換掉的欄位, ...]，每一項是 {欄位: 內容}，沒有專用檔案時是空的。"""
    variants = []
    for index in range(count):
        overrides = {}
        for field, pattern in TEXT_VARIANT_FILES.items():
            path = Path(topic_dir) / pattern.format(index)
            if path.exists():
                overrides[field] = path.read_text(encoding="utf-8")
        variants.append(overrides)
    return variants


def topic_for_variant(topic, index):
    """回傳第 index 組學生看到的題目：換上那一組的說明、起始程式和範例程式。"""
    variants = topic.get("text_variants") or []
    if 0 <= index < len(variants) and variants[index]:
        return {**topic, **variants[index]}
    return topic


def load_levels(base_dir="levels"):
    """
    動態讀取 levels/ 資料夾下的所有關卡與題目，
    並組裝回原本的 LEVELS 串列結構。
    """
    levels_path = Path(base_dir)
    if not levels_path.exists():
        print(f"警告：找不到 {base_dir} 資料夾！")
        return []

    levels = []

    for lvl_dir in sorted(
        levels_path.iterdir(),
        key=lambda p: (p.name.startswith("bonus-"), p.name),
    ):
        if not lvl_dir.is_dir():
            continue

        level_json_file = lvl_dir / "level.json"
        if not level_json_file.exists():
            continue

        with open(level_json_file, "r", encoding="utf-8") as f:
            lvl_data = json.load(f)

        topics_dir = lvl_dir / "topics"
        lvl_data["topics"] = []

        if topics_dir.exists() and topics_dir.is_dir():
            for topic_dir in sorted(
                topics_dir.iterdir(),
                key=lambda p: int(p.name.split('-')[-1])
            ):
                if not topic_dir.is_dir():
                    continue

                info_file = topic_dir / "info.json"
                if not info_file.exists():
                    continue

                with open(info_file, "r", encoding="utf-8") as f:
                    topic_info = json.load(f)

                desc_file = topic_dir / "description.md"
                starter_file = topic_dir / "starter.py"
                test_file = topic_dir / "test.py"
                example_file = topic_dir / "example_code.py"

                topic_info["description"] = desc_file.read_text(encoding="utf-8") if desc_file.exists() else ""
                topic_info["starter_code"] = starter_file.read_text(encoding="utf-8") if starter_file.exists() else ""
                topic_info["test_code"] = test_file.read_text(encoding="utf-8") if test_file.exists() else ""
                topic_info["example_code"] = example_file.read_text(encoding="utf-8") if example_file.exists() else ""
                topic_info["test_variants"] = load_test_variants(topic_dir)
                topic_info["text_variants"] = load_text_variants(topic_dir, len(topic_info["test_variants"]))
                topic_info["sno_reference"], topic_info["sno_tests"] = load_sno_reference(topic_dir)

                lvl_data["topics"].append(topic_info)

        levels.append(lvl_data)

    return levels

def get_levels_by_id():
    """呼叫 load_levels() 並轉換為以 level_id 為 Key 的字典"""
    levels = load_levels()
    return {level["id"]: level for level in levels if "id" in level}


if __name__ == "__main__":

    loaded_levels = load_levels()
    print(f"成功載入 {len(loaded_levels)} 個關卡！")

    if loaded_levels and loaded_levels[0].get("topics"):
        first_topic = loaded_levels[0]["topics"][0]
        print(f"第一題標題: {first_topic['title']}")
        print(f"第一題測試碼:\n{first_topic['test_code']}")