# bonus-data-structures-2 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-2 編成 references/bonus-data-structures-2.1.pkl
import pybryt

class Node:

    def __init__(self, data):
        self.data = data
        self.next = None

class SinglyLinkedList:

    def __init__(self):
        self.head = None

    def append(self, data):
        new_node = Node(data)
        if not self.head:
            self.head = new_node
            return
        current = self.head
        while current.next:
            current = current.next
        current.next = new_node

    def insert_at(self, index, data):
        new_node = Node(data)
        if index == 0:
            new_node.next = self.head
            self.head = new_node
            return
        current = self.head
        count = 0
        while current and count < index - 1:
            current = current.next
            count += 1
        if current is None:
            raise IndexError('索引超出範圍 (Index out of bounds)')
        new_node.next = current.next
        current.next = new_node

    def delete_by_value(self, data):
        if not self.head:
            return
        if self.head.data == data:
            self.head = self.head.next
            return
        current = self.head
        while current.next:
            if current.next.data == data:
                current.next = current.next.next
                return
            current = current.next

    def to_list(self):
        result = []
        current = self.head
        while current:
            result.append(current.data)
            current = current.next
        return result

class SinglyLinkedListAdvanced(SinglyLinkedList):

    def reverse(self):
        """將串列反轉（原地反轉節點的 next 指標，不是回傳反轉後的 list）"""
        prev = None
        current = self.head
        while current is not None:
            next_node = current.next
            current.next = prev
            prev = current
            current = next_node
        self.head = prev

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
sll = SinglyLinkedListAdvanced()
for item in [7, 3, 9, 1, 5]:
    sll.append(item)
sll.reverse()
reversed_list = ("反轉 7, 3, 9, 1, 5", sll.to_list())

# %%
pybryt.Value(reversed_list, name="串列反轉正確", success_message="通過", failure_message="「反轉 7, 3, 9, 1, 5」的結果不正確")
