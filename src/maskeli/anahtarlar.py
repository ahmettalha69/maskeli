"""Anahtar dosyalarının nerede tutulacağı.

Anahtar dosyası (``*.anahtar.json``) maskelenen gerçek değerleri içerir.
Maskeli dosyanın yanında durursa ikisi birlikte paylaşılabilir ya da yapay
zekâya birlikte yüklenebilir; maskelemenin anlamı kalmaz. Bu yüzden 0.2.1'den
beri anahtarlar kullanıcıya özel ayrı bir klasöre yazılır:

  Windows   %LOCALAPPDATA%\\maskeli\\anahtarlar
  macOS     ~/Library/Application Support/maskeli/anahtarlar
  Linux     $XDG_DATA_HOME/maskeli/anahtarlar  (yoksa ~/.local/share/...)

``MASKELI_ANAHTAR_KLASORU`` ortam değişkeniyle ya da ``anahtar_klasoru``
parametresiyle başka bir klasör (ör. şifreli bir disk) seçilebilir.
"""

from __future__ import annotations

import json
import os
import sys

ORTAM_DEGISKENI = "MASKELI_ANAHTAR_KLASORU"
UZANTI = ".anahtar.json"


def anahtar_klasoru() -> str:
    """Varsayılan anahtar klasörünün yolu (oluşturmaz)."""
    secili = os.environ.get(ORTAM_DEGISKENI)
    if secili:
        return os.path.abspath(os.path.expanduser(secili))
    if sys.platform == "win32":
        taban = os.environ.get("LOCALAPPDATA") or os.path.expanduser(r"~\AppData\Local")
    elif sys.platform == "darwin":
        taban = os.path.expanduser("~/Library/Application Support")
    else:
        taban = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(taban, "maskeli", "anahtarlar")


def _klasor_hazirla(klasor: str) -> str:
    os.makedirs(klasor, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(klasor, 0o700)
        except OSError:
            pass
    return klasor


def _kok_ad(dosya: str) -> str:
    return os.path.splitext(os.path.basename(dosya))[0]


def yeni_anahtar_yolu(cikti: str, klasor: str | None = None) -> str:
    """Maskeli çıktı için anahtar klasöründe boş bir dosya adı üretir."""
    klasor = _klasor_hazirla(klasor or anahtar_klasoru())
    kok = os.path.join(klasor, _kok_ad(cikti))
    aday, n = kok + UZANTI, 2
    while os.path.exists(aday):
        aday = f"{kok}_{n}{UZANTI}"
        n += 1
    return aday


def izinleri_kis(yol: str) -> None:
    """Anahtarı yalnızca sahibi okuyabilsin (Windows'ta kullanıcı klasörü zaten özeldir)."""
    if os.name != "nt":
        try:
            os.chmod(yol, 0o600)
        except OSError:
            pass


def _kayitli_dosya(yol: str) -> str | None:
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f).get("dosya")
    except (OSError, ValueError, AttributeError):
        return None


def anahtar_bul(dosya: str, klasor: str | None = None) -> str | None:
    """Maskeli bir dosyanın anahtarını bulur; bulamazsa ya da emin olamazsa None.

    Önce anahtar klasörüne bakar (``<ad>.anahtar.json``, ``<ad>_2.anahtar.json``…),
    sonra eski sürümlerin yaptığı gibi dosyanın yanına. Aynı adda birden çok
    anahtar varsa yalnızca içinde bu dosyanın yolu kayıtlı olan seçilir.
    """
    kok = _kok_ad(dosya)
    tam = os.path.abspath(dosya)
    adaylar = []
    for k in (klasor or anahtar_klasoru(), os.path.dirname(tam)):
        ilk = os.path.join(k, kok + UZANTI)
        if os.path.isfile(ilk):
            adaylar.append(ilk)
        n = 2
        while os.path.isfile(os.path.join(k, f"{kok}_{n}{UZANTI}")):
            adaylar.append(os.path.join(k, f"{kok}_{n}{UZANTI}"))
            n += 1
    for a in adaylar:
        kayitli = _kayitli_dosya(a)
        if kayitli and os.path.normcase(os.path.abspath(kayitli)) == os.path.normcase(tam):
            return a
    return adaylar[0] if len(adaylar) == 1 else None


__all__ = ["anahtar_klasoru", "anahtar_bul", "yeni_anahtar_yolu", "ORTAM_DEGISKENI"]
