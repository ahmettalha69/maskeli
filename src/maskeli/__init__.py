"""maskeli — Türkçe belgelerdeki kişisel verileri yerelde maskeler.

>>> import maskeli
>>> metin, anahtar = maskeli.maskele("Sayın Ahmet Yılmaz, TC: 10000000146")
>>> metin
'Sayın [KISI_1], TC: [TCKN_1]'
>>> maskeli.geri_koy("[KISI_1] için işlem tamam.", anahtar)
'Ahmet Yılmaz için işlem tamam.'
"""

from .anahtarlar import anahtar_klasoru
from .motor import Maskeleyici, geri_koy, kismi_gizle, maskele
from .tespit import TURLER, Bulgu, baslik_ipucu, tespit_et

__all__ = [
    "Maskeleyici", "maskele", "geri_koy", "kismi_gizle", "tespit_et", "baslik_ipucu",
    "Bulgu", "TURLER", "dosya_maskele", "dosya_geri_koy", "anahtar_klasoru",
]
__version__ = "0.2.1"


def dosya_maskele(*args, **kwargs):
    """Bir dosyayı maskeler. Bkz. :func:`maskeli.belgeler.dosya_maskele`."""
    from .belgeler import dosya_maskele as _f
    return _f(*args, **kwargs)


def dosya_geri_koy(*args, **kwargs):
    """Maskeli bir dosyaya gerçek değerleri geri koyar."""
    from .belgeler import dosya_geri_koy as _f
    return _f(*args, **kwargs)
