# chapter-2-bonus-1-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-2-bonus-1-1 編成 references/chapter-2-bonus-1-1.0.pkl
import pybryt

# %%
class BSTNode:
    def __init__(self, data):
        self.data = data
        self.left = None
        self.right = None

def insert(root, data):
    if root is None:
        return BSTNode(data)
    if data < root.data:
        root.left = insert(root.left, data)
    elif data > root.data:
        root.right = insert(root.right, data)
    return root

def search(root, target):
    if root is None:
        return False
    if target == root.data:
        return True
    if target < root.data:
        return search(root.left, target)
    return search(root.right, target)

# %% tests
# insert() 來自題目提供的範例程式；樹的內容在這裡自己建，不依賴學生 Notebook 裡的 bst_root
test_tree = None
for node_value in [8, 3, 10, 1, 6, 14]:
    test_tree = insert(test_tree, node_value)
# 答案只有 True / False，前面加上搜尋的數字，才分得出是哪一次搜尋答對
found_middle = ("search 6", search(test_tree, 6))
found_leaf = ("search 14", search(test_tree, 14))
missing_large = ("search 100", search(test_tree, 100))
missing_small = ("search 0", search(test_tree, 0))

# %%
pybryt.Value(found_middle, name="找到正確的中間節點", success_message="通過", failure_message="樹裡有 6，search 應回傳 True")
pybryt.Value(found_leaf, name="找到正確的葉節點", success_message="通過", failure_message="樹裡有 14，search 應回傳 True")
pybryt.Value(missing_large, name="正確判斷較大的值不存在", success_message="通過", failure_message="樹裡沒有 100，search 應回傳 False")
pybryt.Value(missing_small, name="正確判斷較小的值不存在", success_message="通過", failure_message="樹裡沒有 0，search 應回傳 False")
