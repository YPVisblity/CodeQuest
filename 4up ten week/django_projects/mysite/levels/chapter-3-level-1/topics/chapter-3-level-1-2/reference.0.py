# chapter-3-level-1-2 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-3-level-1-2 編成 references/chapter-3-level-1-2.0.pkl
import matplotlib
import matplotlib.pyplot as plt
import pybryt

def plot_compare_investment(months, stock_values, fund_values):
    fig, ax = plt.subplots()
    ax.plot(months, stock_values, label='股票')
    ax.plot(months, fund_values, label='基金')
    ax.legend()
    return ax

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
ax1 = plot_compare_investment([1, 2, 3, 4], [100, 120, 90, 150], [80, 85, 95, 110])
legend_box1 = ax1.get_legend()
legend1 = ("第一組圖例", [text.get_text() for text in legend_box1.get_texts()] if legend_box1 else [])
lines1 = ("第一組線條數量", len(ax1.lines))
line_data1 = ("第一組線條資料", [(list(line.get_xdata()), list(line.get_ydata())) for line in ax1.lines])
ax2 = plot_compare_investment([1, 2, 3], [50, 60, 55], [70, 65, 80])
legend_box2 = ax2.get_legend()
legend2 = ("第二組圖例", [text.get_text() for text in legend_box2.get_texts()] if legend_box2 else [])
lines2 = ("第二組線條數量", len(ax2.lines))
line_data2 = ("第二組線條資料", [(list(line.get_xdata()), list(line.get_ydata())) for line in ax2.lines])

# %%
pybryt.Value(legend1, name="圖例正確標示股票與基金", success_message="通過", failure_message="「第一組圖例」的結果不正確")
pybryt.Value(lines1, name="正確畫出兩條線", success_message="通過", failure_message="「第一組線條數量」的結果不正確")
pybryt.Value(line_data1, name="第一組折線資料正確", success_message="通過", failure_message="「第一組線條資料」的結果不正確")
pybryt.Value(legend2, name="換一組資料後圖例仍正確", success_message="通過", failure_message="「第二組圖例」的結果不正確")
pybryt.Value(lines2, name="第二組折線數量正確", success_message="通過", failure_message="「第二組線條數量」的結果不正確")
pybryt.Value(line_data2, name="第二組折線資料正確", success_message="通過", failure_message="「第二組線條資料」的結果不正確")
