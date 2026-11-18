# chapter-3-level-2-2 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-3-level-2-2 編成 references/chapter-3-level-2-2.0.pkl
import pybryt

def verify_download(file_info):
    if not file_info['filename'].endswith('.mp4'):
        return 'Error:格式錯誤'
    if file_info['size'] <= 0:
        return 'Error:檔案損毀'
    if not file_info['checksum_valid']:
        return 'Error:校驗失敗'
    return 'OK:下載成功'

def verify_video_library(file_list):
    total = len(file_list)
    success = 0
    failed = []
    for f in file_list:
        result = verify_download(f)
        if result == 'OK:下載成功':
            success += 1
        else:
            failed.append(f['filename'])
    return {'total': total, 'success': success, 'failed': failed}

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
files = [
    {"filename": "lesson01.mp4", "size": 15420, "checksum_valid": True},
    {"filename": "lesson02.txt", "size": 8300, "checksum_valid": True},
    {"filename": "lesson03.mp4", "size": 0, "checksum_valid": True},
    {"filename": "lesson04.mp4", "size": 12000, "checksum_valid": False},
    {"filename": "lesson05.txt", "size": 0, "checksum_valid": False},
]
mixed = ("有成功也有失敗", verify_video_library(files))
all_valid = ("全部成功", verify_video_library([{"filename": "a.mp4", "size": 100, "checksum_valid": True}, {"filename": "b.mp4", "size": 200, "checksum_valid": True}]))
empty = ("空的影片庫", verify_video_library([]))

# %%
pybryt.Value(mixed, name="正確統計成功與失敗的影片", success_message="通過", failure_message="「有成功也有失敗」的結果不正確")
pybryt.Value(all_valid, name="正確統計全部成功的情況", success_message="通過", failure_message="「全部成功」的結果不正確")
pybryt.Value(empty, name="正確處理空影片庫的情況", success_message="通過", failure_message="「空的影片庫」的結果不正確")
