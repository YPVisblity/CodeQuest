def summarize_log(filename):
    """讀取任務日誌並回傳統計 dict；檔案不存在時回傳 "Error:找不到檔案" """
    # TODO: 請完成這個函式
    pass

# ===== 自我檢查 =====
assert summarize_log(sample_log_path) == {"count": 3, "total": 247, "best": "NOVA", "bad_lines": 2}
assert summarize_log("不存在的日誌.txt") == "Error:找不到檔案"

print("恭喜！自我檢查全部通過，可以提交評測。")
