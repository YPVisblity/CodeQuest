# bonus-data-structures-6 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py bonus-data-structures-6 編成 references/bonus-data-structures-6.0.pkl
import pybryt

class Stack:

    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)

    def pop(self):
        if not self.is_empty():
            return self.items.pop()
        return None

    def peek(self):
        if not self.is_empty():
            return self.items[-1]
        return None

    def is_empty(self):
        return len(self.items) == 0

class QueueUsingStacks:

    def __init__(self):
        self.stack_in = Stack()
        self.stack_out = Stack()

    def enqueue(self, item):
        self.stack_in.push(item)

    def dequeue(self):
        if self.stack_out.is_empty():
            while not self.stack_in.is_empty():
                self.stack_out.push(self.stack_in.pop())
        return self.stack_out.pop()

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
qs = QueueUsingStacks()
stack_in_type = ("stack_in 是 Stack", isinstance(qs.stack_in, Stack))
stack_out_type = ("stack_out 是 Stack", isinstance(qs.stack_out, Stack))
for item in [1, 2, 3]:
    qs.enqueue(item)
lazy_transfer = ("enqueue 後 stack_out 還是空的", qs.stack_out.is_empty())
dequeue1 = ("第一次 dequeue", qs.dequeue())
transferred_all = ("dequeue 後 stack_in 已清空", qs.stack_in.is_empty())
qs.enqueue(4)
dequeue2 = ("第二次 dequeue", qs.dequeue())
dequeue3 = ("第三次 dequeue", qs.dequeue())
dequeue4 = ("第四次 dequeue", qs.dequeue())

# %%
pybryt.Value(stack_in_type, name="正確使用輸入堆疊", success_message="通過", failure_message="「stack_in 是 Stack」的結果不正確")
pybryt.Value(stack_out_type, name="正確使用輸出堆疊", success_message="通過", failure_message="「stack_out 是 Stack」的結果不正確")
pybryt.Value(lazy_transfer, name="正確延遲轉移元素", success_message="通過", failure_message="「enqueue 後 stack_out 還是空的」的結果不正確")
pybryt.Value(dequeue1, name="第一次取出順序正確", success_message="通過", failure_message="「第一次 dequeue」的結果不正確")
pybryt.Value(transferred_all, name="正確轉移全部元素", success_message="通過", failure_message="「dequeue 後 stack_in 已清空」的結果不正確")
pybryt.Value(dequeue2, name="第二次取出順序正確", success_message="通過", failure_message="「第二次 dequeue」的結果不正確")
pybryt.Value(dequeue3, name="第三次取出順序正確", success_message="通過", failure_message="「第三次 dequeue」的結果不正確")
pybryt.Value(dequeue4, name="第四次取出順序正確", success_message="通過", failure_message="「第四次 dequeue」的結果不正確")
