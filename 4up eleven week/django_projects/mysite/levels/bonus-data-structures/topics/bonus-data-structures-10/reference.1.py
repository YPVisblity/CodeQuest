# bonus-data-structures-10 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-10 編成 references/bonus-data-structures-10.1.pkl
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

def find_min(node):
    """回傳以 node 為根的子樹中，資料值最小的節點"""
    current = node
    while current.left is not None:
        current = current.left
    return current

def delete_node(root, data):
    """刪除 BST 中資料值等於 data 的節點，回傳刪除後的樹根"""
    if root is None:
        return root
    if data < root.data:
        root.left = delete_node(root.left, data)
    elif data > root.data:
        root.right = delete_node(root.right, data)
    else:
        if root.left is None:
            return root.right
        elif root.right is None:
            return root.left
        successor = find_min(root.right)
        root.data = successor.data
        root.right = delete_node(root.right, successor.data)
    return root

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
root = None
for node_value in [20, 9, 31, 4, 15, 40, 12, 17]:
    root = insert(root, node_value)
root = delete_node(root, 9)
two_children = ("刪除有兩個子節點的 9", inorder_values(root))
root = delete_node(root, 40)
leaf = ("再刪除葉節點 40", inorder_values(root))

# %%
pybryt.Value(two_children, name="正確刪除有兩個子節點的節點", success_message="通過", failure_message="「刪除有兩個子節點的 9」的結果不正確")
pybryt.Value(leaf, name="正確刪除葉節點/單一子節點的節點", success_message="通過", failure_message="「再刪除葉節點 40」的結果不正確")
