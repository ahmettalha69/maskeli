"""Her biçim için: maskele -> içerik gerçekten değişti mi -> geri koy -> orijinalle birebir aynı mı."""

import csv
import json

import pytest

from maskeli import dosya_geri_koy, dosya_maskele
from maskeli.cli import main

openpyxl = pytest.importorskip("openpyxl")
docx = pytest.importorskip("docx")
pptx = pytest.importorskip("pptx")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"
GIZLI = ["Ahmet Yılmaz", "10000000146", "0532 123 45 67", "ahmet@gmail.com"]


def _gizli_yok(metin: str):
    for g in GIZLI:
        assert g not in metin, f"maskelenmemiş: {g}"


# ---------------------------------------------------------------- Excel

def test_excel(tmp_path):
    yol = tmp_path / "m.xlsx"
    k = openpyxl.Workbook()
    s = k.active
    s.append(["Ad Soyad", "TC Kimlik No", "Telefon", "Not", "Ürün Adı", "Tutar"])
    s.append(["Ahmet Yılmaz", 10000000146, 5321234567, "Ahmet Bey'e 0532 123 45 67'den ulaşın", "Gül Kurusu", 10])
    s.append(["", "10000000146", "", "", "", "=F2*2"])
    s["A1"].font = openpyxl.styles.Font(bold=True)
    k.save(yol)

    sonuc = dosya_maskele(str(yol))
    maskeli = openpyxl.load_workbook(sonuc.cikti).active
    degerler = [[c.value for c in r] for r in maskeli.iter_rows()]
    assert degerler[1][:4] == ["[KISI_1]", "[TCKN_1]", "[TELEFON_1]", "[KISI_1] Bey'e [TELEFON_1]'den ulaşın"]
    assert degerler[1][4] == "Gül Kurusu"      # ürün kolonu isim sayılmaz
    assert degerler[2][1] == "[TCKN_1]"        # metin olarak yazılmış aynı TC
    assert degerler[2][5] == "=F2*2"           # formül korunur
    assert maskeli["A1"].font.bold             # biçim korunur

    acik = dosya_geri_koy(sonuc.cikti, sonuc.anahtar)
    a = [[c.value for c in r] for r in openpyxl.load_workbook(yol).active.iter_rows()]
    b = [[c.value for c in r] for r in openpyxl.load_workbook(acik).active.iter_rows()]
    assert a == b                              # sayı hücreleri yine sayı


# ---------------------------------------------------------------- Word

def test_word_bolunmus_metin_ve_tablo(tmp_path):
    yol = tmp_path / "w.docx"
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "Yetkili: Ahmet Yılmaz"
    p = d.add_paragraph("TC: ")
    p.add_run("100000").bold = True
    p.add_run("00146").italic = True
    p.add_run(" tel 0532 123 45 67, ahmet@gmail.com")
    d.add_paragraph("Deniz kenarındaki şube Bayram'da kapalı.")
    t = d.add_table(rows=2, cols=2)
    t.cell(0, 0).text, t.cell(0, 1).text = "Ad Soyad", "Ürün"
    t.cell(1, 0).text, t.cell(1, 1).text = "Kemal Sunal", "Gül Suyu"
    d.save(yol)

    sonuc = dosya_maskele(str(yol))
    m = docx.Document(sonuc.cikti)
    govde = "".join(x.text or "" for x in m.element.body.iter(W))
    _gizli_yok(govde)
    assert "Deniz kenarındaki şube Bayram'da kapalı." in govde
    ust = m.sections[0].header.paragraphs[0].text
    assert ust.startswith("Yetkili: [KISI_") and "Ahmet" not in ust
    assert [c.text for c in m.tables[0].rows[0].cells] == ["Ad Soyad", "Ürün"]
    assert m.tables[0].cell(1, 0).text.startswith("[KISI_")
    assert m.paragraphs[0].runs[1].text == "[TCKN_1]" and m.paragraphs[0].runs[1].bold

    acik = dosya_geri_koy(sonuc.cikti, sonuc.anahtar)
    o = docx.Document(yol)
    g = docx.Document(acik)
    assert "".join(x.text or "" for x in o.element.body.iter(W)) == "".join(x.text or "" for x in g.element.body.iter(W))


# ---------------------------------------------------------------- PowerPoint

def test_sunum(tmp_path):
    yol = tmp_path / "s.pptx"
    prs = pptx.Presentation()
    sl = prs.slides.add_slide(prs.slide_layouts[1])
    sl.shapes.title.text = "Şikâyetler"
    sl.placeholders[1].text_frame.text = "Kritik: Ahmet Yılmaz — 0532 123 45 67"
    sl.notes_slide.notes_text_frame.text = "ahmet@gmail.com yazacak"
    prs.save(yol)

    sonuc = dosya_maskele(str(yol))
    m = pptx.Presentation(sonuc.cikti).slides[0]
    assert m.placeholders[1].text_frame.text == "Kritik: [KISI_1] — [TELEFON_1]"
    assert m.notes_slide.notes_text_frame.text == "[EPOSTA_1] yazacak"

    acik = pptx.Presentation(dosya_geri_koy(sonuc.cikti, sonuc.anahtar)).slides[0]
    assert acik.placeholders[1].text_frame.text == "Kritik: Ahmet Yılmaz — 0532 123 45 67"


# ---------------------------------------------------------------- CSV, metin
# PDF testleri: test_pdf.py

def test_csv_turkce_excel(tmp_path):
    yol = tmp_path / "c.csv"
    yol.write_bytes("Alıcı;GSM;Ürün Adı\nGül Yıldız;5441234567;Gül Kurusu\n".encode("cp1254"))
    sonuc = dosya_maskele(str(yol))
    satirlar = list(csv.reader(open(sonuc.cikti, encoding="utf-8-sig"), delimiter=";"))
    assert satirlar[1] == ["[KISI_1]", "[TELEFON_1]", "Gül Kurusu"]
    acik = dosya_geri_koy(sonuc.cikti, sonuc.anahtar)
    assert list(csv.reader(open(acik, encoding="utf-8-sig"), delimiter=";"))[1] == ["Gül Yıldız", "5441234567", "Gül Kurusu"]


def test_metin_dosyasi(tmp_path):
    yol = tmp_path / "t.txt"
    # write_bytes: Windows'ta write_text satır sonlarını kendisi çevirir
    yol.write_bytes("Sayın Ahmet Yılmaz,\r\nTC 10000000146\r\n".encode("utf-8"))
    sonuc = dosya_maskele(str(yol))
    assert open(sonuc.cikti, encoding="utf-8", newline="").read() == "Sayın [KISI_1],\r\nTC [TCKN_1]\r\n"


def test_desteklenmeyen(tmp_path):
    yol = tmp_path / "a.zip"
    yol.write_bytes(b"x")
    with pytest.raises(ValueError, match="Desteklenmeyen"):
        dosya_maskele(str(yol))


def test_orijinale_dokunulmaz_ve_ustune_yazilmaz(tmp_path):
    yol = tmp_path / "t.txt"
    yol.write_text("TC 10000000146", encoding="utf-8")
    s1 = dosya_maskele(str(yol))
    s2 = dosya_maskele(str(yol))
    assert yol.read_text(encoding="utf-8") == "TC 10000000146"
    assert s1.cikti != s2.cikti


# ---------------------------------------------------------------- komut satırı

def test_cli_maskele_ve_geri_koy(tmp_path, capsys, anahtar_klasoru):
    yol = tmp_path / "t.txt"
    yol.write_text("Sayın Ahmet Yılmaz, TC 10000000146", encoding="utf-8")
    assert main(["maskele", str(yol)]) == 0
    cikti = capsys.readouterr().out
    assert "Kişi adı 1" in cikti and "anahtar:" in cikti
    maskeli = tmp_path / "t_maskeli.txt"
    anahtar = anahtar_klasoru / "t_maskeli.anahtar.json"
    assert not (tmp_path / "t_maskeli.anahtar.json").exists()
    assert "anonimleştirme değildir" in cikti
    assert maskeli.read_text(encoding="utf-8") == "Sayın [KISI_1], TC [TCKN_1]"
    assert json.loads(anahtar.read_text(encoding="utf-8"))["anahtar"]["[TCKN_1]"] == "10000000146"
    assert main(["geri-koy", str(maskeli), "--anahtar", str(anahtar)]) == 0
    assert (tmp_path / "t_acik.txt").read_text(encoding="utf-8") == "Sayın Ahmet Yılmaz, TC 10000000146"


def test_cli_tara_dosyayi_degistirmez(tmp_path, capsys):
    yol = tmp_path / "t.txt"
    yol.write_text("TC 10000000146", encoding="utf-8")
    assert main(["tara", str(yol)]) == 0
    assert "T.C. kimlik no: 1" in capsys.readouterr().out
    assert sorted(p.name for p in tmp_path.iterdir()) == ["t.txt"]


def test_cli_metin(capsys):
    assert main(["metin", "Sayın Ahmet Yılmaz"]) == 0
    assert capsys.readouterr().out.strip() == "Sayın [KISI_1]"


# ---------------------------------------------------------------- büyük dosyalar

def test_excel_akis_modu(tmp_path, monkeypatch):
    """Çok büyük dosyalar için satır satır işleme: değerler doğru, geri koyma kayıpsız."""
    import maskeli.belgeler.excel as ex
    monkeypatch.setattr(ex, "AKIS_ESIGI", 0)  # küçük dosyada akış modunu zorla
    yol = tmp_path / "b.xlsx"
    k = openpyxl.Workbook()
    s = k.active
    s.append(["Müşteri Adı", "Telefon", "Tutar", "Not", "Formül"])
    for i in range(300):
        s.append([f"Ahmet Yılmaz", 5321234567, 10.5 + i, "Zile basmayın" if i % 2 else "0532 123 45 67 aranacak", f"=C{i + 2}*2"])
    k.save(yol)

    adimlar = []
    sonuc = dosya_maskele(str(yol), ilerleme=lambda a, n: adimlar.append(a))
    assert {"aciliyor", "maskeleniyor", "kaydediliyor"} <= set(adimlar)
    assert any("akış modunda" in n for n in sonuc.notlar)
    satirlar = list(openpyxl.load_workbook(sonuc.cikti).active.iter_rows(values_only=True))
    assert satirlar[1] == ("[KISI_1]", "[TELEFON_1]", 10.5, "[TELEFON_1] aranacak", "=C2*2")
    assert satirlar[2][3] == "Zile basmayın"

    acik = dosya_geri_koy(sonuc.cikti, sonuc.anahtar)
    a = list(openpyxl.load_workbook(yol).active.iter_rows(values_only=True))
    b = list(openpyxl.load_workbook(acik).active.iter_rows(values_only=True))
    assert a == b


def test_rapor_kolon_ozeti_ve_sinir(tmp_path):
    yol = tmp_path / "r.xlsx"
    k = openpyxl.Workbook()
    s = k.active
    s.append(["Ad Soyad", "GSM"])
    for i in range(400):
        s.append([f"Kişi {i} Yılmaz", f"0532 123 {i // 100 + 10} {i % 100:02d}"])
    k.save(yol)
    sonuc = dosya_maskele(str(yol))
    rapor = open(sonuc.rapor, encoding="utf-8").read()
    assert "Toplam 800 kişisel veri" in rapor
    assert "Sheet › Ad Soyad: kişi adı 400" in rapor and "Sheet › GSM: telefon 400" in rapor
    assert "(ilk 200)" in rapor and "… ve 600 kayıt daha" in rapor


def test_cli_geri_koy_anahtari_kendisi_bulur(tmp_path, capsys):
    yol = tmp_path / "t.txt"
    yol.write_text("TC 10000000146", encoding="utf-8")
    assert main(["maskele", str(yol)]) == 0
    assert main(["geri-koy", str(tmp_path / "t_maskeli.txt")]) == 0
    assert (tmp_path / "t_acik.txt").read_text(encoding="utf-8") == "TC 10000000146"
    assert main(["anahtarlar"]) == 0
    assert "t_maskeli.anahtar.json" in capsys.readouterr().out


def test_cli_anahtar_bulunamazsa_hata(tmp_path, capsys):
    yol = tmp_path / "x_maskeli.txt"
    yol.write_text("[TCKN_1]", encoding="utf-8")
    assert main(["geri-koy", str(yol)]) == 1
    assert "anahtar bulunamadı" in capsys.readouterr().err
