from flask import Flask, render_template, request, send_file
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
import os

app = Flask(__name__)

# ================= SAFE INDIAN NUMBER TO WORDS =================

def number_to_words(num):

    def one(n):
        return ["", "One", "Two", "Three", "Four", "Five", "Six",
                "Seven", "Eight", "Nine", "Ten", "Eleven", "Twelve",
                "Thirteen", "Fourteen", "Fifteen", "Sixteen",
                "Seventeen", "Eighteen", "Nineteen"][n]

    def ten(n):
        return ["", "", "Twenty", "Thirty", "Forty",
                "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"][n]

    def two(n):
        if n == 0:
            return ""
        elif n < 20:
            return one(n)
        else:
            return ten(n // 10) + " " + one(n % 10)

    def three(n):
        if n == 0:
            return ""
        elif n < 100:
            return two(n)
        else:
            return one(n // 100) + " Hundred " + two(n % 100)

    if num == 0:
        return "Zero"

    crore = num // 10000000
    num %= 10000000
    lakh = num // 100000
    num %= 100000
    thousand = num // 1000
    num %= 1000
    hundred = num

    result = ""
    if crore:
        result += three(crore) + " Crore "
    if lakh:
        result += three(lakh) + " Lakh "
    if thousand:
        result += three(thousand) + " Thousand "
    if hundred:
        result += three(hundred)

    return result.strip()

# ================= ROUTES =================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate_invoice():

    invoice_no = request.form['invoice_no']
    invoice_date = request.form['invoice_date']

    buyer_name = request.form['buyer_name']
    buyer_address = request.form['buyer_address']
    buyer_gstin = request.form['buyer_gstin']
    state = request.form['state']
    previous_balance = float(request.form['previous_balance'])

    descriptions = request.form.getlist('description[]')
    hsns = request.form.getlist('hsn[]')
    gsts = request.form.getlist('gst[]')
    quantities = request.form.getlist('quantity[]')
    rates = request.form.getlist('rate[]')

    static_folder = os.path.join(os.getcwd(), "static")
    if not os.path.exists(static_folder):
        os.makedirs(static_folder)

    filepath = os.path.join(static_folder, f"{invoice_no}.pdf")

    doc = SimpleDocTemplate(filepath, pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()

    # ================= HEADER =================

    logo_path = os.path.join("static", "logo.jpeg")
    logo = Image(logo_path, width=1.1*inch, height=1.1*inch) if os.path.exists(logo_path) else ""

    header_table = Table(
        [[logo, Paragraph("<b>M/S Motilal Electricals & Advance Solutions</b>", styles['Title'])]],
        colWidths=[1.5*inch, 4.5*inch]
    )

    header_table.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1, colors.black),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE')
    ]))

    elements.append(header_table)
    elements.append(Spacer(1, 8))

    elements.append(Paragraph("<para align='center'><b>TAX INVOICE</b></para>", styles['Heading2']))
    elements.append(Spacer(1, 10))

    # ================= INVOICE INFO =================

    info_table = Table([
        ["Invoice No:", invoice_no, "Date:", invoice_date],
        ["GSTIN:", "23GHKPS1452M1ZW", "State:", state]
    ], colWidths=[1.2*inch, 2*inch, 1*inch, 1.8*inch])

    info_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.7, colors.black)
    ]))

    elements.append(info_table)
    elements.append(Spacer(1, 12))

    # ================= BILL TO / CONSIGNEE =================

    bill_ship_table = Table([
        [
            Paragraph(f"<b>Buyer (Bill To)</b><br/>{buyer_name}<br/>{buyer_address}<br/>GSTIN: {buyer_gstin}", styles['Normal']),
            Paragraph(f"<b>Consignee (Ship To)</b><br/>{buyer_name}<br/>{buyer_address}<br/>GSTIN: {buyer_gstin}", styles['Normal'])
        ]
    ], colWidths=[3*inch, 3*inch])

    bill_ship_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.7, colors.black)
    ]))

    elements.append(bill_ship_table)
    elements.append(Spacer(1, 12))

    # ================= GST TABLE =================

    table_data = [
        ["Sl", "Description", "HSN", "Qty", "Rate",
         "Taxable", "CGST", "SGST", "Total"]
    ]

    grand_total = 0
    total_tax = 0

    for i in range(len(descriptions)):
        qty = float(quantities[i])
        rate = float(rates[i])
        gst_rate = float(gsts[i])

        taxable = qty * rate
        cgst = taxable * (gst_rate/2) / 100
        sgst = taxable * (gst_rate/2) / 100
        total = taxable + cgst + sgst

        grand_total += total
        total_tax += cgst + sgst

        table_data.append([
            str(i+1),
            descriptions[i],
            hsns[i],
            qty,
            rate,
            round(taxable,2),
            round(cgst,2),
            round(sgst,2),
            round(total,2)
        ])

    gst_table = Table(
        table_data,
        colWidths=[
            0.4*inch,
            1.4*inch,
            0.7*inch,
            0.5*inch,
            0.7*inch,
            0.8*inch,
            0.7*inch,
            0.7*inch,
            0.8*inch
        ]
    )

    gst_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.lightgrey),
        ('GRID', (0,0), (-1,-1), 0.6, colors.black),
        ('ALIGN', (3,1), (-1,-1), 'RIGHT')
    ]))

    elements.append(gst_table)
    elements.append(Spacer(1, 15))

    # ================= TOTAL SUMMARY =================

    current_balance = grand_total + previous_balance

    totals_table = Table([
        ["Total Tax:", round(total_tax,2)],
        ["Grand Total:", round(grand_total,2)],
        ["Previous Balance:", previous_balance],
        ["Current Balance:", round(current_balance,2)]
    ], colWidths=[4*inch, 2*inch])

    totals_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.7, colors.black),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT')
    ]))

    elements.append(totals_table)
    elements.append(Spacer(1, 12))

    # ================= AMOUNT IN WORDS =================

    words = number_to_words(int(current_balance))

    elements.append(Paragraph(
        f"<b>Amount in Words:</b> {words} Rupees Only",
        styles['Normal']
    ))
    elements.append(Spacer(1, 20))

    # ================= SIGNATURE =================

    sign_table = Table(
        [
            ["Customer Signature", "Authorised Signatory & Seal"],
            ["", ""]
        ],
        colWidths=[3*inch, 3*inch],
        rowHeights=[0.4*inch, 1.0*inch]
    )

    sign_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 1, colors.black),
        ('ALIGN', (0,0), (-1,-1), 'CENTER')
    ]))

    elements.append(sign_table)
    elements.append(Spacer(1, 15))

    # ================= DISCLAIMER =================

    elements.append(Paragraph(
        "<para align='center'><b>This is a computer-generated invoice.</b></para>",
        styles['Normal']
    ))

    doc.build(elements)

    return send_file(filepath, as_attachment=True)

if __name__ == '__main__':
    app.run()