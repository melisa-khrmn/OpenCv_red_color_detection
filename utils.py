"""
utils.py - Ortak Yardımcı Fonksiyonlar
Kırmızı Renk Tespiti Projesi
"""

import cv2
import numpy as np


# ─────────────────────────────────────────────
# HSV Eşik Değerleri (Kırmızı iki aralıkta)
# ─────────────────────────────────────────────
# Kırmızı renk, HSV renk uzayında 0° civarında ve 340-360° civarında yer alır.
# Bu yüzden iki ayrı maske oluşturup birleştirmek gerekir.

DEFAULT_LOWER_RED1 = np.array([0,   120, 70])
DEFAULT_UPPER_RED1 = np.array([10,  255, 255])

DEFAULT_LOWER_RED2 = np.array([170, 120, 70])
DEFAULT_UPPER_RED2 = np.array([180, 255, 255])


def apply_red_mask(hsv_frame: np.ndarray,
                   lower1: np.ndarray = DEFAULT_LOWER_RED1,
                   upper1: np.ndarray = DEFAULT_UPPER_RED1,
                   lower2: np.ndarray = DEFAULT_LOWER_RED2,
                   upper2: np.ndarray = DEFAULT_UPPER_RED2) -> np.ndarray:
    """
    HSV görüntüsüne iki aralıklı kırmızı renk maskesi uygular.

    Parametreler
    -----------
    hsv_frame : HSV uzayındaki görüntü
    lower1/upper1 : Alt kırmızı ton aralığı (0-10)
    lower2/upper2 : Üst kırmızı ton aralığı (170-180)

    Döndürür
    --------
    Birleştirilmiş ikili maske (uint8)
    """
    mask1 = cv2.inRange(hsv_frame, lower1, upper1)
    mask2 = cv2.inRange(hsv_frame, lower2, upper2)
    return cv2.bitwise_or(mask1, mask2)


def clean_mask(mask: np.ndarray,
               kernel_size: int = 5,
               iterations: int = 2) -> np.ndarray:
    """
    Morfolojik işlemlerle maskedeki gürültüyü temizler.

    - Erosion : Küçük beyaz noktaları siler
    - Dilation: Sınırları geri genişletir
    """
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE,
                                       (kernel_size, kernel_size))
    mask = cv2.erode(mask, kernel, iterations=iterations)
    mask = cv2.dilate(mask, kernel, iterations=iterations)
    return mask


def find_red_contours(mask: np.ndarray,
                      min_area: int = 500):
    """
    Maskede konturları bulur ve minimum alana göre filtreler.

    Döndürür
    --------
    list[np.ndarray] : Geçerli konturların listesi
    """
    contours, _ = cv2.findContours(mask.copy(),
                                   cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
    return [c for c in contours if cv2.contourArea(c) > min_area]


def draw_bounding_boxes(frame: np.ndarray,
                        contours: list,
                        color: tuple = (0, 255, 0),
                        thickness: int = 2) -> np.ndarray:
    """
    Konturların etrafına dikdörtgen çizer ve alan+merkez bilgisi yazar.

    Döndürür
    --------
    Üzerine çizim yapılmış frame kopyası
    """
    output = frame.copy()
    for i, cnt in enumerate(contours):
        x, y, w, h = cv2.boundingRect(cnt)
        area = cv2.contourArea(cnt)

        # Dikdörtgen
        cv2.rectangle(output, (x, y), (x + w, y + h), color, thickness)

        # Alan etiketi
        label = f"#{i + 1}  Alan: {int(area)}px"
        cv2.putText(output, label,
                    (x, y - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                    color, 2, cv2.LINE_AA)

        # Merkez noktası
        cx, cy = x + w // 2, y + h // 2
        cv2.circle(output, (cx, cy), 4, (0, 0, 255), -1)

    return output


def overlay_text(frame: np.ndarray,
                 text: str,
                 pos: tuple = (10, 30),
                 color: tuple = (255, 255, 255),
                 scale: float = 0.7,
                 thickness: int = 2) -> None:
    """Görüntü üzerine koyu fonlu metin yazar (okunabilirlik için)."""
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, thickness)
    x, y = pos
    cv2.rectangle(frame, (x - 4, y - th - 4), (x + tw + 4, y + 4),
                  (0, 0, 0), -1)
    cv2.putText(frame, text, (x, y),
                cv2.FONT_HERSHEY_SIMPLEX, scale, color, thickness, cv2.LINE_AA)


def stack_frames(frames: list, scale: float = 1.0) -> np.ndarray:
    """
    Birden fazla frame'i yatay olarak yan yana birleştirir.
    Gri-scale frame'leri otomatik olarak BGR'ye çevirir.
    """
    resized = []
    for f in frames:
        if len(f.shape) == 2:          # Gri-scale → BGR
            f = cv2.cvtColor(f, cv2.COLOR_GRAY2BGR)
        if scale != 1.0:
            f = cv2.resize(f, (0, 0), fx=scale, fy=scale)
        resized.append(f)
    return np.hstack(resized)
