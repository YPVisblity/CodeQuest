# bonus-data-structures-4 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py bonus-data-structures-4 編成 references/bonus-data-structures-4.0.pkl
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

def infix_to_postfix(expression):
    """將中序表達式轉換為後序表達式，只需處理 + - * / 與括號"""
    precedence = {'+': 1, '-': 1, '*': 2, '/': 2}
    stack = Stack()
    output = []
    for char in expression:
        if char.isspace():
            continue
        if char.isalnum():
            output.append(char)
        elif char == '(':
            stack.push(char)
        elif char == ')':
            while not stack.is_empty() and stack.peek() != '(':
                output.append(stack.pop())
            stack.pop()
        elif char in precedence:
            while not stack.is_empty() and stack.peek() in precedence and (precedence[stack.peek()] >= precedence[char]):
                output.append(stack.pop())
            stack.push(char)
    while not stack.is_empty():
        output.append(stack.pop())
    return ''.join(output)

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
parentheses = ("有括號的式子", infix_to_postfix("(A+B)*C"))
precedence = ("先乘後加", infix_to_postfix("A+B*C"))

# %%
pybryt.Value(parentheses, name="含括號的中序式轉換正確", success_message="通過", failure_message="「有括號的式子」的結果不正確")
pybryt.Value(precedence, name="運算優先順序處理正確", success_message="通過", failure_message="「先乘後加」的結果不正確")
