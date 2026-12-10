"""Türkçe'ye duyarlı küçük metin yardımcıları."""

from __future__ import annotations

import unicodedata

_ASCII = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def tr_kucuk(s: str) -> str:
    """Türkçe kurallarına göre küçük harf ("İ"->"i", "I"->"ı")."""
    return unicodedata.normalize("NFC", s).replace("I", "ı").replace("İ", "i").lower()


def tr_buyuk(s: str) -> str:
    return s.replace("i", "İ").replace("ı", "I").upper()


def katla(s: str) -> str:
    """Karşılaştırma anahtarı: küçük harf, Türkçe karakterler ASCII.

    >>> katla("AYŞE IŞIK")
    'ayse isik'
    """
    return tr_kucuk(s).translate(_ASCII)


def tr_baslik(s: str) -> str:
    return " ".join(tr_buyuk(k[:1]) + tr_kucuk(k[1:]) for k in s.split())
