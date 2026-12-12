import pytest

from maskeli import baslik_ipucu, tespit_et
from maskeli._dogrulama import iban_gecerli, luhn_gecerli, tckn_gecerli, vkn_gecerli


def turler(metin, **kw):
    return [(b.tur, b.deger) for b in tespit_et(metin, **kw)]


# ---------------------------------------------------------------- doğrulamalar

def test_tckn():
    assert tckn_gecerli("10000000146")
    assert not tckn_gecerli("10000000147")
    assert not tckn_gecerli("01234567890")  # 0 ile başlayamaz
    assert not tckn_gecerli("1000000014")


def test_vkn():
    assert vkn_gecerli("8589857288")
    assert not vkn_gecerli("8589857289")


def test_iban_ve_kart():
    assert iban_gecerli("TR330006100519786457841326")
    assert not iban_gecerli("TR330006100519786457841327")
    assert luhn_gecerli("4111111111111111")
    assert not luhn_gecerli("4111111111111112")


# ---------------------------------------------------------------- bulması gerekenler

@pytest.mark.parametrize("metin, beklenen", [
    ("TC: 10000000146", ("TCKN", "10000000146")),
    ("Vergi No: 8589857288", ("VKN", "8589857288")),
    ("0532 123 45 67", ("TELEFON", "0532 123 45 67")),
    ("(0532) 123 45 67", ("TELEFON", "(0532) 123 45 67")),
    ("+90 532 123 45 67", ("TELEFON", "+90 532 123 45 67")),
    ("05321234567", ("TELEFON", "05321234567")),
    ("ara (0216) 345 67 89", ("TELEFON", "(0216) 345 67 89")),
    ("mail: ayse.demir@gmail.com", ("EPOSTA", "ayse.demir@gmail.com")),
    ("TR33 0006 1005 1978 6457 8413 26", ("IBAN", "TR33 0006 1005 1978 6457 8413 26")),
    ("kart 4111 1111 1111 1111", ("KART", "4111 1111 1111 1111")),
    ("araç 34 ABC 123", ("PLAKA", "34 ABC 123")),
    ("araç 06 AB 1234", ("PLAKA", "06 AB 1234")),
    ("pasaport no U12345678", ("PASAPORT", "U12345678")),
    ("sunucu 192.168.1.10", ("IP", "192.168.1.10")),
    ("Caferağa Mah. Moda Cad. No:12 D:7 Kadıköy/İstanbul adresine",
     ("ADRES", "Caferağa Mah. Moda Cad. No:12 D:7 Kadıköy/İstanbul")),
    ("Sayın Ahmet Yılmaz,", ("KISI", "Ahmet Yılmaz")),
    ("Ayşe Nur Demir'in siparişi", ("KISI", "Ayşe Nur Demir")),
    ("Deniz Kaya geldi", ("KISI", "Deniz Kaya")),
    ("kurye Gül Hanım'a verdi", ("KISI", "Gül")),
    ("Sayın Karaca,", ("KISI", "Karaca")),
])
def test_bulur(metin, beklenen):
    assert beklenen in turler(metin)


# ---------------------------------------------------------------- bulmaması gerekenler

@pytest.mark.parametrize("metin", [
    "Sipariş no 12345678901",          # TC doğrulamasından geçmez
    "1234567890 adet ürün",            # VKN için bağlam yok
    "Deniz kenarında yürüdük.",
    "Fatih ilçesinde Bayram tatili.",
    "Umut ediyoruz ki Gül kurusu gelsin.",
    "Sayın Müşterimiz,",
    "Müşteri hizmetleri: 444 0 444 ve 0850 222 33 44",  # kurumsal numaralar
    "Araç 34 KLM 4567",                # geçersiz plaka biçimi
    "Toplam 1.250 TL, 10.12.2026",
])
def test_bulmaz(metin):
    assert turler(metin) == []


def test_ipucu_tum_hucre():
    assert turler("Kemal Sunal", ipucu="KISI") == [("KISI", "Kemal Sunal")]
    assert turler("  5321234567 ", ipucu="TELEFON") == [("TELEFON", "5321234567")]
    assert turler("Gül Kurusu Çay", ipucu="KISI_DEGIL") == []


def test_tur_secimi():
    assert turler("Ahmet Yılmaz 0532 123 45 67", turler=("TELEFON",)) == [("TELEFON", "0532 123 45 67")]


@pytest.mark.parametrize("baslik, beklenen", [
    ("Ad Soyad", "KISI"), ("Müşteri Adı", "KISI"), ("ALICI", "KISI"),
    ("TC Kimlik No", "TCKN"), ("Vergi No", "VKN"), ("Cep Tel", "TELEFON"), ("GSM", "TELEFON"),
    ("E-posta", "EPOSTA"), ("IBAN", "IBAN"), ("Araç Plakası", "PLAKA"), ("Teslimat Adresi", "ADRES"),
    ("Ürün Adı", "KISI_DEGIL"), ("Şube", "KISI_DEGIL"),
    ("Müşteri No", None), ("Tutar", None), (None, None),
])
def test_baslik_ipucu(baslik, beklenen):
    assert baslik_ipucu(baslik) == beklenen


# ---------------------------------------------------------------- 0.2.1

def test_vkn_baglami_sayidan_sonra():
    assert turler("Şirketin 4795889652 vergi kimlik numaralı hesabı") == [("VKN", "4795889652")]
    assert turler("4795889652 (VKN) bilgisi") == [("VKN", "4795889652")]


def test_vkn_baglamsiz_sayi_vkn_sayilmaz():
    assert turler("Sipariş 4795889652 numarasıyla kaydedildi") == []


def test_satir_sonundaki_ad_alt_satiri_yutmaz():
    from maskeli._metin import SATIR_SONU
    metin = f"İş Sahibi Can Yıldırım{SATIR_SONU}İmza"
    assert [b.deger for b in tespit_et(metin) if b.tur == "KISI"] == ["Can Yıldırım"]
    # Ad satır sonunda bölündüyse soyadı yine bulunur
    metin = f"Görüşülen Mehmet{SATIR_SONU}Kaya geldi"
    assert [b.deger.replace(SATIR_SONU, " ") for b in tespit_et(metin)] == ["Mehmet Kaya"]


def test_form_kelimeleri_soyadi_sayilmaz():
    assert [b.deger for b in tespit_et("Onaylayan Ahmet İmza Tarih") if b.tur == "KISI"] == ["Ahmet"]


@pytest.mark.parametrize("ad", ["Gülseren", "Haluk", "Nagehan", "Şenol", "Yurdanur", "Eymen", "Tayyar"])
def test_genisletilmis_isim_sozlugu(ad):
    assert ("KISI", ad) in turler(f"Dosyayı {ad} hazırladı.")


@pytest.mark.parametrize("kelime", ["Temel", "Güven", "Savaş", "Malik", "Yeter", "Kuzey"])
def test_gundelik_kelimeler_tek_basina_isim_sayilmaz(kelime):
    assert turler(f"{kelime} konular ele alındı.") == []
