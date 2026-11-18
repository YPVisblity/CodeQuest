# chapter-3-level-2-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-3-level-2-1 編成 references/chapter-3-level-2-1.0.pkl
import pybryt

def verify_download(file_info):
    if not file_info['filename'].endswith('.mp4'):
        return 'Error:格式錯誤'
    if file_info['size'] <= 0:
        return 'Error:檔案損毀'
    if not file_info['checksum_valid']:
        return 'Error:校驗失敗'
    return 'OK:下載成功'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
case1 = ("完整的 mp4", verify_download({"filename": "lesson01.mp4", "size": 15420, "checksum_valid": True}))
case2 = ("不是 mp4", verify_download({"filename": "lesson02.txt", "size": 8300, "checksum_valid": True}))
case3 = ("檔案大小為 0", verify_download({"filename": "lesson03.mp4", "size": 0, "checksum_valid": True}))
case4 = ("校驗碼錯誤", verify_download({"filename": "lesson04.mp4", "size": 12000, "checksum_valid": False}))
case5 = ("格式、大小、校驗碼都有問題", verify_download({"filename": "lesson05.txt", "size": 0, "checksum_valid": False}))

# %%
pybryt.Value(case1, name="正確判定完整檔案", success_message="通過", failure_message="「完整的 mp4」的結果不正確")
pybryt.Value(case2, name="正確偵測非mp4格式", success_message="通過", failure_message="「不是 mp4」的結果不正確")
pybryt.Value(case3, name="正確偵測檔案大小異常", success_message="通過", failure_message="「檔案大小為 0」的結果不正確")
pybryt.Value(case4, name="正確偵測校驗碼異常", success_message="通過", failure_message="「校驗碼錯誤」的結果不正確")
pybryt.Value(case5, name="正確依優先順序（格式錯誤>檔案損毀>校驗失敗）回傳", success_message="通過", failure_message="「格式、大小、校驗碼都有問題」的結果不正確")
