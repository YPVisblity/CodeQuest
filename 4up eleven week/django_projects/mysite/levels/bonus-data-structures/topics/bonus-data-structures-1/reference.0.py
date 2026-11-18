# bonus-data-structures-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py bonus-data-structures-1 編成 references/bonus-data-structures-1.0.pkl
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
        if index < 0:
            raise IndexError('索引不可為負數 (Index cannot be negative)')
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

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
sll = SinglyLinkedList()
for item in [10, 20, 30]:
    sll.append(item)
after_append = ("append 三個元素後", sll.to_list())
sll.insert_at(1, 15)
after_insert = ("insert_at(1, 15) 後", sll.to_list())
sll.delete_by_value(15)
after_delete = ("delete_by_value(15) 後", sll.to_list())

# %%
pybryt.Value(after_append, name="append三個元素後的串列正確", success_message="通過", failure_message="「append 三個元素後」的結果不正確")
pybryt.Value(after_insert, name="insert_at後的串列正確", success_message="通過", failure_message="「insert_at(1, 15) 後」的結果不正確")
pybryt.Value(after_delete, name="delete_by_value後的串列正確", success_message="通過", failure_message="「delete_by_value(15) 後」的結果不正確")
