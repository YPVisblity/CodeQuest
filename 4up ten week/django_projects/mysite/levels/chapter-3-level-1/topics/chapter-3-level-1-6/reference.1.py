# chapter-3-level-1-6 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-3-level-1-6 編成 references/chapter-3-level-1-6.1.pkl
import matplotlib
import matplotlib.pyplot as plt
import pybryt

def create_pie_chart(activity, hours):
    fig, ax = plt.subplots()
    ax.pie(hours, labels=activity)
    ax.set_title('一天時間分配')
    return ax

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
ax1 = create_pie_chart(["通勤", "工作", "休息"], [2, 9, 13])
count1 = ("第一組區塊數量", len(ax1.patches))
labels1 = ("第一組活動標籤", [text.get_text() for text in ax1.texts if text.get_text()])
ratios1 = ("第一組比例", [round(float(wedge.theta2 - wedge.theta1) / 360, 6) for wedge in ax1.patches])
title1 = ("第一組標題", ax1.get_title())
ax2 = create_pie_chart(["閱讀", "遊戲", "運動", "家事"], [2, 3, 1, 2])
count2 = ("第二組區塊數量", len(ax2.patches))
labels2 = ("第二組活動標籤", [text.get_text() for text in ax2.texts if text.get_text()])
ratios2 = ("第二組比例", [round(float(wedge.theta2 - wedge.theta1) / 360, 6) for wedge in ax2.patches])
title2 = ("第二組標題", ax2.get_title())

# %%
pybryt.Value(count1, name="第一組圓餅區塊數量正確", success_message="通過", failure_message="「第一組區塊數量」的結果不正確")
pybryt.Value(labels1, name="第一組活動標籤正確", success_message="通過", failure_message="「第一組活動標籤」的結果不正確")
pybryt.Value(ratios1, name="第一組活動比例正確", success_message="通過", failure_message="「第一組比例」的結果不正確")
pybryt.Value(title1, name="第一組圖表標題正確", success_message="通過", failure_message="「第一組標題」的結果不正確")
pybryt.Value(count2, name="第二組圓餅區塊數量正確", success_message="通過", failure_message="「第二組區塊數量」的結果不正確")
pybryt.Value(labels2, name="第二組活動標籤正確", success_message="通過", failure_message="「第二組活動標籤」的結果不正確")
pybryt.Value(ratios2, name="第二組活動比例正確", success_message="通過", failure_message="「第二組比例」的結果不正確")
pybryt.Value(title2, name="第二組圖表標題正確", success_message="通過", failure_message="「第二組標題」的結果不正確")
