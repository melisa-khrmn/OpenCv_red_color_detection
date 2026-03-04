"""
generate_sample.py - Örnek Test Görüntüsü Oluşturucu
Kırmızı Renk Tespiti Projesi

Çalıştır: python generate_sample.py
Çıktı   : images/sample.jpg
"""

import cv2
import numpy as np
import os

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "images", "sample.jpg")

def create_sample_image(width: int = 800, height: int = 500) -> np.ndarray:
    """
    Farklı renk ve boyutlarda şekiller içeren sentetik test görüntüsü oluşturur.
    Kırmızı nesnelerin yanı sıra yeşil ve mavi nesneler de içerir; böylece
    segmentasyon sonucunu görsel olarak doğrulamak kolaylaşır.
    """
    # Hafif gradyan arka plan (koyu gri → lacivert)
    img = np.zeros((height, width, 3), dtype=np.uint8)
    for y in range(height):
        t = y / height
        img[y] = (int(30 + 20 * t), int(30 + 30 * t), int(50 + 40 * t))

    # ── Kırmızı nesneler ──────────────────────────────────────────────────
    # Büyük kırmızı daire
    cv2.circle(img, (150, 130), 80, (30, 20, 220), -1)
    # Kırmızı dikdörtgen
    cv2.rectangle(img, (350, 60), (530, 210), (10, 15, 200), -1)
    # Küçük kırmızı daire (gürültü testi)
    cv2.circle(img, (650, 100), 35, (20, 10, 210), -1)
    # Kırmızı üçgen (doldurulmuş poligon)
    pts = np.array([[600, 320], [720, 420], [480, 420]], np.int32)
    cv2.fillPoly(img, [pts], (15, 15, 215))

    # ── Kırmızı OLMAYAN nesneler (dikkat dağıtıcı) ───────────────────────
    cv2.rectangle(img, (50, 320), (200, 460), (30, 180, 30), -1)   # Yeşil kutu
    cv2.circle(img, (700, 380), 60, (180, 60, 20), -1)             # Mavi daire
    cv2.rectangle(img, (300, 300), (440, 460), (200, 140, 20), -1) # Camgöbeği

    # Metin etiketi
    cv2.putText(img, "Ornek Test Goruntusu - Kirmizi Tespit",
                (10, height - 15),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65,
                (220, 220, 220), 2, cv2.LINE_AA)

    # Hafif Gaussian blur (gerçekçilik)
    img = cv2.GaussianBlur(img, (3, 3), 0)
    return img


if __name__ == "__main__":
    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    sample = create_sample_image()
    cv2.imwrite(OUTPUT_PATH, sample)
    print(f"[OK] Ornek goruntu kaydedildi: {OUTPUT_PATH}")
    print("     Boyut:", sample.shape[1], "x", sample.shape[0], "px")
