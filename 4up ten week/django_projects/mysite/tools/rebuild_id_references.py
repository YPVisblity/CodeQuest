"""Rebuild ID-aware references from saved teacher solutions and topic tests.

Run from mysite:
    python tools/rebuild_id_references.py                  # 全部重建
    python tools/rebuild_id_references.py --topic TOPIC    # 只重建一題
    python tools/rebuild_id_references.py --dry-run        # 只檢查能不能建出來，不寫入任何檔案

題目清單直接從 teacher/*.ipynb 找：這個工具產生的教師 Notebook 固定是 4 個 cell
（說明、參考解、測試、build_reference(...)），第 4 個 cell 裡的題目 id 就是對應的題目，
所以不需要另外維護一份清單檔。
"""
from pathlib import Path
import argparse, json, re, sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import nbformat
from pages.id_reference import build_reference

TOPIC_IN_NOTEBOOK = re.compile(r"build_reference\(\s*['\"]([\w-]+)['\"]")


def find_teacher_notebooks():
    """回傳 {題目 id: 教師 Notebook 路徑}。"""
    found = {}
    for notebook_path in sorted((ROOT/'teacher').glob('*.ipynb')):
        nb = nbformat.read(notebook_path, as_version=4)
        if len(nb.cells) != 4:
            continue
        match = TOPIC_IN_NOTEBOOK.search(nb.cells[3].source)
        if not match:
            continue
        topic = match.group(1)
        if topic in found:
            raise ValueError(f'{topic} 有兩份教師 Notebook：{found[topic].name}、{notebook_path.name}')
        found[topic] = notebook_path
    return found


def find_test_file(topic):
    """題目資料夾通常和題目 id 同名；不同名時改用 info.json 裡的 id 找。"""
    matches = list((ROOT/'levels').glob(f'*/topics/{topic}/test.py'))
    if not matches:
        for info in (ROOT/'levels').glob('*/topics/*/info.json'):
            if json.loads(info.read_text(encoding='utf-8-sig')).get('id') == topic:
                matches.append(info.with_name('test.py'))
    if len(matches) != 1 or not matches[0].exists():
        raise ValueError(f'找不到 {topic} 唯一對應的 test.py（找到 {len(matches)} 個）')
    return matches[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--topic')
    parser.add_argument('--dry-run', action='store_true', help='只檢查，不寫入 references/ 和教師 Notebook')
    args = parser.parse_args()
    notebooks = find_teacher_notebooks()
    if args.topic and args.topic not in notebooks:
        parser.error(f'Unknown topic: {args.topic}')
    failed = []
    for topic, notebook_path in notebooks.items():
        if args.topic and topic != args.topic:
            continue
        try:
            nb = nbformat.read(notebook_path, as_version=4)
            solution = nb.cells[1].source
            tests = find_test_file(topic).read_text(encoding='utf-8-sig')
            reference = build_reference(topic, solution, tests)
            if not args.dry_run:
                target = ROOT/'references'/f'{topic}.pkl'
                temporary = target.with_suffix('.pkl.pending')
                reference.dump(str(temporary))
                temporary.replace(target)
                nb.cells[2].source = 'std_id3n = 0\n'+tests
                nb.cells[3].source = f"from pages.id_reference import build_reference\nreference = build_reference({topic!r}, {solution!r}, {tests!r})\n"
                nbformat.write(nb, notebook_path)
            print(f'{topic}: {len(reference.annotations)} checkpoints')
        except Exception as error:
            failed.append(topic)
            print(f'ERR {topic}: {type(error).__name__}: {error}')
    if failed:
        print(f'\n{len(failed)} 題失敗：' + '、'.join(failed))
        return 1
    return 0

if __name__ == '__main__':
    sys.exit(main())
