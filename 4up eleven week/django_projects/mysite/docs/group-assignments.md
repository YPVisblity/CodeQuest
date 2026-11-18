# 群組作業與 PyBryt 批改

## 教師操作

1. 首頁 → 教師介面 → 群組管理，建立群組並加入學生。
2. 開啟群組，點選「建立／管理此群組的作業」。
3. 輸入作業名稱、題目說明，或上傳題目附件（PDF、Markdown、文字、Notebook）。
4. 上傳含 PyBryt 檢查點的教師參考答案 `.ipynb`；頁面提供可下載的 Notebook 範例。後台自動編譯成該作業的 `.pkl`。
5. 建立作業後，可選擇群組成員，上傳該學生的 `.ipynb`，立即交由 PyBryt 批改。
6. 作業頁保留每次上傳、上傳者、學生、時間及檢查點結果。遇到執行錯誤時可以重新批改。

## 學生操作

首頁 → 群組作業 → 所屬群組 → 作業，查看題目、下載附件並上傳 `.ipynb`。
每次繳交自動批改；學生只能看到自己的紀錄，無法下載教師參考檔或其他學生作業。
移出群組後，即無法進入該群組作業。

## 評分參考檔

參考 Notebook 需包含正確解法、測試呼叫及 `pybryt.Value` 等檢查點，例如：

```python
import pybryt

def value(x, y):
    return x * y if x > 0 and y > 0 else "ERROR"

result1 = value(26, 6)
result2 = value(5, 0)
pybryt.Value(result1, name="一般乘法", failure_message="請檢查乘法")
pybryt.Value(result2, name="零值處理", failure_message="請檢查零值")
```

後台沿用 `teacher/footprint.ipynb` 的 `ReferenceImplementation.compile()` 與 `dump()` 流程，但使用各份作業自己的檔案，不執行整份 footprint Notebook 或覆寫既有關卡參考檔。

- 轉檔在獨立背景程序中執行，限時 120 秒。沒有檢查點、執行錯誤或逾時時會提示教師，作業不發布。
- 只有教師能上傳及啟動參考 Notebook 轉檔。此流程經使用者明確同意，會以應用程式權限執行教師的程式；獨立程序不等同作業系統隔離。
- 使用參考檔批改時，學生 Notebook 應自行包含測試呼叫，例如 `result1 = value(26, 6)`，不能只有函式定義；也可以在建立作業時另外上傳 `test.py`，批改時會接在學生 Notebook 後面一起執行。
- PyBryt 比對執行過程中的記憶體值，並非只比對函式最終輸出。
- 不再接受 JSON 作為新作業參考檔；既有作業已產生的 `.pkl` 及測試程式保持有效。

## 只用 test.py 批改（不上傳參考答案）

適合「執行整支程式、檢查輸出或產生的檔案」的作業，例如 ETtoday 新聞擷取作業。

1. 建立作業時只上傳 `test.py`，不上傳教師參考答案。
2. 在作業頁的「整批上傳與批改」一次選取全班的檔案（`.py` 或 `.ipynb`）。檔名開頭必須是學號，例如 `CBF114023.py`，系統會對應到群組裡同帳號的學生；`.py` 會自動轉成 Notebook。對不到的檔案不會儲存，可改用上方「代學生上傳並批改」手動選學生。
3. 按「全部批改」，系統會逐一批改每位學生最新的一份，頁面要保持開啟。
4. 批改完按「下載批改結果（.txt）」；「含詳細紀錄」的版本會附上 test.py 執行時印出的所有內容。

批改時系統會把學生的程式存成 `學號.py`，再執行 `test.py`。`test.py` 可以用 `# %%` 分成多格，並使用這些變數：

| 變數 | 內容 |
|---|---|
| `CQ_STUDENT_ID` | 學號：上傳的檔名開頭像學號時用檔名，否則用帳號 |
| `CQ_USER_ID` | 學生在網站資料庫的編號 |
| `CQ_STUDENT_PY` | 學生程式的完整路徑 |
| `CQ_WORK_DIR` | 這次批改專用的暫存資料夾，批改完會刪除 |
| `CQ_CACHE_DIR` | 這份作業所有學生共用、不會刪除的資料夾（`assignment_uploads/cache/<作業編號>/`） |
| `CQ_RESULTS` | 空的 list，放入各評分項目：`{"name", "passed", "message", "score", "full"}`（`score`、`full` 可省略） |
| `CQ_INVALID` | 選用；設成一段文字表示這次批改無效（例如連不上對方網站），結果會標成未完成 |

- `test.py` 每一格的執行上限是 20 分鐘；學生程式由 `test.py` 自行執行，逾時也由它控制。
- ETtoday 作業的 `test.py` 由 `homework/make_grading_notebook.py --test-py ettoday_test.py` 產生，評分規則和評分 notebook 相同。每位學生約需 1.5 分鐘；網頁只抓一次，之後全班共用快取。
- 批改用的學號取自檔名。學生程式裡寫的學號若和檔名不同，起始位置和檔名都會被判為不符。
- 和參考檔轉檔一樣，`test.py` 與學生程式是以應用程式的權限執行，沒有作業系統層級的隔離。

## 儲存與維護

- 題目、參考檔及學生作業放在 `assignment_uploads/`，位於公開媒體目錄以外；下載由登入及群組權限檢查控制。
- 原有關卡及其批改流程繼續使用原本的參考檔。群組作業使用獨立紀錄，不計入原有關卡點數或解鎖。
- 每個上傳檔案上限 10 MB。批改沿用現有 PyBryt 與 Python Kernel 環境。
- 部署到其他環境時，執行 `python manage.py migrate`，並一併備份資料庫與 `assignment_uploads/`。
