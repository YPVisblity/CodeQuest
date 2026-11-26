# bonus-data-structures-5 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-5 編成 references/bonus-data-structures-5.1.pkl
import pybryt
from collections import deque

class Queue:

    def __init__(self):
        self.items = deque()

    def enqueue(self, item):
        """加入佇列尾端"""
        self.items.append(item)

    def dequeue(self):
        """移除並回傳佇列前端元素，若為空則回傳 None"""
        if not self.is_empty():
            return self.items.popleft()
        return None

    def peek(self):
        """查看佇列前端元素，若為空則回傳 None"""
        if not self.is_empty():
            return self.items[0]
        return None

    def is_empty(self):
        """判斷佇列是否為空"""
        return len(self.items) == 0

def simulate_print_jobs(jobs):
    """輸入工作名稱 list，依 FIFO 順序處理，回傳處理順序的 list"""
    q = Queue()
    for job in jobs:
        q.enqueue(job)
    result = []
    while not q.is_empty():
        result.append(q.dequeue())
    return result

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
job_queue = Queue()
job_queue.enqueue(8)
job_queue.enqueue(3)
peek = ("查看前端", job_queue.peek())
dequeue1 = ("第一次 dequeue", job_queue.dequeue())
dequeue2 = ("第二次 dequeue", job_queue.dequeue())
empty = ("dequeue 完後是否為空", job_queue.is_empty())
print_jobs = ("列印工作的處理順序", simulate_print_jobs(["海報.png", "名單.xlsx", "合約.docx", "收據.pdf"]))

# %%
pybryt.Value(peek, name="peek回傳第一個元素正確", success_message="通過", failure_message="「查看前端」的結果不正確")
pybryt.Value(dequeue1, name="dequeue第一個元素正確", success_message="通過", failure_message="「第一次 dequeue」的結果不正確")
pybryt.Value(dequeue2, name="dequeue第二個元素正確", success_message="通過", failure_message="「第二次 dequeue」的結果不正確")
pybryt.Value(empty, name="is_empty回傳True正確", success_message="通過", failure_message="「dequeue 完後是否為空」的結果不正確")
pybryt.Value(print_jobs, name="simulate_print_jobs結果正確", success_message="通過", failure_message="「列印工作的處理順序」的結果不正確")
