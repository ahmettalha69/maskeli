import pytest


@pytest.fixture(autouse=True)
def anahtar_klasoru(tmp_path, monkeypatch):
    """Testler anahtarları kullanıcının gerçek anahtar klasörüne değil, geçici klasöre yazar."""
    klasor = tmp_path / "anahtarlar"
    monkeypatch.setenv("MASKELI_ANAHTAR_KLASORU", str(klasor))
    return klasor
