"""Metindeki kişisel verileri bulur.

Her tür sırayla aranır; daha önce bir türe ait olarak işaretlenen bir
metin parçası bir sonraki türe tekrar verilmez. Sıra güvenilirliğe
göredir: matematiksel doğrulaması olan türler önce, isimler en son.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ._dogrulama import iban_gecerli, luhn_gecerli, tckn_gecerli, vkn_gecerli
from ._isimler import BELIRSIZ, ISIMLER, SOYAD_DEGIL, UNVAN_SONRASI_DEGIL, UNVANLAR
from ._metin import SATIR_SONU, katla

TURLER = ("EPOSTA", "IBAN", "KART", "TCKN", "VKN", "TELEFON", "PASAPORT", "IP", "PLAKA", "ADRES", "KISI")

TUR_ADLARI = {
    "KISI": "Kişi adı", "TCKN": "T.C. kimlik no", "VKN": "Vergi kimlik no", "TELEFON": "Telefon",
    "EPOSTA": "E-posta", "IBAN": "IBAN", "KART": "Kart no", "PLAKA": "Plaka", "ADRES": "Adres",
    "IP": "IP adresi", "PASAPORT": "Pasaport no",
}


@dataclass(frozen=True)
class Bulgu:
    """Bulunan bir kişisel veri."""

    tur: str
    bas: int
    son: int
    deger: str
    guven: str = "yuksek"  # "kesin" | "yuksek" | "orta"


# ---------------------------------------------------------------- kalıplar

_EPOSTA = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IBAN = re.compile(r"\bTR\s?\d{2}(?:\s?\d{4}){5}\s?\d{2}\b", re.IGNORECASE)
_KART = re.compile(r"(?<![\d])(?:\d[ -]?){12,18}\d(?![\d])")
_TCKN = re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)")
_VKN = re.compile(r"(?<!\d)\d{10}(?!\d)")
_CEP = re.compile(
    r"(?<![\d+(])\(?(?:\+?90[\s.-]?|0[\s.-]?)?\(?5\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\d)")
_SABIT = re.compile(
    r"(?<![\d+(])\(?(?:\+?90[\s.-]?|0[\s.-]?)\(?[2-4]\d{2}\)?[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}(?!\d)")
_PASAPORT = re.compile(r"\b[A-Z]\d{8}\b")
_IP = re.compile(r"(?<![\d.])(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)(?![\d.])")
_PLAKA = re.compile(r"(?<![\w])(0[1-9]|[1-7]\d|8[01])\s?([A-PR-VYZ]{1,3})\s?(\d{2,5})(?![\w])")
_KELIME = re.compile(r"[^\W\d_]+(?:\.(?=\s))?")
_TOKEN = re.compile(r"\S+")

_VKN_BAGLAM = re.compile(r"(vergi|vkn|v\.k\.n)", re.IGNORECASE)
_PASAPORT_BAGLAM = re.compile(r"pasaport|passport", re.IGNORECASE)

_ADRES_GUCLU = {
    "mah", "mh", "mahallesi", "mahalle", "cad", "cd", "caddesi", "cadde", "sk", "sok", "sokak",
    "sokagi", "bulv", "blv", "bulvar", "bulvari", "mevkii", "koyu",
}
_ADRES_ZAYIF = {"no", "kat", "daire", "d", "blok", "apt", "apartmani", "sitesi", "site", "kapi", "ic"}


def _rakam(s: str) -> str:
    return re.sub(r"\D", "", s)


class _Isaret:
    """Hangi karakterlerin zaten bir türe verildiğini tutar."""

    def __init__(self, n: int):
        self.dolu = bytearray(n)

    def bos_mu(self, bas: int, son: int) -> bool:
        return not any(self.dolu[bas:son])

    def isaretle(self, bas: int, son: int) -> None:
        self.dolu[bas:son] = b"\x01" * (son - bas)


# ---------------------------------------------------------------- dedektörler

def _kaliptan(metin, isaret, kalip, tur, dogrula=None, guven="yuksek", baglam=None, baglam_sonra=False):
    """baglam: değerden önceki 40 karakterde aranır; baglam_sonra=True ise sonraki 30 karakterde de."""
    sonuc = []
    for m in kalip.finditer(metin):
        bas, son = m.span()
        if not isaret.bos_mu(bas, son):
            continue
        if dogrula and not dogrula(m.group(0)):
            continue
        if baglam is not None:
            onceki = metin[max(0, bas - 40):bas]
            sonraki = metin[son:son + 30] if baglam_sonra else ""
            if not baglam.search(onceki) and not baglam.search(sonraki):
                continue
        isaret.isaretle(bas, son)
        sonuc.append(Bulgu(tur, bas, son, m.group(0), guven))
    return sonuc


def _telefon(metin, isaret):
    sonuc = []
    for kalip in (_CEP, _SABIT):
        for m in kalip.finditer(metin):
            bas, son = m.span()
            r = _rakam(m.group(0))
            if r.startswith("90"):
                r = r[2:]
            if r.startswith("0"):
                r = r[1:]
            if m.group(0).startswith("(") and ")" not in m.group(0):
                bas += 1  # parantez numaranın tamamını sarıyor: "(0532 123 45 67)"
            if len(r) != 10 or not isaret.bos_mu(bas, son):
                continue
            isaret.isaretle(bas, son)
            sonuc.append(Bulgu("TELEFON", bas, son, metin[bas:son], "yuksek"))
    return sonuc


def _plaka_gecerli(m: re.Match) -> bool:
    harf, rakam = len(m.group(2)), len(m.group(3))
    return (harf == 1 and 4 <= rakam <= 5) or (harf == 2 and 3 <= rakam <= 4) or (harf == 3 and 2 <= rakam <= 3)


def _plaka(metin, isaret):
    sonuc = []
    for m in _PLAKA.finditer(metin):
        bas, son = m.span()
        if _plaka_gecerli(m) and isaret.bos_mu(bas, son):
            isaret.isaretle(bas, son)
            sonuc.append(Bulgu("PLAKA", bas, son, m.group(0), "yuksek"))
    return sonuc


def _adres(metin, isaret):
    """Adres benzeri kelime dizilerini bulur.

    Bir dizi; büyük harfle başlayan kelimeler, sayılar, 'No:12' gibi
    parçalar ve adres anahtar kelimelerinden oluşur. Küçük harfli sıradan
    bir kelimede kesilir. En az bir güçlü anahtar kelime (Mah., Cad., Sk.)
    ve en az 3 parça içermelidir.
    """
    tokenler = [(m.start(), m.end(), m.group(0)) for m in _TOKEN.finditer(metin)]
    sonuc = []
    i = 0
    while i < len(tokenler):
        dizi, guclu = [], False
        j = i
        while j < len(tokenler):
            bas, son, t = tokenler[j]
            if not isaret.bos_mu(bas, son):
                break
            if dizi and "\n" in metin[dizi[-1][1]:bas]:
                break
            temiz = t.strip(",;()")
            k = katla(temiz.rstrip(".:"))
            k_on = katla(temiz.split(":")[0].rstrip("."))
            uygun = (
                k in _ADRES_GUCLU or k in _ADRES_ZAYIF or k_on in _ADRES_ZAYIF
                or any(c.isdigit() for c in temiz)
                or temiz[:1].isupper() or temiz in {"/", "-"}
            )
            if not uygun or (temiz.endswith(":") and k_on not in _ADRES_ZAYIF):
                break
            if k in _ADRES_GUCLU:
                guclu = True
            if not guclu and (k in UNVANLAR or katla(temiz) in UNVANLAR):
                j += 1  # "Sayın" gibi unvanlar adresin parçası değildir
                dizi = []
                continue
            dizi.append((bas, son, t))
            j += 1
            if t.endswith(",") and not guclu:
                dizi = []  # "Ahmet Yılmaz, Moda Cad." — virgülden önceki kısım adres değil
                continue
            if t.endswith(".") and k not in _ADRES_GUCLU | _ADRES_ZAYIF and guclu \
                    and (j >= len(tokenler) or not tokenler[j][2][:1].isdigit()):
                break
        if guclu and len(dizi) >= 3:
            # Güçlü anahtar kelimeden önce en fazla 4 kelime al
            ilk_guclu = next(n for n, (_, _, t) in enumerate(dizi)
                             if katla(t.strip(",;()").rstrip(".:")) in _ADRES_GUCLU)
            dizi = dizi[max(0, ilk_guclu - 4):]
            bas, son = dizi[0][0], dizi[-1][1]
            while son > bas and metin[son - 1] in ",;.:(":
                if metin[son - 1] == "." and katla(metin[bas:son].split()[-1].rstrip(".")) in _ADRES_GUCLU:
                    break
                son -= 1
            isaret.isaretle(bas, son)
            sonuc.append(Bulgu("ADRES", bas, son, metin[bas:son], "orta"))
            i = j
        else:
            i = max(j, i + 1)
    return sonuc


_HITAP = {"bey", "hanim", "beyefendi", "hanimefendi"}


def _buyuk_mu(k: str) -> bool:
    return k[:1].isupper()


def _isim(metin, isaret, bilinen: frozenset | set = frozenset()):
    """Sözlükteki isimlerden ve bağlamdan kişi adlarını bulur."""
    kelimeler = [(m.start(), m.end(), m.group(0)) for m in _KELIME.finditer(metin)]
    sonuc = []
    i = 0
    while i < len(kelimeler):
        bas, son, k = kelimeler[i]
        if not _buyuk_mu(k) or not isaret.bos_mu(bas, son):
            i += 1
            continue
        a = katla(k.rstrip("."))
        onceki = katla(kelimeler[i - 1][2]) if i > 0 else ""
        unvanli = i > 0 and onceki in UNVANLAR and metin[kelimeler[i - 1][1]:bas].strip() in ("", ".")

        # Ardından gelen soyadı adayları (yalnız boşlukla ayrılmış, büyük harfli)
        ek = []
        j = i + 1
        while j < len(kelimeler) and len(ek) < 3:
            b2, s2, k2 = kelimeler[j]
            ara = metin[kelimeler[j - 1][1]:b2]
            # Satır sonu yalnızca addan hemen sonra aşılır ("Ahmet⏎Yılmaz");
            # "Can Yıldırım⏎İmza"da alt satırın ilk kelimesi soyadı sayılmaz.
            satir_atla = ara == SATIR_SONU and not ek
            if (ara not in (" ", "  ") and not satir_atla) or not _buyuk_mu(k2) or katla(k2.rstrip(".")) in SOYAD_DEGIL \
                    or not isaret.bos_mu(b2, s2) or k2.endswith("."):
                break
            ek.append(kelimeler[j])
            j += 1

        # Hemen ardından "Bey/Hanım" geliyorsa: "Gül Hanım", "Demir Bey'e"
        sonraki = kelimeler[i + 1] if i + 1 < len(kelimeler) else None
        hitapli = (
            sonraki is not None and not ek
            and metin[son:sonraki[0]] == " "
            and katla(sonraki[2]) in _HITAP
        )

        kisi = False
        if hitapli and a not in UNVAN_SONRASI_DEGIL and a not in SOYAD_DEGIL:
            kisi = True
        elif a in ISIMLER:
            kisi = True
        elif a in BELIRSIZ and (ek or unvanli):
            kisi = True
        elif unvanli and a not in UNVAN_SONRASI_DEGIL and a not in SOYAD_DEGIL:
            kisi = True
        elif a in bilinen and a not in SOYAD_DEGIL:
            kisi = True
            ek = []  # bilinen parça tek başına işaretlenir

        if kisi:
            son_ = ek[-1][1] if ek else son
            if k.endswith(".") and not ek:
                son_ -= 1
            isaret.isaretle(bas, son_)
            guven = "yuksek" if (ek or unvanli or hitapli or a in bilinen) else "orta"
            sonuc.append(Bulgu("KISI", bas, son_, metin[bas:son_], guven))
            i = j if ek else i + 1
        else:
            i += 1
    return sonuc


# ---------------------------------------------------------------- ana fonksiyon

def tespit_et(
    metin: str,
    ipucu: str | None = None,
    turler: tuple[str, ...] | None = None,
    bilinen_isimler: frozenset | set = frozenset(),
) -> list[Bulgu]:
    """Metindeki kişisel verileri bulur.

    ipucu: Metnin tamamının hangi türde olduğu biliniyorsa (ör. Excel'de
    "Telefon" başlıklı kolon) o tür. Bu durumda değer bütünüyle o tür sayılır.

    >>> [(b.tur, b.deger) for b in tespit_et("Ahmet Yılmaz 0532 123 45 67")]
    [('TELEFON', '0532 123 45 67'), ('KISI', 'Ahmet Yılmaz')]
    """
    if not metin or not metin.strip():
        return []
    secili = set(turler or TURLER)
    # Hızlı ön filtre: rakam, büyük harf ya da @ içermeyen metinde (ör. "teslim edildi")
    # hiçbir tür bulunamaz. Büyük tablolarda taramanın çoğunu atlatır.
    if not ipucu and not any(c.isdigit() or c.isupper() or c == "@" for c in metin):
        return []

    if ipucu == "KISI_DEGIL":
        secili -= {"KISI", "ADRES"}
        ipucu = None
    if ipucu and ipucu in secili:
        bas = len(metin) - len(metin.lstrip())
        son = len(metin.rstrip())
        deger = metin[bas:son]
        if ipucu in {"TCKN", "VKN", "TELEFON", "IBAN", "KART"} and not any(c.isdigit() for c in deger):
            pass
        else:
            return [Bulgu(ipucu, bas, son, deger, "kesin")]

    isaret = _Isaret(len(metin))
    bulgular: list[Bulgu] = []
    if "EPOSTA" in secili:
        bulgular += _kaliptan(metin, isaret, _EPOSTA, "EPOSTA", guven="kesin")
    if "IBAN" in secili:
        bulgular += _kaliptan(metin, isaret, _IBAN, "IBAN", iban_gecerli, "kesin")
    if "KART" in secili:
        bulgular += _kaliptan(metin, isaret, _KART, "KART",
                              lambda s: luhn_gecerli(s) and _rakam(s)[0] in "345689"
                              and len(_rakam(s)) in (15, 16, 19), "kesin")
    if "TCKN" in secili:
        bulgular += _kaliptan(metin, isaret, _TCKN, "TCKN", tckn_gecerli, "kesin")
    if "VKN" in secili:
        bulgular += _kaliptan(metin, isaret, _VKN, "VKN", vkn_gecerli, "kesin",
                              baglam=_VKN_BAGLAM, baglam_sonra=True)
    if "TELEFON" in secili:
        bulgular += _telefon(metin, isaret)
    if "PASAPORT" in secili:
        bulgular += _kaliptan(metin, isaret, _PASAPORT, "PASAPORT", guven="yuksek",
                              baglam=_PASAPORT_BAGLAM, baglam_sonra=True)
    if "IP" in secili:
        bulgular += _kaliptan(metin, isaret, _IP, "IP", guven="orta")
    if "PLAKA" in secili:
        bulgular += _plaka(metin, isaret)
    if "ADRES" in secili:
        bulgular += _adres(metin, isaret)
    if "KISI" in secili:
        bulgular += _isim(metin, isaret, bilinen_isimler)
    return bulgular


# ---------------------------------------------------------------- başlık ipuçları

_KIMLIK_KELIMELERI = {"no", "id", "kod", "kodu", "tarih", "tarihi", "sayisi", "adet", "tutar", "numarasi", "sayi"}
_KISI_DEGIL_KELIMELERI = {
    "urun", "urunler", "marka", "model", "kategori", "firma", "sirket", "magaza", "sube", "depo",
    "sehir", "il", "ilce", "semt", "bolge", "renk", "beden", "aciklama", "durum", "statu", "product",
}
_KISI_KELIMELERI = {
    "musteri", "alici", "gonderen", "personel", "calisan", "hasta", "ogrenci", "veli", "yetkili",
    "kurye", "surucu", "sofor", "kisi", "uye", "abone", "kullanici", "name", "isim", "soyisim",
}


def baslik_ipucu(baslik: object) -> str | None:
    """Bir tablo kolon başlığından içeriğin türünü tahmin eder.

    >>> baslik_ipucu("Müşteri Adı"), baslik_ipucu("Ürün Adı"), baslik_ipucu("GSM")
    ('KISI', 'KISI_DEGIL', 'TELEFON')
    """
    if baslik is None:
        return None
    k = katla(str(baslik)).strip()
    if not k or len(k) > 40:
        return None
    parca = [p for p in re.split(r"[^a-z0-9]+", k) if p]
    if not parca:
        return None
    ps = set(parca)
    if ps & {"tc", "tckn", "kimlik"} and "vergi" not in ps:
        return "TCKN"
    if ps & {"vkn", "vergi"}:
        return "VKN"
    if ps & {"telefon", "tel", "gsm", "cep", "phone", "mobile", "telefonu"}:
        return "TELEFON"
    if ps & {"eposta", "email", "mail", "posta"} and ("e" in ps or ps & {"eposta", "email", "mail"}):
        return "EPOSTA"
    if "iban" in ps:
        return "IBAN"
    if "plaka" in ps or "plakasi" in ps:
        return "PLAKA"
    if ps & {"adres", "adresi", "address"}:
        return "ADRES"
    if ps & _KISI_DEGIL_KELIMELERI:
        return "KISI_DEGIL"
    if parca[0] in {"ad", "adi", "isim", "soyad", "soyadi", "adsoyad", "name"} and not (ps & _KIMLIK_KELIMELERI):
        return "KISI"
    if ps & _KISI_KELIMELERI and not (ps & _KIMLIK_KELIMELERI):
        return "KISI"
    return None
