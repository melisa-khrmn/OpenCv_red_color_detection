"""
main.py - Statik Görüntü Üzerinde Kırmızı Renk Tespiti
Kırmızı Renk Tespiti Projesi
=====================================================
Kullanım:
    python main.py                      # Varsayılan örnek görüntü
    python main.py images/benim.jpg     # Kendi görüntünüz
"""

import cv2
import numpy as np
import sys
import os

# Proje kök dizinini Python yoluna ekle
sys.path.insert(0, os.path.dirname(__file__))
from utils import (apply_red_mask, clean_mask,
                   find_red_contours, draw_bounding_boxes,
                   overlay_text, stack_frames)

# ─── Sabitler ────────────────────────────────────────────────────────────────
SAMPLE_IMAGE = os.path.join(os.path.dirname(__file__), "images", "sample.jpg")
WINDOW_TITLE  = "Kirmizi Renk Tespiti - Statik Goruntu"
MIN_CONTOUR_AREA = 400   # px² — bu alanın altındaki tespitler yok sayılır


def generate_sample_if_needed(path: str) -> None:
    """Örnek görüntü yoksa otomatik oluşturur."""
    if not os.path.isfile(path):
        print(f"[BILGI] Ornek goruntu bulunamadi, olusturuluyor: {path}")
        from generate_sample import create_sample_image
        os.makedirs(os.path.dirname(path), exist_ok=True)
        img = create_sample_image()
        cv2.imwrite(path, img)
        print("[OK]   Goruntu olusturuldu.")


def process_image(image_path: str) -> None:
    """
    Ana işlem fonksiyonu.
    ┌─────────────────────────────────────────────────────────┐
    │  1. Görüntüyü oku                                       │
    │  2. BGR → HSV dönüşümü                                  │
    │  3. Kırmızı renk maskesi oluştur (iki aralık)           │
    │  4. Morfolojik gürültü temizliği                        │
    │  5. Kontur tespiti ve filtreleme                        │
    │  6. Dikdörtgenlerle işaretleme                          │
    │  7. Sonuçları yan yana göster                           │
    └─────────────────────────────────────────────────────────┘
    """

    # ── Adım 1: Görüntüyü Oku ────────────────────────────────────────────────
    frame = cv2.imread(image_path)
    if frame is None:
        print(f"[HATA] Goruntu okunamadi: {image_path}")
        print("       Dosya yolunu kontrol edin veya once generate_sample.py calistirin.")
        sys.exit(1)

    print(f"[OK] Goruntu yuklendi: {image_path}")
    print(f"     Boyut : {frame.shape[1]} x {frame.shape[0]} piksel")

    # ── Adım 2: BGR → HSV Dönüşümü ───────────────────────────────────────────
    # HSV (Hue-Saturation-Value): Renk bilgisi yalnızca H kanalında bulunur.
    # Bu sayede aydınlatma değişimine karşı BGR'den çok daha dayanıklıdır.
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # ── Adım 3: Kırmızı Maske ────────────────────────────────────────────────
    mask_raw = apply_red_mask(hsv)

    # ── Adım 4: Morfolojik Temizlik ───────────────────────────────────────────
    mask_clean = clean_mask(mask_raw, kernel_size=7, iterations=2)

    # ── Adım 5: Kontur Tespiti ────────────────────────────────────────────────
    contours = find_red_contours(mask_clean, min_area=MIN_CONTOUR_AREA)
    print(f"[OK] Tespit edilen kirmizi nesne sayisi: {len(contours)}")

    # ── Adım 6: Dikdörtgenle İşaretleme ──────────────────────────────────────
    result = draw_bounding_boxes(frame, contours, color=(0, 255, 0), thickness=2)

    # ── Bilgi Metni ───────────────────────────────────────────────────────────
    overlay_text(frame,   "Orijinal Goruntu", (10, 30))
    overlay_text(result,  f"Tespit: {len(contours)} kirmizi nesne", (10, 30))

    # Maske görsel (gri → renkli gösterim)
    mask_vis = cv2.cvtColor(mask_clean, cv2.COLOR_GRAY2BGR)
    overlay_text(mask_vis, "HSV Maskesi", (10, 30))

    # ── Adım 7: Göster ────────────────────────────────────────────────────────
    # Üç görüntüyü yan yana birleştir: Orijinal | Tespit | Maske
    combined = stack_frames([frame, result, mask_vis], scale=0.9)

    cv2.imshow(WINDOW_TITLE, combined)
    print("\n[BILGI] Goruntu penceresi acildi.")
    print("        Kapatmak icin herhangi bir tusa basin veya pencereyi kapatın.")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


# ── Giriş Noktası ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    if len(sys.argv) > 1:
        image_path = sys.argv[1]
    else:
        generate_sample_if_needed(SAMPLE_IMAGE)
        image_path = SAMPLE_IMAGE

    process_image(image_path)
