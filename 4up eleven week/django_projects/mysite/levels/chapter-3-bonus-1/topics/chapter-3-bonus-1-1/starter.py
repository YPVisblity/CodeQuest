def summarize_log(filename):
    # TODO: 讀取日誌並回傳統計結果
    pass


# ===== 自我檢查 =====
assert summarize_log(sample_log_path) == {"count": 3, "total": 247, "best": "NOVA", "bad_lines": 2}
assert summarize_log(sample_log_path.with_name("不存在的日誌.txt")) == "Error:找不到檔案"

print("恭喜！自我檢查全部通過，可以提交評測。")
