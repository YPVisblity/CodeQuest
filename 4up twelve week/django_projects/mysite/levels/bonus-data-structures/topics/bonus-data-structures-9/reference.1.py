# bonus-data-structures-9 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-9 編成 references/bonus-data-structures-9.1.pkl
import pybryt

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

def inorder_values(node, result=None):
    if result is None:
        result = []
    if node is not None:
        inorder_values(node.left, result)
        result.append(node.data)
        inorder_values(node.right, result)
    return result

def search(root, target):
    """在 BST 中搜尋 target 是否存在，回傳 True 或 False"""
    if root is None:
        return False
    if target == root.data:
        return True
    elif target < root.data:
        return search(root.left, target)
    else:
        return search(root.right, target)

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
test_tree = None
for node_value in [20, 9, 31, 4, 15, 40]:
    test_tree = insert(test_tree, node_value)
search1 = ("search 15", search(test_tree, 15))
search2 = ("search 40", search(test_tree, 40))
search3 = ("search 99", search(test_tree, 99))
search4 = ("search 2", search(test_tree, 2))

# %%
pybryt.Value(search1, name="找到正確的中間節點", success_message="通過", failure_message="「search 15」的結果不正確")
pybryt.Value(search2, name="找到正確的葉節點", success_message="通過", failure_message="「search 40」的結果不正確")
pybryt.Value(search3, name="正確判斷較大的值不存在", success_message="通過", failure_message="「search 99」的結果不正確")
pybryt.Value(search4, name="正確判斷較小的值不存在", success_message="通過", failure_message="「search 2」的結果不正確")
