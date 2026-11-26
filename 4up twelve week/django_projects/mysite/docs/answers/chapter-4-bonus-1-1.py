# 解鎖挑戰：感測器趨勢圖
import matplotlib.pyplot as plt

def plot_sensor_trend(readings):
    """過濾空值後畫出感測器趨勢圖並回傳 ax；沒有有效資料時回傳 "Error:無有效資料" """
    valid = [r for r in readings if r["value"] is not None]   # 0 是正常資料，要用 is not None
    if not valid:
        return "Error:無有效資料"

    hours = [r["hour"] for r in valid]
    values = [r["value"] for r in valid]

    fig, ax = plt.subplots()
    ax.plot(hours, values)
    ax.set_xlim(min(hours), max(hours))     # hour 不一定照順序，用最小/最大值
    ax.set_ylim(min(values), max(values))
    ax.set_title("平均：" + str(round(sum(values) / len(values), 2)))
    return ax

# ===== 自我檢查 =====
ax = plot_sensor_trend(sample_readings)
assert list(ax.lines[0].get_xdata()) == [8, 10, 11, 12]
assert list(ax.lines[0].get_ydata()) == [20, 0, 35, 28]
assert ax.get_xlim() == (8.0, 12.0)
assert ax.get_ylim() == (0.0, 35.0)
assert ax.get_title() == "平均：20.75"
assert plot_sensor_trend([{"hour": 8, "value": None}]) == "Error:無有效資料"
assert plot_sensor_trend([]) == "Error:無有效資料"

print("恭喜！自我檢查全部通過，可以提交評測。")
