# bonus-data-structures-12 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py bonus-data-structures-12 編成 references/bonus-data-structures-12.0.pkl
import pybryt
from collections import deque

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

def shortest_path(graph, start, end):
    """利用 BFS 找出 start 到 end 的最短路徑，回傳節點 list；不連通則回傳 None"""
    if start == end:
        return [start]
    visited = {start}
    queue = deque([start])
    predecessor = {start: None}
    while queue:
        node = queue.popleft()
        for neighbor in graph[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                predecessor[neighbor] = node
                if neighbor == end:
                    path = []
                    step = end
                    while step is not None:
                        path.append(step)
                        step = predecessor[step]
                    path.reverse()
                    return path
                queue.append(neighbor)
    return None

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
graph = {"A": ["B", "C"], "B": ["A", "D"], "C": ["A", "D"], "D": ["B", "C", "E"], "E": ["D"]}
path = shortest_path(graph, "A", "E")
shortest_path_valid = ("A 到 E 的最短路徑", path in [["A", "B", "D", "E"], ["A", "C", "D", "E"]])
same_node = ("起點等於終點", shortest_path(graph, "A", "A"))
isolated = dict(graph)
isolated["E"] = []
unreachable = ("到不了的節點", shortest_path(isolated, "E", "A"))

# %%
pybryt.Value(shortest_path_valid, name="找到一條合法的最短路徑", success_message="通過", failure_message="「A 到 E 的最短路徑」的結果不正確")
pybryt.Value(same_node, name="起點等於終點時正確回傳", success_message="通過", failure_message="「起點等於終點」的結果不正確")
pybryt.Value(unreachable, name="正確處理無法到達的節點", success_message="通過", failure_message="「到不了的節點」的結果不正確")
