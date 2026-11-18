# chapter-4-level-2-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-4-level-2-1 編成 references/chapter-4-level-2-1.0.pkl
import threading
import pybryt

def play_multimedia(audio_path, video_path, audio_player, video_player):
    audio_thread = threading.Thread(target=audio_player, args=(audio_path,), name='AudioThread')
    video_thread = threading.Thread(target=video_player, args=(video_path,), name='VideoThread')
    audio_thread.start()
    video_thread.start()
    audio_thread.join()
    video_thread.join()
    return '多媒體播放完成'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
import threading

play_record = []
barrier = threading.Barrier(2)

def fake_audio_player(path):
    try:
        barrier.wait(timeout=2)
        sync_status = "同步"
    except threading.BrokenBarrierError:
        sync_status = "不同步"
    play_record.append(("audio", path, threading.current_thread().name, sync_status))

def fake_video_player(path):
    try:
        barrier.wait(timeout=2)
        sync_status = "同步"
    except threading.BrokenBarrierError:
        sync_status = "不同步"
    play_record.append(("video", path, threading.current_thread().name, sync_status))

result = ("回傳值", play_multimedia("music.mp3", "movie.mp4", fake_audio_player, fake_video_player))
threads = ("兩個執行緒的執行紀錄", sorted(play_record))

# %%
pybryt.Value(result, name="音訊與影片播放工作皆已完成", success_message="通過", failure_message="「回傳值」的結果不正確")
pybryt.Value(threads, name="成功建立AudioThread與VideoThread同步執行影音工作", success_message="通過", failure_message="「兩個執行緒的執行紀錄」的結果不正確")
