"""Maskeleme ve geri koyma motoru."""

from __future__ import annotations

import json
import os
import re
from collections import Counter
from dataclasses import dataclass

from ._metin import SATIR_SONU, katla
from .tespit import TUR_ADLARI, TURLER, Bulgu, tespit_et

YER_TUTUCU = re.compile(r"\[(" + "|".join(TURLER) + r")_(\d+)\]")
_SAYISAL = {"TCKN", "VKN", "TELEFON", "IBAN", "KART", "PASAPORT", "IP"}


@dataclass
class Kayit:
    """Rapor için maskelenen her verinin kaydı."""

    tur: str
    yer_tutucu: str
    onizleme: str
    konum: str
    guven: str
    grup: str = ""  # ör. Excel'de "Siparişler › Müşteri Adı" — raporda kolon bazında özet için


def kismi_gizle(tur: str, deger: str) -> str:
    """Değerin biçimini koruyup çoğunu yıldızlar.

    >>> kismi_gizle("TELEFON", "0532 123 45 67")
    '05** *** ** 67'
    >>> kismi_gizle("KISI", "Ahmet Yılmaz")
    'A**** Y*****'
    >>> kismi_gizle("EPOSTA", "ayse.demir@gmail.com")
    'a*********@gmail.com'
    """
    if tur == "EPOSTA" and "@" in deger:
        ad, alan = deger.split("@", 1)
        return ad[:1] + "*" * (len(ad) - 1) + "@" + alan
    if tur in _SAYISAL or tur == "PLAKA":
        yer = [i for i, c in enumerate(deger) if c.isalnum()]
        acik = set(yer[:2] + yer[-2:]) if len(yer) > 6 else set(yer[:1])
        return "".join(c if (i in acik or not c.isalnum()) else "*" for i, c in enumerate(deger))
    # Kişi, adres: her kelimenin ilk harfi kalır
    return " ".join(k[:1] + "*" * (len(k) - 1) if k[:1].isalpha() else k for k in deger.split(" "))


ORNEK_SINIRI = 200


class Maskeleyici:
    """Bir belge (ya da belge grubu) boyunca tutarlı maskeleme yapar.

    Aynı değer her yerde aynı yer tutucuyu alır: "Ahmet Yılmaz" belgenin
    her yerinde ``[KISI_1]`` olur. Gerçek değerler ``anahtar`` sözlüğünde
    tutulur ve ``geri_koy`` ile yerine konur.

    mod:
      "etiket" — [KISI_1] gibi geri alınabilir yer tutucular (varsayılan)
      "kismi"  — 05** *** ** 67 gibi kısmi gizleme (geri alınamaz)
    """

    def __init__(self, mod: str = "etiket", turler: tuple[str, ...] | None = None):
        if mod not in ("etiket", "kismi"):
            raise ValueError("mod 'etiket' ya da 'kismi' olmalı")
        self.mod = mod
        self.turler = tuple(turler) if turler else TURLER
        self.anahtar: dict[str, str] = {}
        # Rapor için: büyük dosyalarda bellek şişmesin diye tüm kayıtlar değil,
        # sayaçlar ve sınırlı sayıda örnek tutulur.
        self.kayitlar: list[Kayit] = []          # ilk ORNEK_SINIRI kayıt
        self.orta_kayitlar: list[Kayit] = []     # düşük güvenli ilk 50 kayıt
        self.toplam = 0
        self.orta_sayisi = 0
        self._tur_sayaci: Counter = Counter()
        self._grup_sayaci: dict[str, Counter] = {}
        self._esleme: dict[tuple[str, str], str] = {}
        self._sayac: Counter = Counter()
        self._parca: dict[str, str | None] = {}  # isim parçası -> yer tutucu (belirsizse None)
        # konum -> [(yer tutucu, o konumdaki orijinal yazım), ...] — dosyayı birebir geri açmak için
        self.izler: dict[str, list[tuple[str, str]]] = {}
        self.ekler: dict = {}  # belge türüne özel bilgiler (ör. Excel'de sayı olan hücreler)
        self._onbellek: dict = {}   # (metin, ipucu) -> bulgular; tekrar eden hücreler bir kez taranır
        self._surum = 0             # isim parçaları değişince önbellek geçersizleşir

    # ------------------------------------------------------------ yardımcılar
    @staticmethod
    def _normal(tur: str, deger: str) -> str:
        if tur in _SAYISAL:
            r = re.sub(r"[^0-9A-Za-z]", "", deger).upper()
            if tur == "TELEFON":
                r = r[-10:]
            return r
        return " ".join(katla(deger).split())

    def _bilinen_parcalar(self) -> set[str]:
        return {p for p, t in self._parca.items() if t is not None}

    def _kisi_kaydet(self, deger: str, yt: str) -> None:
        parcalar = [katla(p) for p in deger.split() if len(p) >= 3]
        for p in parcalar if len(parcalar) > 1 else []:
            onceki = self._parca.get(p, "∅")
            yeni = yt if onceki in ("∅", yt) else None
            if onceki != yeni:
                self._parca[p] = yeni
                self._surum += 1

    def _yer_tutucu(self, b: Bulgu) -> str:
        n = self._normal(b.tur, b.deger)
        anahtar = (b.tur, n)
        if anahtar in self._esleme:
            return self._esleme[anahtar]
        if b.tur == "KISI" and len(n.split()) == 1 and self._parca.get(n):
            yt = self._parca[n]
            self._esleme[anahtar] = yt
            return yt
        self._sayac[b.tur] += 1
        yt = f"[{b.tur}_{self._sayac[b.tur]}]"
        self._esleme[anahtar] = yt
        self.anahtar[yt] = b.deger.replace(SATIR_SONU, " ")
        if b.tur == "KISI":
            self._kisi_kaydet(b.deger, yt)
        return yt

    # ------------------------------------------------------------ genel API
    def tespit(self, metin: str, ipucu: str | None = None) -> list[Bulgu]:
        if self._onbellek.get("_surum") != self._surum:
            self._onbellek = {"_surum": self._surum}
            self._bilinen = self._bilinen_parcalar()
        anahtar = (metin, ipucu)
        sonuc = self._onbellek.get(anahtar)
        if sonuc is None:
            sonuc = tespit_et(metin, ipucu, self.turler, self._bilinen)
            if len(self._onbellek) > 50_000:
                self._onbellek = {"_surum": self._surum}
            self._onbellek[anahtar] = sonuc
        return sonuc

    def ogren(self, metin: str, ipucu: str | None = None) -> None:
        """Belgeyi değiştirmeden kişileri tanır.

        Belgeyi iki kez gezmek, "Yılmaz Bey" gibi sadece soyadı geçen yerlerin
        tam ad belgenin ilerisinde geçse bile doğru kişiye bağlanmasını sağlar.
        """
        if ipucu and ipucu != "KISI":
            return  # bu geçiş yalnızca kişi adlarını öğrenir
        for b in self.tespit(metin, ipucu):
            if b.tur == "KISI" and len(b.deger.split()) > 1:
                self._yer_tutucu(b)

    def duzenlemeler(
        self, metin: str, ipucu: str | None = None, konum: str = "", grup: str = "",
    ) -> list[tuple[int, int, str]]:
        """(başlangıç, bitiş, yeni_metin) listesi döndürür — biçim korumalı yazıcılar için."""
        sonuc = []
        for b in sorted(self.tespit(metin, ipucu), key=lambda x: x.bas):
            yeni = kismi_gizle(b.tur, b.deger) if self.mod == "kismi" else self._yer_tutucu(b)
            yt = yeni if self.mod == "etiket" else f"[{b.tur}]"
            self._kaydet(b, yt, konum, grup)
            sonuc.append((b.bas, b.son, yeni))
        # Orijinal yazım tam addan farklıysa ("Yılmaz Bey") konum izi saklanır
        if self.mod == "etiket" and konum and sonuc:
            iz = [(yeni, metin[bas:son].replace(SATIR_SONU, " ")) for bas, son, yeni in sonuc]
            if any(self.anahtar.get(y) != d for y, d in iz):
                self.izler[konum] = iz
        return sonuc

    def _kaydet(self, b: Bulgu, yt: str, konum: str, grup: str) -> None:
        self.toplam += 1
        self._tur_sayaci[b.tur] += 1
        if grup:
            self._grup_sayaci.setdefault(grup, Counter())[b.tur] += 1
        if len(self.kayitlar) < ORNEK_SINIRI or (b.guven == "orta" and len(self.orta_kayitlar) < 50):
            k = Kayit(b.tur, yt, kismi_gizle(b.tur, b.deger), konum, b.guven, grup)
            if len(self.kayitlar) < ORNEK_SINIRI:
                self.kayitlar.append(k)
            if b.guven == "orta" and len(self.orta_kayitlar) < 50:
                self.orta_kayitlar.append(k)
        if b.guven == "orta":
            self.orta_sayisi += 1

    def maskele(self, metin: str, ipucu: str | None = None, konum: str = "") -> str:
        """Metindeki kişisel verileri maskeler.

        >>> m = Maskeleyici()
        >>> m.maskele("Ahmet Yılmaz'ı 0532 123 45 67'den arayın.")
        "[KISI_1]'ı [TELEFON_1]'den arayın."
        >>> m.geri_koy("[KISI_1] ile görüşüldü.")
        'Ahmet Yılmaz ile görüşüldü.'
        """
        return uygula(metin, self.duzenlemeler(metin, ipucu, konum))

    def geri_koy(self, metin: str) -> str:
        return geri_koy(metin, self.anahtar)

    # ------------------------------------------------------------ anahtar ve rapor
    def anahtar_kaydet(self, yol: str, dosya: str | None = None) -> None:
        """Anahtarı yazar. ``dosya``: bu anahtarın ait olduğu maskeli dosya (geri koyarken bulmak için)."""
        from .anahtarlar import izinleri_kis

        veri = {
            "_uyari": "Bu dosya maskelenen gerçek kişisel verileri içerir. Paylaşmayın, "
                      "maskeli dosyayla birlikte göndermeyin.",
            **({"dosya": os.path.abspath(dosya)} if dosya else {}),
            "anahtar": self.anahtar,
            "konumlar": self.izler,
            **({"ekler": self.ekler} if self.ekler else {}),
        }
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        izinleri_kis(yol)

    @staticmethod
    def anahtar_yukle(yol: str) -> dict[str, str]:
        """Anahtar dosyasından {yer_tutucu: gerçek_değer} sözlüğünü okur."""
        return Maskeleyici.anahtar_dosyasi_yukle(yol)[0]

    @staticmethod
    def anahtar_dosyasi_yukle(yol: str) -> tuple[dict[str, str], dict[str, list]]:
        """(anahtar, konumlar) döndürür."""
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
        if "anahtar" in veri:
            return veri["anahtar"], veri.get("konumlar", {})
        return veri, {}

    def ozet(self) -> dict[str, int]:
        return dict(self._tur_sayaci)

    def rapor(self, baslik: str = "", fiil: str = "maskelendi") -> str:
        satirlar = []
        if baslik:
            satirlar += [baslik, "=" * len(baslik), ""]
        if not self.toplam:
            return "\n".join(satirlar + ["Kişisel veri bulunamadı."])
        satirlar.append(f"Toplam {_sayi(self.toplam)} kişisel veri {fiil}:")
        for tur, n in self._tur_sayaci.most_common():
            satirlar.append(f"  - {TUR_ADLARI.get(tur, tur)}: {_sayi(n)}")
        if self._grup_sayaci:
            satirlar += ["", "Kolon bazında:"]
            for g, c in self._grup_sayaci.items():
                ic = ", ".join(f"{TUR_ADLARI.get(t, t).lower()} {_sayi(n)}" for t, n in c.most_common())
                satirlar.append(f"  - {g}: {ic}")
        if self.orta_sayisi:
            satirlar += ["", f"Kontrol etmeniz önerilenler (daha düşük güvenle bulundu, {_sayi(self.orta_sayisi)} adet):"]
            for k in self.orta_kayitlar:
                satirlar.append(f"  - {k.konum or '-'}: {TUR_ADLARI.get(k.tur, k.tur)} {k.onizleme} → {k.yer_tutucu}")
            if self.orta_sayisi > len(self.orta_kayitlar):
                satirlar.append(f"  … ve {_sayi(self.orta_sayisi - len(self.orta_kayitlar))} tane daha")
        satirlar += [
            "", "Not: İsim ve adres tespiti sözlük ve kurallarla yapılır; %100 değildir.",
            "Paylaşmadan önce maskeli dosyaya göz atın.",
        ]
        if self.mod == "etiket":
            satirlar += [
                "Geri alınabilir maskeleme anonimleştirme değil, takma adlandırmadır: anahtar",
                "durdukça veri kişisel veri sayılır ve KVKK yükümlülükleri sürer.",
            ]
        satirlar += ["", "Ayrıntılı liste" + (f" (ilk {ORNEK_SINIRI}):" if self.toplam > ORNEK_SINIRI else ":")]
        for k in self.kayitlar:
            satirlar.append(f"  {k.konum or '-':<22} {k.yer_tutucu:<14} {TUR_ADLARI.get(k.tur, k.tur):<16} {k.onizleme}")
        if self.toplam > len(self.kayitlar):
            satirlar.append(f"  … ve {_sayi(self.toplam - len(self.kayitlar))} kayıt daha")
        return "\n".join(satirlar)


def _sayi(n: int) -> str:
    """1234567 -> '1.234.567'"""
    return f"{n:,}".replace(",", ".")


def uygula(metin: str, duzenlemeler: list[tuple[int, int, str]]) -> str:
    """Düzenlemeleri sondan başa uygular."""
    for bas, son, yeni in sorted(duzenlemeler, key=lambda d: d[0], reverse=True):
        metin = metin[:bas] + yeni + metin[son:]
    return metin


def geri_koy_duzenlemeleri(
    metin: str, anahtar: dict[str, str], iz: list | None = None,
) -> list[tuple[int, int, str]]:
    """Yer tutucuların yerine konacak değerler.

    ``iz`` verilirse ve bu konumdaki yer tutucular maskeleme anındakiyle
    aynı sıradaysa, her biri o konumdaki orijinal yazımına döner
    ("Öztürk Bey" yine "Öztürk Bey" olur). Aksi hâlde kişinin tam adı kullanılır.
    """
    eslesmeler = [m for m in YER_TUTUCU.finditer(metin) if m.group(0) in anahtar]
    if iz and len(iz) == len(eslesmeler) and all(m.group(0) == i[0] for m, i in zip(eslesmeler, iz)):
        return [(m.start(), m.end(), i[1]) for m, i in zip(eslesmeler, iz)]
    return [(m.start(), m.end(), anahtar[m.group(0)]) for m in eslesmeler]


def geri_koy(metin: str, anahtar: dict[str, str]) -> str:
    """Yer tutucuları anahtardaki gerçek değerlerle değiştirir."""
    return uygula(metin, geri_koy_duzenlemeleri(metin, anahtar))


def maskele(metin: str, mod: str = "etiket") -> tuple[str, dict[str, str]]:
    """Tek seferlik kullanım: (maskeli_metin, anahtar) döndürür.

    >>> maskeli, anahtar = maskele("TC: 10000000146")
    >>> maskeli
    'TC: [TCKN_1]'
    """
    m = Maskeleyici(mod)
    m.ogren(metin)
    return m.maskele(metin), m.anahtar
