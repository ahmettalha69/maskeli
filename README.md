<p align="center"><img src="docs/logo.svg" alt="maskeli logosu" width="96"></p>

<h1 align="center">maskeli</h1>

<p align="center">
  <b>Türkçe belgelerdeki kişisel verileri yapay zekâya göndermeden, kendi bilgisayarınızda maskeleyin.</b><br>
  Excel · Word · PowerPoint · PDF · CSV &nbsp;—&nbsp; KVKK uyumlu çalışmak için, internetsiz.
</p>

<p align="center">
  <a href="https://github.com/ahmettalha69/maskeli/actions/workflows/test.yml"><img src="https://github.com/ahmettalha69/maskeli/actions/workflows/test.yml/badge.svg" alt="testler"></a>
  <a href="https://pypi.org/project/maskeli/"><img src="https://img.shields.io/pypi/v/maskeli.svg?label=PyPI" alt="PyPI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.10%2B-3776ab.svg" alt="Python 3.10+"></a>
  <a href="tests/test_ag_yok.py"><img src="https://img.shields.io/badge/a%C4%9F%20eri%C5%9Fimi-yok-0f766e.svg" alt="ağ erişimi yok"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/%C3%A7ekirdek%20ba%C4%9F%C4%B1ml%C4%B1l%C4%B1k-0-0f766e.svg" alt="çekirdekte sıfır bağımlılık"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/lisans-MIT-green.svg" alt="Lisans: MIT"></a>
</p>

<p align="center">
  <b><a href="https://github.com/ahmettalha69/maskeli/releases/latest/download/Maskeli.exe">Windows için indir (Maskeli.exe)</a></b> — kurulum gerekmez, Python gerekmez
</p>

<p align="center">
  <a href="#hızlı-başlangıç">Hızlı başlangıç</a> ·
  <a href="#panel-terminal-bilmeden-kullanım">Panel</a> ·
  <a href="#neleri-bulur">Neleri bulur?</a> ·
  <a href="#desteklenen-dosyalar">Dosyalar</a> ·
  <a href="#sınırlar">Sınırlar</a> ·
  <a href="#english">English</a>
</p>

<p align="center"><img src="docs/once-sonra.png" alt="maskeli önce/sonra: müşteri Excel'indeki isim, TC, telefon, e-posta ve IBAN yer tutucularla değişiyor, tutarlar aynı kalıyor" width="900"></p>

> 🔒 **Verileriniz bilgisayarınızdan çıkmaz.** İnternet bağlantısı, API anahtarı ya da bulut servisi yok.
> Bu yalnızca bir iddia değil: [`tests/test_ag_yok.py`](tests/test_ag_yok.py) kaynak kodda hiçbir ağ
> kütüphanesi olmadığını ve internet tamamen kapalıyken her şeyin çalıştığını her sürümde doğrular.

> **Önce verini bul, sonra maskele.** Kişisel verinin bilgisayarınızda nerede durduğunu görmek için kardeş araç
> [izci](https://github.com/ahmettalha69/izci): klasörleri, ağ paylaşımlarını ya da tüm bilgisayarı tarar ve ham veri içermeyen bir KVKK ön test raporu çıkarır.

Elinizde müşteri listesi olan bir Excel, şikâyet kaydı olan bir Word dosyası ya da isimlerle dolu bir sunum var.
Bunu ChatGPT'ye özetletmek, bir danışmanla paylaşmak ya da eğitimde kullanmak istiyorsunuz, ama içinde
TC kimlik numaraları, telefonlar ve isimler var. KVKK açısından bu verilerin dışarı çıkmaması gerekiyor.

`maskeli` dosyayı açar, kişisel verileri bulur, **biçimi bozmadan** yer tutucularla değiştirir ve
yapay zekânın cevabına gerçek değerleri geri koyar.

- **Biçim bozulmaz.** Excel'de formüller ve sayılar, Word'de kalın/italik ve tablolar, PowerPoint'te slayt düzeni yerinde kalır.
- **Tutarlıdır.** "Ahmet Yılmaz", "Ahmet Bey", "AHMET YILMAZ" hep `[KISI_1]` olur; yapay zekâ kimin kim olduğunu bilmeden ilişkileri anlar.
- **Geri alınabilir.** Gerçek değerler bilgisayarınızda kalan bir anahtar dosyasındadır; cevabı tek adımda gerçek isimlere çevirirsiniz.
- **Yanlış alarm vermez.** TC, VKN, IBAN ve kart numaraları matematiksel kontrol hanesiyle doğrulanır; "Deniz kenarı" ya da "Gül Kurusu Çay" maskelenmez.
- **Herkes kullanabilir.** Çalışanlar için sürükle-bırak masaüstü paneli, geliştiriciler için Python API ve komut satırı.

## Hızlı başlangıç

```bash
pip install maskeli[belge]
maskeli maskele musteriler.xlsx      # → musteriler_maskeli.xlsx + anahtar + rapor
```

Ya da kodda:

```python
import maskeli

metin, anahtar = maskeli.maskele("Sayın Ayşe Demir, TC 10000000146, tel 0532 123 45 67")
# 'Sayın [KISI_1], TC [TCKN_1], tel [TELEFON_1]'

maskeli.geri_koy("[KISI_1] aranmalı.", anahtar)
# 'Ayşe Demir aranmalı.'
```

## Akış: maskele → yapay zekâya ver → geri koy

```
musteriler.xlsx ──maskele──► musteriler_maskeli.xlsx ──► ChatGPT / Claude / danışman
                     │                                            │
                     ▼                                            ▼
     musteriler_maskeli.anahtar.json  ◄───geri koy───  "[KISI_1] 3 kez iade istedi…"
     (ayrı anahtar klasöründe kalır)                              │
                                                                  ▼
                                                 "Ahmet Yılmaz 3 kez iade istedi…"
```

Anahtar dosyası gerçek değerleri içerir ve **yalnızca sizin bilgisayarınızda** kalır. Yapay zekâ yalnızca
`[KISI_1]`'i görür.

### Anahtar dosyası nerede?

Maskeli dosyanın yanına **yazılmaz**; ikisi yan yana durursa birlikte paylaşılabilir ya da yapay zekâya
birlikte yüklenebilir. Anahtarlar kullanıcıya özel ayrı bir klasöre gider:

| Sistem | Anahtar klasörü |
|---|---|
| Windows | `%LOCALAPPDATA%\maskeli\anahtarlar` |
| macOS | `~/Library/Application Support/maskeli/anahtarlar` |
| Linux | `~/.local/share/maskeli/anahtarlar` |

Başka bir klasör (ör. şifreli bir disk) için `MASKELI_ANAHTAR_KLASORU` ortam değişkenini ya da
`--anahtar-klasoru` seçeneğini kullanın. Maskeli dosyanın adını değiştirmediyseniz geri koyarken anahtar
kendiliğinden bulunur; yapay zekânın ürettiği yeni bir dosya için anahtarı panelde "Anahtar seç…" ile ya da
`--anahtar` ile verin. `maskeli anahtarlar` komutu klasörü ve içindekileri gösterir.

> **Maskeleme anonimleştirme değildir.** Geri alınabilir maskeleme (`[KISI_1]`) KVKK açısından
> *takma adlandırmadır*: anahtar dosyası durdukça veri kişisel veri sayılır ve KVKK yükümlülükleri
> (ör. yurt dışına aktarım için m.9) sürer. `maskeli` riski azaltır, yükümlülüğü kaldırmaz. Geri dönüşü
> olmayan bir çıktı gerekiyorsa `--mod kismi` kullanın ve anahtar saklamayın.

## Kurulum

```bash
pip install maskeli            # metin maskeleme — sıfır bağımlılık
pip install maskeli[belge]     # + Excel, Word, PowerPoint, PDF desteği
pip install maskeli[panel]     # + masaüstü paneli (sürükle-bırak)
```

## Panel: terminal bilmeden kullanım

Çalışanlar için kompakt bir masaüstü paneli var. Komut yazmak gerekmez:

<p align="center"><img src="docs/panel.png" alt="maskeli masaüstü paneli" width="420"></p>

| Sekme | Ne yapar |
|---|---|
| **Dosya** | Excel, Word, PowerPoint, PDF, CSV dosyalarını sürükleyip bırakın, **Maskele**'ye basın. Sonuç orijinalin yanına kaydedilir; çift tıklayınca açılır. |
| **Metin** | Bir e-postayı ya da notu yapıştırın. Maskeli hâli panoya kopyalanır, doğrudan ChatGPT'ye yapıştırabilirsiniz. |
| **Geri koy** | Yapay zekânın cevabını yapıştırın; gerçek isimler ve numaralar geri gelir. Metin sekmesinin anahtarı otomatik kullanılır. |

```bash
maskeli-panel
```

### Windows: hazır program

**[Maskeli.exe'yi indirin](https://github.com/ahmettalha69/maskeli/releases/latest/download/Maskeli.exe)** ve çift tıklayın. Kurulum ya da Python gerekmez; dosyaları
exe'nin simgesinin üzerine sürükleyip bırakmak da olur.

- Exe, her sürümde GitHub Actions üzerinde bu depodaki koddan, testler geçtikten sonra üretilir
  ([`exe.yml`](.github/workflows/exe.yml)). Elle yüklenmiş bir dosya değildir.
- Exe imzalı değildir; Windows ilk açılışta "Windows kişisel bilgisayarınızı korudu" uyarısı gösterebilir.
  **Ek bilgi → Yine de çalıştır** ile açılır.
- İndirdiğiniz dosyanın değiştirilmediğini doğrulamak için [sürüm sayfasındaki](https://github.com/ahmettalha69/maskeli/releases/latest)
  `Maskeli.exe.sha256` ile karşılaştırabilirsiniz: `certutil -hashfile Maskeli.exe SHA256`

Exe'yi kendiniz üretmek isterseniz `paketleme\Maskeli_exe_olustur.bat` dosyasına çift tıklayın;
testler Windows'ta çalıştırılır ve `dist\Maskeli.exe` oluşur.

## Kullanım (geliştiriciler için)

### Komut satırı

```bash
maskeli maskele musteriler.xlsx sikayet.docx sunum.pptx
# ✓ musteriler.xlsx → musteriler_maskeli.xlsx  (Kişi adı 6, T.C. kimlik no 3, Telefon 5, ...)
#   anahtar: …/maskeli/anahtarlar/musteriler_maskeli.anahtar.json  (gerçek değerler — paylaşmayın)
#   rapor:   musteriler_maskeli.rapor.txt

maskeli tara sozlesme.docx                 # dosyayı değiştirmeden ne bulunduğunu göster
maskeli maskele rapor.docx --mod kismi     # geri alınamaz kısmi gizleme: 05** *** ** 67
maskeli maskele liste.xlsx -t TCKN,TELEFON # yalnızca seçilen türler

# Yapay zekânın cevabına (ya da maskeli dosyaya) gerçek değerleri geri koy
maskeli geri-koy musteriler_maskeli.xlsx   # anahtar, anahtar klasöründe bulunur
maskeli geri-koy cevap.docx --anahtar ~/.local/share/maskeli/anahtarlar/musteriler_maskeli.anahtar.json
pbpaste | maskeli geri-koy - --anahtar musteriler_maskeli.anahtar.json
maskeli anahtarlar                         # anahtar klasörünü ve içindekileri göster

maskeli metin "Sayın Ahmet Yılmaz, TC 10000000146"
# Sayın [KISI_1], TC [TCKN_1]
```

### Python

```python
import maskeli

metin, anahtar = maskeli.maskele("Sayın Ahmet Yılmaz, TC 10000000146, tel 0532 123 45 67")
# 'Sayın [KISI_1], TC [TCKN_1], tel [TELEFON_1]'

cevap = yapay_zeka(metin)                 # örn. "[KISI_1] aranmalı."
maskeli.geri_koy(cevap, anahtar)          # "Ahmet Yılmaz aranmalı."

sonuc = maskeli.dosya_maskele("musteriler.xlsx")
sonuc.cikti, sonuc.anahtar, sonuc.rapor   # dosya yolları (anahtar, anahtar klasöründe)
maskeli.dosya_geri_koy("musteriler_maskeli.xlsx")   # anahtarı kendisi bulur
maskeli.anahtar_klasoru()                 # anahtarların yazıldığı klasör
```

## Neleri bulur?

| Tür | Yer tutucu | Nasıl | Güvenilirlik |
|---|---|---|---|
| T.C. kimlik no | `[TCKN_1]` | 11 hane + resmi kontrol hanesi hesabı | çok yüksek |
| Vergi kimlik no | `[VKN_1]` | 10 hane + kontrol hesabı + "vergi/VKN" bağlamı | çok yüksek |
| IBAN | `[IBAN_1]` | TR + mod-97 doğrulaması | çok yüksek |
| Kredi/banka kartı | `[KART_1]` | Luhn doğrulaması | çok yüksek |
| E-posta | `[EPOSTA_1]` | kalıp | çok yüksek |
| Telefon | `[TELEFON_1]` | cep ve sabit hat kalıpları; 444/0850 kurumsal numaralar hariç | yüksek |
| Plaka | `[PLAKA_1]` | il kodu (01–81) + Türk plaka harf/rakam kuralları | yüksek |
| Pasaport no | `[PASAPORT_1]` | kalıp + "pasaport" bağlamı | yüksek |
| IP adresi | `[IP_1]` | kalıp | orta |
| Adres | `[ADRES_1]` | Mah./Cad./Sk./No: içeren kelime dizileri | orta |
| Kişi adı | `[KISI_1]` | ~430 yaygın Türkçe isim + soyadı + bağlam ("Sayın", "… Bey/Hanım") | orta–yüksek |

Doğrulama hesapları rastgele sayıların yanlışlıkla maskelenmesini engeller. 11 haneli bir sipariş numarası,
kontrol hanesi tutmadığı için TC kimlik no sayılmaz.

**Gündelik kelime olan isimler** (Deniz, Gül, Umut, Bayram, Fatih…) ancak yanlarında soyadı ya da bağlam
varsa isim sayılır. "Deniz kenarında" maskelenmez, "Deniz Kaya" maskelenir.

**Tablolarda kolon başlığı ipucu verir.** "Ad Soyad", "Alıcı", "TC Kimlik No", "GSM", "Teslimat Adresi"
gibi başlıkların altındaki her hücre o türde sayılır. "Ürün Adı", "Şube", "Marka" gibi kolonlarda isim aranmaz,
yani "Gül Kurusu Çay" bir kişi sayılmaz.

## Desteklenen dosyalar

| Biçim | Ne korunur | Not |
|---|---|---|
| `.xlsx` `.xlsm` | hücre biçimleri, formüller, sayfa yapısı | sayı hücreleri geri konduğunda yine sayı olur; grafik ve resimler korunmayabilir |
| `.docx` | yazı tipi, kalın/italik/renk, tablolar, üst/alt bilgi, köprüler | yarısı kalın yazılmış bir numara bile tek parça maskelenir |
| `.pptx` | slayt düzeni, metin kutuları, tablolar, konuşmacı notları | grafik içindeki veriler işlenmez |
| `.csv` `.tsv` | ayraç (`;` `,`), Excel'in Türkçe kodlaması (cp1254) | |
| `.txt` `.md` `.log` | satır sonları | |
| `.pdf` | sayfa düzeni, yazı tipleri, kişisel veri olmayan metin | **gerçek karartma**, aşağıya bakın |

**PDF: gerçek karartma.** Üstüne yalnızca siyah kutu çizen araçlar metni yerinde bırakır; kopyala-yapıştırla
geri okunabilir. `maskeli` kişisel veriyi **sayfanın içinden siler**, yerine siyah kutu ve içinde `[KISI_1]`
gibi etiket koyar. Kişisel veri olmayan metin seçilebilir kalır, böylece yapay zekâ belgeyi okuyabilir ve
cevabına gerçek değerler geri konabilir.

- Form alanları ve notlar sayfaya gömülür; bağlantılar, belge bilgileri (yazar, başlık), küçük resimler
  ve dosyada kalan eski içerik temizlenir.
- Veri bir resmin üstündeyse (ör. taranmış belgeye eklenmiş görünmez metin) o sayfa siyah kutularla
  birlikte resme çevrilir; rapor bunu yazar.
- **Güvenlik kilidi:** Kaydetmeden önce çıktı yeniden okunur. Maskelenen bir değer hâlâ okunabiliyorsa
  sayfa resme çevrilir; yine okunabiliyorsa dosya hiç yazılmaz.
- Taranmış (fotoğraf) PDF'lerde metin yoktur, OCR gerekir; bu sürümde desteklenmez. Hiç metni olmayan PDF
  maskelenmez ve hata verilir, bazı sayfaları metinsiz olan PDF için rapor o sayfaları listeler.
- Maskeli PDF'e geri koyarken metin `.txt` olarak çıkar (orijinal PDF zaten sizdedir).
- PDF için [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) (Apache-2.0/BSD-3, Chrome'un PDF motoru)
  kullanılır.

## Büyük dosyalar

Sipariş dökümü gibi büyük Excel dosyaları için ölçümler (11 kolonluk tipik sipariş tablosu, test makinesi;
sizin bilgisayarınızda süre farklı olabilir):

| Satır | Süre | Bellek | Mod |
|---|---|---|---|
| 50.000 | ~14 sn | ~350 MB | normal: hücre biçimleri korunur |
| 250.000 | ~75 sn | ~250 MB | akış: satır satır işlenir |

- **~1 milyon hücrenin üstünde akış moduna geçilir.** Dosya bütünüyle belleğe alınmaz. Değerler, formüller
  ve sayfalar korunur, hücre biçimleri (renk, kalınlık) korunmaz. Rapor bunu not olarak yazar.
- Aynı değer ("Kadıköy", "Teslim edildi") tekrar tekrar taranmaz. Tutar, adet gibi sayılar hiç taranmaz.
- Rapor büyük dosyada da kısa kalır: kolon bazında özet ve ilk 200 kayıt.
- Panel işlem sırasında ilerlemeyi gösterir.

## Rapor

Her maskelemede bir `*.rapor.txt` oluşur: kaç veri bulundu, hangi konumda, ve **kontrol etmeniz önerilenler**
(adres gibi daha düşük güvenle bulunanlar). Raporda gerçek değerler açıkça yazmaz (`A**** Y*****`).

## Sınırlar

- İsim ve adres tespiti sözlük ve kurallarla yapılır, **%100 değildir**. Sözlükte olmayan nadir bir isim,
  bağlam yoksa kaçabilir. Paylaşmadan önce maskeli dosyaya göz atın ve raporu okuyun.
- Sağlık, din, siyasi görüş gibi KVKK m.6 özel nitelikli verileri serbest metinden anlamak dil modeli
  gerektirir. `maskeli` bunları tespit etmez.
- `maskeli` hukuki danışmanlık değildir. Geri alınabilir maskeleme anonimleştirme değil takma
  adlandırmadır: anahtar dosyası ile kişiye geri dönülebildiği için veri kişisel veri olmaya devam eder.

## Yol haritası

- [x] Gerçek PDF karartması (metni silerek)
- [x] İsim sözlüğünün genişletilmesi (0.2.1: ~820 isim)
- [ ] Kurum adı tespiti
- [ ] Tarayıcıda çalışan demo (Pyodide; veri yine cihazdan çıkmaz)
- [ ] `.odt`, `.eml`, `.json` desteği

## Katkı

Hata bildirirken **gerçek kişisel veri paylaşmayın**. Uydurma değerler kullanın. Geçerli kontrol hanesine
sahip uydurma bir TC için `10000000146` kullanabilirsiniz. Ayrıntılar [CONTRIBUTING.md](CONTRIBUTING.md)'de.

```bash
git clone https://github.com/ahmettalha69/maskeli && cd maskeli
pip install -e ".[dev]"
pytest
python ornekler/ornek_uret.py   # uydurma verili örnek Excel/Word/PowerPoint/PDF/CSV üretir
```

## Benzer projeler

- [kvkk-pii](https://pypi.org/project/kvkk-pii/): Türkçe metinlerde kişisel veri tespiti; isteğe bağlı dil
  modeli katmanlarıyla özel nitelikli verileri de arar. Metin odaklıdır. `maskeli` ise belge biçimlerini
  koruyarak maskelemeye ve terminal kullanmayan çalışanlar için bir panele odaklanır. İki proje bağımsız
  olarak geliştirilmiştir ve ortak kod içermez.
- [Microsoft Presidio](https://github.com/microsoft/presidio): çok dilli, genel amaçlı kişisel veri tespiti.

## English

`maskeli` detects and masks Turkish personal data (national ID with checksum, tax ID, IBAN, cards, phones,
e-mails, plates, addresses, person names) in **Excel, Word, PowerPoint, CSV, text and PDF** files —
locally, with no network access — preserving formatting, and restores the originals in AI responses
afterwards via a local key file. `pip install maskeli[belge]`.
Windows users can download the ready-to-run desktop app:
[Maskeli.exe](https://github.com/ahmettalha69/maskeli/releases/latest/download/Maskeli.exe).

## Lisans

MIT
