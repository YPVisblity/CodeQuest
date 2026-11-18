"""
產生「ETtoday 新聞擷取作業」的評分 notebook。

用法：
    python make_grading_notebook.py 學生.py [學生2.py ...] [--news 繳交的新聞資料夾] [--execute]
    python make_grading_notebook.py 資料夾            # 資料夾內所有 .py 各產生一份
    python make_grading_notebook.py --test-py test.py # 產生給 CodeQuest 網站群組作業用的 test.py（評分規則相同）

產生的 notebook：
    1. 學生程式碼（原封不動，以 %%writefile 存成 學號.py）
    2. 在獨立資料夾重新執行學生程式（一般執行 + 模擬第 3 篇連線失敗）
    3. 以參考答案規則，對同一份列表頁 HTML 產生標準答案
    4. 五個評分項目的檢查點，各自列出 ✔/✘ 與建議得分
    5. 附：繳交的 txt 檔檢查、總結

--execute：產生後直接執行（會實際連線 ETtoday，每位學生約 1～3 分鐘），
           並把各學生的分數彙整到 grading_summary.csv。
           若評分端被 ETtoday 暫時封鎖，會標示無效並停止後續學生的評分。
--cache-dir：共用網頁快取資料夾；一次評多位學生時建議指定同一個，減少對 ETtoday 的請求。
--test-py：不產生 notebook，改成輸出一份 test.py。在 CodeQuest 網站建立群組作業時只上傳這份 test.py
           （不上傳參考答案），網站批改每位學生時就會執行它；評分程式碼和 notebook 完全相同，
           只有設定改成由網站提供（學號、學生程式路徑、暫存資料夾、全班共用的快取資料夾）。

AI 使用說明：本檔案由 AI（Claude）協助撰寫。
"""
import argparse
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

import nbformat
from nbformat.v4 import new_code_cell, new_markdown_cell, new_notebook


# ======================================================================
# notebook 各儲存格的範本（__XXX__ 會被替換）
# ======================================================================

MD_HEADER = r'''
# 評分：__SID__　ETtoday 新聞擷取作業

- 學生程式：`__PY_ORIG__`
- 繳交的新聞資料夾：`__NEWS_DIR__`
- 產生時間：__NOW__

**使用方式**：直接 Run All（會實際連線 ETtoday，約 2～3 分鐘）。

**流程**
1. 下方「學生程式」儲存格原封不動地保存學生的 .py（以 `%%writefile` 寫成 `學號.py`）
2. 在 `_grading___SID__/` 底下的獨立資料夾重新執行學生程式，模擬助教的重新執行：
   - **一般執行**：全新資料夾，產生要比對的 txt
   - **模擬失敗**：事先建立空的 `學號_news` 資料夾（模擬助教刪除 txt 後重新執行），並讓學生程式請求的第 3 篇新聞連線失敗，測試是否印出失敗訊息並補抓下一篇
3. 評分程式會記錄學生程式實際取得的列表頁 HTML，並以**同一份 HTML** 依參考答案規則產生標準答案，因此列表更新不會影響比對
4. 五個評分項目各一格檢查點（✔ 通過 / ✘ 未通過），最後彙整建議得分；教師可在最後一格以 `MANUAL_SCORES` 調整

**注意**
- 網頁會存入共用快取（`CACHE_DIR`），多位學生共用，避免短時間大量請求被 ETtoday 暫時封鎖；列表頁 10 分鐘內共用
- ETtoday 會拒絕沒有設定瀏覽器 User-Agent 的請求，這類請求不使用快取、照實連線（與助教重新執行時的結果相同）
- 若評分端本身連不上 ETtoday，會標示「本次評分無效」，請稍後重新執行
'''

CODE_SETTINGS = r'''
from pathlib import Path

# ====== 本次評分設定 ======
STUDENT_ID = __SID_REPR__
ORIGINAL_PY = __PY_ORIG_REPR__           # 學生原始檔（僅供紀錄）
SUBMITTED_NEWS_DIR = __NEWS_DIR_REPR__   # 學生繳交（ZIP 解壓後）的新聞資料夾；None 表示不檢查

WORK_DIR = Path("_grading___SID__").resolve()   # 重新執行用的工作資料夾
STUDENT_PY = WORK_DIR / "__SID__.py"

RUN_FAULT_TEST = True            # 模擬第 3 篇新聞連線失敗，測試補抓
VERIFY_SUBMITTED_ONLINE = True   # 連線比對繳交 txt 的標題與正文
ACCEPT_FULLWIDTH_VARIANT = True  # 檔名中全形「：？」等換成 _ 或保留都算正確（作業說明範例一與規則(2)不一致）
CONTENT_RECALL_MIN = 0.90        # 正文需涵蓋參考答案正文的比例（以字數計）
CONTENT_LENGTH_RATIO_MAX = 1.5   # 正文長度不可超過參考答案的倍數（避免整頁文字都存進去）
RUN_TIMEOUT = 300                # 學生程式執行逾時（秒）

# 網頁快取（多位學生共用）：學生程式與評分程式的請求優先使用快取，大幅減少對 ETtoday 的請求，避免被暫時封鎖。
# 列表頁在 LIST_CACHE_TTL 秒內共用（同一批評分的學生看到同一份列表），新聞頁一律共用。設為 False 則全部即時連線。
USE_CACHE = True
CACHE_DIR = Path(__CACHE_DIR_REPR__)
LIST_CACHE_TTL = 600

WORK_DIR.mkdir(exist_ok=True)
'''

MD_STUDENT = r'''
## 學生程式（原封不動）

下一格會把學生程式存成 `_grading___SID__/__SID__.py`，之後以 `python __SID__.py` 的方式在獨立資料夾執行（與助教重新執行的情境相同）。
'''

MD_TOOLS = r'''
## 評分工具（參考答案規則、執行與比對函式，不需修改）
'''

CODE_TOOLS = r'''
import ast, hashlib, io, json, os, re, shutil, statistics, subprocess, sys, time, tokenize
from urllib.parse import urljoin

import pandas as pd
import requests
from bs4 import BeautifulSoup
from IPython.display import display

pd.set_option("display.max_colwidth", 60)
pd.set_option("display.max_rows", 200)

# ---------------- 參考答案規則 ----------------
LIST_URL = "https://www.ettoday.net/news/news-list.htm"
NEWS_PREFIX = "https://www.ettoday.net/news/"
NEWS_COUNT, CYCLE, TITLE_CHARS = 20, 30, 20
ARTICLE_RE = re.compile(r"https?://www\.ettoday\.net/news/\d{8}/\d+\.htm")
PRINTED_URL_RE = re.compile(r"https?://[\w.-]*ettoday\.net/news/(?:\d{8}/)?\d+(?:\.htm)?")   # 學生輸出中的新聞網址
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"),
    "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8",
}
NOISE_SELECTORS = ["script", "style", "noscript", "iframe", "div.ad_in_news", "div.et_editor"]

_session = requests.Session()
_session.headers.update(HEADERS)
_article_cache = {}
GRADER_NET_ERRORS = []      # 評分程式自己連線失敗的紀錄


def _cache_path(url):
    return CACHE_DIR / (hashlib.sha1(url.encode("utf-8")).hexdigest() + ".html")


def get_html(url, ttl=None):
    """優先讀快取（ttl 秒內有效；None 表示永久），否則連線取得並寫入快取。"""
    p = _cache_path(url)
    if USE_CACHE and p.exists() and (ttl is None or time.time() - p.stat().st_mtime <= ttl):
        return p.read_bytes()
    try:
        r = _session.get(url, timeout=10)
        r.raise_for_status()
    except requests.RequestException as e:
        GRADER_NET_ERRORS.append(f"{url}：{type(e).__name__}: {e}")
        raise
    finally:
        time.sleep(1)
    if USE_CACHE:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        p.write_bytes(r.content)
    return r.content


def probe_ettoday():
    """不經快取直接連線列表頁，確認評分端能否連上 ETtoday。"""
    try:
        r = _session.get(LIST_URL, timeout=10)
        r.raise_for_status()
        return True, ""
    except requests.RequestException as e:
        return False, f"{type(e).__name__}: {e}"
    finally:
        time.sleep(1)


def network_errors(run):
    """學生程式執行中、非模擬的連線錯誤。"""
    return [r for r in run["requests"] if "error" in r and "[評分測試]" not in r["error"]
            and re.search(r"ConnectionError|Timeout|SSLError|ProxyError|ChunkedEncodingError", r["error"])]


def norm_url(u):
    return u.strip().split("#")[0].replace("http://", "https://", 1) if u else u


def calc_start(sid):
    r = int(sid[-3:]) % CYCLE
    return r if r else CYCLE


def news_list_from_html(html_bytes):
    """由列表頁 HTML 取得 [(標題, URL)]，只含 NEWS_PREFIX 開頭，保持原順序。"""
    soup = BeautifulSoup(html_bytes.decode("utf-8", errors="replace"), "html.parser")
    block = soup.find(class_="part_list_2")
    news = []
    if block is not None:
        for h3 in block.find_all("h3"):
            a = h3.find("a", href=True)
            if a is None:
                continue
            url = urljoin(LIST_URL, a["href"].strip())
            if url.startswith(NEWS_PREFIX):
                news.append((a.get_text(strip=True), url))
    return news


def fetch_reference_list():
    return news_list_from_html(get_html(LIST_URL, ttl=LIST_CACHE_TTL))


def ref_article(url):
    """參考答案擷取單篇新聞：回傳 {"ok", "title", "paragraphs"} 或 {"ok": False, "error", "network"}。"""
    url = norm_url(url)
    if url in _article_cache:
        return _article_cache[url]
    if not url or not ARTICLE_RE.fullmatch(url):
        result = {"ok": False, "network": False, "error": "網址格式不是 www.ettoday.net/news/ 新聞"}
    else:
        try:
            soup = BeautifulSoup(get_html(url).decode("utf-8", errors="replace"), "html.parser")
            h1, story = soup.select_one("h1.title"), soup.select_one("div.story")
            if h1 is None or story is None:
                raise ValueError("找不到 h1.title 或 div.story")
            for sel in NOISE_SELECTORS:
                for t in story.select(sel):
                    t.decompose()
            for br in story.find_all("br"):
                br.replace_with("\n")
            paras = [ln.strip() for p in story.find_all("p") for ln in p.get_text().splitlines() if ln.strip()]
            title = h1.get_text(strip=True)
            if not title or not paras:
                raise ValueError("標題或正文為空")
            result = {"ok": True, "title": title, "paragraphs": paras}
        except requests.RequestException as e:
            result = {"ok": False, "network": True, "error": f"{type(e).__name__}: {e}"}
        except Exception as e:
            result = {"ok": False, "network": False, "error": f"{type(e).__name__}: {e}"}
    _article_cache[url] = result
    return result


_INVALID = re.compile(r'[\\/:*?"<>|\x00-\x1f\x7f]')
_FULLWIDTH = re.compile(r'[＼／：＊？＂＜＞｜]')


def title_part(title, fullwidth=False):
    part = _INVALID.sub("_", title[:TITLE_CHARS])
    if fullwidth:
        part = _FULLWIDTH.sub("_", part)
    part = part.strip()
    while part.endswith("."):
        part = part[:-1].rstrip()
    return part or "untitled"


def unique_name(base, used):
    name, seq = base + ".txt", 0
    while name.lower() in used:
        seq += 1
        name = f"{base}_{seq:02d}.txt"
    used.add(name.lower())
    return name


def build_expected(sid, news_list, skip_urls=()):
    """依參考答案規則產生標準答案：預定 20 篇（planned）與最後實際應寫入的 20 篇（final）。"""
    start = calc_start(sid)
    planned = news_list[start - 1 : start - 1 + NEWS_COUNT]
    final, skipped, used = [], [], set()
    for pos in range(start, len(news_list) + 1):
        if len(final) >= NEWS_COUNT:
            break
        url = news_list[pos - 1][1]
        if url in skip_urls:
            skipped.append((pos, url, "模擬失敗（評分測試）"))
            continue
        art = ref_article(url)
        if not art["ok"]:
            skipped.append((pos, url, art["error"]))
            continue
        final.append({"pos": pos, "url": url, "title": art["title"], "paragraphs": art["paragraphs"],
                      "filename": unique_name(f"{sid}_{title_part(art['title'])}", used)})
    return {"start": start, "planned": planned, "final": final, "skipped": skipped}


# ---------------- 執行學生程式 ----------------
RUNNER_CODE = r"""
import hashlib, json, os, re, runpy, sys, time
script, run_dir, fail_nth = sys.argv[1], sys.argv[2], int(sys.argv[3])
cache_dir, list_ttl = sys.argv[4], float(sys.argv[5])
import requests
import requests.sessions
import requests.structures

ARTICLE = re.compile(r"https?://www\.ettoday\.net/news/\d{8}/\d+\.htm")
_orig_request = requests.sessions.Session.request
_seen, _fail = [], set()
_log = open(os.path.join(run_dir, "_requests.jsonl"), "a", encoding="utf-8")
_snapshot = os.path.join(run_dir, "_list_snapshot.html")

def _cache_file(u):
    return os.path.join(cache_dir, hashlib.sha1(u.encode("utf-8")).hexdigest() + ".html")

def _from_cache(u):
    if not cache_dir or not os.path.exists(_cache_file(u)):
        return None
    if "news-list" in u and time.time() - os.path.getmtime(_cache_file(u)) > list_ttl:
        return None
    with open(_cache_file(u), "rb") as f:
        return f.read()

def _to_cache(u, data):
    if cache_dir:
        os.makedirs(cache_dir, exist_ok=True)
        tmp = _cache_file(u) + f".{os.getpid()}.tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, _cache_file(u))

def _cached_response(method, u, data):
    r = requests.models.Response()
    r.status_code, r.reason, r.url = 200, "OK", u
    r._content, r._content_consumed = data, True
    r.headers = requests.structures.CaseInsensitiveDict({"Content-Type": "text/html; charset=utf-8"})
    r.encoding = "utf-8"
    r.request = requests.models.Request(method=str(method).upper(), url=u).prepare()
    return r

def _request(self, method, url, *args, **kwargs):
    u = str(url)
    rec = {"t": time.time(), "method": method, "url": u}
    if ARTICLE.match(u) and u not in _seen:
        _seen.append(u)
        if fail_nth and len(_seen) == fail_nth:
            _fail.add(u)
    try:
        if u in _fail:
            raise requests.exceptions.ConnectionError("[評分測試] 模擬連線失敗")
        is_get = str(method).upper() == "GET"
        # ETtoday 會拒絕預設的 python-requests User-Agent；沒設定瀏覽器 UA 的請求不使用快取，照實連線
        hdrs = requests.structures.CaseInsensitiveDict(self.headers or {})
        hdrs.update(kwargs.get("headers") or {})
        ua = hdrs.get("User-Agent") or ""
        browser_ua = bool(ua) and "python-requests" not in ua
        data = _from_cache(u) if (is_get and browser_ua) else None
        if data is not None:
            resp = _cached_response(method, u, data)
            rec["cached"] = True
        else:
            resp = _orig_request(self, method, url, *args, **kwargs)
            if is_get and resp.status_code == 200 and "ettoday.net" in u:
                _to_cache(u, resp.content)
        rec["status"] = resp.status_code
        if "news-list" in u and not os.path.exists(_snapshot):
            with open(_snapshot, "wb") as f:
                f.write(resp.content)
        return resp
    except Exception as e:
        rec["error"] = f"{type(e).__name__}: {e}"
        raise
    finally:
        _log.write(json.dumps(rec, ensure_ascii=False) + "\n")
        _log.flush()

requests.sessions.Session.request = _request   # 記錄請求、使用快取（模擬失敗時才會讓請求失敗）
sys.argv = [script]
runpy.run_path(script, run_name="__main__")
"""
RUNNER_PY = WORK_DIR / "_runner.py"
RUNNER_PY.write_text(RUNNER_CODE, encoding="utf-8")


def find_output(run_dir):
    groups = {}
    for p in run_dir.rglob("*.txt"):
        groups.setdefault(p.parent, []).append(p)
    if not groups:
        return None, []
    want = f"{STUDENT_ID}_news".lower()
    best = max(groups, key=lambda d: (d.name.lower() == want, len(groups[d])))
    return best, sorted(groups[best])


def run_student(run_name, fail_nth=0, precreate_folder=False):
    run_dir = WORK_DIR / run_name
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True)
    script = run_dir / STUDENT_PY.name
    shutil.copy2(STUDENT_PY, script)
    if precreate_folder:
        (run_dir / f"{STUDENT_ID}_news").mkdir()
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    t0 = time.time()
    try:
        cache_arg = str(CACHE_DIR) if USE_CACHE else ""
        cp = subprocess.run([sys.executable, str(RUNNER_PY), str(script), str(run_dir), str(fail_nth),
                             cache_arg, str(LIST_CACHE_TTL)],
                            cwd=run_dir, env=env, stdin=subprocess.DEVNULL,
                            capture_output=True, timeout=RUN_TIMEOUT)
        code, out, err = cp.returncode, cp.stdout, cp.stderr
    except subprocess.TimeoutExpired as e:
        code, out, err = None, e.stdout or b"", (e.stderr or b"") + "\n[評分] 執行逾時".encode()
    log_path, snap = run_dir / "_requests.jsonl", run_dir / "_list_snapshot.html"
    reqs = ([json.loads(l) for l in log_path.read_text(encoding="utf-8").splitlines() if l.strip()]
            if log_path.exists() else [])
    out_dir, files = find_output(run_dir)
    return {
        "dir": run_dir, "exit_code": code, "elapsed": time.time() - t0,
        "stdout": out.decode("utf-8", "replace"), "stderr": err.decode("utf-8", "replace"),
        "requests": reqs,
        "news_list": news_list_from_html(snap.read_bytes()) if snap.exists() else None,
        "failed_urls": list(dict.fromkeys(r["url"] for r in reqs if "[評分測試]" in r.get("error", ""))),
        "out_dir": out_dir, "files": files,
    }


def show_run(run, label):
    n_cached = sum(1 for r in run["requests"] if r.get("cached"))
    print(f"【{label}】結束代碼：{run['exit_code']}　耗時：{run['elapsed']:.1f} 秒　"
          f"HTTP 請求：{len(run['requests'])} 次（其中 {n_cached} 次使用快取）")
    if run["out_dir"]:
        print(f"輸出資料夾：{run['out_dir'].relative_to(run['dir'])}　txt 檔數：{len(run['files'])}")
    else:
        print("輸出資料夾：（找不到任何 .txt）")
    print("-" * 25 + " 學生程式輸出 stdout " + "-" * 25)
    print(run["stdout"].rstrip()[:15000] or "（無輸出）")
    if run["stderr"].strip():
        print("-" * 25 + " 錯誤輸出 stderr " + "-" * 25)
        print(run["stderr"].rstrip()[-4000:])


# ---------------- 文字檔解析與比對 ----------------
_WS = re.compile(r"\s+")
_HTML_TAG = re.compile(r"</?(?:p|div|span|a|img|br|script|strong|figure|iframe)\b[^>]*>", re.I)


def _n(s):
    return _WS.sub("", s or "")


def parse_txt(path):
    raw = path.read_bytes()
    info = {"path": path, "name": path.name, "utf8": True}
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        info["utf8"] = False
        text = raw.decode("cp950", errors="replace")
    m_title = re.search(r"^[ \t]*標題[ \t]*[：:][ \t]*(.*?)[ \t]*$", text, re.M)
    m_url = re.search(r"^[ \t]*網址[ \t]*[：:][ \t]*(\S+)", text, re.M)
    m_content = re.search(r"^[ \t]*新聞內容[ \t]*[：:][ \t]*\n?", text, re.M)
    info["title"] = m_title.group(1) if m_title else None
    url = m_url.group(1) if m_url else None
    if url is None:                      # 沒有「網址：」欄位時，退而找檔案中的新聞網址
        m = ARTICLE_RE.search(text)
        url = m.group(0) if m else None
    info["url"] = norm_url(url)
    info["content"] = text[m_content.end():].strip() if m_content else None
    info["fields_ok"] = bool(m_title and m_url and m_content and info["title"] and info["content"])
    return info


def content_check(content, ref_paragraphs):
    s = _n(content)
    parts = [_n(p) for p in ref_paragraphs if _n(p)]
    total = sum(map(len, parts)) or 1
    recall = sum(len(p) for p in parts if p in s) / total
    ratio = len(s) / total
    html = bool(_HTML_TAG.search(content or ""))
    lines = len([l for l in (content or "").splitlines() if l.strip()])
    ok = bool(content) and recall >= CONTENT_RECALL_MIN and ratio <= CONTENT_LENGTH_RATIO_MAX and not html
    return {"recall": recall, "ratio": ratio, "html": html, "lines": lines, "ref_lines": len(parts), "ok": ok}


def assess_files(files, news_list=None, any_suffix=False):
    """逐檔比對：標題、正文（與參考答案擷取同一網址的結果比較）與檔名。"""
    pos_of = {}
    for i, (_, u) in enumerate(news_list or [], start=1):
        pos_of.setdefault(u, i)
    infos = [parse_txt(p) for p in files]
    for info in infos:
        info["pos"] = pos_of.get(info["url"])
        ref = ref_article(info["url"]) if info["url"] else {"ok": False, "network": False, "error": "檔案中找不到網址"}
        info["ref"] = ref
        if ref["ok"]:
            info["title_ok"] = (info["title"] or "").strip() == ref["title"]
            info["chk"] = content_check(info["content"], ref["paragraphs"])
            info["content_ok"] = info["chk"]["ok"]
        else:   # 參考端連線失敗 → None（無法驗證，不扣分）；其他原因 → False
            info["chk"] = None
            info["title_ok"] = info["content_ok"] = (None if ref.get("network") else False)
    infos.sort(key=lambda i: (i["pos"] is None, i["pos"] or 0, i["name"]))
    used_s, used_f = set(), set()
    for info in infos:
        title = info["ref"]["title"] if info["ref"]["ok"] else (info["title"] or "")
        base_s = f"{STUDENT_ID}_{title_part(title)}"
        base_f = f"{STUDENT_ID}_{title_part(title, True)}"
        info["exp_name"] = unique_name(base_s, used_s)
        exp_f = unique_name(base_f, used_f)
        if any_suffix:   # 繳交檔案不知道原本順序，序號 _01、_02 皆接受
            stem = info["name"][:-4].lower()
            bases = {base_s.lower()} | ({base_f.lower()} if ACCEPT_FULLWIDTH_VARIANT else set())
            info["name_ok"] = stem in bases or re.sub(r"_\d{2}$", "", stem) in bases
        else:
            ok_names = {info["exp_name"].lower()} | ({exp_f.lower()} if ACCEPT_FULLWIDTH_VARIANT else set())
            info["name_ok"] = info["name"].lower() in ok_names
    return infos


# ---------------- 靜態分析學生程式碼 ----------------
def analyze_source(src):
    st = {"syntax_ok": True}
    lines = src.splitlines(keepends=True)
    comments = []
    try:
        for t in tokenize.generate_tokens(io.StringIO(src).readline):
            if t.type == tokenize.COMMENT:
                comments.append(t.string)
                r, c = t.start
                lines[r - 1] = lines[r - 1][:c] + lines[r - 1][t.end[1]:]
    except (tokenize.TokenError, IndentationError):
        pass
    code = "".join(lines)               # 去除註解後的程式碼
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        tree, st["syntax_ok"], st["syntax_error"] = None, False, str(e)
    nodes = list(ast.walk(tree)) if tree else []
    strs = "\n".join(n.value for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str))

    st["hardcoded_urls"] = sorted(set(re.findall(r"https?://[\w.-]*ettoday\.net/news/(?:\d{8}/)?\d+(?:\.htm)?", code)))
    st["bs4_import"] = bool(re.search(r"from\s+bs4\s+import[^\n]*BeautifulSoup|import\s+bs4", code))
    st["bs4_call"] = "BeautifulSoup(" in code
    st["requests_get"] = bool(re.search(r"import\s+requests", code)) and bool(re.search(r"\.get\s*\(", code))
    st["sel_list"] = "part_list_2" in strs
    st["sel_h3"] = bool(re.search(r"\bh3\b", strs))
    st["filter_prefix"] = "www.ettoday.net/news" in strs
    st["sel_h1_title"] = bool(re.search(r"\bh1\b", strs)) and "title" in strs
    st["sel_story"] = "story" in strs
    st["timeout"] = bool(re.search(r"\btimeout\s*=", code))
    st["user_agent"] = bool(re.search(r"user-agent", code, re.I))
    st["status_check"] = "raise_for_status" in code or "status_code" in code
    st["sleep"] = bool(re.search(r"\bsleep\s*\(", code))
    st["exist_ok"] = bool(re.search(r"exist_ok\s*=\s*True", code))
    st["utf8_write"] = bool(re.search(r"encoding\s*=\s*['\"]utf-?8", code, re.I))
    st["ai_note"] = any(re.search(r"(?<![A-Za-z])AI(?![A-Za-z])|ChatGPT|GPT|Claude|Copilot|Gemini", c, re.I)
                        for c in comments)
    funcs = [n for n in nodes if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    st["n_functions"] = len(funcs)
    st["bare_except"] = any(isinstance(n, ast.ExceptHandler) and n.type is None for n in nodes)

    # 每篇新聞是否各自有 try/except（try 在迴圈內，或迴圈內呼叫了含 try 的函式）
    funcs_with_try = {f.name for f in funcs if any(isinstance(x, ast.Try) for x in ast.walk(f))}
    st["try_in_loop"] = False
    for loop in (n for n in nodes if isinstance(n, (ast.For, ast.While))):
        for x in ast.walk(loop):
            if isinstance(x, ast.Try):
                st["try_in_loop"] = True
            if isinstance(x, ast.Call):
                fn = x.func.id if isinstance(x.func, ast.Name) else getattr(x.func, "attr", None)
                if fn in funcs_with_try:
                    st["try_in_loop"] = True

    # 起始位置是否由學號計算（而非直接寫數字，例如 7 % 30）
    mods = [n for n in nodes if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mod)]
    st["start_hardcoded"] = bool(mods) and all(isinstance(n.left, ast.Constant) for n in mods)
    return st


def folder_test(run):
    """事先建立資料夾的那次執行：能否判斷「資料夾已存在」時可正常執行。"""
    if "FileExistsError" in run["stderr"]:
        return False, "資料夾已存在時出錯（FileExistsError）"
    if run["files"]:
        return True, "資料夾已存在時仍正常寫入檔案"
    return None, "程式沒有寫出任何檔案，無法判斷"


def mark(ok):
    return "—" if ok is None else ("✔" if ok else "✘")


SCORES = {}


def record(item, score, full, notes=()):
    score = max(0.0, min(float(full), round(float(score), 1)))
    SCORES[item] = {"score": score, "full": full, "notes": list(notes)}
    print(f"\n▶ {item}：建議得分 {score} / {full}")
    for n in notes:
        print("   ・" + n)


def checklist(rows):
    """rows: [(說明, 是否通過, 得分, 配分)]"""
    df = pd.DataFrame([{"檢查項目": r[0], "結果": mark(r[1]), "得分": r[2], "配分": r[3]} for r in rows])
    display(df)
    return sum(r[2] for r in rows)


SRC = STUDENT_PY.read_text(encoding="utf-8")
STATIC = analyze_source(SRC)
print("學號：", STUDENT_ID, "　應有起始位置：第", calc_start(STUDENT_ID), "篇")
print("語法檢查：", "通過" if STATIC["syntax_ok"] else "語法錯誤 " + STATIC["syntax_error"])
'''

MD_RUN = r'''
## 重新執行學生程式

### (A) 一般執行（全新資料夾）
'''

CODE_RUN_NORMAL = r'''
NORMAL = run_student("run_normal", fail_nth=0, precreate_folder=False)
show_run(NORMAL, "一般執行")
'''

MD_EXPECTED = r'''
### (B) 標準答案：以學生程式取得的同一份列表頁 HTML，依參考答案規則產生
'''

CODE_EXPECTED = r'''
GRADING_VALID, INVALID_REASON = True, ""
if NORMAL["news_list"] is not None:
    LIST_SOURCE = "學生程式執行時取得的列表頁（同一份 HTML）"
    NEWS_LIST = NORMAL["news_list"]
else:
    LIST_SOURCE = "評分程式自行取得（學生程式沒有成功以 requests 取得列表頁）"
    try:
        NEWS_LIST = fetch_reference_list()
    except requests.RequestException as e:
        NEWS_LIST = []
        GRADING_VALID, INVALID_REASON = False, f"評分程式無法取得列表頁：{e}"

# 學生程式遇到連線錯誤時，確認是不是評分端被 ETtoday 封鎖（若是，本次評分無效，不應算成學生的錯）
if GRADING_VALID and network_errors(NORMAL):
    ok, err = probe_ettoday()
    if ok:
        print(f"⚠ 學生程式有 {len(network_errors(NORMAL))} 次連線錯誤，但評分端可正常連線 → 視為學生程式的問題（例如未設定 User-Agent）")
    else:
        GRADING_VALID, INVALID_REASON = False, f"評分端也無法連上 ETtoday（{err}），可能被暫時封鎖"
if not GRADING_VALID:
    print("=" * 70)
    print("⚠⚠ 本次評分無效：" + INVALID_REASON)
    print("   請稍候（約 10～30 分鐘）再重新執行整份 notebook，以下分數僅供參考。")
    print("=" * 70)

EXPECTED = build_expected(STUDENT_ID, NEWS_LIST)
start, planned, final = EXPECTED["start"], EXPECTED["planned"], EXPECTED["final"]
N_EXPECTED = len(final) or NEWS_COUNT

print("列表來源：", LIST_SOURCE)
print(f"篩選後共 {len(NEWS_LIST)} 則；起始位置第 {start} 篇；預定第 {start}～{start + len(planned) - 1} 篇（{len(planned)} 篇）")
if len(planned) < NEWS_COUNT:
    print(f"⚠ 篩選後的列表從第 {start} 篇起不足 {NEWS_COUNT} 篇，以下各項以 {N_EXPECTED} 篇為滿分基準")
for pos, url, reason in EXPECTED["skipped"]:
    print(f"⚠ 參考答案第 {pos} 篇擷取失敗，改抓下一篇：{url}（{reason}）")
display(pd.DataFrame([{"位置": a["pos"], "標題": a["title"], "URL": a["url"], "預期檔名": a["filename"]} for a in final]))
'''

MD_FAULT = r'''
### (C) 模擬失敗執行：事先建立空的 `學號_news` 資料夾，並讓學生程式請求的第 3 篇新聞收到 `ConnectionError`

若程式異常結束，會在全新資料夾再執行一次，以區分是「資料夾已存在」還是「例外處理」造成的問題。
'''

CODE_FAULT = r'''
FAULT = FAULT_EXPECTED = None
if RUN_FAULT_TEST:
    FAULT = run_student("run_fault", fail_nth=3, precreate_folder=True)
    show_run(FAULT, "模擬失敗（資料夾已存在）")
    RERUN_OK, RERUN_NOTE = folder_test(FAULT)
    if RERUN_OK is not True and FAULT["exit_code"] is not None:
        print("\n→ 在全新資料夾再執行一次模擬失敗測試，以區分是不是「資料夾已存在」造成的問題\n")
        fresh = run_student("run_fault_fresh", fail_nth=3, precreate_folder=False)
        show_run(fresh, "模擬失敗（全新資料夾）")
        if RERUN_OK is None and fresh["files"]:
            RERUN_OK, RERUN_NOTE = False, "資料夾已存在時沒有寫出任何檔案，全新資料夾則正常"
        if RERUN_OK is False:   # 例外處理的檢查改用全新資料夾那次的結果，避免重複扣分
            FAULT = fresh
    if RERUN_OK is None:
        RERUN_OK = STATIC["exist_ok"]
        RERUN_NOTE += "；改以是否使用 exist_ok=True 判斷"
    if GRADING_VALID and network_errors(FAULT):
        ok, err = probe_ettoday()
        if not ok:
            GRADING_VALID, INVALID_REASON = False, f"評分端無法連上 ETtoday（{err}），可能被暫時封鎖"
            print("⚠⚠ 本次評分無效：" + INVALID_REASON)
    FAULT_EXPECTED = build_expected(STUDENT_ID, FAULT["news_list"] or NEWS_LIST, skip_urls=set(FAULT["failed_urls"]))
    print("\n模擬失敗的新聞：", FAULT["failed_urls"] or "（學生程式未請求到第 3 篇新聞）")
    print("資料夾已存在測試：", RERUN_NOTE)
else:
    RERUN_OK = STATIC["exist_ok"]
    RERUN_NOTE = "未實際測試，以是否使用 exist_ok=True 判斷"
    print("未執行模擬失敗測試（RUN_FAULT_TEST = False）")
'''

MD_ITEM1 = r'''
## 檢查點 1：正確取得新聞列表及新聞 URL（20%）

- 取學生程式輸出（檢查點一）中前 20 個新聞 URL，與標準答案預定的 20 篇比對：得分 = 20 × 相符篇數 ÷ 預定篇數
- 相符的新聞順序與標準答案不同：再扣 2 分
- 程式中直接寫死新聞 URL → 本項 0 分
'''

CODE_ITEM1 = r'''
ITEM1 = "1. 正確取得新聞列表及新聞 URL"
printed = [norm_url(u) for u in PRINTED_URL_RE.findall(NORMAL["stdout"])]
planned_urls = [u for _, u in planned]
printed_n = printed[:len(planned)]
hit = len(set(printed_n) & set(planned_urls))
order_ok = [u for u in printed_n if u in planned_urls] == [u for u in planned_urls if u in printed_n]
rows = []
for k, (title, url) in enumerate(planned):
    got = printed_n[k] if k < len(printed_n) else None
    res = "✔" if got == url else ("位置不同" if got in planned_urls else "✘")
    rows.append({"位置": start + k, "預期標題（列表頁）": title, "預期 URL": url,
                 "學生輸出的 URL": got or "（無）", "": res})

list_requested = any("news-list" in r["url"] for r in NORMAL["requests"])
checks = [
    ("程式中沒有寫死新聞 URL", not STATIC["hardcoded_urls"]),
    ("執行時以 requests 讀取新聞列表頁", list_requested),
    ("程式使用 part_list_2 區塊與 h3", STATIC["sel_list"] and STATIC["sel_h3"]),
    ("程式篩選 https://www.ettoday.net/news/ 開頭的網址", STATIC["filter_prefix"]),
    (f"起始位置正確（學號末三碼 {STUDENT_ID[-3:]} → 第 {start} 篇）", bool(planned) and printed[:1] == planned_urls[:1]),
    ("新聞順序與標準答案相同", order_ok and hit > 0),
]
for label, ok in checks:
    print(f"  {mark(ok)} {label}")
if STATIC["hardcoded_urls"]:
    print("    寫死的 URL：", STATIC["hardcoded_urls"])
display(pd.DataFrame(rows))

notes = [f"檢查點一的 URL 相符 {hit} / {len(planned)} 篇"]
if STATIC["hardcoded_urls"]:
    score, notes = 0, notes + ["程式中寫死新聞 URL → 本項 0 分"]
else:
    score = 20 * hit / len(planned) if planned else 0
    if hit and not order_ok:
        score -= 2
        notes.append("順序與標準答案不同，扣 2 分")
record(ITEM1, score, 20, notes)
'''

MD_ITEM2 = r'''
## 檢查點 2：正確使用 BeautifulSoup 擷取新聞（25%）

| 項目 | 配分 |
|---|---|
| 匯入並使用 BeautifulSoup 解析 HTML | 5 |
| 列表頁選擇器：`part_list_2`（3）、`h3`（2） | 5 |
| 新聞頁選擇器：`h1.title`（2.5）、`div.story`（2.5） | 5 |
| 實際執行：寫出的新聞與標準答案應寫入的新聞相符的比例 | 10 |
'''

CODE_ITEM2 = r'''
ITEM2 = "2. 正確使用 BeautifulSoup 擷取新聞"
INFOS = assess_files(NORMAL["files"], NEWS_LIST)
exp_urls = [a["url"] for a in final]
got_urls = {i["url"] for i in INFOS}
n_match = sum(u in got_urls for u in exp_urls)

s = checklist([
    ("from bs4 import BeautifulSoup", STATIC["bs4_import"], 2 if STATIC["bs4_import"] else 0, 2),
    ("以 BeautifulSoup(...) 解析 HTML", STATIC["bs4_call"], 3 if STATIC["bs4_call"] else 0, 3),
    ("列表頁選擇器 part_list_2", STATIC["sel_list"], 3 if STATIC["sel_list"] else 0, 3),
    ("列表頁選擇器 h3", STATIC["sel_h3"], 2 if STATIC["sel_h3"] else 0, 2),
    ("新聞頁選擇器 h1.title", STATIC["sel_h1_title"], 2.5 if STATIC["sel_h1_title"] else 0, 2.5),
    ("新聞頁選擇器 div.story", STATIC["sel_story"], 2.5 if STATIC["sel_story"] else 0, 2.5),
    (f"實際寫出標準答案中的新聞 {n_match} / {len(exp_urls)} 篇", n_match == len(exp_urls) and n_match > 0,
     round(10 * n_match / N_EXPECTED, 1), 10),
])
missing = [a for a in final if a["url"] not in got_urls]
extra = [i for i in INFOS if i["url"] not in exp_urls]
for a in missing:
    print(f"  ✘ 缺少第 {a['pos']} 篇：{a['url']}  {a['title']}")
for i in extra:
    print(f"  ✘ 不在標準答案中：{i['name']}（{i['url']}）")
record(ITEM2, s, 25, [f"寫出的新聞與標準答案相符 {n_match} / {len(exp_urls)} 篇"])
'''

MD_ITEM3 = r'''
## 檢查點 3：正確取得標題與正文（25%）

對學生程式寫出的每個 txt，以參考答案擷取**同一網址**的結果比對：
- 標題：與新聞頁 `h1.title` 完全相同（0.5）
- 正文：涵蓋參考答案正文 ≥ 90%（以字數計，忽略空白）、長度不超過 1.5 倍、沒有殘留 HTML 標籤（0.5）

得分 = 25 × 各篇得分總和 ÷ 標準答案篇數；缺少的篇數以 0 計。
'''

CODE_ITEM3 = r'''
ITEM3 = "3. 正確取得標題與正文"
COUNTED = sorted(INFOS, key=lambda i: (i["url"] not in exp_urls, i["pos"] or 10**6))[:N_EXPECTED]
rows, total = [], 0.0
for i in COUNTED:
    t_ok, c_ok, chk = i["title_ok"], i["content_ok"], i["chk"]
    total += 0.5 * (t_ok is not False) + 0.5 * (c_ok is not False)
    rows.append({
        "位置": i["pos"], "檔名": i["name"],
        "標題": mark(t_ok), "正文": mark(c_ok),
        "涵蓋率": f"{chk['recall']:.0%}" if chk else "", "長度比": f"{chk['ratio']:.2f}" if chk else "",
        "段落數(學生/參考)": f"{chk['lines']}/{chk['ref_lines']}" if chk else "",
        "HTML殘留": mark(not chk["html"]) if chk else "",
        "欄位齊全": mark(i["fields_ok"]),
        "備註": "" if i["ref"]["ok"] else i["ref"]["error"],
    })
display(pd.DataFrame(rows))

notes = [f"標題正確 {sum(i['title_ok'] is not False for i in COUNTED)} 篇、正文正確 {sum(i['content_ok'] is not False for i in COUNTED)} 篇（基準 {N_EXPECTED} 篇）"]
for i in COUNTED:
    if i["title_ok"] is False and i["ref"]["ok"]:
        notes.append(f"標題不同：{i['name']}\n       學生：{i['title']}\n       參考：{i['ref']['title']}")
if any(i["title_ok"] is None for i in COUNTED):
    notes.append("有新聞因評分端連線失敗無法驗證，暫不扣分")
if not all(i["fields_ok"] for i in COUNTED):
    notes.append("有檔案缺少「標題：」「網址：」或「新聞內容：」")
record(ITEM3, 25 * total / N_EXPECTED, 25, notes)

if COUNTED:   # 預覽第一篇的開頭
    print("\n----- 預覽：" + COUNTED[0]["name"] + " -----")
    print(COUNTED[0]["path"].read_text(encoding="utf-8", errors="replace")[:500])
'''

MD_ITEM4 = r'''
## 檢查點 4：正確建立 20 個文字檔案（15%）

- 檔案數量：7.5 × min(檔案數, 基準篇數) ÷ 基準篇數
- 檔名正確（`學號_標題前20字.txt`、特殊字元換成 `_`、去除頭尾空白與結尾句點、重複時加 `_01`）：7.5 × 正確檔名數 ÷ 基準篇數
- 每多 1 個檔案扣 1 分；資料夾名稱不是 `學號_news` 扣 1 分；檔案不是 UTF-8 扣 1 分
'''

CODE_ITEM4 = r'''
ITEM4 = "4. 正確建立 20 個文字檔案"
n_files = len(INFOS)
n_names = sum(i["name_ok"] for i in COUNTED)
display(pd.DataFrame([{"位置": i["pos"], "學生檔名": i["name"], "預期檔名": i["exp_name"],
                       "檔名": mark(i["name_ok"]), "UTF-8": mark(i["utf8"])} for i in COUNTED]))

out_dir = NORMAL["out_dir"]
folder_ok = out_dir is not None and out_dir.name.lower() == f"{STUDENT_ID}_news".lower()
utf8_ok = all(i["utf8"] for i in INFOS)
extra_n = max(0, n_files - N_EXPECTED)
score = 7.5 * min(n_files, N_EXPECTED) / N_EXPECTED + 7.5 * n_names / N_EXPECTED
score -= extra_n + (0 if folder_ok else 1) + (0 if utf8_ok else 1)
print(f"  {mark(n_files == N_EXPECTED)} 檔案數：{n_files}（基準 {N_EXPECTED}）")
print(f"  {mark(folder_ok)} 資料夾名稱：{out_dir.name if out_dir else '（無）'}")
print(f"  {mark(utf8_ok)} 全部為 UTF-8 編碼")
notes = [f"檔案 {n_files} 個、檔名正確 {n_names} 個（基準 {N_EXPECTED}）"]
if extra_n:
    notes.append(f"多出 {extra_n} 個檔案，扣 {extra_n} 分")
for i in COUNTED:
    if not i["name_ok"]:
        notes.append(f"檔名不符：{i['name']} → 預期 {i['exp_name']}")
record(ITEM4, score, 15, notes)
'''

MD_ITEM5 = r'''
## 檢查點 5：程式結構、可讀性及例外處理（15%）

| 項目 | 配分 |
|---|---|
| 每篇新聞各自 try/except（失敗不會中斷整個程式） | 3 |
| 模擬失敗測試：失敗後繼續擷取、印出失敗 URL、仍寫滿基準篇數、補抓的新聞正確（各 1） | 4 |
| 資料夾已存在時可正常執行（模擬失敗執行時事先建立資料夾） | 2 |
| 請求設定 User-Agent、timeout、raise_for_status / status_code（各 1） | 3 |
| 每次請求之間有等待（time.sleep） | 1 |
| 程式結構：有定義函式（1）、起始位置由學號計算而非寫死數字（1）（自動判斷僅供參考） | 2 |
'''

CODE_ITEM5 = r'''
ITEM5 = "5. 程式結構、可讀性及例外處理"
rows = []
rows.append(("每篇新聞各自 try/except", STATIC["try_in_loop"], 3 if STATIC["try_in_loop"] else 0, 3))

if FAULT is not None:
    f_infos = [parse_txt(p) for p in FAULT["files"]]
    f_urls = {i["url"] for i in f_infos}
    f_exp = {a["url"] for a in FAULT_EXPECTED["final"]}
    failed = FAULT["failed_urls"]
    reqs = FAULT["requests"]
    k_fail = next((k for k, r in enumerate(reqs) if "[評分測試]" in r.get("error", "")), None)
    continued = k_fail is not None and any(ARTICLE_RE.match(r["url"]) and r["url"] not in failed
                                           for r in reqs[k_fail + 1:])
    c1 = continued and FAULT["exit_code"] == 0
    c2 = bool(failed) and all(u in FAULT["stdout"] for u in failed)
    c3 = len(f_infos) == len(FAULT_EXPECTED["final"]) and not (set(failed) & f_urls)
    c4 = bool(f_exp) and f_urls == f_exp
    rows += [("模擬失敗：失敗後繼續擷取後續新聞，且正常結束", c1, int(c1), 1),
             ("模擬失敗：輸出中印出失敗新聞的 URL", c2, int(c2), 1),
             (f"模擬失敗：仍寫入 {len(FAULT_EXPECTED['final'])} 篇且不含失敗新聞（實際 {len(f_infos)} 篇）", c3, int(c3), 1),
             ("模擬失敗：補抓的新聞與標準答案相同", c4, int(c4), 1)]
else:
    rows.append(("模擬失敗測試未執行（以 try/except 檢查結果代替）", STATIC["try_in_loop"], 4 if STATIC["try_in_loop"] else 0, 4))

rows.append((f"資料夾已存在時可正常執行（{RERUN_NOTE}）", RERUN_OK, 2 if RERUN_OK else 0, 2))
rows.append(("headers 設定 User-Agent", STATIC["user_agent"], int(STATIC["user_agent"]), 1))
rows.append(("requests 設定 timeout", STATIC["timeout"], int(STATIC["timeout"]), 1))
rows.append(("raise_for_status() 或檢查 status_code", STATIC["status_check"], int(STATIC["status_check"]), 1))

ts = sorted(r["t"] for r in NORMAL["requests"])
gaps = [b - a for a, b in zip(ts, ts[1:])]
median_gap = statistics.median(gaps) if len(gaps) >= 2 else None
sleep_ok = STATIC["sleep"] and (median_gap is None or median_gap >= 0.9)
gap_txt = f"（請求間隔中位數 {median_gap:.2f} 秒）" if median_gap is not None else ""
rows.append(("每次請求後等待 time.sleep" + gap_txt, sleep_ok, int(sleep_ok), 1))

has_func = STATIC["n_functions"] > 0
start_ok = not STATIC["start_hardcoded"]
rows.append((f"有定義函式（{STATIC['n_functions']} 個）", has_func, int(has_func), 1))
rows.append(("起始位置由學號計算（非寫死數字）", start_ok, int(start_ok), 1))

score = checklist(rows)
print("其他觀察（不計分）：")
print(f"  {mark(STATIC['ai_note'])} 程式開頭有 AI 使用標註註解（若未使用 AI 則不需要）")
print(f"  {mark(not STATIC['bare_except'])} 沒有使用不指定例外類型的 except:")
print(f"  {mark(STATIC['exist_ok'])} os.makedirs(..., exist_ok=True)")
print(f"  {mark(STATIC['utf8_write'])} 寫檔指定 encoding='utf-8'")
record(ITEM5, score, 15, ["「程式結構」2 分為自動判斷，請教師視程式可讀性調整"])
'''

MD_SUBMITTED = r'''
## 附：繳交的 txt 檔檢查（不計入上方分數，供教師參考）

繳交的檔案是學生當時執行的結果，新聞列表早已更新，因此無法比對起始位置；這裡只檢查數量、檔名規則、內容格式，並連線確認標題與正文確實來自該網址。
'''

CODE_SUBMITTED = r'''
from datetime import datetime

SUBMITTED_NOTES = []
if SUBMITTED_NEWS_DIR and Path(SUBMITTED_NEWS_DIR).is_dir():
    sub_dir = Path(SUBMITTED_NEWS_DIR)
    sub_files = sorted(sub_dir.glob("*.txt"))
    if VERIFY_SUBMITTED_ONLINE:
        sub_infos = assess_files(sub_files, any_suffix=True)
    else:
        sub_infos = [parse_txt(p) for p in sub_files]
    n = len(sub_infos)
    print(f"資料夾：{sub_dir}")
    print(f"  {mark(sub_dir.name.lower() == f'{STUDENT_ID}_news'.lower())} 資料夾名稱：{sub_dir.name}")
    print(f"  {mark(n == NEWS_COUNT)} txt 檔數：{n}")
    if n != NEWS_COUNT:
        SUBMITTED_NOTES.append(f"繳交的 txt 有 {n} 個（應為 {NEWS_COUNT} 個）")

    rows = []
    for i in sub_infos:
        mtime = datetime.fromtimestamp(i["path"].stat().st_mtime).strftime("%m-%d %H:%M")
        prefix_ok = i["name"].lower().startswith(f"{STUDENT_ID}_".lower())
        row = {"檔名": i["name"], "修改時間": mtime, "學號前綴": mark(prefix_ok), "欄位齊全": mark(i["fields_ok"]),
               "UTF-8": mark(i["utf8"]), "網址": mark(bool(i["url"]) and i["url"].startswith(NEWS_PREFIX))}
        if VERIFY_SUBMITTED_ONLINE:
            chk = i["chk"]
            row.update({"檔名規則": mark(i["name_ok"]), "標題=h1": mark(i["title_ok"]), "正文": mark(i["content_ok"]),
                        "涵蓋率": f"{chk['recall']:.0%}" if chk else "", "備註": "" if i["ref"]["ok"] else i["ref"]["error"]})
        rows.append(row)
    display(pd.DataFrame(rows))

    times = pd.Series([r["修改時間"] for r in rows]).value_counts()
    if len(times) > 1:
        print("⚠ 檔案修改時間不只一批，可能有舊的執行結果殘留：")
        print(times.to_string())
        SUBMITTED_NOTES.append("檔案修改時間分成多批：" + "、".join(f"{t}（{c} 個）" for t, c in times.items()))
    urls = [i["url"] for i in sub_infos if i["url"]]
    if len(urls) != len(set(urls)):
        SUBMITTED_NOTES.append("有重複網址的檔案")
    if VERIFY_SUBMITTED_ONLINE:
        bad = [i["name"] for i in sub_infos if i["name_ok"] is False]
        if bad:
            SUBMITTED_NOTES.append(f"檔名不符規則 {len(bad)} 個：" + "、".join(bad))
        bad = [i["name"] for i in sub_infos if i["title_ok"] is False or i["content_ok"] is False]
        if bad:
            SUBMITTED_NOTES.append(f"標題或正文與網頁不符 {len(bad)} 個：" + "、".join(bad))
    if not all(i["fields_ok"] for i in sub_infos):
        SUBMITTED_NOTES.append("有檔案缺少「標題：」「網址：」或「新聞內容：」")
    print("\n觀察：" if SUBMITTED_NOTES else "\n繳交檔案未發現問題")
    for s in SUBMITTED_NOTES:
        print("  ・" + s)
else:
    print("未指定或找不到繳交的新聞資料夾（SUBMITTED_NEWS_DIR）")
'''

MD_SUMMARY = r'''
## 總結

如需人工調整分數，在 `MANUAL_SCORES` 填入項目名稱與分數，例如 `{"5. 程式結構、可讀性及例外處理": 13}`。
'''

CODE_SUMMARY = r'''
MANUAL_SCORES = {}

summary = []
for item, v in SCORES.items():
    final_score = MANUAL_SCORES.get(item, v["score"])
    summary.append({"評分項目": item, "建議得分": v["score"], "採用得分": final_score, "配分": v["full"]})
df = pd.DataFrame(summary)
total = df["採用得分"].sum()
display(df)
print(f"學號 {STUDENT_ID}　總分：{total:.1f} / 100")
if not GRADING_VALID:
    print("\n⚠⚠ 本次評分無效：" + INVALID_REASON + "。請稍後重新執行整份 notebook。")
if GRADER_NET_ERRORS:
    print(f"\n⚠ 評分程式有 {len(GRADER_NET_ERRORS)} 次連線失敗，相關新聞以「無法驗證、不扣分」處理：")
    for e in GRADER_NET_ERRORS[:5]:
        print("  ・" + e)
if SUBMITTED_NOTES:
    print("\n繳交檔案觀察（未計分）：")
    for s in SUBMITTED_NOTES:
        print("  ・" + s)

result = {"student_id": STUDENT_ID, "total": round(float(total), 1), "valid": GRADING_VALID,
          "invalid_reason": INVALID_REASON,
          "items": {r["評分項目"]: r["採用得分"] for r in summary},
          "submitted_notes": SUBMITTED_NOTES}
_ = (WORK_DIR / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
'''


# ======================================================================
# 產生 notebook
# ======================================================================

def detect_sid(py):
    m = re.match(r"[A-Za-z]+\d+", py.stem)
    return m.group(0) if m else py.stem.split()[0]


def read_source(py):
    for enc in ("utf-8-sig", "cp950"):
        try:
            return py.read_text(encoding=enc)
        except UnicodeDecodeError:
            pass
    return py.read_text(encoding="utf-8", errors="replace")


def detect_news_dir(py, sid):
    """找學生繳交的新聞資料夾：.py 所在資料夾本身，或其下名稱含「學號_news」的資料夾。"""
    sid_l = sid.lower()
    cands = [py.parent]
    for d in sorted(py.parent.glob("*")) + sorted(py.parent.glob("*/*")):
        if d.is_dir() and d.name.lower().startswith(f"{sid_l}_news"):
            cands.append(d)
    for d in cands:
        if any(p.name.lower().startswith(sid_l + "_") for p in d.glob("*.txt")):
            return d
    return None


def build_notebook(py, sid, news_dir, cache_dir):
    src = read_source(py).replace("\r\n", "\n")
    repl = {
        "__SID_REPR__": repr(sid),
        "__PY_ORIG_REPR__": repr(str(py)),
        "__NEWS_DIR_REPR__": repr(str(news_dir)) if news_dir else "None",
        "__CACHE_DIR_REPR__": repr(str(cache_dir)),
        "__PY_ORIG__": str(py),
        "__NEWS_DIR__": str(news_dir) if news_dir else "（未指定）",
        "__NOW__": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "__SID__": sid,
    }

    def fill(t):
        for k, v in repl.items():
            t = t.replace(k, v)
        return t.strip("\n")

    cells = []
    md = lambda t: cells.append(new_markdown_cell(fill(t)))
    code = lambda t: cells.append(new_code_cell(fill(t)))

    md(MD_HEADER)
    code(CODE_SETTINGS)
    md(MD_STUDENT)
    cells.append(new_code_cell(f"%%writefile _grading_{sid}/{sid}.py\n" + src.rstrip("\n") + "\n"))
    md(MD_TOOLS)
    code(CODE_TOOLS)
    md(MD_RUN)
    code(CODE_RUN_NORMAL)
    md(MD_EXPECTED)
    code(CODE_EXPECTED)
    md(MD_FAULT)
    code(CODE_FAULT)
    for m, c in [(MD_ITEM1, CODE_ITEM1), (MD_ITEM2, CODE_ITEM2), (MD_ITEM3, CODE_ITEM3),
                 (MD_ITEM4, CODE_ITEM4), (MD_ITEM5, CODE_ITEM5),
                 (MD_SUBMITTED, CODE_SUBMITTED), (MD_SUMMARY, CODE_SUMMARY)]:
        md(m)
        code(c)

    nb = new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python"}
    nbformat.validate(nb)
    return nb


def build_test_py():
    """把評分用的各段程式接成一份 test.py，給 CodeQuest 網站的群組作業使用（CQ_ 開頭的變數由網站提供）。"""
    settings = CODE_SETTINGS
    for old, new in [
        ("__SID_REPR__", "CQ_STUDENT_ID"),
        ("__PY_ORIG_REPR__", "CQ_STUDENT_PY"),
        ("__NEWS_DIR_REPR__", "None"),          # 網站上只重新執行程式，不檢查另外繳交的 ZIP
        ("__CACHE_DIR_REPR__", "CQ_CACHE_DIR"),
        ('WORK_DIR = Path("_grading___SID__").resolve()', 'WORK_DIR = Path(CQ_WORK_DIR) / "_grading"'),
        ('STUDENT_PY = WORK_DIR / "__SID__.py"', "STUDENT_PY = Path(CQ_STUDENT_PY)"),
        # 網站上一批學生要批改比較久，列表頁共用 6 小時，讓同一批學生比對同一份列表
        ("LIST_CACHE_TTL = 600", "LIST_CACHE_TTL = 6 * 3600"),
    ]:
        if settings.count(old) != 1:
            raise RuntimeError(f"CODE_SETTINGS 裡找不到唯一的 {old!r}，請同步修改 build_test_py()")
        settings = settings.replace(old, new)

    report = r'''
# 把五個評分項目交給網站
for _item, _v in SCORES.items():
    CQ_RESULTS.append({"name": _item, "score": _v["score"], "full": _v["full"],
                       "passed": _v["score"] >= _v["full"], "message": "\n".join(_v["notes"])})
if not GRADING_VALID:
    CQ_INVALID = INVALID_REASON
'''
    parts = [
        ("設定", settings), ("評分工具", CODE_TOOLS), ("一般執行", CODE_RUN_NORMAL), ("標準答案", CODE_EXPECTED),
        ("模擬失敗執行", CODE_FAULT), ("檢查點 1", CODE_ITEM1), ("檢查點 2", CODE_ITEM2), ("檢查點 3", CODE_ITEM3),
        ("檢查點 4", CODE_ITEM4), ("檢查點 5", CODE_ITEM5), ("繳交的 txt", CODE_SUBMITTED), ("總結", CODE_SUMMARY),
        ("回報給網站", report),
    ]
    header = (
        "# ETtoday 新聞擷取作業的 test.py：給 CodeQuest 網站「群組作業」使用（建立作業時只上傳這個檔，不上傳參考答案）。\n"
        "# 由 make_grading_notebook.py --test-py 產生；要調整評分規則請改 make_grading_notebook.py 後重新產生。\n"
        "# AI 使用說明：本檔案由 AI（Claude）協助撰寫。\n"
    )
    return header + "".join(f"\n# %% {title}\n{code.strip(chr(10))}\n" for title, code in parts)


def execute_notebook(nb, out_dir):
    if sys.platform == "win32":
        import asyncio
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    from nbconvert.preprocessors import ExecutePreprocessor
    ep = ExecutePreprocessor(timeout=1800, kernel_name="python3", allow_errors=True)
    ep.preprocess(nb, {"metadata": {"path": str(out_dir)}})


def main():
    ap = argparse.ArgumentParser(description="產生 ETtoday 作業評分 notebook")
    ap.add_argument("paths", nargs="*", help="學生的 .py 檔，或包含 .py 的資料夾")
    ap.add_argument("--test-py", metavar="輸出檔", help="輸出給 CodeQuest 網站群組作業用的 test.py，不產生 notebook")
    ap.add_argument("--news", help="繳交的新聞資料夾（只有一個學生時使用；預設自動尋找）")
    ap.add_argument("--sid", help="學號（只有一個學生時使用；預設由檔名判斷）")
    ap.add_argument("--out-dir", help="notebook 輸出資料夾（預設為 .py 所在處；若 .py 在新聞資料夾內則放上一層）")
    ap.add_argument("--cache-dir", help="共用網頁快取資料夾（預設為 notebook 輸出資料夾下的 _ettoday_cache）")
    ap.add_argument("--execute", action="store_true", help="產生後直接執行並彙整 grading_summary.csv")
    args = ap.parse_args()

    if args.test_py:
        out = Path(args.test_py)
        out.write_text(build_test_py(), encoding="utf-8")
        print("已寫入：", out.resolve())
        return
    if not args.paths:
        ap.error("請指定學生的 .py 檔或資料夾，或使用 --test-py 輸出 test.py")

    pys = []
    for p in map(Path, args.paths):
        if p.is_dir():
            pys += sorted(x for x in p.glob("*.py") if not x.name.startswith("_"))
        elif p.suffix.lower() == ".py":
            pys.append(p)
    if not pys:
        sys.exit("找不到 .py 檔")

    results = []
    for py in pys:
        py = py.resolve()
        sid = args.sid if (args.sid and len(pys) == 1) else detect_sid(py)
        news_dir = Path(args.news).resolve() if (args.news and len(pys) == 1) else detect_news_dir(py, sid)
        if args.out_dir:
            out_dir = Path(args.out_dir).resolve()
        else:
            out_dir = news_dir.parent if (news_dir and news_dir == py.parent) else py.parent
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"_grading_{sid}").mkdir(exist_ok=True)

        cache_dir = Path(args.cache_dir).resolve() if args.cache_dir else out_dir / "_ettoday_cache"
        nb = build_notebook(py, sid, news_dir, cache_dir)
        out_path = out_dir / f"{sid}_grading.ipynb"
        print(f"[{sid}] 學生程式：{py}")
        print(f"[{sid}] 繳交資料夾：{news_dir or '（找不到）'}")
        if args.execute:
            print(f"[{sid}] 執行評分中（約 2～3 分鐘）...")
            execute_notebook(nb, out_dir)
            res_path = out_dir / f"_grading_{sid}" / "result.json"
            if res_path.exists():
                res = json.loads(res_path.read_text(encoding="utf-8"))
                results.append((out_dir, res))
                print(f"[{sid}] 總分：{res['total']}" + ("" if res.get("valid", True) else "（無效）"))
        nbformat.write(nb, out_path)
        print(f"[{sid}] 已寫入：{out_path}")
        if results and not results[-1][1].get("valid", True):
            print(f"⚠ 評分無效：{results[-1][1].get('invalid_reason')}")
            print("⚠ 可能已被 ETtoday 暫時封鎖，停止後續評分。請稍後再對剩下的學生執行。")
            break

    if results:
        csv_path = results[0][0] / "grading_summary.csv"
        new = not csv_path.exists()
        with open(csv_path, "a", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            items = list(results[0][1]["items"])
            if new:
                w.writerow(["學號", "總分", *items, "有效", "繳交檔案觀察", "評分時間"])
            for _, r in results:
                w.writerow([r["student_id"], r["total"], *[r["items"].get(k, "") for k in items],
                            "是" if r.get("valid", True) else "否：" + r.get("invalid_reason", ""),
                            "；".join(r["submitted_notes"]), datetime.now().strftime("%Y-%m-%d %H:%M")])
        print("彙整：", csv_path)


if __name__ == "__main__":
    main()
