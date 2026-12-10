"""Düz metin dosyaları (.txt, .md, .log)."""

from __future__ import annotations

from ..motor import uygula
from ._ortak import Birim


def metin_oku(yol: str) -> str:
    with open(yol, "rb") as f:
        ham = f.read()
    for kodlama in ("utf-8-sig", "cp1254"):
        try:
            return ham.decode(kodlama)
        except UnicodeDecodeError:
            continue
    return ham.decode("latin-1")


class MetinBelgesi:
    cikti_uzantisi = None
    notlar: list[str] = []

    def __init__(self, yol: str):
        self.satirlar = metin_oku(yol).splitlines(keepends=True)

    def birimler(self, yazilacak: bool = True):
        for i, satir in enumerate(self.satirlar):
            govde = satir.rstrip("\r\n")
            son = satir[len(govde):]

            def yaz(d, i=i, govde=govde, son=son):
                self.satirlar[i] = uygula(govde, d) + son

            yield Birim(govde, None, f"satır {i + 1}", yaz)

    def kaydet(self, yol: str) -> None:
        with open(yol, "w", encoding="utf-8", newline="") as f:
            f.write("".join(self.satirlar))
