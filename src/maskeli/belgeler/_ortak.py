"""Belge işleyicilerin ortak parçaları."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

Duzenleme = tuple[int, int, str]


@dataclass
class Birim:
    """Belgede tek başına işlenen bir metin parçası (hücre, paragraf, satır...)."""

    metin: str
    ipucu: str | None
    konum: str
    yaz: Callable[[list[Duzenleme]], None]
    grup: str = ""  # raporda kolon bazında özet için (ör. "Siparişler › Telefon")


def dugumlere_uygula(dugumler: list, duzenlemeler: list[Duzenleme], hazirla=None) -> None:
    """Düzenlemeleri, metni birden fazla düğüme (Word/PowerPoint metin parçası)
    bölünmüş bir paragrafa biçimi bozmadan uygular.

    Değişen bölüm, başladığı düğümün biçimini alır; sonraki düğümlerden
    taşan kısım silinir. ``dugumler`` öğelerinin ``.text`` özelliği olmalı.
    """
    metinler = [d.text or "" for d in dugumler]
    baslar, p = [], 0
    for t in metinler:
        baslar.append(p)
        p += len(t)
    toplam = p

    def bul(konum: int, bitis: bool) -> int:
        for i in range(len(metinler)):
            s, e = baslar[i], baslar[i] + len(metinler[i])
            if (s <= konum < e) or (bitis and s < konum <= e):
                return i
        return len(metinler) - 1

    for bas, son, yeni in sorted(duzenlemeler, key=lambda d: d[0], reverse=True):
        if bas >= toplam and toplam:
            continue
        i, j = bul(bas, False), bul(son, True)
        if i == j:
            t = metinler[i]
            metinler[i] = t[: bas - baslar[i]] + yeni + t[son - baslar[i]:]
        else:
            metinler[i] = metinler[i][: bas - baslar[i]] + yeni
            for k in range(i + 1, j):
                metinler[k] = ""
            metinler[j] = metinler[j][son - baslar[j]:]

    for d, t in zip(dugumler, metinler):
        if (d.text or "") != t:
            if hazirla:
                hazirla(d)
            d.text = t
