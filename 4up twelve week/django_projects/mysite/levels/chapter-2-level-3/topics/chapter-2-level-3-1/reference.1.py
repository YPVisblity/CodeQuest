# chapter-2-level-3-1 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-2-level-3-1 編成 references/chapter-2-level-3-1.1.pkl
import pybryt
import requests

def show_headers(url, headers=None, label=''):
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        print(f'{label}伺服器收到的 headers：')
        print(resp.json())
    except Exception as e:
        print(f'{label}請求失敗（httpbin.org 可能暫時連不上）：{e}')

def fetch_with_header(url):
    """建立帶有 User-Agent 的 headers，發送請求並回傳 status_code"""
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
    response = requests.get(url, headers=headers)
    return response.status_code
from unittest.mock import patch, MagicMock

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
from unittest.mock import patch, MagicMock

captured = {}

def fake_get(address, headers=None, **kwargs):
    captured.update(url=address, headers=headers or {})
    response = MagicMock()
    response.status_code = 404
    return response

with patch("requests.get", side_effect=fake_get):
    returned_status = fetch_with_header("https://example.org/news")

sent_headers = captured.get("headers", {})
user_agent = sent_headers.get("User-Agent", "")
status = ("回傳的狀態碼", returned_status)
requested_url = ("請求的網址", captured.get("url"))
has_user_agent = ("有帶 User-Agent", "User-Agent" in sent_headers)
browser_user_agent = ("User-Agent 像瀏覽器", "python-requests" not in user_agent.lower() and any(word in user_agent.lower() for word in ["mozilla", "chrome", "safari", "firefox", "edge"]))

# %%
pybryt.Value(status, name="函式正確回傳狀態碼", success_message="通過", failure_message="「回傳的狀態碼」的結果不正確")
pybryt.Value(requested_url, name="正確使用傳入的網址", success_message="通過", failure_message="「請求的網址」的結果不正確")
pybryt.Value(has_user_agent, name="已帶入 User-Agent", success_message="通過", failure_message="「有帶 User-Agent」的結果不正確")
pybryt.Value(browser_user_agent, name="User-Agent 格式符合瀏覽器", success_message="通過", failure_message="「User-Agent 像瀏覽器」的結果不正確")
