"""maskeli'nin hiçbir koşulda ağa çıkmadığını doğrular.

Bir KVKK aracının kendisinin veri sızdırmadığını kanıtlaması gerekir:
1. Kaynak kodda hiçbir ağ kütüphanesi içe aktarılmaz.
2. İnternet tamamen kapatılsa bile metin ve dosya maskeleme çalışır.
"""

import ast
import pathlib
import socket

import pytest

import maskeli

KAYNAK = pathlib.Path(maskeli.__file__).parent
AG_MODULLERI = {
    "socket", "ssl", "urllib", "urllib3", "http", "requests", "httpx", "aiohttp", "ftplib",
    "smtplib", "telnetlib", "xmlrpc", "websocket", "websockets", "asyncio", "subprocess",
}
# panel.py, ürettiği dosyayı/klasörü işletim sisteminde açmak için subprocess kullanır
# ("open"/"xdg-open"); bu bir ağ işlemi değildir. Başka hiçbir istisna yoktur.
ISTISNALAR = {("panel.py", "subprocess")}


def test_kaynakta_ag_kutuphanesi_yok():
    bulunan = []
    for dosya in KAYNAK.rglob("*.py"):
        for dugum in ast.walk(ast.parse(dosya.read_text(encoding="utf-8"))):
            if isinstance(dugum, ast.Import):
                adlar = [a.name for a in dugum.names]
            elif isinstance(dugum, ast.ImportFrom):
                adlar = [dugum.module or ""]
            else:
                continue
            bulunan += [f"{dosya.name}: {a}" for a in adlar
                        if a.split(".")[0] in AG_MODULLERI and (dosya.name, a) not in ISTISNALAR]
    assert not bulunan, f"Ağ/dış süreç kütüphanesi bulundu: {bulunan}"


@pytest.fixture
def internet_kapali(monkeypatch):
    def engelle(*a, **k):
        raise AssertionError("maskeli ağ bağlantısı açmaya çalıştı!")

    for ad in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, ad, engelle)


def test_internet_kapaliyken_calisir(internet_kapali, tmp_path):
    metin, anahtar = maskeli.maskele("Sayın Ahmet Yılmaz, TC 10000000146")
    assert metin == "Sayın [KISI_1], TC [TCKN_1]"

    yol = tmp_path / "t.txt"
    yol.write_text("tel 0532 123 45 67", encoding="utf-8")
    s = maskeli.dosya_maskele(str(yol))
    assert maskeli.dosya_geri_koy(s.cikti, s.anahtar)


def test_internet_kapaliyken_belgeler(internet_kapali, tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    docx = pytest.importorskip("docx")
    k = openpyxl.Workbook()
    k.active.append(["Ad Soyad"])
    k.active.append(["Ahmet Yılmaz"])
    k.save(tmp_path / "a.xlsx")
    maskeli.dosya_maskele(str(tmp_path / "a.xlsx"))
    d = docx.Document()
    d.add_paragraph("Sayın Ahmet Yılmaz")
    d.save(tmp_path / "a.docx")
    maskeli.dosya_maskele(str(tmp_path / "a.docx"))


def test_internet_kapaliyken_pdf(internet_kapali, tmp_path):
    pytest.importorskip("pypdfium2")
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    c = canvas.Canvas(str(tmp_path / "a.pdf"))
    c.drawString(40, 800, "TC 10000000146")
    c.save()
    s = maskeli.dosya_maskele(str(tmp_path / "a.pdf"))
    assert s.cikti.endswith(".pdf")
