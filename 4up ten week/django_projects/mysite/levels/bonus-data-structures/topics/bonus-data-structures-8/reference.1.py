# bonus-data-structures-8 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-8 編成 references/bonus-data-structures-8.1.pkl
import pybryt

class TreeNode:

    def __init__(self, data):
        self.data = data
        self.left = None
        self.right = None

def preorder(node, result=None):
    if result is None:
        result = []
    if node is not None:
        result.append(node.data)
        preorder(node.left, result)
        preorder(node.right, result)
    return result
from collections import deque

def level_order(root):
    """層序走訪，回傳依層次由上到下、由左到右排列的資料 list"""
    result = []
    if root is None:
        return result
    queue = deque([root])
    while queue:
        node = queue.popleft()
        result.append(node.data)
        if node.left is not None:
            queue.append(node.left)
        if node.right is not None:
            queue.append(node.right)
    return result

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
root = TreeNode("M")
root.left = TreeNode("F")
root.right = TreeNode("T")
root.left.left = TreeNode("B")
root.left.right = TreeNode("H")
root.right.right = TreeNode("W")
level_order_result = ("層序走訪", level_order(root))
empty_tree = ("空樹", level_order(None))

# %%
pybryt.Value(level_order_result, name="層序走訪順序正確", success_message="通過", failure_message="「層序走訪」的結果不正確")
pybryt.Value(empty_tree, name="正確處理空樹", success_message="通過", failure_message="「空樹」的結果不正確")
