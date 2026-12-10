# Katkı rehberi

Katkılarınızı bekliyoruz. Bu bir gizlilik aracı olduğu için tek bir kesin kural var:

> **Issue, PR, test ya da örnekte asla gerçek kişisel veri kullanmayın.**
> Uydurma isimler ve doğrulamadan geçen uydurma numaralar kullanın (TC: `10000000146`,
> IBAN: `TR33 0006 1005 1978 6457 8413 26`, kart: `4111 1111 1111 1111`).

## Kolay başlangıçlar

1. **Kaçan bir isim:** `src/maskeli/_isimler.py` içindeki `_ISIMLER` listesine ekleyin. İsim aynı zamanda
   gündelik bir kelimeyse (Bahar, Umut…) `_BELIRSIZ` listesine ekleyin.
2. **Yanlış maskelenen bir kelime:** Örnek cümleyle issue açın. Genelde `SOYAD_DEGIL` ya da
   `UNVAN_SONRASI_DEGIL` listesine eklemek çözer.
3. **Tanınmayan bir kolon başlığı:** `tespit.py` içindeki `baslik_ipucu` fonksiyonuna ekleyin.

Her değişiklik için `tests/` altına, önceki davranışı bozmadığınızı gösteren bir test ekleyin:

- "Bulmalı" örnekleri `test_tespit.py::test_bulur` testine
- "Bulmamalı" örnekleri `test_tespit.py::test_bulmaz` testine

## Kurallar

- Çekirdek (`maskeli/` kökü) **sıfır bağımlılıklı** kalır. Belge kütüphaneleri yalnızca `belgeler/` altında
  ve isteğe bağlıdır.
- Hiçbir modül ağ kütüphanesi kullanamaz. `tests/test_ag_yok.py` bunu otomatik kontrol eder.

## Geliştirme

```bash
pip install -e ".[dev]"
pytest
```
