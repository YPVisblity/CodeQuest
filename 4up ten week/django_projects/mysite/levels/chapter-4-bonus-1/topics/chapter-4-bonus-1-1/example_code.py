# 範例：AI 寫的感測器趨勢圖（有Bug，僅供參考，勿直接使用）
import matplotlib.pyplot as plt

def buggy_plot_sensor_trend(readings):
    hours = [r["hour"] for r in readings if r["value"]]     # Bug：數值為 0 的正常資料也被丟掉
    values = [r["value"] for r in readings if r["value"]]
    fig, ax = plt.subplots()
    ax.plot(hours, values)
    ax.set_xlim(0, 24)                                       # Bug：座標範圍寫死
    ax.set_ylim(0, 50)
    ax.set_title("平均：" + str(round(sum(values) / len(values), 2)))  # Bug：沒有資料時會除以零
    return ax

sample_readings = [
    {"hour": 8, "value": 20},
    {"hour": 9, "value": None},
    {"hour": 10, "value": 0},
    {"hour": 11, "value": 35},
    {"hour": 12, "value": 28},
]

# 試著執行看看會發生什麼事：
ax = buggy_plot_sensor_trend(sample_readings)
print("AI 畫出的時間點：", list(ax.lines[0].get_xdata()))   # 10 點那筆數值 0 的資料不見了
print("AI 設定的 X 軸範圍：", ax.get_xlim())                # 跟實際資料 (8, 12) 對不起來
