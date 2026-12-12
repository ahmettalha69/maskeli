"""PDF gerçek karartma: veri sayfanın içinden silinmeli, yalnızca üstü örtülmemeli."""

import io

import pytest

from maskeli import Maskeleyici, dosya_geri_koy, dosya_maskele

pytest.importorskip("pypdfium2")
pypdf = pytest.importorskip("pypdf")
canvas = pytest.importorskip("reportlab.pdfgen.canvas")

GIZLI = ["Ahmet Yilmaz", "10000000146", "0532 123 45 67", "ali.veli@example.com"]


def _pdf(yol, ciz):
    c = canvas.Canvas(str(yol))
    ciz(c)
    c.save()
    return str(yol)


def _metin(yol) -> str:
    return "\n".join(s.extract_text() or "" for s in pypdf.PdfReader(yol).pages)


def _ham_icerik(yol) -> bytes:
    """Dosyadaki her nesnenin (akışlar açılmış hâlde) ham baytları."""
    okuyucu = pypdf.PdfReader(yol)
    ham = b""
    for no in range(1, int(okuyucu.trailer["/Size"])):
        try:
            nesne = okuyucu.get_object(no)
        except Exception:
            continue
        if nesne is None:
            continue
        ham += nesne.get_data() if hasattr(nesne, "get_data") else repr(nesne).encode()
    return ham


def _sozlesme(c):
    c.setAuthor("Ahmet Yilmaz")
    c.setTitle("TC 10000000146")
    c.drawString(40, 800, "Musteri: Ahmet Yilmaz Bey, TC 10000000146, iletisim icin")
    c.drawString(40, 780, "Tel 0532 123 45 67 ve diger bilgiler")
    c.drawString(40, 760, "ali.veli@example.com")
    c.linkURL("mailto:ali.veli@example.com", (40, 755, 200, 772))
    c.showPage()
    c.drawString(40, 800, "Ikinci sayfa, kisisel veri yok.")


def test_veri_sayfadan_silinir(tmp_path):
    girdi = _pdf(tmp_path / "s.pdf", _sozlesme)
    assert b"10000000146" in _ham_icerik(girdi)   # testin kendisi doğru mu

    s = dosya_maskele(girdi)
    assert s.cikti.endswith("_maskeli.pdf")
    metin = _metin(s.cikti)
    for g in GIZLI:
        assert g not in metin
    for etiket in ("[KISI_1]", "[TCKN_1]", "[TELEFON_1]", "[EPOSTA_1]"):
        assert etiket in metin
    # Kişisel veri olmayan metin seçilebilir metin olarak kalır, okuma sırası korunur
    assert "Musteri: [KISI_1] Bey" in metin
    assert "diger bilgiler" in metin and "Ikinci sayfa" in metin

    # Dosyanın hiçbir yerinde (eski içerik akışı, belge bilgisi, bağlantı) iz kalmaz
    ham = _ham_icerik(s.cikti)
    for g in (b"10000000146", b"Ahmet", b"Yilmaz", b"ali.veli", b"0532"):
        assert g not in ham, g
    assert "/Author" not in (pypdf.PdfReader(s.cikti).metadata or {})
    assert any("gerçekten karartıldı" in n for n in s.notlar)


def test_geri_koy_metin_olarak(tmp_path):
    s = dosya_maskele(_pdf(tmp_path / "s.pdf", _sozlesme))
    acik = dosya_geri_koy(s.cikti, s.anahtar)
    assert acik.endswith("_acik.txt")
    icerik = open(acik, encoding="utf-8").read()
    assert "Ahmet Yilmaz Bey" in icerik and "10000000146" in icerik


def test_satir_sonunda_bolunen_deger(tmp_path):
    def ciz(c):
        c.drawString(40, 800, "Kritik musteri, aranacak numara 0533 987 65")
        c.drawString(40, 785, "43 olarak kayitli.")

    s = dosya_maskele(_pdf(tmp_path / "b.pdf", ciz))
    metin = _metin(s.cikti)
    assert "[TELEFON_1]" in metin
    assert "987" not in metin and "43 olarak" not in metin and "olarak kayitli" in metin


def test_kismi_mod(tmp_path):
    s = dosya_maskele(_pdf(tmp_path / "s.pdf", _sozlesme), mod="kismi")
    metin = _metin(s.cikti)
    assert "10000000146" not in metin and "10*******46" in metin
    assert s.anahtar is None


def test_resim_ustundeki_metin_sayfayi_resme_cevirir(tmp_path):
    """Taranmış belgeye eklenmiş görünmez metin: altındaki resimde veri görünür,
    yalnızca metni silmek yetmez; sayfa siyah kutularla resme çevrilmeli."""
    pil = pytest.importorskip("PIL.Image")
    from reportlab.lib.utils import ImageReader

    tampon = io.BytesIO()
    pil.new("RGB", (200, 40), "white").save(tampon, "PNG")
    tampon.seek(0)

    def ciz(c):
        c.drawImage(ImageReader(tampon), 30, 770, 400, 50)
        t = c.beginText(40, 790)
        t.setTextRenderMode(3)   # görünmez
        t.textLine("TC 10000000146 kayitli")
        c.drawText(t)

    s = dosya_maskele(_pdf(tmp_path / "r.pdf", ciz))
    assert any("resme çevrildi" in n for n in s.notlar)
    assert b"10000000146" not in _ham_icerik(s.cikti)
    assert "[TCKN_1]" in _metin(s.cikti)


def test_ic_ice_nesnedeki_veri(tmp_path):
    def ciz(c):
        c.beginForm("f")
        c.drawString(40, 800, "TC 10000000146 formda")
        c.endForm()
        c.doForm("f")

    s = dosya_maskele(_pdf(tmp_path / "f.pdf", ciz))
    assert b"10000000146" not in _ham_icerik(s.cikti)


def test_sahte_kalin_yazi(tmp_path):
    """Kalın görünsün diye iki kez, kaydırılarak çizilmiş metin: ikinci kopya da gitmeli."""
    def ciz(c):
        c.drawString(40, 800, "TC 10000000146 kalin")
        c.drawString(40.3, 800, "TC 10000000146 kalin")

    s = dosya_maskele(_pdf(tmp_path / "k.pdf", ciz))
    assert b"10000000146" not in _ham_icerik(s.cikti)


def test_taranmis_pdf_maskelenmez_ve_yazilmaz(tmp_path):
    yol = _pdf(tmp_path / "bos.pdf", lambda c: c.rect(10, 10, 100, 100))
    with pytest.raises(ValueError, match="OCR"):
        dosya_maskele(yol)
    assert not (tmp_path / "bos_maskeli.pdf").exists()


def test_ayni_kisi_ayni_etiket(tmp_path):
    def ciz(c):
        c.drawString(40, 800, "Sayin Ahmet Yilmaz basvurdu.")
        c.showPage()
        c.drawString(40, 800, "Ahmet Yilmaz ile tekrar gorusuldu.")

    m = Maskeleyici()
    s = dosya_maskele(_pdf(tmp_path / "a.pdf", ciz), maskeleyici=m)
    sayfalar = [p.extract_text() for p in pypdf.PdfReader(s.cikti).pages]
    assert "[KISI_1]" in sayfalar[0] and "[KISI_1]" in sayfalar[1]
    assert m.anahtar["[KISI_1]"] == "Ahmet Yilmaz"


def test_satir_sonundaki_ad_alt_satirdaki_kelimeyi_yutmaz(tmp_path):
    def ciz(c):
        c.drawString(40, 800, "Is Sahibi Can Yildirim")
        c.drawString(40, 785, "Imza ve kase burada")
        c.drawString(40, 760, "Gorusulen Mehmet")
        c.drawString(40, 745, "Kaya tarafindan onaylandi")

    s = dosya_maskele(_pdf(tmp_path / "i.pdf", ciz))
    metin = _metin(s.cikti)
    assert "Imza ve kase" in metin
    assert "Yildirim" not in metin and "Mehmet" not in metin and "Kaya taraf" not in metin
    assert s.maskeleyici.anahtar["[KISI_1]"] == "Can Yildirim"
    assert s.maskeleyici.anahtar["[KISI_2]"] == "Mehmet Kaya"
