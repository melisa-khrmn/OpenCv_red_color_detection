"""
camera.py - Gerçek Zamanlı Kamera Üzerinden Kırmızı Renk Tespiti
Kırmızı Renk Tespiti Projesi
=====================================================
Özellikler:
    • Canlı kamera akışı (webcam indeks 0)
    • Trackbar ile HSV eşiklerini anlık ayarlama
    • FPS göstergesi
    • Ekran görüntüsü alma (S tuşu)

Kullanım:
    python camera.py

Kontroller:
    Q veya ESC   — Çıkış
    S            — Ekran görüntüsü kaydet (screenshots/ klasörüne)
    SPACE        — Dondur / Devam Et
"""

import cv2
import numpy as np
import sys
import os
import time

sys.path.insert(0, os.path.dirname(__file__))
from utils import apply_red_mask, clean_mask, find_red_contours, draw_bounding_boxes, overlay_text

# ─── Sabitler ────────────────────────────────────────────────────────────────
CAMERA_INDEX    = 0         # 0 = ilk webcam; değiştirmeye gerek yok
WINDOW_MAIN     = "Canli Goruntu - Kirmizi Tespit"
WINDOW_CTRL     = "HSV Kontrol Paneli (Trackbar)"
SCREENSHOT_DIR  = os.path.join(os.path.dirname(__file__), "screenshots")
MIN_AREA        = 600       # px² — küçük gürültüleri filtreler


# ─── Trackbar Yardımcıları ───────────────────────────────────────────────────
def nothing(_):
    """Trackbar callback — işlem yok."""
    pass


def create_control_window() -> None:
    """
    HSV kontrol panelini oluşturur.
    İki kırmızı ton aralığı için ayrı ayrı trackbar'lar içerir:
        Alt Aralık  : H 0-10  (açık kırmızı)
        Üst Aralık  : H 160-180 (koyu kırmızı / magenta)

    S_Min değerleri 140 olarak ayarlandı → yalnızca gerçekten
    doygun (canlı) kırmızı renkler tespit edilir; krem, pembe,
    ten rengi gibi düşük doygunluklu renkler elenir.
    """
    cv2.namedWindow(WINDOW_CTRL)

    # ── Alt kırmızı aralık (H ~ 0-10) ────────────────────────────
    cv2.createTrackbar("H_Alt_Min",  WINDOW_CTRL,   0, 180, nothing)
    cv2.createTrackbar("H_Alt_Max",  WINDOW_CTRL,  10, 180, nothing)
    cv2.createTrackbar("S_Alt_Min",  WINDOW_CTRL, 140, 255, nothing)  # ↑ 100→140
    cv2.createTrackbar("V_Alt_Min",  WINDOW_CTRL,  80, 255, nothing)  # ↑ 70→80

    # ── Üst kırmızı aralık (H ~ 160-180) ─────────────────────────
    cv2.createTrackbar("H_Ust_Min",  WINDOW_CTRL, 160, 180, nothing)
    cv2.createTrackbar("H_Ust_Max",  WINDOW_CTRL, 180, 180, nothing)
    cv2.createTrackbar("S_Ust_Min",  WINDOW_CTRL, 140, 255, nothing)  # ↑ 100→140
    cv2.createTrackbar("V_Ust_Min",  WINDOW_CTRL,  80, 255, nothing)  # ↑ 70→80

    # ── Diğer parametreler ────────────────────────────────────────
    cv2.createTrackbar("Min Alan",   WINDOW_CTRL, 800, 5000, nothing)  # ↑ 600→800
    cv2.createTrackbar("Morfoloji",  WINDOW_CTRL,   3,   10, nothing)  # ↑ 2→3


def read_trackbars() -> dict:
    """Tüm trackbar değerlerini okuyup sözlük olarak döndürür."""
    return {
        "lower1": np.array([
            cv2.getTrackbarPos("H_Alt_Min", WINDOW_CTRL),
            cv2.getTrackbarPos("S_Alt_Min", WINDOW_CTRL),
            cv2.getTrackbarPos("V_Alt_Min", WINDOW_CTRL),
        ]),
        "upper1": np.array([
            cv2.getTrackbarPos("H_Alt_Max", WINDOW_CTRL),
            255, 255
        ]),
        "lower2": np.array([
            cv2.getTrackbarPos("H_Ust_Min", WINDOW_CTRL),
            cv2.getTrackbarPos("S_Ust_Min", WINDOW_CTRL),
            cv2.getTrackbarPos("V_Ust_Min", WINDOW_CTRL),
        ]),
        "upper2": np.array([
            cv2.getTrackbarPos("H_Ust_Max", WINDOW_CTRL),
            255, 255
        ]),
        "min_area":    cv2.getTrackbarPos("Min Alan",  WINDOW_CTRL),
        "morph_iters": max(1, cv2.getTrackbarPos("Morfoloji", WINDOW_CTRL)),
    }


# ─── FPS Hesaplayıcı ─────────────────────────────────────────────────────────
class FPSCounter:
    def __init__(self, history: int = 30):
        self._times = []
        self._history = history

    def tick(self) -> float:
        now = time.time()
        self._times.append(now)
        if len(self._times) > self._history:
            self._times.pop(0)
        if len(self._times) < 2:
            return 0.0
        elapsed = self._times[-1] - self._times[0]
        return (len(self._times) - 1) / elapsed if elapsed > 0 else 0.0


# ─── Ana Döngü ───────────────────────────────────────────────────────────────
def run_camera() -> None:
    """
    Kamera akışını başlatır ve gerçek zamanlı işlem döngüsünü çalıştırır.
    """

    # Kamerayı aç
    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print(f"[HATA] Kamera (indeks {CAMERA_INDEX}) acilamadi.")
        print("       Farkli bir indeks denemek icin CAMERA_INDEX sabitini degistirin.")
        sys.exit(1)

    # Ideal çözünürlük iste (kamera destekliyorsa)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT,  720)

    actual_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    actual_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    print(f"[OK] Kamera acildi. Cozunurluk: {actual_w}x{actual_h}")
    print("     Kontroller: Q/ESC = Cikis | S = Ekran Goruntusu | SPACE = Dondur")

    create_control_window()
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)

    fps_counter = FPSCounter()
    paused      = False
    frozen_frame = None

    while True:
        # ── Kare Al ──────────────────────────────────────────────────────────
        if not paused:
            ret, frame = cap.read()
            if not ret:
                print("[UYARI] Kameradan kare alinamadi, yeniden deneniyor...")
                continue
            frozen_frame = frame.copy()
        else:
            frame = frozen_frame.copy()

        fps = fps_counter.tick()

        # ── Trackbar'lardan Değerleri Oku ─────────────────────────────────
        params = read_trackbars()

        # ── HSV Dönüşümü & Maske ──────────────────────────────────────────
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        mask_raw = apply_red_mask(
            hsv,
            lower1=params["lower1"], upper1=params["upper1"],
            lower2=params["lower2"], upper2=params["upper2"],
        )
        mask_clean = clean_mask(mask_raw, kernel_size=5,
                                iterations=params["morph_iters"])

        # ── Kontur Tespiti ────────────────────────────────────────────────
        contours = find_red_contours(mask_clean,
                                     min_area=max(100, params["min_area"]))

        # ── Çizim ────────────────────────────────────────────────────────
        result = frame.copy()

        # 1) Yarı saydam kırmızı dolgu — tespit edilen bölgeyi boyar
        if contours:
            overlay = result.copy()
            for cnt in contours:
                x, y, w, h = cv2.boundingRect(cnt)
                # Dikdörtgen içini kırmızı (BGR: 0,0,255) ile doldur
                cv2.rectangle(overlay, (x, y), (x + w, y + h), (0, 0, 255), -1)
            # %40 saydamlıkla orijinal görüntüyle karıştır
            cv2.addWeighted(overlay, 0.40, result, 0.60, 0, result)

        # 2) Kalın sarı kenarlık kutusu + alan etiketi
        for i, cnt in enumerate(contours):
            x, y, w, h = cv2.boundingRect(cnt)
            area = cv2.contourArea(cnt)
            # Dış sarı kutu (kalın, göze çarpan)
            cv2.rectangle(result, (x, y), (x + w, y + h), (0, 220, 255), 3)
            # İç beyaz ince kutu (derinlik hissi)
            cv2.rectangle(result, (x+2, y+2), (x+w-2, y+h-2), (255, 255, 255), 1)
            # Etiket
            label = f"#{i+1} KIRMIZI | {int(area)}px"
            cv2.rectangle(result, (x, y - 26), (x + len(label)*10, y), (0, 0, 180), -1)
            cv2.putText(result, label, (x + 4, y - 7),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)
            # Merkez noktası
            cx, cy = x + w // 2, y + h // 2
            cv2.circle(result, (cx, cy), 6, (0, 255, 255), -1)
            cv2.circle(result, (cx, cy), 6, (0, 0, 0), 1)

        # 3) Büyük uyarı yazısı — nesne varsa yanıp söner
        if contours:
            banner = f"  KIRMIZI TESPIT EDILDI: {len(contours)} NESNE  "
            bh = 50
            cv2.rectangle(result, (0, result.shape[0]-bh), (result.shape[1], result.shape[0]), (0, 0, 160), -1)
            cv2.putText(result, banner,
                        (10, result.shape[0] - 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 255, 255), 2, cv2.LINE_AA)

        # ── HUD Bilgileri ─────────────────────────────────────────────────
        status = "DONDURULDU" if paused else "CANLI"
        overlay_text(result, f"FPS: {fps:.1f}  |  {status}", (10, 30))
        overlay_text(result, f"Tespit: {len(contours)} kirmizi nesne", (10, 62))

        # Maske önizlemesi (sağ üst köşe — küçük siyah/beyaz maske)
        thumb_h = frame.shape[0] // 5
        thumb_w = frame.shape[1] // 5
        mask_thumb = cv2.resize(
            cv2.cvtColor(mask_clean, cv2.COLOR_GRAY2BGR),
            (thumb_w, thumb_h)
        )
        rx = result.shape[1] - thumb_w - 10
        result[10: 10 + thumb_h, rx: rx + thumb_w] = mask_thumb
        cv2.rectangle(result, (rx-1, 9), (rx+thumb_w+1, 10+thumb_h+1), (180, 180, 180), 1)
        overlay_text(result, "MASKE", (rx + 4, thumb_h + 6), scale=0.45)

        # ── Göster ────────────────────────────────────────────────────────
        cv2.imshow(WINDOW_MAIN, result)

        # ── Klavye Kontrolü ───────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF

        if key in (ord('q'), ord('Q'), 27):   # Q veya ESC → Çıkış
            print("[BILGI] Cikis yapiliyor...")
            break

        elif key == ord(' '):                  # SPACE → Dondur / Devam
            paused = not paused
            print(f"[BILGI] {'Donduruldu' if paused else 'Devam edildi'}")

        elif key in (ord('s'), ord('S')):      # S → Ekran görüntüsü
            ts = time.strftime("%Y%m%d_%H%M%S")
            path = os.path.join(SCREENSHOT_DIR, f"screenshot_{ts}.jpg")
            cv2.imwrite(path, result)
            print(f"[OK] Ekran goruntusu kaydedildi: {path}")

    cap.release()
    cv2.destroyAllWindows()


# ─── Giriş Noktası ───────────────────────────────────────────────────────────
if __name__ == "__main__":
    run_camera()
