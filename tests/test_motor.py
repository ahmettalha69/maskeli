import json

import pytest

from maskeli import Maskeleyici, geri_koy, maskele
from maskeli.motor import geri_koy_duzenlemeleri


def test_ayni_kisi_ayni_yer_tutucu():
    m = Maskeleyici()
    t = ("Yılmaz Bey dün aradı. Müşterimiz Ahmet Yılmaz iade istiyor. "
         "AHMET YILMAZ'ın talebi açık. Ahmet ayrıca Ayşe Demir'i önerdi.")
    m.ogren(t)
    sonuc = m.maskele(t)
    assert sonuc == ("[KISI_1] Bey dün aradı. Müşterimiz [KISI_1] iade istiyor. "
                     "[KISI_1]'ın talebi açık. [KISI_1] ayrıca [KISI_2]'i önerdi.")
    assert m.anahtar == {"[KISI_1]": "Ahmet Yılmaz", "[KISI_2]": "Ayşe Demir"}


def test_ayni_numara_farkli_yazim():
    metin, anahtar = maskele("0532 123 45 67 ya da 05321234567 ya da +90 532 123 45 67")
    assert metin == "[TELEFON_1] ya da [TELEFON_1] ya da [TELEFON_1]"


def test_ortak_soyad_belirsizse_baglamaz():
    m = Maskeleyici()
    t = "Ahmet Yılmaz ve Mehmet Yılmaz geldi. Yılmaz Bey bekliyor."
    m.ogren(t)
    sonuc = m.maskele(t)
    assert "[KISI_1]" in sonuc and "[KISI_2]" in sonuc
    # "Yılmaz" iki kişiye ait olabileceği için kendi başına bir kişiye bağlanmaz
    assert "[KISI_1] Bey" not in sonuc and "[KISI_2] Bey" not in sonuc


def test_geri_koy_yz_cevabi():
    metin, anahtar = maskele("Sayın Ahmet Yılmaz, TC 10000000146.")
    cevap = "Özet: [KISI_1] ([TCKN_1]) için işlem tamam. [KISI_9] bilinmiyor."
    assert geri_koy(cevap, anahtar) == "Özet: Ahmet Yılmaz (10000000146) için işlem tamam. [KISI_9] bilinmiyor."


def test_iz_ile_orijinal_yazim_doner():
    anahtar = {"[KISI_1]": "Ahmet Yılmaz"}
    iz = [("[KISI_1]", "Yılmaz")]
    d = geri_koy_duzenlemeleri("[KISI_1] Bey", anahtar, iz)
    assert d == [(0, 8, "Yılmaz")]
    # İz uyuşmazsa (metin değişmişse) tam ad kullanılır
    d = geri_koy_duzenlemeleri("[KISI_1] ve [KISI_1]", anahtar, iz)
    assert [x[2] for x in d] == ["Ahmet Yılmaz", "Ahmet Yılmaz"]


def test_kismi_mod_anahtar_tutmaz():
    m = Maskeleyici("kismi")
    assert m.maskele("TC 10000000146, ayse@gmail.com") == "TC 10*******46, a***@gmail.com"
    assert m.anahtar == {}


def test_gecersiz_mod():
    with pytest.raises(ValueError):
        Maskeleyici("sil")


def test_anahtar_dosyasi(tmp_path):
    m = Maskeleyici()
    m.maskele("TC 10000000146", konum="satır 1")
    yol = tmp_path / "a.json"
    m.anahtar_kaydet(str(yol))
    veri = json.loads(yol.read_text(encoding="utf-8"))
    assert "Paylaşmayın" in veri["_uyari"]
    assert Maskeleyici.anahtar_yukle(str(yol)) == {"[TCKN_1]": "10000000146"}


def test_rapor():
    m = Maskeleyici()
    m.maskele("Sayın Ahmet Yılmaz, Moda Cad. No:3 Kadıköy", konum="p1")
    r = m.rapor("deneme")
    assert "Kişi adı: 1" in r and "Kontrol etmeniz önerilenler" in r
    assert "Ahmet" not in r  # rapor gerçek değeri açık yazmaz
