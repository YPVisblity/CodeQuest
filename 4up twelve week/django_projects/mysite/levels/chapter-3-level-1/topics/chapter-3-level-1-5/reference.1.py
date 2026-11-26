# chapter-3-level-1-5 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-3-level-1-5 編成 references/chapter-3-level-1-5.1.pkl
import matplotlib
import matplotlib.pyplot as plt
import pybryt

def create_scatter_plot(height, weight):
    fig, ax = plt.subplots()
    ax.scatter(height, weight)
    ax.set_title('身高體重關係')
    ax.set_xlabel('身高')
    ax.set_ylabel('體重')
    return ax

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
ax1 = create_scatter_plot([152, 158, 171, 176], [47, 52, 66, 70])
points1 = ("第一組散點座標", [tuple(point) for collection in ax1.collections for point in collection.get_offsets().tolist()])
labels1 = ("第一組標題與軸名稱", (ax1.get_title(), ax1.get_xlabel(), ax1.get_ylabel()))
ax2 = create_scatter_plot([163, 168, 182], [58, 61, 80])
points2 = ("第二組散點座標", [tuple(point) for collection in ax2.collections for point in collection.get_offsets().tolist()])
labels2 = ("第二組標題與軸名稱", (ax2.get_title(), ax2.get_xlabel(), ax2.get_ylabel()))

# %%
pybryt.Value(points1, name="第一組散點座標正確", success_message="通過", failure_message="「第一組散點座標」的結果不正確")
pybryt.Value(labels1, name="第一組圖表標題與軸名稱正確", success_message="通過", failure_message="「第一組標題與軸名稱」的結果不正確")
pybryt.Value(points2, name="第二組散點座標正確", success_message="通過", failure_message="「第二組散點座標」的結果不正確")
pybryt.Value(labels2, name="第二組圖表標題與軸名稱正確", success_message="通過", failure_message="「第二組標題與軸名稱」的結果不正確")
