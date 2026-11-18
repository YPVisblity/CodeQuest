# chapter-3-level-1-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-3-level-1-1 編成 references/chapter-3-level-1-1.0.pkl
import matplotlib
import matplotlib.pyplot as plt
import pybryt

def plot_investment(months, values):
    fig, ax = plt.subplots()
    ax.plot(months, values)
    ax.set_xlim(min(months), max(months))
    ax.set_ylim(min(values), max(values))
    return ax

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
ax1 = plot_investment([1, 2, 3, 4, 5, 6], [100, 120, 90, 150, 200, 180])
xlim1 = ("第一組 X 軸範圍", tuple(float(x) for x in ax1.get_xlim()))
ylim1 = ("第一組 Y 軸範圍", tuple(float(y) for y in ax1.get_ylim()))
ax2 = plot_investment([1, 2, 3], [50, 80, 60])
xlim2 = ("第二組 X 軸範圍", tuple(float(x) for x in ax2.get_xlim()))
ylim2 = ("第二組 Y 軸範圍", tuple(float(y) for y in ax2.get_ylim()))

# %%
pybryt.Value(xlim1, name="X軸範圍正確對應到資料的月份範圍", success_message="通過", failure_message="「第一組 X 軸範圍」的結果不正確")
pybryt.Value(ylim1, name="Y軸範圍正確對應到資料的數值範圍", success_message="通過", failure_message="「第一組 Y 軸範圍」的結果不正確")
pybryt.Value(xlim2, name="換一組資料後X軸範圍仍正確，證明沒有寫死", success_message="通過", failure_message="「第二組 X 軸範圍」的結果不正確")
pybryt.Value(ylim2, name="換一組資料後Y軸範圍仍正確", success_message="通過", failure_message="「第二組 Y 軸範圍」的結果不正確")
