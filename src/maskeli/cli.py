"""Komut satırı.

    maskeli maskele musteriler.xlsx sikayet.docx      # dosyaları maskele
    maskeli maskele rapor.pdf --mod kismi              # geri alınamaz kısmi gizleme
    maskeli tara sozlesme.docx                         # değiştirmeden ne bulunduğunu göster
    maskeli geri-koy cevap.docx --anahtar musteriler_maskeli.anahtar.json
    maskeli metin "Sayın Ahmet Yılmaz, TC 10000000146"
    echo "[KISI_1] aranacak" | maskeli geri-koy - --anahtar x.anahtar.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import __version__
from .motor import Maskeleyici, geri_koy, maskele
from .tespit import TUR_ADLARI, TURLER


def _utf8() -> None:
    for akis in (sys.stdout, sys.stderr):
        try:
            akis.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def _turler(deger: str | None):
    if not deger:
        return None
    secili = tuple(t.strip().upper() for t in deger.split(",") if t.strip())
    bilinmeyen = [t for t in secili if t not in TURLER]
    if bilinmeyen:
        raise SystemExit(f"Bilinmeyen tür: {', '.join(bilinmeyen)}. Geçerli: {', '.join(TURLER)}")
    return secili


def _maskele(arg) -> int:
    from .belgeler import dosya_maskele

    hata = 0
    for yol in arg.dosyalar:
        try:
            m = Maskeleyici(arg.mod, _turler(arg.turler))
            s = dosya_maskele(yol, arg.cikti if len(arg.dosyalar) == 1 else None, maskeleyici=m)
        except (ValueError, RuntimeError, OSError) as e:
            print(f"✗ {yol}: {e}", file=sys.stderr)
            hata = 1
            continue
        ozet = ", ".join(f"{TUR_ADLARI.get(t, t)} {n}" for t, n in s.maskeleyici.ozet().items()) or "kişisel veri bulunamadı"
        print(f"✓ {yol} → {s.cikti}  ({ozet})")
        if s.anahtar:
            print(f"  anahtar: {s.anahtar}  (gerçek değerler — paylaşmayın)")
        if s.rapor:
            print(f"  rapor:   {s.rapor}")
        for n in s.notlar:
            print(f"  not: {n}")
    return hata


def _tara(arg) -> int:
    from .belgeler import _isleyici

    for yol in arg.dosyalar:
        belge = _isleyici(yol)
        m = Maskeleyici("etiket", _turler(arg.turler))
        for b in belge.birimler():
            m.ogren(b.metin, b.ipucu)
        for b in belge.birimler():
            m.duzenlemeler(b.metin, b.ipucu, b.konum)
        print(m.rapor(f"{yol} — tarama (dosya değiştirilmedi)", fiil="bulundu"))
        print()
    return 0


def _geri_koy(arg) -> int:
    if arg.dosya == "-":
        anahtar = Maskeleyici.anahtar_yukle(arg.anahtar)
        sys.stdout.write(geri_koy(sys.stdin.read(), anahtar))
        return 0
    from .belgeler import dosya_geri_koy

    cikti = dosya_geri_koy(arg.dosya, arg.anahtar, arg.cikti)
    print(f"✓ {arg.dosya} → {cikti}")
    return 0


def _metin(arg) -> int:
    girdi = arg.metin if arg.metin not in (None, "-") else sys.stdin.read()
    maskeli_metin, anahtar = maskele(girdi, arg.mod)
    print(maskeli_metin)
    if arg.anahtar and arg.mod == "etiket":
        with open(arg.anahtar, "w", encoding="utf-8") as f:
            json.dump({"anahtar": anahtar}, f, ensure_ascii=False, indent=2)
        print(f"(anahtar: {arg.anahtar})", file=sys.stderr)
    return 0


def main(argv: list[str] | None = None) -> int:
    _utf8()
    p = argparse.ArgumentParser(
        prog="maskeli",
        description="Türkçe belgelerdeki kişisel verileri yerelde maskeler. Hiçbir veri dışarı gönderilmez.",
    )
    p.add_argument("-V", "--version", action="version", version=f"maskeli {__version__}")
    alt = p.add_subparsers(dest="komut", required=True)

    turler_yardim = f"Yalnızca bu türler (virgülle): {','.join(TURLER)}"

    a = alt.add_parser("maskele", help="Dosyaları maskele")
    a.add_argument("dosyalar", nargs="+")
    a.add_argument("-m", "--mod", choices=["etiket", "kismi"], default="etiket",
                   help="etiket: [KISI_1] (geri alınabilir, varsayılan) · kismi: 05** *** ** 67")
    a.add_argument("-o", "--cikti", help="Çıktı dosyası (tek dosya için)")
    a.add_argument("-t", "--turler", help=turler_yardim)
    a.set_defaults(f=_maskele)

    a = alt.add_parser("tara", help="Dosyayı değiştirmeden bulunan kişisel verileri listele")
    a.add_argument("dosyalar", nargs="+")
    a.add_argument("-t", "--turler", help=turler_yardim)
    a.set_defaults(f=_tara)

    a = alt.add_parser("geri-koy", help="Maskeli dosya ya da yapay zekâ çıktısına gerçek değerleri geri koy")
    a.add_argument("dosya", help="Dosya yolu ya da standart girdi için '-'")
    a.add_argument("-a", "--anahtar", required=True, help="*.anahtar.json dosyası")
    a.add_argument("-o", "--cikti")
    a.set_defaults(f=_geri_koy)

    a = alt.add_parser("metin", help="Komut satırından verilen metni maskele")
    a.add_argument("metin", nargs="?", help="Metin ya da standart girdi için '-'")
    a.add_argument("-m", "--mod", choices=["etiket", "kismi"], default="etiket")
    a.add_argument("-a", "--anahtar", help="Anahtarı bu dosyaya kaydet")
    a.set_defaults(f=_metin)

    arg = p.parse_args(argv)
    return arg.f(arg)


if __name__ == "__main__":
    raise SystemExit(main())
