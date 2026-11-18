# chapter-4-level-1-1 參考答案，第 0 組（學生 id 除以 2 餘 0 時使用）
# 用 python build_references.py chapter-4-level-1-1 編成 references/chapter-4-level-1-1.0.pkl
import cv2
import numpy as np
import pybryt

def draw_image_contours(image):
    gray_image = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    _, binary_image = cv2.threshold(gray_image, 127, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    contours, hierarchy = cv2.findContours(binary_image.copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    contour_image = image.copy()
    cv2.drawContours(contour_image, contours, -1, (0, 0, 255), 2)
    return (gray_image, binary_image, contour_image)

# %% tests
# 檢查點寫成 (說明, 結果)：加上說明文字，才不會和程式裡其他相同的值混在一起
import cv2
import numpy as np

image = np.zeros((120, 160, 3), dtype=np.uint8)
cv2.rectangle(image, (20, 20), (70, 80), (255, 255, 255), -1)
cv2.circle(image, (120, 60), 15, (255, 255, 255), -1)
gray_image, binary_image, contour_image = draw_image_contours(image)
gray = ("灰階圖", (gray_image.shape, gray_image.ndim, int(gray_image.sum())))
binary = ("二值化圖", (binary_image.shape, tuple(int(v) for v in np.unique(binary_image)), int(np.count_nonzero(binary_image))))
red_pixels = (contour_image[:, :, 0] == 0) & (contour_image[:, :, 1] == 0) & (contour_image[:, :, 2] == 255)
contours = ("輪廓圖", (contour_image.shape, int(np.count_nonzero(red_pixels))))

# %%
pybryt.Value(gray, name="成功將BGR圖片轉換成單通道灰階圖片", success_message="通過", failure_message="「灰階圖」的結果不正確")
pybryt.Value(binary, name="成功使用Otsu方法將灰階圖片二值化", success_message="通過", failure_message="「二值化圖」的結果不正確")
pybryt.Value(contours, name="成功在原圖副本上以紅色、厚度2繪製全部輪廓", success_message="通過", failure_message="「輪廓圖」的結果不正確")
