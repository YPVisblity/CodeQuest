# 解鎖挑戰：任務日誌統計
def summarize_log(filename):
    """讀取任務日誌並回傳統計 dict；檔案不存在時回傳 "Error:找不到檔案" """
    try:
        f = open(filename, encoding="utf-8")
    except FileNotFoundError:
        return "Error:找不到檔案"

    count = 0
    total = 0
    best = None
    best_score = None
    bad_lines = 0
    with f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                name, score = line.split(",")   # 段數不是 2 會丟出 ValueError
                score = int(score)              # 不是整數也會丟出 ValueError
            except ValueError:
                bad_lines += 1
                continue
            name = name.strip()
            count += 1
            total += score
            if best_score is None or score > best_score:   # 用 > 才會保留先出現的同分者
                best = name
                best_score = score

    return {"count": count, "total": total, "best": best, "bad_lines": bad_lines}

# ===== 自我檢查 =====
assert summarize_log(sample_log_path) == {"count": 3, "total": 247, "best": "NOVA", "bad_lines": 2}
assert summarize_log("不存在的日誌.txt") == "Error:找不到檔案"

print("恭喜！自我檢查全部通過，可以提交評測。")
