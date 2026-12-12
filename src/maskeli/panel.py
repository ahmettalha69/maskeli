"""maskeli paneli — terminal kullanmayan çalışanlar için masaüstü arayüzü.

    maskeli-panel                 (pip install maskeli[panel])
    python -m maskeli.panel

Üç sekme:
  Dosya    — Excel/Word/PowerPoint/PDF/CSV'yi sürükle-bırak, maskele
  Metin    — yapıştır, maskele, kopyala (yapay zekâya göndermek için)
  Geri koy — yapay zekânın cevabını yapıştır, gerçek değerler geri gelsin

Tüm işlemler bu bilgisayarda yapılır; panel internete bağlanmaz.
"""

from __future__ import annotations

import os
import queue
import subprocess  # yalnızca üretilen dosyayı/klasörü işletim sisteminde açmak için
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from . import __version__
from .anahtarlar import anahtar_klasoru
from .belgeler import DESTEKLENEN, dosya_geri_koy, dosya_maskele
from .motor import YER_TUTUCU, Maskeleyici, geri_koy
from .tespit import TUR_ADLARI

try:  # Sürükle-bırak isteğe bağlıdır; yoksa tıklayıp seçilir
    from tkinterdnd2 import DND_FILES, TkinterDnD
except Exception:  # pragma: no cover
    DND_FILES = None
    TkinterDnD = None

# ------------------------------------------------------------------ görünüm
KOYU = "#0F172A"      # başlık zemini
ANA = "#0F766E"       # ana renk (teal)
ANA_KOYU = "#115E59"
ZEMIN = "#F8FAFC"
KART = "#FFFFFF"
CIZGI = "#CBD5E1"
SOLUK = "#64748B"
METIN = "#0F172A"
UYARI = "#B45309"
HATA = "#B91C1C"
YAZI = "Segoe UI" if sys.platform.startswith("win") else "DejaVu Sans"


def _ac(yol: str) -> None:
    if sys.platform.startswith("win"):
        os.startfile(yol)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", yol])
    else:
        subprocess.Popen(["xdg-open", yol])


def _ozet_metni(ozet: dict) -> str:
    if not ozet:
        return "kişisel veri bulunamadı"
    toplam = sum(ozet.values())
    ayrinti = ", ".join(f"{TUR_ADLARI.get(t, t).lower()} {n}" for t, n in sorted(ozet.items(), key=lambda x: -x[1]))
    return f"{toplam} veri · {ayrinti}"


def _stiller(kok: tk.Misc) -> None:
    st = ttk.Style(kok)
    st.theme_use("clam")
    st.configure(".", background=ZEMIN, foreground=METIN, font=(YAZI, 10))
    st.configure("TFrame", background=ZEMIN)
    st.configure("Kart.TFrame", background=KART)
    st.configure("TLabel", background=ZEMIN)
    st.configure("Kart.TLabel", background=KART)
    st.configure("Soluk.TLabel", foreground=SOLUK, font=(YAZI, 9))
    st.configure("Bolum.TLabel", font=(YAZI, 10, "bold"))
    st.configure("Uyari.TLabel", foreground=UYARI, font=(YAZI, 9))
    st.configure("Ana.TButton", background=ANA, foreground="white", borderwidth=0,
                 font=(YAZI, 10, "bold"), padding=(14, 8), focuscolor=ANA)
    st.map("Ana.TButton", background=[("disabled", "#94A3B8"), ("active", ANA_KOYU)])
    st.configure("TButton", padding=(10, 5), background="#E2E8F0", borderwidth=0, focuscolor="#E2E8F0")
    st.map("TButton", background=[("active", "#CBD5E1"), ("disabled", "#F1F5F9")])
    st.configure("Sekme.TButton", background=ZEMIN, foreground=SOLUK, padding=(16, 8),
                 font=(YAZI, 10), borderwidth=0, focuscolor=ZEMIN)
    st.map("Sekme.TButton", background=[("active", "#E2E8F0")])
    st.configure("SekmeSecili.TButton", background=KART, foreground=ANA, padding=(16, 8),
                 font=(YAZI, 10, "bold"), borderwidth=0, focuscolor=KART)
    st.configure("TRadiobutton", background=ZEMIN)
    st.configure("Treeview", rowheight=26, fieldbackground=KART, background=KART, borderwidth=0)
    st.configure("Treeview.Heading", font=(YAZI, 9, "bold"), background="#F1F5F9", borderwidth=0)
    st.map("Treeview", background=[("selected", "#CCFBF1")], foreground=[("selected", METIN)])


def _metin_kutusu(ust, yukseklik=6, salt_okunur=False) -> tk.Text:
    t = tk.Text(ust, height=yukseklik, wrap="word", relief="flat", font=(YAZI, 10),
                bg=KART, fg=METIN, padx=10, pady=8, highlightthickness=1,
                highlightbackground=CIZGI, highlightcolor=ANA, undo=True)
    if salt_okunur:
        t.configure(bg="#F1F5F9")
    return t


def _yaz(kutu: tk.Text, icerik: str) -> None:
    kutu.configure(state="normal")
    kutu.delete("1.0", "end")
    kutu.insert("1.0", icerik)


class Panel(ttk.Frame):
    def __init__(self, kok: tk.Tk, ilk_dosyalar: list[str] | None = None):
        super().__init__(kok)
        self.kok = kok
        self.oturum = Maskeleyici()          # Metin sekmesinin anahtarı
        self.dosya_anahtari: str | None = None  # Geri koy için seçilen anahtar dosyası
        self.dosyalar: dict[str, dict] = {}   # ağaç satırı -> bilgi
        self.kuyruk: queue.Queue = queue.Queue()

        self.pack(fill="both", expand=True)
        self._baslik()
        self._sekme_cubugu()
        self.govde = ttk.Frame(self, padding=(16, 12, 16, 8))
        self.govde.pack(fill="both", expand=True)
        self.sayfalar = {
            "dosya": self._dosya_sayfasi(),
            "metin": self._metin_sayfasi(),
            "geri": self._geri_sayfasi(),
        }
        self._alt_bilgi()
        self.goster("dosya")
        if ilk_dosyalar:
            self.after(150, lambda: self.dosya_ekle(ilk_dosyalar))

    # ------------------------------------------------------------ iskelet
    def _baslik(self) -> None:
        b = tk.Frame(self, bg=KOYU, padx=18, pady=12)
        b.pack(fill="x")
        tk.Label(b, text="maskeli", bg=KOYU, fg="white", font=(YAZI, 16, "bold")).pack(side="left")
        tk.Label(b, text="  Kişisel verileri yapay zekâya göndermeden maskeler", bg=KOYU,
                 fg="#94A3B8", font=(YAZI, 9)).pack(side="left", pady=(5, 0))
        tk.Label(b, text="● Çevrimdışı", bg=KOYU, fg="#5EEAD4", font=(YAZI, 9, "bold")).pack(side="right")

    def _sekme_cubugu(self) -> None:
        cubuk = tk.Frame(self, bg=ZEMIN, padx=12, pady=0)
        cubuk.pack(fill="x", pady=(8, 0))
        self.sekme_dugmeleri = {}
        for ad, etiket in (("dosya", "Dosya"), ("metin", "Metin"), ("geri", "Geri koy")):
            d = ttk.Button(cubuk, text=etiket, style="Sekme.TButton", command=lambda a=ad: self.goster(a))
            d.pack(side="left", padx=(0, 2))
            self.sekme_dugmeleri[ad] = d
        tk.Frame(self, bg=CIZGI, height=1).pack(fill="x", padx=16)

    def _alt_bilgi(self) -> None:
        a = ttk.Frame(self, padding=(16, 0, 16, 10))
        a.pack(fill="x", side="bottom")
        self.durum = ttk.Label(a, text="Veriler yalnızca bu bilgisayarda işlenir.", style="Soluk.TLabel")
        self.durum.pack(side="left")
        ttk.Label(a, text=f"v{__version__}", style="Soluk.TLabel").pack(side="right")

    def goster(self, ad: str) -> None:
        for s in self.sayfalar.values():
            s.pack_forget()
        self.sayfalar[ad].pack(fill="both", expand=True)
        for a, d in self.sekme_dugmeleri.items():
            d.configure(style="SekmeSecili.TButton" if a == ad else "Sekme.TButton")
        self.etkin = ad

    def bilgi(self, metin: str, renk: str = SOLUK) -> None:
        self.durum.configure(text=metin, foreground=renk)

    # ------------------------------------------------------------ DOSYA
    def _dosya_sayfasi(self) -> ttk.Frame:
        s = ttk.Frame(self.govde)

        self.birak = tk.Canvas(s, height=112, bg=KART, highlightthickness=0, cursor="hand2")
        self.birak.pack(fill="x")
        self.birak.bind("<Configure>", self._birak_ciz)
        self.birak.bind("<Button-1>", lambda _e: self._dosya_sec())
        if TkinterDnD is not None:
            try:
                self.birak.drop_target_register(DND_FILES)
                self.birak.dnd_bind("<<Drop>>", lambda e: self.dosya_ekle(list(self.kok.tk.splitlist(e.data))))
                self.birak.dnd_bind("<<DropEnter>>", lambda e: self._birak_ciz(vurgu=True) or e.action)
                self.birak.dnd_bind("<<DropLeave>>", lambda e: self._birak_ciz() or e.action)
            except Exception:  # pragma: no cover - sürükle-bırak yüklenemezse tıklama yeter
                pass

        cerceve = ttk.Frame(s)
        cerceve.pack(fill="both", expand=True, pady=(12, 0))
        self.agac = ttk.Treeview(cerceve, columns=("durum",), show="tree headings", height=5, selectmode="browse")
        self.agac.heading("#0", text="Dosya", anchor="w")
        self.agac.heading("durum", text="Durum", anchor="w")
        self.agac.column("#0", width=260, stretch=True)
        self.agac.column("durum", width=220, stretch=True)
        self.agac.tag_configure("tamam", foreground=ANA)
        self.agac.tag_configure("hata", foreground=HATA)
        self.agac.tag_configure("uyari", foreground=UYARI)
        self.agac.tag_configure("bekliyor", foreground=SOLUK)
        self.agac.pack(fill="both", expand=True)
        self.agac.bind("<<TreeviewSelect>>", lambda _e: self._secim_degisti())
        self.agac.bind("<Double-1>", lambda _e: self._sonucu_ac())

        secenek = ttk.Frame(s)
        secenek.pack(fill="x", pady=(10, 0))
        ttk.Label(secenek, text="Biçim:", style="Bolum.TLabel").pack(side="left")
        self.mod = tk.StringVar(value="etiket")
        ttk.Radiobutton(secenek, text="Geri alınabilir  [KISI_1]", value="etiket", variable=self.mod).pack(side="left", padx=(8, 0))
        ttk.Radiobutton(secenek, text="Yıldızlı  A**** Y*****", value="kismi", variable=self.mod).pack(side="left", padx=(10, 0))

        dugmeler = ttk.Frame(s)
        dugmeler.pack(fill="x", pady=(10, 0))
        self.maskele_btn = ttk.Button(dugmeler, text="Maskele", style="Ana.TButton", command=self._maskele, state="disabled")
        self.maskele_btn.pack(side="left")
        self.ac_btn = ttk.Button(dugmeler, text="Aç", command=self._sonucu_ac, state="disabled")
        self.ac_btn.pack(side="left", padx=(8, 0))
        self.klasor_btn = ttk.Button(dugmeler, text="Klasörü aç", command=self._klasoru_ac, state="disabled")
        self.klasor_btn.pack(side="left", padx=(6, 0))
        self.rapor_btn = ttk.Button(dugmeler, text="Rapor", command=self._raporu_ac, state="disabled")
        self.rapor_btn.pack(side="left", padx=(6, 0))
        ttk.Button(dugmeler, text="Temizle", command=self._temizle).pack(side="right")

        self.dosya_notu = ttk.Label(
            s, style="Uyari.TLabel", wraplength=520, justify="left",
            text="Maskeli dosya, orijinalin yanına '_maskeli' ekiyle kaydedilir. Gerçek değerleri "
                 "içeren anahtar dosyası onun yanına değil, ayrı anahtar klasörüne yazılır; "
                 "maskeli dosyayla birlikte paylaşmayın.\n"
                 "Geri alınabilir maskeleme anonimleştirme değildir: anahtar durdukça veri "
                 "kişisel veri sayılır, KVKK yükümlülükleri sürer.")
        self.dosya_notu.pack(fill="x", pady=(10, 0))
        return s

    def _birak_ciz(self, _e=None, vurgu: bool = False) -> None:
        c = self.birak
        c.delete("all")
        w, h = c.winfo_width(), c.winfo_height()
        c.configure(bg="#F0FDFA" if vurgu else KART)
        c.create_rectangle(4, 4, w - 4, h - 4, outline=ANA if vurgu else CIZGI, width=2, dash=(6, 4))
        c.create_text(w / 2, h / 2 - 14, text="Dosyaları buraya sürükleyin ya da seçmek için tıklayın",
                      font=(YAZI, 11, "bold"), fill=ANA if vurgu else METIN)
        c.create_text(w / 2, h / 2 + 14, text="Excel · Word · PowerPoint · PDF · CSV · TXT",
                      font=(YAZI, 9), fill=SOLUK)

    def _dosya_sec(self) -> None:
        uzantilar = " ".join(f"*{u}" for u in sorted(DESTEKLENEN))
        yollar = filedialog.askopenfilenames(
            title="Maskelenecek dosyaları seçin",
            filetypes=[("Desteklenen dosyalar", uzantilar), ("Tüm dosyalar", "*.*")])
        if yollar:
            self.dosya_ekle(list(yollar))

    def dosya_ekle(self, yollar: list[str]) -> None:
        eklenen = 0
        for yol in yollar:
            yol = os.path.abspath(yol)
            if os.path.isdir(yol):
                continue
            if any(v["yol"] == yol for v in self.dosyalar.values()):
                continue
            uzanti = os.path.splitext(yol)[1].lower()
            if uzanti not in DESTEKLENEN:
                self.bilgi(f"Desteklenmeyen dosya atlandı: {os.path.basename(yol)}", HATA)
                continue
            sid = self.agac.insert("", "end", text="  " + os.path.basename(yol), values=("Hazır",), tags=("bekliyor",))
            self.dosyalar[sid] = {"yol": yol, "cikti": None, "rapor": None, "anahtar": None}
            eklenen += 1
        if eklenen:
            self.maskele_btn.configure(state="normal")
            self.bilgi(f"{len(self.dosyalar)} dosya hazır. 'Maskele'ye basın.")
            self.goster("dosya")

    def _temizle(self) -> None:
        self.agac.delete(*self.agac.get_children())
        self.dosyalar.clear()
        self.maskele_btn.configure(state="disabled")
        self._secim_degisti()
        self.bilgi("Veriler yalnızca bu bilgisayarda işlenir.")

    def _maskele(self) -> None:
        isler = [(sid, v["yol"]) for sid, v in self.dosyalar.items() if v["cikti"] is None]
        if not isler:
            self.bilgi("Listedeki dosyaların hepsi zaten maskelendi.")
            return
        mod = self.mod.get()
        self.maskele_btn.configure(state="disabled")
        for sid, _ in isler:
            self.agac.item(sid, values=("İşleniyor…",), tags=("bekliyor",))

        def isci():
            for sid, yol in isler:
                def ilerle(asama, sayi, sid=sid):
                    metin = {"aciliyor": "Açılıyor…", "taraniyor": f"Taranıyor… {sayi:,}",
                             "maskeleniyor": f"Maskeleniyor… {sayi:,} hücre",
                             "kaydediliyor": "Kaydediliyor…"}.get(asama, "İşleniyor…").replace(",", ".")
                    self.kuyruk.put(("ilerleme", sid, metin))
                try:
                    s = dosya_maskele(yol, mod=mod, ilerleme=ilerle)
                    self.kuyruk.put(("tamam", sid, s.cikti, s.rapor, s.anahtar, s.maskeleyici.ozet(), s.notlar))
                except Exception as e:  # noqa: BLE001 - kullanıcıya gösterilir
                    self.kuyruk.put(("hata", sid, str(e)))
            self.kuyruk.put(("bitti",))

        threading.Thread(target=isci, daemon=True).start()
        self.after(60, self._kuyrugu_oku)

    def _kuyrugu_oku(self) -> None:
        try:
            while True:
                m = self.kuyruk.get_nowait()
                if m[0] == "ilerleme":
                    self.agac.item(m[1], values=(m[2],))
                elif m[0] == "tamam":
                    _, sid, cikti, rapor, anahtar, ozet, notlar = m
                    self.dosyalar[sid].update(cikti=cikti, rapor=rapor, anahtar=anahtar)
                    toplam = sum(ozet.values())
                    durum = (f"✓ {toplam:,} veri maskelendi".replace(",", ".")) if toplam else "✓ Kişisel veri bulunamadı"
                    if cikti.endswith(".txt") and not self.dosyalar[sid]["yol"].lower().endswith(".txt"):
                        durum += " · metin olarak"
                    if any("resme çevrildi" in n for n in notlar):
                        durum += " · bazı sayfalar resme çevrildi"
                    if any("yalnızca resim var" in n for n in notlar):
                        durum += " · metinsiz sayfa var, rapora bakın"
                        self.agac.item(sid, values=(durum,), tags=("uyari",))
                    else:
                        self.agac.item(sid, values=(durum,), tags=("tamam",))
                    if anahtar:
                        self.dosya_anahtari = anahtar
                        if not self.oturum.anahtar:
                            self.anahtar_kaynagi.set("dosya")
                        self._anahtar_etiketi_guncelle()
                elif m[0] == "hata":
                    _, sid, mesaj = m
                    if "OCR" in mesaj:
                        mesaj = "Metin bulunamadı (taranmış PDF?), maskelenmedi"
                    self.agac.item(sid, values=("✗ " + mesaj,), tags=("hata",))
                else:
                    self.maskele_btn.configure(state="normal")
                    tamam = sum(1 for v in self.dosyalar.values() if v["cikti"])
                    self.bilgi(f"{tamam} dosya maskelendi. Sonucu görmek için çift tıklayın.", ANA)
                    ilk = next((s for s, v in self.dosyalar.items() if v["cikti"]), None)
                    if ilk:
                        self.agac.selection_set(ilk)
                    return
        except queue.Empty:
            pass
        self.after(60, self._kuyrugu_oku)

    def _secili(self) -> dict | None:
        sec = self.agac.selection()
        return self.dosyalar.get(sec[0]) if sec else None

    def _secim_degisti(self) -> None:
        v = self._secili()
        durum = "normal" if v and v["cikti"] else "disabled"
        for d in (self.ac_btn, self.klasor_btn, self.rapor_btn):
            d.configure(state=durum)

    def _sonucu_ac(self) -> None:
        v = self._secili()
        if v and v["cikti"]:
            _ac(v["cikti"])

    def _klasoru_ac(self) -> None:
        v = self._secili()
        if v and v["cikti"]:
            _ac(os.path.dirname(v["cikti"]))

    def _raporu_ac(self) -> None:
        v = self._secili()
        if v and v["rapor"]:
            _ac(v["rapor"])

    # ------------------------------------------------------------ METİN
    def _metin_sayfasi(self) -> ttk.Frame:
        s = ttk.Frame(self.govde)
        ttk.Label(s, text="Maskelenecek metni yapıştırın", style="Bolum.TLabel").pack(anchor="w")
        ttk.Label(s, text="E-posta, not, şikâyet metni… Sonucu kopyalayıp yapay zekâya verebilirsiniz.",
                  style="Soluk.TLabel").pack(anchor="w", pady=(0, 6))
        self.metin_girdi = _metin_kutusu(s, 6)
        self.metin_girdi.pack(fill="both", expand=True)

        d = ttk.Frame(s)
        d.pack(fill="x", pady=8)
        ttk.Button(d, text="Maskele ve kopyala", style="Ana.TButton", command=self._metin_maskele).pack(side="left")
        ttk.Button(d, text="Yeni oturum", command=self._oturum_sifirla).pack(side="right")

        self.metin_cikti = _metin_kutusu(s, 6, salt_okunur=True)
        self.metin_cikti.pack(fill="both", expand=True)
        self.oturum_notu = ttk.Label(s, style="Soluk.TLabel", wraplength=520, justify="left",
                                     text="Anahtar bu pencere açık olduğu sürece hatırlanır.")
        self.oturum_notu.pack(anchor="w", pady=(6, 0))
        return s

    def _metin_maskele(self) -> None:
        girdi = self.metin_girdi.get("1.0", "end-1c")
        if not girdi.strip():
            self.bilgi("Önce maskelenecek metni yapıştırın.", UYARI)
            return
        once = self.oturum.ozet()
        self.oturum.ogren(girdi)
        sonuc = self.oturum.maskele(girdi, konum="metin")
        _yaz(self.metin_cikti, sonuc)
        self._panoya(sonuc)
        ozet = {t: n - once.get(t, 0) for t, n in self.oturum.ozet().items() if n - once.get(t, 0)}
        self.bilgi("Maskelendi ve panoya kopyalandı: " + _ozet_metni(ozet), ANA)
        self.oturum_notu.configure(
            text=f"Bu oturumda {len(self.oturum.anahtar)} farklı değer maskelendi. Yapay zekânın cevabını "
                 "'Geri koy' sekmesine yapıştırın; anahtar otomatik kullanılır.")
        self.anahtar_kaynagi.set("oturum")
        self._anahtar_etiketi_guncelle()

    def _oturum_sifirla(self) -> None:
        if self.oturum.anahtar and not messagebox.askyesno(
                "Yeni oturum", "Bu oturumun anahtarı silinecek; önceki maskelemeler geri konamaz. Devam edilsin mi?"):
            return
        self.oturum = Maskeleyici()
        _yaz(self.metin_cikti, "")
        self.oturum_notu.configure(text="Yeni oturum başladı.")
        self._anahtar_etiketi_guncelle()

    # ------------------------------------------------------------ GERİ KOY
    def _geri_sayfasi(self) -> ttk.Frame:
        s = ttk.Frame(self.govde)
        ust = ttk.Frame(s)
        ust.pack(fill="x")
        ttk.Label(ust, text="Anahtar:", style="Bolum.TLabel").pack(side="left")
        self.anahtar_kaynagi = tk.StringVar(value="oturum")
        ttk.Radiobutton(ust, text="Bu oturum", value="oturum", variable=self.anahtar_kaynagi,
                        command=self._anahtar_etiketi_guncelle).pack(side="left", padx=(8, 0))
        ttk.Radiobutton(ust, text="Dosya", value="dosya", variable=self.anahtar_kaynagi,
                        command=self._anahtar_etiketi_guncelle).pack(side="left", padx=(8, 0))
        ttk.Button(ust, text="Anahtar seç…", command=self._anahtar_sec).pack(side="right")
        ttk.Button(ust, text="Anahtar klasörü", command=self._anahtar_klasorunu_ac).pack(side="right", padx=(0, 6))
        self.anahtar_etiket = ttk.Label(s, style="Soluk.TLabel")
        self.anahtar_etiket.pack(anchor="w", pady=(4, 8))

        ttk.Label(s, text="Yapay zekânın cevabını yapıştırın", style="Bolum.TLabel").pack(anchor="w")
        self.geri_girdi = _metin_kutusu(s, 6)
        self.geri_girdi.pack(fill="both", expand=True, pady=(6, 0))
        d = ttk.Frame(s)
        d.pack(fill="x", pady=8)
        ttk.Button(d, text="Geri koy ve kopyala", style="Ana.TButton", command=self._geri_koy_metin).pack(side="left")
        ttk.Button(d, text="Bir dosyaya geri koy…", command=self._geri_koy_dosya).pack(side="right")
        self.geri_cikti = _metin_kutusu(s, 6, salt_okunur=True)
        self.geri_cikti.pack(fill="both", expand=True)
        self._anahtar_etiketi_guncelle()
        return s

    def _anahtar(self) -> dict | str | None:
        if self.anahtar_kaynagi.get() == "oturum":
            return self.oturum.anahtar or None
        return self.dosya_anahtari

    def _anahtar_etiketi_guncelle(self) -> None:
        if not hasattr(self, "anahtar_etiket"):
            return
        if self.anahtar_kaynagi.get() == "oturum":
            n = len(self.oturum.anahtar)
            t = f"Metin sekmesinde maskelenen {n} değer kullanılacak." if n else \
                "Bu oturumda henüz metin maskelenmedi. Bir dosyanın anahtarını kullanmak için 'Dosya'yı seçin."
        else:
            t = f"Kullanılacak anahtar: {os.path.basename(self.dosya_anahtari)}" if self.dosya_anahtari else \
                "Anahtar seçilmedi. Maskeli dosyanın adı değişmediyse 'Bir dosyaya geri koy' anahtarı " \
                "kendisi bulur; değilse 'Anahtar seç…' ile anahtar klasöründen seçin."
        self.anahtar_etiket.configure(text=t)

    def _anahtar_sec(self) -> None:
        klasor = anahtar_klasoru()
        yol = filedialog.askopenfilename(title="Anahtar dosyasını seçin",
                                         initialdir=klasor if os.path.isdir(klasor) else None,
                                         filetypes=[("maskeli anahtarı", "*.anahtar.json"), ("JSON", "*.json")])
        if yol:
            self.dosya_anahtari = yol
            self.anahtar_kaynagi.set("dosya")
            self._anahtar_etiketi_guncelle()

    def _anahtar_klasorunu_ac(self) -> None:
        klasor = anahtar_klasoru()
        if not os.path.isdir(klasor):
            self.bilgi("Henüz anahtar yok; bir dosya maskelenince klasör oluşur.", UYARI)
            return
        _ac(klasor)

    def _geri_koy_metin(self) -> None:
        anahtar = self._anahtar()
        if not anahtar:
            self.bilgi("Önce bir anahtar gerekli.", UYARI)
            return
        sozluk = Maskeleyici.anahtar_yukle(anahtar) if isinstance(anahtar, str) else anahtar
        girdi = self.geri_girdi.get("1.0", "end-1c")
        sonuc = geri_koy(girdi, sozluk)
        _yaz(self.geri_cikti, sonuc)
        self._panoya(sonuc)
        if YER_TUTUCU.search(sonuc):
            self.bilgi("Geri kondu ve kopyalandı. Bazı yer tutucular bu anahtarda yok, aynen bırakıldı.", UYARI)
        else:
            self.bilgi("Gerçek değerler geri kondu ve panoya kopyalandı.", ANA)

    def _geri_koy_dosya(self) -> None:
        anahtar = self._anahtar()  # None ise dosyanın anahtarı anahtar klasöründe aranır
        uzantilar = " ".join(f"*{u}" for u in sorted(DESTEKLENEN))
        yol = filedialog.askopenfilename(title="Gerçek değerlerin geri konacağı dosya",
                                         filetypes=[("Desteklenen dosyalar", uzantilar)])
        if not yol:
            return
        try:
            cikti = dosya_geri_koy(yol, anahtar)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Geri konamadı", str(e))
            return
        self.bilgi(f"Kaydedildi: {os.path.basename(cikti)}", ANA)
        _ac(cikti)

    # ------------------------------------------------------------ ortak
    def _panoya(self, metin: str) -> None:
        self.kok.clipboard_clear()
        self.kok.clipboard_append(metin)


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    kok = TkinterDnD.Tk() if TkinterDnD is not None else tk.Tk()
    kok.title("maskeli — KVKK kişisel veri maskeleme")
    kok.geometry("600x640")
    kok.minsize(540, 560)
    kok.configure(bg=ZEMIN)
    simge = os.path.join(os.path.dirname(__file__), "simge.png")
    if os.path.exists(simge):
        try:
            kok.iconphoto(True, tk.PhotoImage(file=simge))
        except tk.TclError:
            pass
    _stiller(kok)
    Panel(kok, ilk_dosyalar=[a for a in argv if os.path.isfile(a)])
    kok.mainloop()


if __name__ == "__main__":
    main()
