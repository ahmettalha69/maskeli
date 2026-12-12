"""Dosya düzeyinde maskeleme ve geri koyma.

Desteklenen biçimler:
  .txt .md .log       düz metin (satır satır)
  .csv .tsv           kolon başlıklarından tür tahmini ile
  .xlsx .xlsm         openpyxl gerekir — biçim korunur
  .docx               python-docx gerekir — biçim korunur
  .pptx               python-pptx gerekir — biçim korunur
  .pdf                pypdfium2 + pypdf gerekir — gerçek karartma (metin sayfadan silinir)

Hepsi için: ``pip install maskeli[belge]``
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from ..anahtarlar import anahtar_bul, anahtar_klasoru, yeni_anahtar_yolu
from ..motor import Maskeleyici, geri_koy_duzenlemeleri
from ._ortak import Birim

DESTEKLENEN = {
    ".txt": "metin", ".md": "metin", ".log": "metin",
    ".csv": "tablo", ".tsv": "tablo",
    ".xlsx": "excel", ".xlsm": "excel",
    ".docx": "word",
    ".pptx": "sunum",
    ".pdf": "pdf",
}


@dataclass
class DosyaSonucu:
    cikti: str
    anahtar: str | None
    rapor: str | None
    maskeleyici: Maskeleyici
    notlar: list[str] = field(default_factory=list)


def _isleyici(yol: str, geri: bool = False):
    uzanti = os.path.splitext(yol)[1].lower()
    tur = DESTEKLENEN.get(uzanti)
    if tur is None:
        raise ValueError(
            f"Desteklenmeyen dosya türü: {uzanti or '(uzantısız)'}. "
            f"Desteklenenler: {', '.join(sorted(DESTEKLENEN))}")
    try:
        if tur == "metin":
            from .metin import MetinBelgesi as S
        elif tur == "tablo":
            from .tablo import TabloBelgesi as S
        elif tur == "excel":
            from .excel import ExcelBelgesi as S
        elif tur == "word":
            from .word import WordBelgesi as S
        elif tur == "sunum":
            from .sunum import SunumBelgesi as S
        else:
            from .pdf import PdfBelgesi as S
    except ImportError as e:
        raise RuntimeError(
            f"{uzanti} dosyaları için ek paket gerekli: pip install maskeli[belge]  ({e.name})") from e
    return S(yol, geri=True) if (geri and tur == "pdf") else S(yol)


def _bos_yol(aday: str) -> str:
    if not os.path.exists(aday):
        return aday
    kok, uzanti = os.path.splitext(aday)
    n = 2
    while os.path.exists(f"{kok}_{n}{uzanti}"):
        n += 1
    return f"{kok}_{n}{uzanti}"


def dosya_maskele(
    girdi: str,
    cikti: str | None = None,
    mod: str = "etiket",
    anahtar: str | None = None,
    rapor: bool = True,
    maskeleyici: Maskeleyici | None = None,
    ilerleme=None,
    anahtar_klasoru: str | None = None,
) -> DosyaSonucu:
    """Dosyadaki kişisel verileri maskeler; orijinal dosyaya dokunmaz.

    Çıktılar (varsayılan adlar):
      <ad>_maskeli.<uzantı>         maskeli belge (girdinin yanına)
      <ad>_maskeli.rapor.txt        neyin maskelendiği (girdinin yanına)
      <ad>_maskeli.anahtar.json     gerçek değerler — PAYLAŞMAYIN (yalnızca mod="etiket").
                                    Maskeli dosyanın yanına değil, anahtar klasörüne
                                    yazılır (bkz. ``maskeli.anahtarlar``); ``anahtar``
                                    ile tam yol, ``anahtar_klasoru`` ile klasör verilebilir.

    ilerleme(aşama, sayı) çağrılır: aşama "aciliyor" | "taraniyor" | "maskeleniyor" | "kaydediliyor".
    """
    bildir = ilerleme or (lambda asama, sayi: None)
    bildir("aciliyor", 0)
    belge = _isleyici(girdi)
    m = maskeleyici or Maskeleyici(mod)

    # 1. geçiş: kişileri tanı ("Yılmaz Bey" önce, "Ahmet Yılmaz" sonra geçse de bağlansın).
    # Çok büyük Excel'lerde (akış modu) dosyayı iki kez okumamak için atlanır;
    # isimler zaten kolonlarından gelir, yalnızca bağlama biraz zayıflar.
    if not getattr(belge, "tek_gecis", False):
        for i, b in enumerate(belge.birimler(yazilacak=False)):
            m.ogren(b.metin, b.ipucu)
            if i % 5000 == 0:
                bildir("taraniyor", i)
    for i, b in enumerate(belge.birimler(yazilacak=True)):   # 2. geçiş: maskele
        d = m.duzenlemeler(b.metin, b.ipucu, b.konum, b.grup)
        if d:
            b.yaz(d)
        if i % 5000 == 0:
            bildir("maskeleniyor", i)
    bildir("kaydediliyor", 0)

    if getattr(belge, "sayisal_konumlar", None):
        m.ekler["sayisal_konumlar"] = sorted(belge.sayisal_konumlar)

    kok, uzanti = os.path.splitext(girdi)
    cikti = cikti or _bos_yol(f"{kok}_maskeli{belge.cikti_uzantisi or uzanti}")
    belge.kaydet(cikti)

    cikti_kok = os.path.splitext(cikti)[0]
    anahtar_yolu = None
    if m.mod == "etiket":
        anahtar_yolu = anahtar or yeni_anahtar_yolu(cikti, anahtar_klasoru)
        m.anahtar_kaydet(anahtar_yolu, dosya=cikti)
    rapor_yolu = None
    notlar = list(belge.notlar)
    if rapor:
        rapor_yolu = f"{cikti_kok}.rapor.txt"
        metin = m.rapor(f"maskeli raporu — {os.path.basename(girdi)}")
        if notlar:
            metin += "\n\nNotlar:\n" + "\n".join(f"  - {n}" for n in notlar)
        with open(rapor_yolu, "w", encoding="utf-8") as f:
            f.write(metin + "\n")
    return DosyaSonucu(cikti, anahtar_yolu, rapor_yolu, m, notlar)


def dosya_geri_koy(girdi: str, anahtar: str | dict | None = None, cikti: str | None = None) -> str:
    """Maskeli (ya da yapay zekâ tarafından işlenmiş) dosyaya gerçek değerleri geri koyar.

    ``anahtar`` verilmezse maskeli dosyanın anahtarı anahtar klasöründe aranır
    (yalnızca dosya adı değişmediyse bulunur; yapay zekânın ürettiği yeni bir
    dosya için anahtarı açıkça verin).
    """
    ekler: dict = {}
    if anahtar is None:
        anahtar = anahtar_bul(girdi)
        if anahtar is None:
            raise ValueError(
                f"{os.path.basename(girdi)} için anahtar bulunamadı. Anahtar dosyasını seçin "
                f"(anahtar klasörü: {anahtar_klasoru()}).")
    if isinstance(anahtar, str):
        sozluk, konumlar = Maskeleyici.anahtar_dosyasi_yukle(anahtar)
        with open(anahtar, encoding="utf-8") as f:
            ekler = json.load(f).get("ekler", {})
    else:
        sozluk, konumlar = anahtar, {}
    belge = _isleyici(girdi, geri=True)
    if hasattr(belge, "sayisal_konumlar"):
        belge.sayisal_konumlar = set(ekler.get("sayisal_konumlar", []))
    for b in belge.birimler(yazilacak=True):
        d = geri_koy_duzenlemeleri(b.metin, sozluk, konumlar.get(b.konum))
        if d:
            b.yaz(d)
    kok, uzanti = os.path.splitext(girdi)
    if kok.endswith("_maskeli"):
        kok = kok[: -len("_maskeli")]
    cikti = cikti or _bos_yol(f"{kok}_acik{belge.cikti_uzantisi or uzanti}")
    belge.kaydet(cikti)
    return cikti


__all__ = ["dosya_maskele", "dosya_geri_koy", "DosyaSonucu", "DESTEKLENEN", "Birim", "anahtar_klasoru"]
