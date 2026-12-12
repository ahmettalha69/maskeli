"""Komut satırı.

    maskeli maskele musteriler.xlsx sikayet.docx      # dosyaları maskele
    maskeli maskele rapor.pdf --mod kismi              # geri alınamaz kısmi gizleme
    maskeli tara sozlesme.docx                         # değiştirmeden ne bulunduğunu göster
    maskeli geri-koy musteriler_maskeli.xlsx           # anahtar, anahtar klasöründe bulunur
    maskeli geri-koy cevap.docx --anahtar musteriler_maskeli.anahtar.json
    maskeli anahtarlar                                 # anahtar klasörünü göster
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

    hata, anahtarli = 0, False
    for yol in arg.dosyalar:
        try:
            m = Maskeleyici(arg.mod, _turler(arg.turler))
            s = dosya_maskele(yol, arg.cikti if len(arg.dosyalar) == 1 else None, maskeleyici=m,
                              anahtar_klasoru=arg.anahtar_klasoru)
        except (ValueError, RuntimeError, OSError) as e:
            print(f"✗ {yol}: {e}", file=sys.stderr)
            hata = 1
            continue
        ozet = ", ".join(f"{TUR_ADLARI.get(t, t)} {n}" for t, n in s.maskeleyici.ozet().items()) or "kişisel veri bulunamadı"
        print(f"✓ {yol} → {s.cikti}  ({ozet})")
        if s.anahtar:
            print(f"  anahtar: {s.anahtar}  (gerçek değerler — paylaşmayın)")
            anahtarli = True
        if s.rapor:
            print(f"  rapor:   {s.rapor}")
        for n in s.notlar:
            print(f"  not: {n}")
    if anahtarli:
        print("\nUnutmayın: geri alınabilir maskeleme anonimleştirme değildir; anahtar durdukça "
              "veri kişisel veridir ve KVKK yükümlülükleri sürer.")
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
        if not arg.anahtar:
            raise SystemExit("Standart girdiden geri koymak için --anahtar gerekli.")
        anahtar = Maskeleyici.anahtar_yukle(arg.anahtar)
        sys.stdout.write(geri_koy(sys.stdin.read(), anahtar))
        return 0
    from .belgeler import dosya_geri_koy

    try:
        cikti = dosya_geri_koy(arg.dosya, arg.anahtar, arg.cikti)
    except (ValueError, RuntimeError, OSError) as e:
        print(f"✗ {arg.dosya}: {e}", file=sys.stderr)
        return 1
    print(f"✓ {arg.dosya} → {cikti}")
    return 0


def _anahtarlar(arg) -> int:
    from .anahtarlar import anahtar_klasoru

    klasor = anahtar_klasoru()
    print(klasor)
    if os.path.isdir(klasor):
        dosyalar = sorted(f for f in os.listdir(klasor) if f.endswith(".anahtar.json"))
        print(f"{len(dosyalar)} anahtar dosyası" + (":" if dosyalar else "."))
        for f in dosyalar:
            print(f"  {f}")
    else:
        print("Henüz anahtar yok.")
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
    a.add_argument("--anahtar-klasoru", help="Anahtarları bu klasöre yaz (varsayılan: kullanıcıya özel "
                                            "maskeli klasörü; MASKELI_ANAHTAR_KLASORU ile de değişir)")
    a.set_defaults(f=_maskele)

    a = alt.add_parser("tara", help="Dosyayı değiştirmeden bulunan kişisel verileri listele")
    a.add_argument("dosyalar", nargs="+")
    a.add_argument("-t", "--turler", help=turler_yardim)
    a.set_defaults(f=_tara)

    a = alt.add_parser("geri-koy", help="Maskeli dosya ya da yapay zekâ çıktısına gerçek değerleri geri koy")
    a.add_argument("dosya", help="Dosya yolu ya da standart girdi için '-'")
    a.add_argument("-a", "--anahtar", help="*.anahtar.json dosyası (verilmezse anahtar klasöründe aranır)")
    a.add_argument("-o", "--cikti")
    a.set_defaults(f=_geri_koy)

    a = alt.add_parser("anahtarlar", help="Anahtar klasörünü ve içindeki anahtarları göster")
    a.set_defaults(f=_anahtarlar)

    a = alt.add_parser("metin", help="Komut satırından verilen metni maskele")
    a.add_argument("metin", nargs="?", help="Metin ya da standart girdi için '-'")
    a.add_argument("-m", "--mod", choices=["etiket", "kismi"], default="etiket")
    a.add_argument("-a", "--anahtar", help="Anahtarı bu dosyaya kaydet")
    a.set_defaults(f=_metin)

    arg = p.parse_args(argv)
    return arg.f(arg)


if __name__ == "__main__":
    raise SystemExit(main())
