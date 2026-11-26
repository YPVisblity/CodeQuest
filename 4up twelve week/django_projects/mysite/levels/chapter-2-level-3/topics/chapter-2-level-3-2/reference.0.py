# chapter-2-level-3-2 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-2-level-3-2 編成 references/chapter-2-level-3-2.0.pkl
import pybryt
from bs4 import BeautifulSoup

def extract_titles(html):
    soup = BeautifulSoup(html, 'html.parser')
    h2_tags = soup.find_all('h2')
    return [tag.get_text() for tag in h2_tags]

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
html1 = "<html><body><h2>第一篇文章</h2><p>內容...</p><h2>第二篇文章</h2><p>內容...</p><h2>第三篇文章</h2></body></html>"
case1 = ("有三個 h2", extract_titles(html1))
html2 = "<html><body><h1>這不是h2</h1><h2>唯一的標題</h2></body></html>"
case2 = ("h1 和 h2 混在一起", extract_titles(html2))
html3 = "<html><body><p>沒有任何h2標籤</p></body></html>"
case3 = ("沒有 h2", extract_titles(html3))

# %%
pybryt.Value(case1, name="正確抓取多個h2並保持順序", success_message="通過", failure_message="「有三個 h2」的結果不正確")
pybryt.Value(case2, name="正確過濾非h2標籤", success_message="通過", failure_message="「h1 和 h2 混在一起」的結果不正確")
pybryt.Value(case3, name="正確處理空結果", success_message="通過", failure_message="「沒有 h2」的結果不正確")
