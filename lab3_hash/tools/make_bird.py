"""Створює змінену версію фото: жовтий птах перефарбовується в червоний."""
import sys
import cv2
import numpy as np

src, dst = sys.argv[1], sys.argv[2]
img = cv2.imread(src)
hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
h, s, v = cv2.split(hsv)
mask = ((h >= 18) & (h <= 33) & (s >= 110)).astype(np.uint8) * 255
region = np.zeros_like(mask)
cv2.ellipse(region, (275, 300), (110, 120), -35, 0, 360, 255, -1)   # ділянка птаха
cv2.rectangle(region, (180, 185), (290, 290), 255, -1)                 # голова
cv2.line(region, (320, 340), (400, 435), 255, 40)                     # хвіст
mask = cv2.bitwise_and(mask, region)
mask = cv2.GaussianBlur(mask, (5, 5), 0)
h_new = ((h.astype(np.int16) - 25) % 180).astype(np.uint8)   # жовтий (~28) -> червоний (~3)
shifted = cv2.cvtColor(cv2.merge([h_new, s, v]), cv2.COLOR_HSV2BGR)
a = (mask.astype(np.float32) / 255)[..., None]
out = (shifted * a + img * (1 - a)).astype(np.uint8)
cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, 92])
print("changed pixels:", int((mask > 127).sum()))
