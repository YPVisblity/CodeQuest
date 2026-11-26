# chapter-3-level-3-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-3-level-3-1 編成 references/chapter-3-level-3-1.0.pkl
import pybryt

def clean_sensor_data(readings):
    return [r for r in readings if r['value'] is not None]

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("有一筆空值", clean_sensor_data([{"sensor": "A", "value": 20}, {"sensor": "B", "value": None}, {"sensor": "C", "value": 30}]))
case2 = ("全部是空值", clean_sensor_data([{"sensor": "X", "value": None}, {"sensor": "Y", "value": None}]))
case3 = ("數值是 0", clean_sensor_data([{"sensor": "Z1", "value": 0}, {"sensor": "Z2", "value": 100}]))

# %%
pybryt.Value(case1, name="正確過濾None，保留其他數值", success_message="通過", failure_message="「有一筆空值」的結果不正確")
pybryt.Value(case2, name="正確處理全空的情況", success_message="通過", failure_message="「全部是空值」的結果不正確")
pybryt.Value(case3, name="正確保留數值0", success_message="通過", failure_message="「數值是 0」的結果不正確")
