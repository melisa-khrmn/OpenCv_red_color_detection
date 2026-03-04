
# Görüntü İşleme Projesi: OpenCV ile Gerçek Zamanlı Kırmızı Renk Tespiti

Ders: Görüntü İşleme
Proje Adı: Gerçek Zamanlı Renk Segmentasyonu ve Nesne Tespiti
Kullanılan Teknoloji: Python, OpenCV
Tarih: Şubat 2026

---

## 1. Sistem Tanımı

Bu proje, Python programlama dili ve OpenCV (Open Source Computer Vision Library) kütüphanesi kullanılarak geliştirilmiş bir gerçek zamanlı renk tespiti sistemidir. Sistem, hem statik görüntüler üzerinde hem de webcam aracılığıyla canlı video akışında kırmızı renkli nesneleri otomatik olarak tespit etmekte ve görsel olarak işaretlemektedir.

Sistemin temel bileşenleri şunlardır:

- main.py: Statik görüntü işleme modülü. Diskteki bir görüntü dosyasını okuyarak kırmızı renk segmentasyonu yapar, tespit edilen nesneleri dikdörtgenlerle işaretler ve orijinal görüntü, tespit sonucu ve maske olmak üzere üç görünümü yan yana ekranda gösterir.

- camera.py: Gerçek zamanlı kamera modülü. Webcam'den sürekli kare alarak her kareyi işler. Kullanıcının HSV eşik parametrelerini canlı olarak ayarlayabilmesine imkan tanıyan trackbar kontrol paneli içerir. FPS göstergesi, ekran görüntüsü alma ve görüntü dondurma özellikleri mevcuttur.

- utils.py: Raporlanabilir ve yeniden kullanılabilir fonksiyonları barındıran yardımcı modül. Renk maskesi uygulama (apply_red_mask), morfolojik gürültü temizliği (clean_mask), kontur tespiti (find_red_contours), sınırlayıcı dikdörtgen çizimi (draw_bounding_boxes), metni görüntü üzerine yazma (overlay_text) ve çoklu kareyi yan yana birleştirme (stack_frames) işlevlerini içerir.

- generate_sample.py: Gerçekçi bir test ortamı oluşturmak amacıyla sentetik giriş görüntüsü üreten araç. Farklı renk ve boyutlarda şekiller (kırmızı daire, dikdörtgen, üçgen; yeşil ve mavi dikkat dağıtıcı nesneler) çizerek algoritmanın doğruluğunu test etmeye olanak tanır.

Proje dosya yapısı aşağıdaki gibidir:

```
red_color_detection/
├── main.py
├── camera.py
├── utils.py
├── generate_sample.py
├── requirements.txt
├── images/
│   └── sample.jpg
└── screenshots/
```

---

## 2. Çalışma Prensipleri

Sistemin çalışma prensipleri beş ana aşamadan oluşmaktadır.

### 2.1 BGR - HSV Renk Uzayı Dönüşümü

OpenCV görüntüleri varsayılan olarak BGR (Blue-Green-Red) formatında işler. Ancak renk tabanlı segmentasyon için HSV (Hue - Saturation - Value) renk uzayı çok daha uygun bir yapı sunar.

HSV renk uzayının bileşenleri:

| Alan | Tanım | Değer Aralığı (OpenCV) |
|------|-------|------------------------|
| H (Ton) | Rengin türünü belirler | 0 - 180 |
| S (Doygunluk) | Rengin canlılık derecesi | 0 - 255 |
| V (Parlaklık) | Rengin aydınlık düzeyi | 0 - 255 |

HSV kullanımının temel avantajı, renk bilgisinin (H kanalı) aydınlatma değişimlerinden (V kanalı) bağımsız tutulmasıdır. Bu sayede farklı ışık koşullarında kırmızı renk tutarlı biçimde tespit edilebilir. Dönüşüm şu şekilde gerçekleştirilir:

```python
hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
```

### 2.2 Kırmızı Renk için İki Aralıklı Maskeleme

Kırmızı rengin HSV renk uzayında çift konumlu bir yapısı vardır. Renk çemberinde 0° ile 360°'de yer aldığından, OpenCV'nin 0-180 ölçeğinde bu iki bölgeye karşılık gelir:

```
Alt Aralık : H = 0 - 10   (açık kırmızı / turuncu-kırmızı)
Ust Aralık : H = 160 - 180  (koyu kırmızı / magenta-kırmızı)
```

Bu nedenle iki ayrı maske oluşturulur ve bitwise OR işlemiyle birleştirilir. Doygunluk alt sınırı S = 120, parlaklık alt sınırı ise V = 70 olarak belirlenmiştir; böylece soluk renkler ve gölgeler elenir:

```python
lower_red1 = np.array([0,   120, 70])
upper_red1 = np.array([10,  255, 255])

lower_red2 = np.array([170, 120, 70])
upper_red2 = np.array([180, 255, 255])

mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
mask  = cv2.bitwise_or(mask1, mask2)
```

cv2.inRange() fonksiyonu her piksel için eşik aralığı içindeyse 255 (beyaz), dışındaysa 0 (siyah) değeri atayan ikili bir maske üretir.

Kamera modunda doygunluk eşiği S = 140'a yükseltilmiştir; böylece pembe, ten rengi ve krem gibi düşük doygunluklu yanlış tespitler büyük ölçüde önlenmektedir.

### 2.3 Morfolojik Gürültü Temizliği

Ham ikili maske, kamera sensörü kaynaklı gürültü nedeniyle küçük yanlış pozitif bölgeler içerebilir. Bu sorun morfolojik görüntü işleme yöntemleriyle giderilir:

Erosion (Erozyon): Yapısal eleman maskeyi piksel düzeyinde "aşındırır", küçük ve izole beyaz nokta gruplarını ortadan kaldırır.

```python
mask = cv2.erode(mask, kernel, iterations=2)
```

Dilation (Dilatasyon): Erozyon sonucu daralan gerçek nesne sınırlarını orijinal boyutlarına geri genişletir.

```python
mask = cv2.dilate(mask, kernel, iterations=2)
```

Yapısal eleman olarak MORPH_ELLIPSE (elips çekirdek) tercih edilmiştir; köşe bozulmalarını azaltmakta ve yuvarlak nesnelere daha iyi uyum sağlamaktadır. Çekirdek boyutu 5x5 veya 7x7 piksel olarak kullanılmıştır.

### 2.4 Kontur Tespiti ve Filtreleme

Morfolojik işlem uygulanmış ikili maskede bağlı nesne bölgeleri kontur algoritmasıyla belirlenir:

```python
contours, _ = cv2.findContours(
    mask,
    cv2.RETR_EXTERNAL,
    cv2.CHAIN_APPROX_SIMPLE
)
```

RETR_EXTERNAL parametresi yalnızca en dıştaki konturları alır, iç içe konturları yok sayar. CHAIN_APPROX_SIMPLE parametresi yatay, dikey ve çapraz doğruların yalnızca uç noktalarını saklayarak bellek kullanımını azaltır.

Tespiti gürültüden arındırmak için minimum alan filtresi uygulanır. Statik modda 400 px², gerçek zamanlı modda ise 600-800 px² alanın altındaki konturlar elenip değerlendirme dışı bırakılır:

```python
contours = [c for c in contours if cv2.contourArea(c) > min_area]
```

### 2.5 Sınırlayıcı Dikdörtgen Çizimi ve Görsel Geri Bildirim

Geçerli alan filtresini geçen her kontur için akslarla hizalı sınırlayıcı dikdörtgen (bounding box) hesaplanır ve ekrana çizilir:

```python
x, y, w, h = cv2.boundingRect(contour)
cv2.rectangle(frame, (x, y), (x + w, y + h), renk, kalinlik)
```

Kamera modunda ek görsel öğeler de eklenmektedir: nesne numarası ve piksel alanı içeren etiket, %40 saydamlıkla kırmızı dolgu efekti, nesnenin merkez koordinatını gösteren nokta ve ekranın alt kısmında büyük bir durum yazısı.

Uygulama akışının diyagramı aşağıda verilmiştir:

```
Görüntü / Kamera Karesi
        |
        v
  BGR - HSV Donusumu
        |
        v
  Iki Aralikli Maskeleme
  (inRange x2, bitwise_or)
        |
        v
  Morfolojik Temizlik
  (Erosion - Dilation)
        |
        v
  Kontur Tespiti
  (findContours + Alan Filtresi)
        |
        v
  Bounding Box Cizimi
  (boundingRect + rectangle)
        |
        v
  Sonuc Gosterimi
  (imshow)
```

---

## 3. Kullanım Alanları ve Örnek Uygulamalar

Renk tabanlı nesne tespiti, bilgisayarla görü alanında geniş bir kullanım yelpazesine sahiptir.

Endüstriyel Kalite Kontrol: Üretim hatlarında renk kodlu ürün etiketlerinin veya hatalı ürün parçalarının otomatik olarak ayrıştırılmasında kullanılır. Örneğin kırmızı renk sıklıkla hata / uyarı işareti olarak standardize edilmiştir.

Robotik ve Otonom Sistemler: Renk tabanlı hedef takibi, navigasyon yardımı ve nesne tutma uygulamalarında ilk adım olarak tercih edilir. Düşük işlem maliyeti nedeniyle gömülü sistemlerde de çalışabilir.

Trafik İşareti Tanıma: Kırmızı trafik levhalarının (dur işareti, kırmızı ışık) önceden tespiti için hızlı bir ön filtre olarak kullanılabilir; böylece derin öğrenme modelinin işlem yükü azaltılır.

Spor Analizi: Kırmızı renkli top, oyuncu forması veya çizgi tespitinde kullanılır. Gerçek zamanlı takip sayesinde anlık istatistik üretilebilir.

Güvenlik ve Gözetleme Sistemleri: Kırmızı renkli nesnelerin veya tehlike işaretlerinin anında algılanması amacıyla kullanılabilir.

Tıbbi Görüntüleme: Doku, damar veya enflamasyon bölgelerindeki kırmızı renk yoğunluğunun analizi için ön işlem adımı olarak uygulanabilir.

Eğitim Amaçlı Uygulamalar: Bu proje özellikle renk segmentasyonu, morfolojik işlemler, kontur analizi ve gerçek zamanlı görüntü işleme temellerini öğretmek amacıyla tasarlanmıştır. Trackbar arayüzü sayesinde parametre etkilerini anlık gözlemlemek mümkündür.

---

## 4. Kullanılan Kütüphaneler ve Sürümleri

| Kütüphane | Versiyon | Kullanım Amacı |
|-----------|----------|----------------|
| opencv-python | >= 4.8.0 | Görüntü okuma, renk dönüşümü, morfoloji, kontur, çizim, GUI |
| numpy | >= 1.24.0 | Dizi tabanlı piksel işlemleri, HSV eşik dizileri |
| Pillow | >= 10.0.0 | Ek görüntü format desteği (opsiyonel) |

Kurulum ve çalıştırma adımları:

```bash
cd red_color_detection
pip install -r requirements.txt

# Statik goruntu modu
python main.py

# Gercek zamanli kamera modu
python camera.py
```

---

## 5. Olası Hatalar ve Çözümleri

| Hata | Olası Neden | Çözüm |
|------|-------------|-------|
| ModuleNotFoundError: cv2 | OpenCV kurulu degil | pip install opencv-python |
| Goruntu okunamadi | Dosya yolu yanlis | Tam yolu belirtin veya generate_sample.py calistirin |
| Kamera acilamadi | Kamera bos degil / yok | CAMERA_INDEX = 1 deneyin |
| Kirmizi tespit edilemiyor | S / V esikleri cok yuksek | Trackbar'da S_Min = 80, V_Min = 50 deneyin |
| Cok fazla yanlis alarm | S esigi cok dusuk | S_Min degerini >= 100'e cikarin |

---

## 6. Sonuc

Bu proje, OpenCV kütüphanesi ile temel görüntü işleme tekniklerinin nasıl bir araya getirileceğini uygulamalı olarak ortaya koymaktadır. HSV renk uzayının sağladığı aydınlatmadan bağımsızlık, morfolojik işlemlerle gürültünün bastırılması ve interaktif trackbar arayüzü sayesinde sistem farklı ortam koşullarına kolaylıkla uyarlanabilmektedir. Projenin öneri düzeyindeki geliştirme adımları şunlardır:

- Çoklu renk tespiti (yeşil, mavi, sarı renk segmentasyonu)
- Nesne takibi algoritmaları entegrasyonu (CSRT veya KCF tracker)
- Derin öğrenme tabanlı sınıflandırıcı ile hibrit sistem tasarımı
- Tespit edilen nesnelerin hareket yönü ve hız hesabı

---

## 7. Kaynakça

1. Bradski, G., & Kaehler, A. (2008). Learning OpenCV: Computer Vision with the OpenCV Library. O'Reilly Media.

2. OpenCV Resmi Dokumantasyonu. (2024). Color conversions - cv::cvtColor. Erisim adresi: https://docs.opencv.org/4.x/d8/d01/group__imgproc__color__conversions.html

3. OpenCV Resmi Dokumantasyonu. (2024). Structural Analysis and Shape Descriptors. Erisim adresi: https://docs.opencv.org/4.x/d3/dc0/group__imgproc__shape.html

4. OpenCV Resmi Dokumantasyonu. (2024). Morphological Transformations. Erisim adresi: https://docs.opencv.org/4.x/d9/d61/tutorial_py_morphological_ops.html

5. Gonzalez, R. C., & Woods, R. E. (2017). Digital Image Processing (4th ed.). Pearson.

6. Numpy Gelistirici Ekibi. (2024). NumPy Reference. Erisim adresi: https://numpy.org/doc/stable/reference/

7. Python Software Foundation. (2024). Python 3 Documentation. Erisim adresi: https://docs.python.org/3/

---

Not: Video icerigi ayri olarak sağlanmaktadir. GitHub kaynak kodu: red_color_detection/ klasoru.
