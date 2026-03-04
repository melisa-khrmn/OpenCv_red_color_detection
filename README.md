# 🔴 Kırmızı Renk Tespiti — OpenCV ile Görüntü İşleme

Python ve OpenCV kullanarak geliştirilen bu proje; statik görüntüler üzerinde ve gerçek zamanlı kamera akışında **kırmızı renk segmentasyonu** yapar, tespit edilen nesneleri dikdörtgenlerle işaretler.

---

## 📁 Proje Yapısı

```
red_color_detection/
├── main.py              # Statik görüntü modu
├── camera.py            # Gerçek zamanlı kamera + trackbar
├── utils.py             # Ortak yardımcı fonksiyonlar
├── generate_sample.py   # Örnek test görüntüsü oluşturucu
├── requirements.txt     # Bağımlılıklar
├── images/
│   └── sample.jpg       # Otomatik oluşturulan örnek görüntü
└── screenshots/         # S tuşuyla kaydedilen ekran görüntüleri
```

---

## 📦 Kullanılan Kütüphaneler

| Kütüphane | Sürüm | Amaç |
|-----------|-------|------|
| `opencv-python` | ≥ 4.8 | Görüntü okuma, HSV dönüşümü, morfoloji, çizim |
| `numpy` | ≥ 1.24 | Dizi işlemleri, renk eşik dizileri |
| `Pillow` | ≥ 10.0 | (İsteğe bağlı) Ek görüntü formatı desteği |

---

## ⚙️ Kurulum

```bash
# 1. Proje dizinine girin
cd red_color_detection

# 2. Bağımlılıkları yükleyin
pip install -r requirements.txt
```

---

## 🚀 Çalıştırma

### Statik Görüntü Modu
```bash
# Örnek görüntü otomatik oluşturulur
python main.py

# Kendi görüntünüzü kullanmak için
python main.py images/benim_resim.jpg
```

### Gerçek Zamanlı Kamera Modu
```bash
python camera.py
```

#### Kamera Kontrolleri
| Tuş | İşlem |
|-----|-------|
| `Q` / `ESC` | Çıkış |
| `SPACE` | Görüntüyü dondur / devam et |
| `S` | Ekran görüntüsü kaydet |

---

## 🧠 Algoritma Mantığı

### 1. BGR → HSV Dönüşümü
OpenCV görüntüleri varsayılan olarak **BGR** formatında okur. Renk tespiti için **HSV** (Hue, Saturation, Value) uzayına dönüştürürüz; çünkü:
- **H (Ton):** Rengi tanımlar (kırmızı → 0° ve 360°)
- **S (Doygunluk):** Rengin canlılığı
- **V (Parlaklık):** Aydınlatmadan etkilenir ama H etkilenmez

```python
hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
```

### 2. İki Aralıklı Kırmızı Maske
Kırmızı renk HSV uzayında **iki farklı bölgede** bulunur:

```
Alt Aralık : H = 0–10   (açık kırmızı)
Üst Aralık : H = 160–180 (koyu kırmızı / magenta)
```

```python
mask1 = cv2.inRange(hsv, [0,  120, 70], [10,  255, 255])
mask2 = cv2.inRange(hsv, [160, 120, 70], [180, 255, 255])
mask  = cv2.bitwise_or(mask1, mask2)
```

### 3. Morfolojik Gürültü Temizliği
- **Erosion:** Küçük beyaz piksel kümelerini (gürültü) yok eder
- **Dilation:** Aşınan sınırları geri genişletir

```python
kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
mask = cv2.erode(mask, kernel, iterations=2)
mask = cv2.dilate(mask, kernel, iterations=2)
```

### 4. Kontur Tespiti (`findContours`)
Temizlenmiş maskede bağlı bölgeler bulunur. Küçük gürültü parçaları minimum alan filtresiyle (`> 500 px²`) elenir.

```python
contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
```

### 5. Sınırlayıcı Dikdörtgen (`boundingRect`)
Her kontur için dikdörtgen koordinatları hesaplanır ve orijinal görüntü üzerine çizilir.

```python
x, y, w, h = cv2.boundingRect(contour)
cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
```

---

## 🎛️ Trackbar Parametreleri (Kamera Modu)

| Parametre | Açıklama | Varsayılan |
|-----------|----------|------------|
| H_Alt_Min / H_Alt_Max | Alt kırmızı ton aralığı | 0 / 10 |
| H_Ust_Min / H_Ust_Max | Üst kırmızı ton aralığı | 160 / 180 |
| S_Alt_Min / S_Ust_Min | Minimum doygunluk | 100 |
| V_Alt_Min / V_Ust_Min | Minimum parlaklık | 70 |
| Min Alan | Kontur minimum alanı (px²) | 600 |
| Morfoloji | Erozyon/dilatasyon tekrar sayısı | 2 |

---

## ❗ Sık Karşılaşılan Hatalar ve Çözümleri

| Hata | Olası Neden | Çözüm |
|------|-------------|-------|
| `ModuleNotFoundError: cv2` | OpenCV kurulu değil | `pip install opencv-python` |
| `Goruntu okunamadi` | Yanlış dosya yolu | Yolu kontrol edin veya `generate_sample.py` çalıştırın |
| `Kamera acilamadi` | Kamera bağlı değil / başka uygulama kullanıyor | Kamerayı kontrol edin, `CAMERA_INDEX` değiştirin (0→1) |
| Kırmızı tespit edilemiyor | S/V değerleri çok yüksek | Trackbar'da S ve V değerlerini düşürün |
| Çok fazla yanlış tespit | S değerleri çok düşük | S_Min değerini yükseltin (≥ 100 önerilir) |

---

## 👩‍💻 Geliştirici Notu

Proje eğitim amaçlı tasarlanmıştır. Kodlar yorumlara sahiptir ve başlangıç seviyesi için uygundur.
