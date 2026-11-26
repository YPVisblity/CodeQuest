# chapter-3-level-3-2 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-3-level-3-2 編成 references/chapter-3-level-3-2.1.pkl
import pybryt

def average_sensor_value(readings):
    valid = [r['value'] for r in readings if r['value'] is not None]
    if len(valid) == 0:
        return 'Error:無有效資料'
    return round(sum(valid) / len(valid), 2)

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("有兩筆空值", average_sensor_value([{"sensor": "T1", "value": 18}, {"sensor": "T2", "value": None}, {"sensor": "T3", "value": 26}, {"sensor": "T4", "value": None}, {"sensor": "T5", "value": 21}]))
case2 = ("全部是空值", average_sensor_value([{"sensor": "P1", "value": None}]))
case3 = ("數值是 0", average_sensor_value([{"sensor": "H1", "value": 0}, {"sensor": "H2", "value": None}, {"sensor": "H3", "value": 55}]))

# %%
pybryt.Value(case1, name="正確過濾並計算平均", success_message="通過", failure_message="「有兩筆空值」的結果不正確")
pybryt.Value(case2, name="正確處理除以零的邊界情況", success_message="通過", failure_message="「全部是空值」的結果不正確")
pybryt.Value(case3, name="正確計算平均值", success_message="通過", failure_message="「數值是 0」的結果不正確")
