完成 plot_sensor_trend(readings)。輸入為字典清單，每筆包含 hour（時間）和 value（數值或 None）。
略過 value 為 None 的資料，保留 0 並維持輸入順序。以 hour 為 X 軸、value 為 Y 軸畫一條折線。
兩軸範圍分別設定為有效時間與有效數值的最小值到最大值。
標題格式為「平均：」接上 str(round(平均值, 2))，例如「平均：20.75」。
繪圖成功時回傳 Matplotlib 的 Axes 物件。輸入為空或所有 value 都是 None 時回傳 "Error:無有效資料"。
注意：評測時會用其他資料測試，請依函式收到的資料計算，不要把答案寫死。
