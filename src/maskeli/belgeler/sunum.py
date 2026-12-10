"""PowerPoint (.pptx) — python-pptx ile, slayt düzeni ve yazı biçimleri korunur.

Metin kutuları, gruplanmış şekiller, tablolar (ilk satır başlık) ve
konuşmacı notları işlenir.
"""

from __future__ import annotations

from pptx import Presentation
from pptx.oxml.ns import qn

from ..tespit import baslik_ipucu
from ._ortak import Birim, dugumlere_uygula


def _sekiller(sekiller):
    for s in sekiller:
        if s.shape_type == 6 or hasattr(s, "shapes"):  # grup
            try:
                yield from _sekiller(s.shapes)
                continue
            except AttributeError:
                pass
        yield s


def _paragraf_birimi(p_el, ipucu, konum):
    dugumler = list(p_el.iter(qn("a:t")))
    if not dugumler:
        return None
    metin = "".join(d.text or "" for d in dugumler)
    if not metin.strip():
        return None

    def yaz(d, dugumler=dugumler):
        dugumlere_uygula(dugumler, d)

    return Birim(metin, ipucu, konum, yaz)


class SunumBelgesi:
    cikti_uzantisi = None

    def __init__(self, yol: str):
        self.sunum = Presentation(yol)
        self.notlar = ["Grafiklerin içindeki veriler (grafik tabloları) işlenmedi."]

    def birimler(self, yazilacak: bool = True):
        for n, slayt in enumerate(self.sunum.slides, 1):
            for sekil in _sekiller(slayt.shapes):
                if getattr(sekil, "has_table", False) and sekil.has_table:
                    tablo = sekil.table
                    satirlar = list(tablo.rows)
                    basliklar = [baslik_ipucu(h.text) for h in satirlar[0].cells] if len(satirlar) > 1 else []
                    for r, satir in enumerate(satirlar):
                        for c, hucre in enumerate(satir.cells):
                            ipucu = basliklar[c] if r > 0 and c < len(basliklar) else None
                            for p in hucre.text_frame.paragraphs:
                                b = _paragraf_birimi(p._p, ipucu, f"slayt {n}, tablo {r + 1}.{c + 1}")
                                if b:
                                    yield b
                elif getattr(sekil, "has_text_frame", False) and sekil.has_text_frame:
                    for p in sekil.text_frame.paragraphs:
                        b = _paragraf_birimi(p._p, None, f"slayt {n}")
                        if b:
                            yield b
            if slayt.has_notes_slide:
                for p in slayt.notes_slide.notes_text_frame.paragraphs:
                    b = _paragraf_birimi(p._p, None, f"slayt {n} notu")
                    if b:
                        yield b

    def kaydet(self, yol: str) -> None:
        self.sunum.save(yol)
