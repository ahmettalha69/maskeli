"""CSV / TSV dosyaları — kolon başlıklarından tür tahmini yapılır."""

from __future__ import annotations

import csv
import io

from ..motor import uygula
from ..tespit import baslik_ipucu
from ._ortak import Birim
from .metin import metin_oku


class TabloBelgesi:
    cikti_uzantisi = None
    notlar: list[str] = []

    def __init__(self, yol: str):
        metin = metin_oku(yol)
        try:
            self.lehce = csv.Sniffer().sniff(metin[:4096], delimiters=",;\t|")
        except csv.Error:
            self.lehce = csv.excel_tab if yol.lower().endswith(".tsv") else csv.excel
        self.satirlar = list(csv.reader(io.StringIO(metin, newline=""), self.lehce))
        basliklar = self.satirlar[0] if self.satirlar else []
        self.ipuclari = [baslik_ipucu(b) for b in basliklar]
        self.basliklar = basliklar

    def birimler(self, yazilacak: bool = True):
        for r, satir in enumerate(self.satirlar):
            for c, deger in enumerate(satir):
                ipucu = self.ipuclari[c] if r > 0 and c < len(self.ipuclari) else None
                ad = self.basliklar[c] if c < len(self.basliklar) else f"kolon {c + 1}"

                def yaz(d, r=r, c=c, deger=deger):
                    self.satirlar[r][c] = uygula(deger, d)

                yield Birim(deger, ipucu, f"satır {r + 1}, {ad}", yaz, ad if r > 0 else "")

    def kaydet(self, yol: str) -> None:
        with open(yol, "w", encoding="utf-8-sig", newline="") as f:
            csv.writer(f, delimiter=self.lehce.delimiter, quotechar=self.lehce.quotechar or '"').writerows(self.satirlar)
