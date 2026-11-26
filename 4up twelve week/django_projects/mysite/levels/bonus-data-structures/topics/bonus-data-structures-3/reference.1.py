# bonus-data-structures-3 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-3 編成 references/bonus-data-structures-3.1.pkl
import pybryt

class Stack:

    def __init__(self):
        self.items = []

    def push(self, item):
        """將元素加入堆疊頂端"""
        self.items.append(item)

    def pop(self):
        """移除並回傳堆疊頂端的元素，若堆疊為空則回傳 None"""
        if not self.is_empty():
            return self.items.pop()
        return None

    def peek(self):
        """回傳堆疊頂端的元素但不移除，若堆疊為空則回傳 None"""
        if not self.is_empty():
            return self.items[-1]
        return None

    def is_empty(self):
        """檢查堆疊是否為空，回傳布林值"""
        return len(self.items) == 0

def is_balanced(expression):
    """利用 Stack 判斷括號是否成對匹配，回傳 True 或 False"""
    pairs = {')': '(', ']': '[', '}': '{'}
    stack = Stack()
    for char in expression:
        if char in pairs.values():
            stack.push(char)
        elif char in pairs.keys():
            if stack.is_empty():
                return False
            top_char = stack.pop()
            if pairs[char] != top_char:
                return False
    return stack.is_empty()
import sys
from collections import deque

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
stack = Stack()
stack.push(7)
stack.push(4)
peek = ("查看頂端", stack.peek())
pop1 = ("第一次 pop", stack.pop())
pop2 = ("第二次 pop", stack.pop())
empty = ("pop 完後是否為空", stack.is_empty())
balanced1 = ("成對的括號", is_balanced("{[()]}()"))
balanced2 = ("交錯的括號", is_balanced("{(})"))
balanced3 = ("沒有閉合的括號", is_balanced("[[]"))
balanced4 = ("空字串", is_balanced(""))

# %%
pybryt.Value(peek, name="正確查看堆疊頂端", success_message="通過", failure_message="「查看頂端」的結果不正確")
pybryt.Value(pop1, name="正確取出最後加入的元素", success_message="通過", failure_message="「第一次 pop」的結果不正確")
pybryt.Value(pop2, name="正確取出剩餘元素", success_message="通過", failure_message="「第二次 pop」的結果不正確")
pybryt.Value(empty, name="正確判斷空堆疊", success_message="通過", failure_message="「pop 完後是否為空」的結果不正確")
pybryt.Value(balanced1, name="正確辨識配對括號", success_message="通過", failure_message="「成對的括號」的結果不正確")
pybryt.Value(balanced2, name="正確辨識交錯括號", success_message="通過", failure_message="「交錯的括號」的結果不正確")
pybryt.Value(balanced3, name="正確辨識未閉合括號", success_message="通過", failure_message="「沒有閉合的括號」的結果不正確")
pybryt.Value(balanced4, name="正確處理空字串", success_message="通過", failure_message="「空字串」的結果不正確")
