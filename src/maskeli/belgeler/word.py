"""Word (.docx) — python-docx ile, paragraf ve karakter biçimleri korunur.

Gövde, tablolar, metin kutuları, üst ve alt bilgiler işlenir. Tablolarda
ilk satır başlık kabul edilip kolon türü tahmin edilir ("Ad Soyad" kolonu
gibi).
"""

from __future__ import annotations

import docx
from docx.oxml.ns import qn

from ..tespit import baslik_ipucu
from ._ortak import Birim, dugumlere_uygula

_XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


def _korunsun(dugum) -> None:
    dugum.set(_XML_SPACE, "preserve")


def _metin_dugumleri(p_el) -> list:
    return list(p_el.iter(qn("w:t")))


class WordBelgesi:
    cikti_uzantisi = None
    notlar: list[str] = []

    def __init__(self, yol: str):
        self.belge = docx.Document(yol)
        self._ipucu: dict = {}  # paragraf öğesi -> ipucu (öğeler canlı tutulur)
        self._tablo_ipuclari()

    def _tablo_ipuclari(self) -> None:
        for tablo in self.belge.tables:
            satirlar = tablo.rows
            if len(satirlar) < 2:
                continue
            basliklar = [baslik_ipucu(h.text) for h in satirlar[0].cells]
            for satir in list(satirlar)[1:]:
                for c, hucre in enumerate(satir.cells):
                    if c < len(basliklar) and basliklar[c]:
                        for p in hucre.paragraphs:
                            self._ipucu[p._p] = basliklar[c]

    def _paragraflar(self):
        govde = self.belge.element.body
        for i, p in enumerate(govde.iter(qn("w:p"))):
            yield p, f"paragraf {i + 1}"
        for s, bolum in enumerate(self.belge.sections):
            for ad, parca in (("üst bilgi", bolum.header), ("alt bilgi", bolum.footer)):
                if parca.is_linked_to_previous and s > 0:
                    continue
                for i, p in enumerate(parca._element.iter(qn("w:p"))):
                    yield p, f"{ad} {s + 1}.{i + 1}"

    def birimler(self, yazilacak: bool = True):
        for p, konum in self._paragraflar():
            dugumler = _metin_dugumleri(p)
            if not dugumler:
                continue
            metin = "".join(d.text or "" for d in dugumler)
            if not metin.strip():
                continue
            # Hücre paragrafının tamamı ipucu alır; "Ad Soyad" kolonundaki hücre gibi
            ipucu = self._ipucu.get(p)

            def yaz(d, dugumler=dugumler):
                dugumlere_uygula(dugumler, d, _korunsun)

            yield Birim(metin, ipucu, konum, yaz)

    def kaydet(self, yol: str) -> None:
        self.belge.save(yol)
