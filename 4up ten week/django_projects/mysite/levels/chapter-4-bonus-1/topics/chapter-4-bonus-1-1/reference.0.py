# chapter-4-bonus-1-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-4-bonus-1-1 編成 references/chapter-4-bonus-1-1.0.pkl
import pybryt
import matplotlib.pyplot as plt

def plot_sensor_trend(readings):
    valid = [r for r in readings if r["value"] is not None]
    if len(valid) == 0:
        return "Error:無有效資料"
    hours = [r["hour"] for r in valid]
    values = [r["value"] for r in valid]
    average = round(sum(values) / len(values), 2)

    fig, ax = plt.subplots()
    ax.plot(hours, values)
    ax.set_xlim(min(hours), max(hours))
    ax.set_ylim(min(values), max(values))
    ax.set_title("平均：" + str(average))
    return ax

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
ax1 = plot_sensor_trend([{"hour": 8, "value": 20}, {"hour": 9, "value": None}, {"hour": 10, "value": 0}, {"hour": 11, "value": 35}, {"hour": 12, "value": 28}])
data1 = ("第一組折線資料", [(list(line.get_xdata()), list(line.get_ydata())) for line in ax1.lines])
limits1 = ("第一組座標範圍", (tuple(float(x) for x in ax1.get_xlim()), tuple(float(y) for y in ax1.get_ylim())))
title1 = ("第一組標題", ax1.get_title())
ax2 = plot_sensor_trend([{"hour": 15, "value": None}, {"hour": 13, "value": 18}, {"hour": 17, "value": 30}, {"hour": 14, "value": None}, {"hour": 16, "value": 24}])
data2 = ("第二組折線資料", [(list(line.get_xdata()), list(line.get_ydata())) for line in ax2.lines])
limits2 = ("第二組座標範圍", (tuple(float(x) for x in ax2.get_xlim()), tuple(float(y) for y in ax2.get_ylim())))
title2 = ("第二組標題", ax2.get_title())
all_none = ("全部是空值", plot_sensor_trend([{"hour": 8, "value": None}, {"hour": 9, "value": None}]))
empty = ("沒有資料", plot_sensor_trend([]))

# %%
pybryt.Value(data1, name="正確過濾空值並保留數值0的資料", success_message="通過", failure_message="「第一組折線資料」的結果不正確")
pybryt.Value(limits1, name="座標範圍依有效資料動態設定", success_message="通過", failure_message="「第一組座標範圍」的結果不正確")
pybryt.Value(title1, name="標題正確顯示平均值", success_message="通過", failure_message="「第一組標題」的結果不正確")
pybryt.Value(data2, name="折線資料保持原始順序", success_message="通過", failure_message="「第二組折線資料」的結果不正確")
pybryt.Value(limits2, name="時間順序打亂時仍以最小與最大值設定範圍", success_message="通過", failure_message="「第二組座標範圍」的結果不正確")
pybryt.Value(title2, name="換一組資料後平均值仍正確", success_message="通過", failure_message="「第二組標題」的結果不正確")
pybryt.Value(all_none, name="全部為空值時正確回傳錯誤訊息", success_message="通過", failure_message="「全部是空值」的結果不正確")
pybryt.Value(empty, name="空資料時正確回傳錯誤訊息", success_message="通過", failure_message="「沒有資料」的結果不正確")
