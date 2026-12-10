"""Kimlik ve hesap numaralarının matematiksel doğrulamaları.

Bu kontroller bir numaranın *biçimsel olarak geçerli* olduğunu gösterir;
gerçekten birine ait olup olmadığını göstermez. Amaç, rastgele sayıları
kişisel veri sanmamak (yanlış alarmı azaltmak).
"""

from __future__ import annotations


def tckn_gecerli(s: str) -> bool:
    """T.C. Kimlik No doğrulaması (11 hane, ilk hane 0 olamaz, 2 kontrol hanesi).

    >>> tckn_gecerli("10000000146")
    True
    >>> tckn_gecerli("12345678901")
    False
    """
    if len(s) != 11 or not s.isdigit() or s[0] == "0":
        return False
    d = [int(c) for c in s]
    on = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    if on != d[9]:
        return False
    return sum(d[:10]) % 10 == d[10]


def vkn_gecerli(s: str) -> bool:
    """Vergi Kimlik No doğrulaması (10 hane)."""
    if len(s) != 10 or not s.isdigit():
        return False
    toplam = 0
    for i in range(9):
        t = (int(s[i]) + 9 - i) % 10
        u = (t * 2 ** (9 - i)) % 9
        if t != 0 and u == 0:
            u = 9
        toplam += u
    return (10 - toplam % 10) % 10 == int(s[9])


def iban_gecerli(s: str) -> bool:
    """IBAN mod-97 doğrulaması (boşluklar yok sayılır).

    >>> iban_gecerli("TR33 0006 1005 1978 6457 8413 26")
    True
    """
    s = s.replace(" ", "").upper()
    if len(s) < 15 or not s[:2].isalpha() or not s[2:4].isdigit():
        return False
    if s[:2] == "TR" and len(s) != 26:
        return False
    duzen = s[4:] + s[:4]
    sayi = "".join(str(int(c, 36)) for c in duzen)
    return int(sayi) % 97 == 1


def luhn_gecerli(s: str) -> bool:
    """Kredi/banka kartı Luhn doğrulaması.

    >>> luhn_gecerli("4111 1111 1111 1111")
    True
    """
    rakamlar = [int(c) for c in s if c.isdigit()]
    if not 13 <= len(rakamlar) <= 19:
        return False
    toplam = 0
    for i, r in enumerate(reversed(rakamlar)):
        if i % 2 == 1:
            r *= 2
            if r > 9:
                r -= 9
        toplam += r
    return toplam % 10 == 0
