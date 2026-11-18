# chapter-3-level-1-3 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-3-level-1-3 編成 references/chapter-3-level-1-3.1.pkl
import matplotlib
import matplotlib.pyplot as plt
import pybryt

def create_plot(days, temperatures):
    fig, ax = plt.subplots()
    ax.plot(days, temperatures)
    ax.set_title('溫差')
    ax.set_xlabel('天數')
    ax.set_ylabel('溫度')
    return ax

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
ax1 = create_plot([1, 2, 3, 4, 5, 6], [15, 17, 16, 19, 21, 20])
count1 = ("第一組線條數量", len(ax1.lines))
data1 = ("第一組座標", [(list(line.get_xdata()), list(line.get_ydata())) for line in ax1.lines])
labels1 = ("第一組標題與軸名稱", (ax1.get_title(), ax1.get_xlabel(), ax1.get_ylabel()))
ax2 = create_plot([10, 11, 12, 13], [30, 29, 31, 33])
count2 = ("第二組線條數量", len(ax2.lines))
data2 = ("第二組座標", [(list(line.get_xdata()), list(line.get_ydata())) for line in ax2.lines])
labels2 = ("第二組標題與軸名稱", (ax2.get_title(), ax2.get_xlabel(), ax2.get_ylabel()))

# %%
pybryt.Value(count1, name="第一組折線數量正確", success_message="通過", failure_message="「第一組線條數量」的結果不正確")
pybryt.Value(data1, name="第一組折線座標正確", success_message="通過", failure_message="「第一組座標」的結果不正確")
pybryt.Value(labels1, name="第一組圖表標題與軸名稱正確", success_message="通過", failure_message="「第一組標題與軸名稱」的結果不正確")
pybryt.Value(count2, name="第二組折線數量正確", success_message="通過", failure_message="「第二組線條數量」的結果不正確")
pybryt.Value(data2, name="更換資料後仍能正確繪圖", success_message="通過", failure_message="「第二組座標」的結果不正確")
pybryt.Value(labels2, name="第二組圖表標題與軸名稱正確", success_message="通過", failure_message="「第二組標題與軸名稱」的結果不正確")
