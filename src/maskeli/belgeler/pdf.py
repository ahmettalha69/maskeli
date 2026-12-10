"""PDF — metin çıkarılır, maskelenir ve .txt olarak kaydedilir.

Neden PDF'in kendisi değil? PDF'te gerçek karartma (redaksiyon), metni
sayfanın içinden silmeyi gerektirir. Üstüne yalnızca siyah kutu çizen
araçlar metni yerinde bırakır; kopyala-yapıştırla geri okunabilir. Güvenli
olmayan bir karartma yerine şimdilik dürüst bir çözüm sunuyoruz: maskeli
metin. Taranmış (fotoğraf) PDF'lerde metin bulunmaz; OCR gerekir.
"""

from __future__ import annotations

from pypdf import PdfReader

from ..motor import uygula
from ._ortak import Birim


class PdfBelgesi:
    cikti_uzantisi = ".txt"

    def __init__(self, yol: str):
        okuyucu = PdfReader(yol)
        self.sayfalar = [(s.extract_text() or "") for s in okuyucu.pages]
        self.notlar = [
            "PDF'ten maskeli METİN çıkarıldı (.txt); sayfa düzeni korunmadı.",
        ]
        if not any(t.strip() for t in self.sayfalar):
            self.notlar.append(
                "PDF'te okunabilir metin bulunamadı; taranmış (fotoğraf) bir belge olabilir. "
                "Bu sürüm OCR yapmaz — dosya MASKELENMEDİ.")

    def birimler(self, yazilacak: bool = True):
        for i, metin in enumerate(self.sayfalar):
            def yaz(d, i=i, metin=metin):
                self.sayfalar[i] = uygula(metin, d)

            yield Birim(metin, None, f"sayfa {i + 1}", yaz)

    def kaydet(self, yol: str) -> None:
        with open(yol, "w", encoding="utf-8") as f:
            for i, metin in enumerate(self.sayfalar, 1):
                f.write(f"--- Sayfa {i} ---\n{metin.rstrip()}\n\n")
