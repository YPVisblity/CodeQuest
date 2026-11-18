# chapter-2-level-3-2 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-2-level-3-2 編成 references/chapter-2-level-3-2.1.pkl
import pybryt
from bs4 import BeautifulSoup

def extract_titles(html):
    soup = BeautifulSoup(html, 'html.parser')
    h2_tags = soup.find_all('h2')
    return [tag.get_text() for tag in h2_tags]

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
html1 = "<html><body><h2>今日頭條</h2><p>內容...</p><h2>國際新聞</h2></body></html>"
case1 = ("有兩個 h2", extract_titles(html1))
html2 = "<html><body><h3>副標題</h3><h2>焦點新聞</h2><h1>大標題</h1></body></html>"
case2 = ("h1、h3 和 h2 混在一起", extract_titles(html2))
html3 = "<html><body><div><h1>只有大標題</h1></div></body></html>"
case3 = ("沒有 h2", extract_titles(html3))

# %%
pybryt.Value(case1, name="正確抓取多個h2並保持順序", success_message="通過", failure_message="「有兩個 h2」的結果不正確")
pybryt.Value(case2, name="正確過濾非h2標籤", success_message="通過", failure_message="「h1、h3 和 h2 混在一起」的結果不正確")
pybryt.Value(case3, name="正確處理空結果", success_message="通過", failure_message="「沒有 h2」的結果不正確")
