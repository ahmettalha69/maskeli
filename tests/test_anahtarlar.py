"""Anahtar dosyası maskeli dosyanın yanında durmamalı; geri koyarken yine bulunmalı."""

import json
import os
import stat

import pytest

from maskeli import dosya_geri_koy, dosya_maskele
from maskeli.anahtarlar import anahtar_bul, anahtar_klasoru


def _dosya(klasor, ad="musteri.txt", metin="Sayın Ahmet Yılmaz, TC 10000000146"):
    klasor.mkdir(exist_ok=True)
    yol = klasor / ad
    yol.write_text(metin, encoding="utf-8")
    return yol


def test_anahtar_ayri_klasore_yazilir(tmp_path, anahtar_klasoru):
    yol = _dosya(tmp_path / "belgeler")
    s = dosya_maskele(str(yol))
    assert os.path.dirname(s.anahtar) == str(anahtar_klasoru)
    assert not list((tmp_path / "belgeler").glob("*.anahtar.json"))
    veri = json.loads(open(s.anahtar, encoding="utf-8").read())
    assert veri["dosya"] == os.path.abspath(s.cikti)
    assert veri["anahtar"]["[TCKN_1]"] == "10000000146"


def test_geri_koy_anahtari_kendisi_bulur(tmp_path):
    s = dosya_maskele(str(_dosya(tmp_path / "belgeler")))
    acik = dosya_geri_koy(s.cikti)
    assert open(acik, encoding="utf-8").read() == "Sayın Ahmet Yılmaz, TC 10000000146"


def test_ayni_adli_dosyalar_karismaz(tmp_path):
    s1 = dosya_maskele(str(_dosya(tmp_path / "a", metin="TC 10000000146")))
    s2 = dosya_maskele(str(_dosya(tmp_path / "b", metin="TC 10000000078")))
    assert s1.anahtar != s2.anahtar
    assert anahtar_bul(s1.cikti) == s1.anahtar
    assert anahtar_bul(s2.cikti) == s2.anahtar
    assert open(dosya_geri_koy(s2.cikti), encoding="utf-8").read() == "TC 10000000078"


def test_eski_surum_anahtari_dosyanin_yaninda_bulunur(tmp_path):
    klasor = tmp_path / "eski"
    maskeli = _dosya(klasor, "r_maskeli.txt", "TC [TCKN_1]")
    (klasor / "r_maskeli.anahtar.json").write_text(
        json.dumps({"anahtar": {"[TCKN_1]": "10000000146"}}), encoding="utf-8")
    assert open(dosya_geri_koy(str(maskeli)), encoding="utf-8").read() == "TC 10000000146"


def test_bulunamazsa_anlasilir_hata(tmp_path):
    yol = _dosya(tmp_path / "x", "yabanci.txt", "[KISI_1]")
    with pytest.raises(ValueError, match="anahtar bulunamadı"):
        dosya_geri_koy(str(yol))


def test_acik_anahtar_yolu_ve_klasor(tmp_path):
    yol = _dosya(tmp_path / "belgeler")
    s = dosya_maskele(str(yol), anahtar=str(tmp_path / "ozel.json"))
    assert s.anahtar == str(tmp_path / "ozel.json")
    s = dosya_maskele(str(yol), anahtar_klasoru=str(tmp_path / "kasa"))
    assert os.path.dirname(s.anahtar) == str(tmp_path / "kasa")


def test_varsayilan_klasor_kullaniciya_ozel(monkeypatch):
    monkeypatch.delenv("MASKELI_ANAHTAR_KLASORU")
    k = anahtar_klasoru()
    assert k.endswith(os.path.join("maskeli", "anahtarlar"))
    assert os.path.expanduser("~") in k or "LOCALAPPDATA" in os.environ


@pytest.mark.skipif(os.name == "nt", reason="POSIX izinleri")
def test_anahtar_yalnizca_sahibine_acik(tmp_path):
    s = dosya_maskele(str(_dosya(tmp_path / "belgeler")))
    assert stat.S_IMODE(os.stat(s.anahtar).st_mode) == 0o600
    assert stat.S_IMODE(os.stat(os.path.dirname(s.anahtar)).st_mode) == 0o700


def test_kismi_modda_anahtar_yazilmaz(tmp_path, anahtar_klasoru):
    s = dosya_maskele(str(_dosya(tmp_path / "belgeler")), mod="kismi")
    assert s.anahtar is None
    assert not anahtar_klasoru.exists() or not list(anahtar_klasoru.iterdir())


def test_rapor_takma_ad_uyarisi(tmp_path):
    s = dosya_maskele(str(_dosya(tmp_path / "belgeler")))
    assert "anonimleştirme değil" in open(s.rapor, encoding="utf-8").read()
