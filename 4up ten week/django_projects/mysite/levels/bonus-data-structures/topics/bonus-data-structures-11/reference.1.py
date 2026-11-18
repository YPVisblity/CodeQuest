# bonus-data-structures-11 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py bonus-data-structures-11 編成 references/bonus-data-structures-11.1.pkl
import pybryt

def dfs(graph, start, visited=None, result=None):
    if visited is None:
        visited = set()
        result = []
    visited.add(start)
    result.append(start)
    for neighbor in graph[start]:
        if neighbor not in visited:
            dfs(graph, neighbor, visited, result)
    return result
from collections import deque

def bfs(graph, start):
    """廣度優先搜尋，回傳依拜訪順序排列的節點 list"""
    visited = {start}
    result = []
    queue = deque([start])
    while queue:
        node = queue.popleft()
        result.append(node)
        for neighbor in graph[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append(neighbor)
    return result

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
graph = {"S": ["T", "U", "V"], "T": ["S", "W"], "U": ["S"], "V": ["S", "W"], "W": ["T", "V", "X"], "X": ["W"]}
bfs_order = ("從 S 開始", bfs(graph, "S"))

# %%
pybryt.Value(bfs_order, name="BFS 拜訪順序正確", success_message="通過", failure_message="「從 S 開始」的結果不正確")
