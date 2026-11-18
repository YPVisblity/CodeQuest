import matplotlib.pyplot as plt

def plot_sensor_trend(readings):
    """過濾空值後畫出感測器趨勢圖並回傳 ax；沒有有效資料時回傳 "Error:無有效資料" """
    # TODO: 請完成這個函式
    pass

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
