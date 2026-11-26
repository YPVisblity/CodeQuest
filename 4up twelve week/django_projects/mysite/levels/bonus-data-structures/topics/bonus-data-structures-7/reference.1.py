# bonus-data-structures-7 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-7 編成 references/bonus-data-structures-7.1.pkl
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

def inorder(node, result=None):
    """中序走訪：左子樹 -> 根 -> 右子樹"""
    if result is None:
        result = []
    if node is not None:
        inorder(node.left, result)
        result.append(node.data)
        inorder(node.right, result)
    return result

def postorder(node, result=None):
    """後序走訪：左子樹 -> 右子樹 -> 根"""
    if result is None:
        result = []
    if node is not None:
        postorder(node.left, result)
        postorder(node.right, result)
        result.append(node.data)
    return result

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
root = TreeNode("M")
root.left = TreeNode("F")
root.right = TreeNode("T")
root.left.left = TreeNode("B")
root.left.right = TreeNode("H")
root.right.right = TreeNode("W")
inorder_result = ("中序走訪", inorder(root))
postorder_result = ("後序走訪", postorder(root))

# %%
pybryt.Value(inorder_result, name="中序走訪順序正確（左→根→右）", success_message="通過", failure_message="「中序走訪」的結果不正確")
pybryt.Value(postorder_result, name="後序走訪順序正確（左→右→根）", success_message="通過", failure_message="「後序走訪」的結果不正確")
