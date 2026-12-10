"""maskeli için tamamen UYDURMA kişisel verilerle örnek belgeler üretir."""
import openpyxl, docx, csv
from openpyxl.styles import Font, PatternFill
from docx.shared import Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pptx import Presentation
from pptx.util import Inches, Pt as PPt
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- Excel
k = openpyxl.Workbook(); s = k.active; s.title = "Müşteriler"
s.append(["Müşteri No", "Ad Soyad", "TC Kimlik No", "Telefon", "E-posta", "Adres", "Tutar", "Not"])
for c in s[1]:
    c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="E8590C")
veriler = [
 (1001, "Ahmet Yılmaz", 10000000146, 5321234567, "ahmet.yilmaz@gmail.com", "Caferağa Mah. Moda Cad. No:12 D:7 Kadıköy/İstanbul", 1250.5, "Ahmet Bey iade istedi, 0216 345 67 89'dan aranacak."),
 (1002, "AYŞE NUR DEMİR", "19876543210", "0 (533) 987 65 43", "aysenur@firma.com.tr", "Atatürk Mah. Gül Sk. No:5/3 Ümraniye", 89.9, "Kargo gecikti, Demir Hanım bilgilendirildi."),
 (1003, "Mehmet Kaya", "", "+90 542 111 22 33", "", "Barbaros Bulv. Yıldız Apt. No:120 Beşiktaş", 430, "IBAN TR33 0006 1005 1978 6457 8413 26 hesabına iade."),
 (1004, "Deniz Arslan", "23456789012", "05051234567", "deniz.a@outlook.com", "Kızılay Mah. Atatürk Bulvarı No 120/5 Çankaya Ankara", 2100, "Araç plakası 06 ABC 123, teslimat kapıda."),
]
for v in veriler:
    s.append(list(v))
s["G6"] = "=SUM(G2:G5)"
for col, w in zip("ABCDEFGH", [11, 18, 14, 18, 26, 48, 10, 50]):
    s.column_dimensions[col].width = w
k.save("musteriler.xlsx")

# --- Word
d = docx.Document()
d.sections[0].header.paragraphs[0].text = "Müşteri Hizmetleri — Yetkili: Selin Aksoy, tel: 0212 555 44 33"
d.add_heading("Şikâyet Kaydı", 1)
p = d.add_paragraph("Sayın ")
p.add_run("Burak Öztürk").bold = True
p.add_run(", T.C. kimlik numaranız ")
r = p.add_run("100000"); r.bold = True
r = p.add_run("00146"); r.italic = True; r.font.color.rgb = RGBColor(0xC0, 0, 0)
p.add_run(" ile kayıtlı şikâyetiniz alınmıştır. Sizinle 0544 222 33 44 numarasından iletişime geçeceğiz.")
# köprü olarak e-posta
p2 = d.add_paragraph("Sorularınız için: ")
h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), d.part.relate_to("mailto:burak.ozturk@example.com", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True))
hr = OxmlElement("w:r"); ht = OxmlElement("w:t"); ht.text = "burak.ozturk@example.com"; hr.append(ht); h.append(hr); p2._p.append(h)
d.add_paragraph("Teslimat adresi: Kozyatağı Mah. Değirmen Sk. No:8 Kadıköy. Öztürk Bey'in talebi üzerine kurye Gül Hanım'a teslim etti.")
d.add_paragraph("Deniz kenarındaki şubemiz 09:00'da açılır. Fatih şubemizde Bayram boyunca hizmet verilmeyecektir.")
t = d.add_table(rows=3, cols=3); t.style = "Table Grid"
for i, h_ in enumerate(["Ad Soyad", "Telefon", "Sipariş"]): t.cell(0, i).text = h_
for i, row in enumerate([("Cem Karaca", "5551112233", "SP-2041"), ("Sevgi Aydın", "0532 000 11 22", "SP-2042")], 1):
    for j, v in enumerate(row): t.cell(i, j).text = v
d.add_paragraph("İade tutarı TR33 0006 1005 1978 6457 8413 26 IBAN'ına yatırılacaktır.")
d.sections[0].footer.paragraphs[0].text = "Gizlidir — Hazırlayan: Selin Aksoy"
d.save("sikayet_kaydi.docx")

# --- PowerPoint
prs = Presentation()
sl = prs.slides.add_slide(prs.slide_layouts[1])
sl.shapes.title.text = "Ekim Ayı Müşteri Şikâyetleri"
tf = sl.placeholders[1].text_frame
tf.text = "En çok şikâyet: Ahmet Yılmaz (5 kez)"
tf.add_paragraph().text = "Kritik müşteri: Ayşe Nur Demir — 0533 987 65 43"
tf.add_paragraph().text = "Araç 34 KLM 456 kaza yaptı, sürücü Mehmet Kaya"
sl.notes_slide.notes_text_frame.text = "Not: Ahmet Bey'i bizzat Selin Aksoy arayacak (selin.aksoy@firma.com.tr)."
sl2 = prs.slides.add_slide(prs.slide_layouts[5]); sl2.shapes.title.text = "İade Listesi"
tb = sl2.shapes.add_table(3, 3, Inches(0.5), Inches(1.6), Inches(9), Inches(1.5)).table
for i, h_ in enumerate(["Müşteri", "TC Kimlik", "Tutar"]): tb.cell(0, i).text = h_
for i, row in enumerate([("Burak Öztürk", "10000000146", "1.250 TL"), ("Elif Şahin", "19876543210", "430 TL")], 1):
    for j, v in enumerate(row): tb.cell(i, j).text = v
prs.save("sikayet_sunumu.pptx")

# --- PDF
pdfmetrics.registerFont(TTFont("DV", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
c = canvas.Canvas("sozlesme.pdf"); c.setFont("DV", 11)
y = 800
for satir in ["KURYE HİZMET SÖZLEŞMESİ", "", "Taraflar: Murat Çelik (TC: 10000000146) ile",
              "Paket Lojistik A.Ş. (Vergi No: 8589857288) arasında imzalanmıştır.",
              "Kuryenin adresi: Esentepe Mah. Talatpaşa Cad. No:14 Şişli/İstanbul",
              "İletişim: 0532 765 43 21 — murat.celik@example.com", "Ödeme hesabı: TR33 0006 1005 1978 6457 8413 26",
              "Araç plakası: 34 ABC 123", "", "Bu sözleşme 10.12.2026 tarihinde iki nüsha olarak düzenlenmiştir."]:
    c.drawString(60, y, satir); y -= 22
c.save()

# --- CSV (Excel'in Türkçe kaydettiği gibi: ; ayraç, cp1254)
with open("siparisler.csv", "w", encoding="cp1254", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["Sipariş", "Alıcı", "GSM", "Teslimat Adresi", "Ürün Adı"])
    w.writerow(["SP-1", "Zeynep Koç", "05329998877", "Moda Cad. No:3 Kadıköy", "Kulaklık"])
    w.writerow(["SP-2", "Gül Yıldız", "5441234567", "Gül Sk. No:5 Beşiktaş", "Gül Kurusu Çay"])
print("örnekler hazır")
