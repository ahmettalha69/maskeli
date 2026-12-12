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
Abbas Abdi Abdullatif Abdulselam Abdülbaki Abdülkerim Abdülmecit Abdülvahap Adile Afife Afitap Agah
Ahsen Akgün Aksel Alaattin Alaaddin Alime Alisa Almila Alptekin Anıl Asım Asiye Aslıhan Atıf Atilay
Ayfer Aygül Aygün Ayla Aynur Aysun Ayşen Ayşenur Aytaç Aytekin Bahri Barbaros Basri Bedia Bedirhan
Bedriye Behçet Behiye Behram Bekir Belkıs Bengü Berfin Berivan Besime Beyhan Bihter Bilgehan Bircan
Birgül Birol Burçak Burçin Bünyamin Caner Celal Celil Cemil Ceyhun Cihangir Çetin Dağhan Demirhan
Deryanur Dilşad Dilşat Dursun Dündar Ebubekir Ecem Ediz Egemen Ejder Elvan Emrah Enis Ensar Eralp
Eray Ercan Erdal Erdinç Ergün Erkut Ersan Ertan Ertuğ Ertürk Esengül Eşref Eyüp Fadıl Fahrettin
Fahriye Faik Fatoş Fazıl Fehmi Feray Ferda Ferdi Feridun Ferit Feyza Feyyaz Fikri Fikriye Füsun
Gökben Gökmen Gökten Gülbahar Gülbeyaz Gülden Gülhan Gülnur Gülperi Gülseren Gülsün Gülşah Gültekin
Gürkan Gürsel Habibe Hafize Hakkı Haluk Hamdi Hamit Hasibe Haydar Hayrettin Helin Hilmiye Hulusi
Hümeyra Hüsnü Hüsniye İclal İdil İdris İhsan İlkay İlyas İsmihan İzzet Kamuran Kazım Kemalettin
Kerime Kıvanç Koray Kubilay Lamia Latife Lerzan Macit Mahmure Makbule Mazhar Mecit Mediha Mehmetcan
Melih Memduh Memet Mensure Meral Metehan Mihrimah Mikail Mualla Muazzez Muhittin Muhsin Mukaddes
Münevver Münir Müslüm Mustafacan Müzeyyen Nadide Nafiz Nagehan Nahit Naime Nasuh Nazan Nazife Nazım
Nazif Necdet Necip Nefise Nejat Nesibe Nezahat Nezih Nihan Nizamettin Nuran Nurdan Nurgül Nuriye
Nurşen Nüket Oktay Olcay Onat Orçun Özcan Özden Özer Özkan Öznur Pakize Pervin Rahmi Raif Rasime
Recai Refik Rengin Reyhan Rezzan Rıfat Rümeysa Sabahat Sacit Sadettin Safiye Sakine Sanem Saniye
Selahattin Selami Selçuk Semiha Seniha Serdal Sermin Sevtap Seyhan Seyit Sezai Sezen Sezer Sezgin
Sıdıka Sinem Soner Sümeyye Süreyya Şadiye Şahika Şakir Şamil Şebnem Şefik Şehmus Şemsettin Şenol
Şerafettin Şeref Şevval Şükran Şükriye Tamer Tanju Tansu Tarkan Tayyar Tayyip Tevfik Tufan Tuğrul
Tümay Turhan Ülker Ünal Ünzile Vahit Vahap Vasfiye Vedia Vesile Vildan Yurdagül Yurdanur Zahide
Zahit Zarife Zeliha Ziynet Zübeyir Zühre Ayşecan Elifnur Zeynepnur Beyzanur Sümeyra Melisa Yaren
Zümra Nisa Elisa Eymen Umutcan Barışcan Berkant Burakcan Furkancan Taha Hüseyincan Selimcan Emircan
"""

_BELIRSIZ = """
Gül Deniz Can Su Ay Bahar Umut Barış Nur Yıldız Güneş Ceylan Yağmur Ekin Sevgi Mutlu Onur Ümit Cem
Irmak Defne Ela Neşe Hayat Şafak Tan Ozan Erdem Çiçek Tuna Toprak Ateş Bora Kader Sevda Ceren Fidan
Lale Menekşe Nergis Papatya Nisan Eda Ilgaz Doğan Kartal Aslan Kaya Polat Arslan Bulut Esen Erkin
Huzur Gonca Hazal Sema Serra Simay Dünya Aysu Damla Dicle Fırat Seher Rüzgar Sahra Melodi Mehtap Zafer
Alev Yasin Sultan Serap Derin Ufuk Tolga Volkan Ümran Aydın Bilge Zeki Kemal Levent Yüksel Sabri
Fatih Bayram Ramazan Eylül Yıldırım Emir Hasret Hediye Kumsal Nehir Öykü Asya Poyraz Ayaz Hilal Melek
İpek Pınar Rüya Simge Ezgi Duygu Gizem Kudret Medine Yasemin Sevim Mutlu
Adalet Akın Altan Arzu Aziz Baki Batu Berrak Cemre Cennet Cesur Dilber Doğa Efe Ender Eren Esin
Evren Ezel Fazilet Gaye Gazi Gökçe Güven Hadi Halis Hatun Hikmet İnci Kani Korkmaz Kumru Mahir Malik
Mete Nadir Nimet Rana Ruhi Saadet Salim Savaş Seçkin Sedef Selen Selvi Sevinç Sıla Suna Sunay Temel
Timur Turan Yadigar Yaprak Yeter Yılmaz Atlas Kuzey Çınar Aras Duru Ömür Lina Alaz Ilgın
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
İmza İmzası İmzalar Kaşe Tarih Tarihi Unvan Unvanı Adres Adresi Telefon Tel Onay Onaylayan Ek Not
""".split())
