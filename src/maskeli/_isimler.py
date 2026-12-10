"""Yaygın Türkçe kişi adları.

ISIMLER: tek başına geçtiğinde de büyük olasılıkla kişi adı olanlar.
BELIRSIZ: aynı zamanda gündelik kelime olanlar (Gül, Deniz, Umut...).
Bunlar yalnızca yanlarında soyadı benzeri bir kelime ya da "Sayın",
"Ad Soyad:" gibi bir bağlam varsa kişi adı sayılır.

Liste katkıya açıktır; anahtarlar katlanmış (küçük harf, ASCII) tutulur.
"""

from __future__ import annotations

from ._metin import katla

_ISIMLER = """
Abdullah Abdurrahman Adem Adil Adnan Ahmet Akif Ali Alican Alp Alper Alperen Arda Arif Asaf
Aslı Atakan Atilla Avni Ayberk Aybüke Aydın Ayhan Aykut Aylin Ayşe Ayşegül Aysel Ayten Azize
Bahadır Banu Batuhan Bayram Begüm Belgin Belma Berat Berk Berkay Berna Betül Beyza Bilal Bilge
Birsen Burak Burcu Burhan Büşra Busenur Buse Cafer Canan Cansu Cemal Cemile Cengiz Cevdet Ceyda
Cihan Coşkun Cüneyt Çağatay Çağla Çağrı Çiğdem Damla Davut Demet Derya Didem Dilan Dilara Dilek
Doğukan Duygu Ebru Ece Eda Edip Ekrem Elif Elçin Emel Emin Emine Emir Emre Engin Enes Erhan Erkan
Ersin Esma Esra Eylül Ezgi Fadime Fahri Faruk Fatih Fatma Ferhat Feride Fethi Fikret Filiz Fuat
Funda Furkan Gamze Gizem Gökay Gökhan Gönül Gülay Gülşen Gülsüm Gülten Güler Hacer Hakan Halil
Halime Hamza Hande Hanife Harun Hasan Hatice Havva Hayri Hilal Hülya Hüseyin İbrahim İlayda İlhan
İlker İpek İrem İsmail İsmet Kaan Kadir Kamil Kemal Kerem Kevser Kübra Kudret Levent Leyla Lütfi
Mahmut Mehmet Melek Melike Melis Meltem Merve Mert Meryem Mesut Metin Mihriban Mine Mithat Muammer
Muhammed Muhammet Muharrem Murat Mustafa Muzaffer Necati Necla Nedim Nermin Nesrin Nevzat Nihal
Nilay Nilgün Nilüfer Nuray Nurcan Nurhan Nuri Nurten Oğuz Oğuzhan Okan Orhan Osman Özge Özgür
Özlem Pelin Pınar Rabia Ramazan Recep Reşat Rıza Rukiye Rüya Sabri Sadık Sait Salih Saliha Seda
Sedat Sefa Selda Selim Selin Selma Semih Semra Sena Serap Serdar Serkan Sevgül Sevim Sevil Seyfi
Sibel Simge Sinan Songül Suat Süleyman Sultan Şahin Şenay Şengül Şerife Şeyma Şükrü Şule Talha
Taner Tarık Tayfun Tolga Tuba Tuğba Tuğçe Tuncay Turgut Türkan Ufuk Uğur Ümran Ümmühan Vedat Volkan
Yakup Yasemin Yaşar Yavuz Yeliz Yeşim Yiğit Yunus Yusuf Zafer Zehra Zekiye Zeki Zerrin Zeynep Ziya
Zübeyde Zuhal Hilmi Nazlı Nazmi Necmettin Nurettin Fevzi Bülent Erdoğan Erol Ertuğrul Esat İlknur
Kenan Kezban Leman Medine Mevlüt Nail Naci Nalan Necmi Neslihan Nevin Nihat Remzi Rüstem Sabahattin
Sabiha Seçil Şaban Şerif Şevket Tahsin Tekin Tülay Tülin Ülkü Ümmü Yıldırım Yüksel Zekai Zülfiye
Ahu Aleyna Asya Azra Beren Ecrin Elanur Esila Eslem Hiranur Irmaknur Kumsal Miray Nehir Nisanur
Öykü Sudenaz Yağız Alparslan Ayaz Kerim Mirza Poyraz Ömer Göktuğ Göksel Gülcan Gülizar Hasret
Hayriye Hediye İsa Musa Nuh Yahya Zekeriya Rasim Raşit Sami Samet Yasin Yaşar Abdülkadir Abdülhamit
"""

_BELIRSIZ = """
Gül Deniz Can Su Ay Bahar Umut Barış Nur Yıldız Güneş Ceylan Yağmur Ekin Sevgi Mutlu Onur Ümit Cem
Irmak Defne Ela Neşe Hayat Şafak Tan Ozan Erdem Çiçek Tuna Toprak Ateş Bora Kader Sevda Ceren Fidan
Lale Menekşe Nergis Papatya Nisan Eda Ilgaz Doğan Kartal Aslan Kaya Polat Arslan Bulut Esen Erkin
Huzur Gonca Hazal Sema Serra Simay Dünya Aysu Damla Dicle Fırat Seher Rüzgar Sahra Melodi Mehtap Zafer
Alev Yasin Sultan Serap Derin Ufuk Tolga Volkan Ümran Aydın Bilge Zeki Kemal Levent Yüksel Sabri
Fatih Bayram Ramazan Eylül Yıldırım Emir Hasret Hediye Kumsal Nehir Öykü Asya Poyraz Ayaz Hilal Melek
İpek Pınar Rüya Simge Ezgi Duygu Gizem Kudret Medine Yasemin Sevim Mutlu
"""

ISIMLER: frozenset[str] = frozenset(katla(i) for i in _ISIMLER.split())
BELIRSIZ: frozenset[str] = frozenset(katla(i) for i in _BELIRSIZ.split())
# Bir kelime hem ISIMLER'de hem BELIRSIZ'de geçiyorsa belirsiz sayılır.
ISIMLER = ISIMLER - BELIRSIZ
TUM_ISIMLER: frozenset[str] = ISIMLER | BELIRSIZ

# İsimden önce gelince güçlü bağlam olan unvanlar
UNVANLAR: frozenset[str] = frozenset(katla(u) for u in """
Sayın Sn. Sn Bay Bayan Dr. Dr Av. Av Prof. Doç. Op. Uzm. Öğr. Mühendis Müh. Hemşire Hasta
""".split())

# Unvandan sonra gelse de isim olmayan kelimeler ("Sayın Müşterimiz")
UNVAN_SONRASI_DEGIL: frozenset[str] = frozenset(katla(k) for k in """
Müşterimiz Müşteri Yetkili Yetkilisi İlgili Katılımcı Veli Üyemiz Üye Abonemiz Abone Kullanıcı
Yönetici Müdür Müdürü Başkan Başkanı Hocam Meslektaşım Okur Okurlarımız Çalışanımız Personel
""".split())

# İsimden sonra gelince soyadı sayılmayan kelimeler
SOYAD_DEGIL: frozenset[str] = frozenset(katla(k) for k in """
Bey Hanım Beyefendi Hanımefendi Hoca Hocam Abi Abla Usta Efendi Paşa Ağa Bey'e Hanım'a
Mah. Mahallesi Mh. Cad. Caddesi Sk. Sok. Sokak Bulvarı Bulv. Apt. Sitesi Plaza Merkezi
A.Ş. Ltd. Şti. Holding Grup Ve İle Için İçin Tarafından Hakkında Adına
Pazartesi Salı Çarşamba Perşembe Cuma Cumartesi Pazar Ocak Şubat Mart Nisan Mayıs Haziran
Temmuz Ağustos Eylül Ekim Kasım Aralık Türkiye İstanbul Ankara İzmir Bank Bankası
""".split())
