# chapter-3-level-1-4 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-3-level-1-4 編成 references/chapter-3-level-1-4.0.pkl
import matplotlib
import matplotlib.pyplot as plt
import pybryt

def create_bar_chart(fruit, price):
    fig, ax = plt.subplots()
    ax.bar(fruit, price)
    ax.set_title('水果價格')
    ax.set_xlabel('水果')
    ax.set_ylabel('價錢')
    return ax

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
ax1 = create_bar_chart(["Apple", "Banana", "Orange", "Grape"], [30, 45, 25, 40])
heights1 = ("第一組長條高度", [float(bar.get_height()) for bar in ax1.patches])
fruits1 = ("第一組水果名稱", [label.get_text() for label in ax1.get_xticklabels()])
labels1 = ("第一組標題與軸名稱", (ax1.get_title(), ax1.get_xlabel(), ax1.get_ylabel()))
ax2 = create_bar_chart(["Mango", "Peach"], [50, 35])
heights2 = ("第二組長條高度", [float(bar.get_height()) for bar in ax2.patches])
fruits2 = ("第二組水果名稱", [label.get_text() for label in ax2.get_xticklabels()])
labels2 = ("第二組標題與軸名稱", (ax2.get_title(), ax2.get_xlabel(), ax2.get_ylabel()))

# %%
pybryt.Value(heights1, name="第一組長條高度正確", success_message="通過", failure_message="「第一組長條高度」的結果不正確")
pybryt.Value(fruits1, name="第一組水果名稱正確", success_message="通過", failure_message="「第一組水果名稱」的結果不正確")
pybryt.Value(labels1, name="第一組圖表標題與軸名稱正確", success_message="通過", failure_message="「第一組標題與軸名稱」的結果不正確")
pybryt.Value(heights2, name="第二組長條高度正確", success_message="通過", failure_message="「第二組長條高度」的結果不正確")
pybryt.Value(fruits2, name="第二組水果名稱正確", success_message="通過", failure_message="「第二組水果名稱」的結果不正確")
pybryt.Value(labels2, name="第二組圖表標題與軸名稱正確", success_message="通過", failure_message="「第二組標題與軸名稱」的結果不正確")
