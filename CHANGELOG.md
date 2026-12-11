# Değişiklikler

## 0.2.0 — 11 Aralık 2026

**PDF'te gerçek karartma.** PDF artık maskeli metin (.txt) olarak değil, karartılmış PDF olarak çıkar.

- Kişisel veri sayfanın içinden silinir; yerine siyah kutu ve içinde `[KISI_1]` gibi etiket gelir.
  Kişisel veri olmayan metin seçilebilir kalır, sayfa düzeni korunur.
- Form alanları ve notlar sayfaya gömülür; bağlantılar, belge bilgileri (yazar, başlık), küçük resimler ve
  dosyada kalan eski içerik temizlenir.
- Veri bir resmin üstündeyse (ör. taranmış belgeye eklenmiş görünmez metin) o sayfa resme çevrilir.
- Güvenlik kilidi: çıktı kaydedilmeden önce yeniden okunur; maskelenen bir değer hâlâ okunabiliyorsa
  dosya yazılmaz.
- Satır sonunda bölünen telefon ve isimler de bulunur.
- Hiç metni olmayan (taranmış) PDF hata verir ve dosya yazılmaz; OCR yok.
- Maskeli PDF'e geri koyarken metin `.txt` olarak çıkar.
- Yeni bağımlılık (`[belge]` ve `[panel]` eklerinde): `pypdfium2>=5` (Apache-2.0/BSD-3).
- Maskeli.exe her sürümde GitHub Actions ile otomatik üretilip sürüme eklenir.

## 0.1.0 — 10 Aralık 2026

İlk sürüm: TCKN, VKN, IBAN, kart, telefon, e-posta, plaka, pasaport, IP, adres ve kişi adı tespiti;
Excel, Word, PowerPoint, CSV, metin ve PDF (metin olarak) desteği; masaüstü paneli; ağa çıkmadığını
doğrulayan testler.
