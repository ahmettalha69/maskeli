"""PDF — gerçek karartma: kişisel veri sayfanın içinden silinir.

Yalnızca üstüne siyah kutu çizen araçlar metni yerinde bırakır; kopyala-
yapıştırla geri okunabilir. maskeli bunu yapmaz:

1. Form alanları ve notlar sayfaya gömülür (düzleştirilir), kalan bağlantı
   ve not işaretleri silinir.
2. Kişisel veri içeren her metin parçası sayfadan **silinir**; aynı parçanın
   kişisel veri olmayan kısımları aynı yazı tipiyle, aynı yere yeniden yazılır.
   Veri yerine siyah kutu ve içinde ``[KISI_1]`` gibi etiket konur; böylece
   yapay zekâ etiketi görür, cevabına gerçek değer geri konabilir.
3. Kişisel veri bir resmin ya da iç içe bir nesnenin üstündeyse (taranmış
   belgeye eklenmiş görünmez metin gibi) o sayfa bütünüyle resme çevrilir.
4. Dosya pypdf ile baştan yazılır: belge bilgileri (yazar, başlık), XMP,
   küçük resimler, ekler ve kullanılmayan eski nesneler dışarıda kalır.
5. **Güvenlik kilidi:** Çıktı yeniden okunur. Maskelenen bir değer hâlâ o
   sayfada okunabiliyorsa sayfa resme çevrilip yeniden denenir; yine
   okunabiliyorsa dosya yazılmaz, hata verilir.

Taranmış (fotoğraf) PDF'te metin yoktur; OCR gerekir. Hiç metin yoksa dosya
maskelenmez ve hata verilir; bazı sayfalar metinsizse raporda yazılır.

Geri koyarken (``dosya_geri_koy``) PDF'in metni çıkarılır ve gerçek
değerlerle birlikte .txt olarak yazılır; orijinal PDF zaten sizdedir.
"""

from __future__ import annotations

import ctypes
import io
import os
from collections import Counter

import pypdfium2 as pdfium
import pypdfium2.raw as pr
from pypdf import PdfReader, PdfWriter

from .._metin import SATIR_SONU, katla
from ..motor import uygula
from ._ortak import Birim

_RESIM_OLCEGI = 200 / 72          # sayfa resme çevrilirken 200 dpi
_TURKCE_ASCII = str.maketrans("ğĞışŞİ", "gGisSI")   # Helvetica'da olmayan harfler
_TEMIZLENEN_SAYFA_ANAHTARLARI = ("/Thumb", "/Metadata", "/PieceInfo", "/Annots")


# ---------------------------------------------------------------- pdfium yardımcıları
def _karakter(tp, i: int) -> str:
    u = pr.FPDFText_GetUnicode(tp, i)
    if not u or 0xD800 <= u <= 0xDFFF:
        return "�"
    return chr(u)


def _kutu(tp, i: int):
    r = pr.FS_RECTF()
    if not pr.FPDFText_GetLooseCharBox(tp, i, r):
        return None
    if r.right - r.left <= 0 or r.top - r.bottom <= 0:
        return None
    return (r.left, r.bottom, r.right, r.top)


def _koken(tp, i: int):
    x, y = ctypes.c_double(), ctypes.c_double()
    pr.FPDFText_GetCharOrigin(tp, i, x, y)
    return x.value, y.value


def _sinir(nesne):
    l, b, r, t = (ctypes.c_float() for _ in range(4))
    if not pr.FPDFPageObj_GetBounds(nesne, l, b, r, t):
        return None
    return (l.value, b.value, r.value, t.value)


def _kesisir(a, b, pay: float = 0.5) -> bool:
    return not (a[2] <= b[0] + pay or b[2] <= a[0] + pay or a[3] <= b[1] + pay or b[3] <= a[1] + pay)


def _adres(nesne) -> int:
    return ctypes.cast(nesne, ctypes.c_void_p).value or 0


def _metin_ata(nesne, s: str) -> bool:
    tampon = ctypes.create_string_buffer(s.encode("utf-16-le") + b"\0\0")
    return bool(pr.FPDFText_SetText(nesne, ctypes.cast(tampon, pr.FPDF_WIDESTRING)))


def _sayfa_metni(tp) -> tuple[str, list]:
    """Sayfanın metni ve karakterleri (pdfium'un eklediği satır sonları dahil)."""
    n = pr.FPDFText_CountChars(tp)
    karakterler = [_karakter(tp, i) for i in range(n)]
    return "".join(karakterler), karakterler


def _birlesik(tp, karakterler: list[str]) -> tuple[str, list[int]]:
    """Tespit için metin: satır sonları tek ``SATIR_SONU`` karakteri olur.

    PDF'te bir telefon numarası ya da ad soyad satır sonunda bölünebilir
    ("0533 987 65⏎43"); satırlar birleştirilmezse kaçar. Döner: metin ve her
    karakterin sayfa metnindeki sırası.
    """
    cikti, harita = [], []
    for k, c in enumerate(karakterler):
        if c in "\r\n" and pr.FPDFText_IsGenerated(tp, k) == 1:
            if not cikti or cikti[-1].isspace():
                continue
            c = SATIR_SONU
        cikti.append(c)
        harita.append(k)
    return "".join(cikti), harita


def _duzlestir(belge) -> int:
    """Form alanlarını ve notları sayfaya gömer, kalan not işaretlerini siler."""
    silinen = 0
    for i in range(len(belge)):
        sayfa = belge[i]
        pr.FPDFPage_Flatten(sayfa.raw, pr.FLAT_PRINT)
        sayfa.close()
        sayfa = belge[i]   # düzleştirmeden sonra sayfa yeniden yüklenmeli
        while pr.FPDFPage_GetAnnotCount(sayfa.raw) > 0:
            if not pr.FPDFPage_RemoveAnnot(sayfa.raw, 0):
                break
            silinen += 1
        pr.FPDFPage_GenerateContent(sayfa.raw)
        sayfa.close()
    return silinen


def _belge_ac(yol: str):
    try:
        return pdfium.PdfDocument(yol)
    except pdfium.PdfiumError as e:
        raise ValueError(f"PDF açılamadı (bozuk ya da şifreli olabilir): {e}") from e


# ---------------------------------------------------------------- belge
class PdfBelgesi:
    def __init__(self, yol: str, geri: bool = False):
        self.yol = yol
        self.geri = geri
        self.cikti_uzantisi = ".txt" if geri else None
        self.notlar: list[str] = []
        self.duzenlemeler: dict[int, list] = {}

        belge = _belge_ac(yol)
        try:
            if not geri:
                _duzlestir(belge)
            self.sayfalar: list[str] = []
            self._tespit: list[tuple[str, list[int]]] = []
            metinsiz = []
            for i in range(len(belge)):
                sayfa = belge[i]
                tp = sayfa.get_textpage()
                metin, karakterler = _sayfa_metni(tp.raw)
                self.sayfalar.append(metin)
                self._tespit.append(_birlesik(tp.raw, karakterler))
                if not metin.strip():
                    resim_var = any(o.type == pr.FPDF_PAGEOBJ_IMAGE for o in sayfa.get_objects(max_depth=2))
                    if resim_var:
                        metinsiz.append(i + 1)
                tp.close()
                sayfa.close()
        finally:
            belge.close()

        if not any(t.strip() for t in self.sayfalar):
            raise ValueError(
                "PDF'te okunabilir metin bulunamadı; taranmış (fotoğraf) bir belge olabilir. "
                "maskeli OCR yapmaz — dosya MASKELENMEDİ.")
        if metinsiz and not geri:
            self.notlar.append(
                f"Şu sayfalarda metin yok, yalnızca resim var (taranmış olabilir): "
                f"{_liste(metinsiz)}. Bu sayfalar maskelenemedi; paylaşmadan önce kontrol edin.")

    def birimler(self, yazilacak: bool = True):
        for i, metin in enumerate(self.sayfalar):
            if self.geri:
                def yaz(d, i=i):
                    self.duzenlemeler[i] = list(d)

                yield Birim(metin, None, f"sayfa {i + 1}", yaz)
                continue

            birlesik, harita = self._tespit[i]

            def yaz(d, i=i, harita=harita):
                # birleşik metindeki konumlar sayfa metnine çevrilir
                self.duzenlemeler[i] = [(harita[b], harita[s - 1] + 1, y) for b, s, y in d if s > b]

            yield Birim(birlesik, None, f"sayfa {i + 1}", yaz)

    # ------------------------------------------------------------ kaydet
    def kaydet(self, yol: str) -> None:
        if self.geri or os.path.splitext(yol)[1].lower() == ".txt":
            with open(yol, "w", encoding="utf-8", newline="") as f:
                for i, metin in enumerate(self.sayfalar):
                    metin = uygula(metin, self.duzenlemeler.get(i, []))
                    metin = metin.replace("\r\n", "\n").replace("\r", "\n")
                    f.write(f"--- Sayfa {i + 1} ---\n{metin.rstrip()}\n\n")
            return

        resme = set()
        for deneme in range(2):
            veri, resme_cevrilen = self._karart(resme)
            sizan = self._sizinti(veri, resme_cevrilen)
            if not sizan:
                break
            resme |= sizan
        else:
            raise RuntimeError(
                "PDF güvenle karartılamadı: maskelenen bazı değerler hâlâ okunabiliyor "
                f"(sayfa {_liste(sorted(p + 1 for p in sizan))}). Dosya YAZILMADI.")
        with open(yol, "wb") as f:
            f.write(veri)
        if resme_cevrilen:
            self.notlar.append(
                f"Şu sayfalar güvenlik için resme çevrildi, metinleri seçilemez: "
                f"{_liste(sorted(p + 1 for p in resme_cevrilen))}.")
        self.notlar.append(
            "PDF gerçekten karartıldı: kişisel veriler sayfanın içinden silindi, yerlerine "
            "siyah kutu ve etiket kondu. Belge bilgileri (yazar, başlık) ve notlar temizlendi.")

    def _karart(self, zorla_resim: set[int]) -> tuple[bytes, set[int]]:
        belge = _belge_ac(self.yol)
        resme_cevrilen = set()
        try:
            _duzlestir(belge)
            yazi_tipi = pr.FPDFText_LoadStandardFont(belge.raw, b"Helvetica")
            for i, duz in sorted(self.duzenlemeler.items()):
                if not duz:
                    continue
                sayfa = belge[i]
                tp = sayfa.get_textpage()
                isaretler = _isaretler(tp.raw, duz)
                kalan = None if i in zorla_resim else _metinden_sil(
                    belge, sayfa, tp.raw, duz, isaretler, yazi_tipi)
                tp.close()
                if kalan is None:
                    _resme_cevir(belge, sayfa, isaretler)
                    resme_cevrilen.add(i)
                    kalan = range(len(isaretler))
                for e in kalan:   # metin nesnesine bağlanamayan işaretler sona eklenir
                    for kutu, etiket in isaretler[e]:
                        for o in _siyah_kutu(belge, kutu, etiket, yazi_tipi):
                            pr.FPDFPage_InsertObject(sayfa.raw, o)
                pr.FPDFPage_GenerateContent(sayfa.raw)
                sayfa.close()
            ham = io.BytesIO()
            belge.save(ham, flags=pr.FPDF_NO_INCREMENTAL)
        finally:
            belge.close()
        return _temiz_yaz(ham.getvalue()), resme_cevrilen

    def _sizinti(self, veri: bytes, resme_cevrilen: set[int]) -> set[int]:
        """Resme çevrilmesi gereken sayfalar: maskelenen bir değer hâlâ okunabiliyorsa
        ya da yeniden yazılan metin beklenenden belirgin biçimde farklıysa (yazı tipi
        bazı harfleri karşılayamadıysa sayfa bozuk görünmesin)."""
        aranan = {}
        for i, duz in self.duzenlemeler.items():
            degerler = {_kati(self.sayfalar[i][b:s]) for b, s, _ in duz}
            aranan[i] = {d for d in degerler if len(d) >= 2}
        sizan = set()
        okuyucu = PdfReader(io.BytesIO(veri))
        belge = pdfium.PdfDocument(veri)
        try:
            for i, degerler in aranan.items():
                if not degerler:
                    continue
                sayfa = belge[i]
                tp = sayfa.get_textpage()
                metinler = [_sayfa_metni(tp.raw)[0], okuyucu.pages[i].extract_text() or ""]
                tp.close()
                sayfa.close()
                for m in metinler:
                    m = _kati(m)
                    if any(d in m for d in degerler):
                        sizan.add(i)
                if i in resme_cevrilen:
                    continue
                beklenen = Counter(_kati(uygula(self.sayfalar[i], self.duzenlemeler[i])))
                cikan = Counter(_kati(metinler[0]))
                fark = sum(((beklenen - cikan) + (cikan - beklenen)).values())
                if fark > max(3, 0.02 * sum(beklenen.values())):
                    sizan.add(i)
        finally:
            belge.close()
        return sizan


def _liste(sayilar) -> str:
    return ", ".join(str(s) for s in sayilar)


def _kati(s: str) -> str:
    """Karşılaştırma için: boşluksuz, küçük harf, ASCII."""
    return "".join(katla(s).split())


# ---------------------------------------------------------------- karartma adımları
def _isaretler(tp, duzenlemeler) -> list:
    """Her düzenleme için siyah kutular ve etiket: [[(kutu, etiket ya da None), ...], ...].

    Değer birden çok satıra yayılıyorsa her satır ayrı kutu olur; etiket ilk kutuya yazılır.
    """
    sonuc = []
    for bas, son, etiket in duzenlemeler:
        satirlar: list[list[float]] = []
        for k in range(bas, son):
            if pr.FPDFText_IsGenerated(tp, k) == 1:
                continue
            kutu = _kutu(tp, k)
            if kutu is None:
                continue
            if satirlar:
                s = satirlar[-1]
                orta = (kutu[1] + kutu[3]) / 2
                if s[1] <= orta <= s[3] and kutu[0] >= s[0] - 1:
                    s[:] = [min(s[0], kutu[0]), min(s[1], kutu[1]), max(s[2], kutu[2]), max(s[3], kutu[3])]
                    continue
            satirlar.append(list(kutu))
        sonuc.append([(tuple(s), etiket if n == 0 else None) for n, s in enumerate(satirlar)])
    return sonuc


def _metinden_sil(belge, sayfa, tp, duzenlemeler, isaretler, yazi_tipi):
    """Kişisel veri içeren metin nesnelerini siler, geri kalan karakterleri yeniden yazar.

    Bu yöntemle güvenle yapılamıyorsa (veri bir resmin ya da iç içe nesnenin
    üstünde ise) hiçbir şeye dokunmadan None döner; sayfa resme çevrilir.
    Siyah kutu ve etiketler, okuma sırası bozulmasın diye verinin silindiği
    yere eklenir. Döner: hiçbir metin nesnesine bağlanamayan düzenlemeler.
    """
    s = sayfa.raw
    ust_duzey = [pr.FPDFPage_GetObject(s, j) for j in range(pr.FPDFPage_CountObjects(s))]
    sira = {_adres(o): j for j, o in enumerate(ust_duzey)}

    # Veri bir resmin, gölgelemenin ya da iç içe nesnenin üstündeyse metni silmek yetmez.
    kutular = [k for liste in isaretler for k, _ in liste]
    for o in ust_duzey:
        if pr.FPDFPageObj_GetType(o) in (pr.FPDF_PAGEOBJ_IMAGE, pr.FPDF_PAGEOBJ_SHADING, pr.FPDF_PAGEOBJ_FORM):
            sinir = _sinir(o)
            if sinir is None or any(_kesisir(sinir, k) for k in kutular):
                return None

    vurulan: dict[int, int] = {}   # karakter -> düzenleme sırası
    for e, (bas, son, _) in enumerate(duzenlemeler):
        for k in range(bas, son):
            vurulan[k] = e

    etkilenen: dict[int, object] = {}
    for k in vurulan:
        if pr.FPDFText_IsGenerated(tp, k) == 1:
            continue
        nesne = pr.FPDFText_GetTextObject(tp, k)
        if not nesne or _adres(nesne) not in sira:
            return None
        etkilenen[_adres(nesne)] = nesne
    if not etkilenen:
        return set(range(len(duzenlemeler)))

    # Her etkilenen nesnenin karakterleri (sayfa okuma sırasıyla)
    karakterler: dict[int, list[int]] = {a: [] for a in etkilenen}
    for k in range(pr.FPDFText_CountChars(tp)):
        if pr.FPDFText_IsGenerated(tp, k) == 1:
            continue
        nesne = pr.FPDFText_GetTextObject(tp, k)
        a = _adres(nesne)
        if a in karakterler:
            karakterler[a].append(k)

    yeniler = []   # (sıra, eski nesne, [yeni nesneler])
    yerlesen: set[int] = set()
    for a, nesne in sorted(etkilenen.items(), key=lambda x: sira[x[0]]):
        yeni = []
        for parca in _parcalar(tp, karakterler[a], vurulan):
            if isinstance(parca, int):
                if parca not in yerlesen:
                    yerlesen.add(parca)
                    for kutu, etiket in isaretler[parca]:
                        yeni += _siyah_kutu(belge, kutu, etiket, yazi_tipi)
                continue
            y = _kopya_metin(belge, nesne, *parca)
            if y is None:
                for o in yeni + [o for _, _, l in yeniler for o in l]:
                    pr.FPDFPageObj_Destroy(o)
                return None
            yeni.append(y)
        yeniler.append((sira[a], nesne, yeni))

    # Sondan başa: önce yenileri eskinin yerine ekle, sonra eskiyi sil
    for j, eski, yeni in sorted(yeniler, key=lambda x: x[0], reverse=True):
        for n, y in enumerate(yeni):
            pr.FPDFPage_InsertObjectAtIndex(s, y, j + 1 + n)
        pr.FPDFPage_RemoveObject(s, eski)
        pr.FPDFPageObj_Destroy(eski)
    return set(range(len(duzenlemeler))) - yerlesen


def _parcalar(tp, indeksler: list[int], vurulan: dict[int, int]) -> list:
    """Silinmeyecek karakterleri kelime kelime grupla: [((x, y), metin), ...];
    silinen her değerin yerine o düzenlemenin sırası (int) gelir.

    Her kelime kendi ilk harfinin konumuna yazılır; böylece kerning ve harf
    aralığı ayarları kaybolsa da kayma bir kelimeyi aşmaz.
    """
    sonuc = []
    simdiki: list[int] = []
    onceki = None

    def bitir():
        if simdiki:
            metin = "".join(_karakter(tp, k) for k in simdiki)
            if metin.strip():
                sonuc.append((_koken(tp, simdiki[0]), metin))
            simdiki.clear()

    for k in indeksler:
        if k in vurulan or (onceki is not None and k != onceki + 1):
            bitir()
        if k in vurulan:
            if not sonuc or sonuc[-1] != vurulan[k]:
                sonuc.append(vurulan[k])
        else:
            simdiki.append(k)
            if _karakter(tp, k).isspace():
                bitir()
        onceki = k
    bitir()
    return sonuc


def _kopya_metin(belge, kaynak, koken, metin: str):
    """``kaynak`` metin nesnesinin yazı tipi, boyutu ve rengiyle yeni bir metin nesnesi."""
    yazi_tipi = pr.FPDFTextObj_GetFont(kaynak)
    boyut = ctypes.c_float()
    if not yazi_tipi or not pr.FPDFTextObj_GetFontSize(kaynak, boyut):
        return None
    yeni = pr.FPDFPageObj_CreateTextObj(belge.raw, yazi_tipi, boyut.value)
    if not yeni:
        return None
    if not _metin_ata(yeni, metin):
        pr.FPDFPageObj_Destroy(yeni)
        return None
    m = pr.FS_MATRIX()
    pr.FPDFPageObj_GetMatrix(kaynak, m)
    m.e, m.f = koken
    pr.FPDFPageObj_SetMatrix(yeni, m)
    pr.FPDFTextObj_SetTextRenderMode(yeni, pr.FPDFTextObj_GetTextRenderMode(kaynak))
    for al, ver in ((pr.FPDFPageObj_GetFillColor, pr.FPDFPageObj_SetFillColor),
                    (pr.FPDFPageObj_GetStrokeColor, pr.FPDFPageObj_SetStrokeColor)):
        r, g, b, a = (ctypes.c_uint() for _ in range(4))
        if al(kaynak, r, g, b, a):
            ver(yeni, r.value, g.value, b.value, a.value)
    return yeni


def _resme_cevir(belge, sayfa, isaretler) -> None:
    """Sayfanın tamamını, veriler siyaha boyanmış hâlde tek bir resme çevirir."""
    s = sayfa.raw
    for liste in isaretler:
        for kutu, _ in liste:
            for o in _siyah_kutu(belge, kutu, None, None):
                pr.FPDFPage_InsertObject(s, o)
    pr.FPDFPage_GenerateContent(s)

    donus = sayfa.get_rotation()
    bitmap = sayfa.render(scale=_RESIM_OLCEGI, rotation=(360 - donus) % 360, may_draw_forms=False)

    while pr.FPDFPage_CountObjects(s) > 0:
        o = pr.FPDFPage_GetObject(s, 0)
        pr.FPDFPage_RemoveObject(s, o)
        pr.FPDFPageObj_Destroy(o)

    sol, alt, sag, ust = sayfa.get_cropbox()
    resim = pr.FPDFPageObj_NewImageObj(belge.raw)
    pr.FPDFImageObj_SetBitmap(None, 0, resim, bitmap.raw)
    pr.FPDFImageObj_SetMatrix(resim, sag - sol, 0, 0, ust - alt, sol, alt)
    pr.FPDFPage_InsertObject(s, resim)
    bitmap.close()


def _siyah_kutu(belge, kutu, etiket, yazi_tipi) -> list:
    """Siyah kutu ve (varsa) içine beyaz etiket; sayfaya eklenecek nesneler."""
    sol, alt, sag, ust = kutu
    yol = pr.FPDFPageObj_CreateNewRect(sol, alt, sag - sol, ust - alt)
    pr.FPDFPageObj_SetFillColor(yol, 0, 0, 0, 255)
    pr.FPDFPath_SetDrawMode(yol, pr.FPDF_FILLMODE_WINDING, False)
    if not etiket or not yazi_tipi:
        return [yol]

    yukseklik, genislik = ust - alt, sag - sol
    boyut = max(yukseklik * 0.75, 1.0)
    yazi = pr.FPDFPageObj_CreateTextObj(belge.raw, yazi_tipi, boyut)
    if not yazi:
        return [yol]
    if not _metin_ata(yazi, etiket.translate(_TURKCE_ASCII)):
        pr.FPDFPageObj_Destroy(yazi)
        return [yol]
    pr.FPDFPageObj_SetFillColor(yazi, 255, 255, 255, 255)
    yazi_siniri = _sinir(yazi) or (0, 0, genislik, boyut)
    olcek = min(1.0, (genislik - 1) / max(yazi_siniri[2] - yazi_siniri[0], 0.01))
    olcek = max(olcek, 3.0 / boyut)
    m = pr.FS_MATRIX(olcek, 0, 0, olcek, sol + 0.5, alt + (yukseklik - boyut * olcek * 0.72) / 2)
    pr.FPDFPageObj_SetMatrix(yazi, m)
    return [yol, yazi]


def _temiz_yaz(veri: bytes) -> bytes:
    """Yalnızca sayfaları yeni bir dosyaya kopyalar.

    Belge bilgileri, XMP, yer imleri, ekler, JavaScript ve pdfium'un dosyada
    bıraktığı kullanılmayan eski içerik akışları böylece dışarıda kalır.
    """
    okuyucu = PdfReader(io.BytesIO(veri))
    yazici = PdfWriter()
    for sayfa in okuyucu.pages:
        for anahtar in _TEMIZLENEN_SAYFA_ANAHTARLARI:
            if anahtar in sayfa:
                del sayfa[anahtar]
        yeni = yazici.add_page(sayfa)
        yeni.compress_content_streams()
    yazici.add_metadata({"/Producer": "maskeli"})
    cikti = io.BytesIO()
    yazici.write(cikti)
    return cikti.getvalue()
