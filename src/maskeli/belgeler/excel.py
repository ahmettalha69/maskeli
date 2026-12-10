"""Excel (.xlsx, .xlsm) — openpyxl ile.

İki çalışma biçimi vardır:

* Normal mod (varsayılan): dosya bütünüyle açılır; hücre biçimleri, renkler,
  kolon genişlikleri korunur.
* Akış modu (çok büyük dosyalar, ~1 milyon hücre üstü): dosya satır satır
  okunur ve yazılır; bellek kullanımı düşük kalır. Değerler, formüller ve
  sayfalar korunur; hücre biçimleri korunmaz.
"""

from __future__ import annotations

import os

import openpyxl
from openpyxl.utils import get_column_letter

from ..motor import uygula
from ..tespit import baslik_ipucu
from ._ortak import Birim

AKIS_ESIGI = 1_000_000  # hücre sayısı
_SAYISAL_IPUCLARI = (None, "TCKN", "VKN", "TELEFON", "IBAN", "KART")


def hucre_sayisi(yol: str) -> int:
    """Dosyadaki yaklaşık hücre sayısı (dosyayı açmadan, boyut bilgisinden)."""
    kitap = openpyxl.load_workbook(yol, read_only=True)
    try:
        toplam = sum((ws.max_row or 0) * (ws.max_column or 0) for ws in kitap.worksheets)
    finally:
        kitap.close()
    # Bazı programlar boyut bilgisini yazmaz; o durumda dosya büyüklüğüne bak
    if toplam <= 1 and os.path.getsize(yol) > 15_000_000:
        return AKIS_ESIGI + 1
    return toplam


def _metne(deger, ipucu):
    """Hücre değerini taranacak metne çevirir; taranmayacaksa None."""
    if deger is None or isinstance(deger, bool):
        return None
    if isinstance(deger, str):
        if deger.startswith("="):
            return None  # formül
        return deger
    if isinstance(deger, (int, float)):
        if ipucu not in _SAYISAL_IPUCLARI:
            return None  # sayı isim/adres olamaz
        metin = str(int(deger)) if isinstance(deger, float) and deger.is_integer() else str(deger)
        # Hızlı yol: kişisel veri olabilecek uzunlukta olmayan sayılar (tutar, adet) atlanır
        if ipucu is None and len(metin) not in (10, 11, 13, 14, 15, 16, 17, 18, 19):
            return None
        return metin
    return None  # tarih vb.


class ExcelBelgesi:
    cikti_uzantisi = None

    def __init__(self, yol: str, akis: bool | None = None):
        self.yol = yol
        self.xlsm = yol.lower().endswith(".xlsm")
        self.sayisal_konumlar: set[str] = set()
        hucre = hucre_sayisi(yol)
        self.akis = (hucre > AKIS_ESIGI) if akis is None else akis
        self.tek_gecis = self.akis
        if self.akis:
            self.kitap = None
            self.cikis = openpyxl.Workbook(write_only=True)
            self.notlar = [
                "Büyük dosya hızlı akış modunda işlendi: değerler, formüller ve sayfalar korundu; "
                "hücre biçimleri (renk, kalınlık, kolon genişliği) korunmadı.",
            ]
        else:
            self.kitap = openpyxl.load_workbook(yol, keep_vba=self.xlsm)
            self.notlar = [
                "Excel'deki grafikler ve resimler maskeli kopyada korunmayabilir; veriler ve hücre biçimleri korunur.",
                "Formül içeren hücrelere dokunulmadı.",
            ]

    # ------------------------------------------------------------ ortak hücre mantığı
    def _birim(self, deger, satir: int, kolon: int, sayfa: str, ipuclari: dict, basliklar: dict, ata):
        ipucu = ipuclari.get(kolon) if satir > 1 else None
        metin = _metne(deger, ipucu)
        if metin is None or not metin.strip():
            return None
        if isinstance(deger, (int, float)) and ipucu not in _SAYISAL_IPUCLARI:
            ipucu = None
        konum = f"{sayfa}!{get_column_letter(kolon)}{satir}"
        sayi = isinstance(deger, (int, float))

        def yaz(d, metin=metin, konum=konum, sayi=sayi):
            yeni = uygula(metin, d)
            if sayi:
                self.sayisal_konumlar.add(konum)
            # Geri koyarken aslen sayı olan hücre yine sayı olur
            if konum in self.sayisal_konumlar and "[" in metin and yeni.lstrip("-").isdigit():
                ata(int(yeni))
            else:
                ata(yeni)

        grup = f"{sayfa} › {basliklar.get(kolon) or get_column_letter(kolon)}" if satir > 1 else ""
        return Birim(metin, ipucu, konum, yaz, grup)

    # ------------------------------------------------------------ gezinme
    def birimler(self, yazilacak: bool = True):
        if self.akis:
            yield from self._akis_birimleri(yazilacak)
            return
        for sayfa in self.kitap.worksheets:
            ipuclari: dict = {}
            basliklar: dict = {}
            for satir in sayfa.iter_rows():
                for hucre in satir:
                    if hucre.row == 1:
                        ipuclari[hucre.column] = baslik_ipucu(hucre.value)
                        basliklar[hucre.column] = hucre.value
                    if hucre.data_type == "f":
                        continue

                    def ata(v, hucre=hucre):
                        hucre.value = v

                    b = self._birim(hucre.value, hucre.row, hucre.column, sayfa.title, ipuclari, basliklar, ata)
                    if b:
                        yield b

    def _akis_birimleri(self, yazilacak: bool):
        kitap = openpyxl.load_workbook(self.yol, read_only=True, keep_links=False)
        try:
            for sayfa in kitap.worksheets:
                cikis_sayfasi = self.cikis.create_sheet(sayfa.title) if yazilacak else None
                ipuclari: dict = {}
                basliklar: dict = {}
                for r, satir in enumerate(sayfa.iter_rows(values_only=True), 1):
                    degerler = list(satir)
                    if r == 1:
                        ipuclari = {c: baslik_ipucu(v) for c, v in enumerate(degerler, 1)}
                        basliklar = {c: v for c, v in enumerate(degerler, 1)}
                    for c, deger in enumerate(degerler, 1):
                        def ata(v, c=c):
                            degerler[c - 1] = v

                        b = self._birim(deger, r, c, sayfa.title, ipuclari, basliklar, ata)
                        if b:
                            yield b
                    if cikis_sayfasi is not None:
                        cikis_sayfasi.append(degerler)
        finally:
            kitap.close()

    def kaydet(self, yol: str) -> None:
        if self.akis:
            self.cikis.save(yol)
        else:
            self.kitap.save(yol)
