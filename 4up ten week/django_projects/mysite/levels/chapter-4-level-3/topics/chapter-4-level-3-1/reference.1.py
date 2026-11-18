# chapter-4-level-3-1 參考答案，第 1 組（學生 id 除以 2 餘 1 時使用）
# 用 python build_references.py chapter-4-level-3-1 編成 references/chapter-4-level-3-1.1.pkl
import pybryt

def create_voice_announcement(text, output_path, tts_factory):
    if not isinstance(text, str) or not text.strip():
        return 'Error:文字不可為空'
    if not isinstance(output_path, str) or not output_path.lower().endswith('.mp3'):
        return 'Error:檔案格式錯誤'
    tts = tts_factory(text=text.strip(), lang='zh-TW')
    tts.save(output_path)
    return '語音建立完成'

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
tts_record = {}

class FakeTTS:
    def __init__(self, text, lang):
        tts_record.update(text=text, lang=lang)

    def save(self, path):
        tts_record["saved_path"] = path

valid = ("正常文字", create_voice_announcement("  系統即將關機  ", "shutdown.mp3", FakeTTS))
tts_parameters = ("傳給語音物件的參數", dict(tts_record))
empty = ("空白文字", create_voice_announcement("   ", "blank.mp3", FakeTTS))
invalid_extension = ("副檔名不是 mp3", create_voice_announcement("公告", "notice.ogg", FakeTTS))

# %%
pybryt.Value(valid, name="文字轉語音流程執行完成", success_message="通過", failure_message="「正常文字」的結果不正確")
pybryt.Value(tts_parameters, name="正確傳入繁體中文文字、zh-TW語言及MP3路徑", success_message="通過", failure_message="「傳給語音物件的參數」的結果不正確")
pybryt.Value(empty, name="正確阻止空白文字轉換成語音", success_message="通過", failure_message="「空白文字」的結果不正確")
pybryt.Value(invalid_extension, name="正確阻止非MP3格式的輸出", success_message="通過", failure_message="「副檔名不是 mp3」的結果不正確")
