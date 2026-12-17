from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from xml.sax.saxutils import escape
from db import query
def invoice(bid):
 b=query('SELECT * FROM bills WHERE id=?',(bid,))[0]; rows=query('SELECT * FROM lines WHERE bill_id=?',(bid,)); buf=BytesIO(); styles=getSampleStyleSheet(); money=lambda x:f'INR {x/100:,.2f}'
 story=[Paragraph('SmartDine | Demo invoice',styles['Title']),Paragraph(escape(f"Invoice {bid} | {b['created']}"),styles['Normal']),Paragraph(escape(f"Customer: {b['customer']} | {b['mode']} | Table: {b['table_no']} | {b['payment']}"),styles['Normal']),Spacer(1,18)]
 data=[['Item','Qty','Unit price','Amount']]+[[Paragraph(escape(r['name']),styles['Normal']),r['qty'],money(r['price']),money(r['qty']*r['price'])] for r in rows]+[['Subtotal','','',money(b['subtotal'])],['Discount','','',money(b['discount'])],['Tax','','',money(b['tax'])],['TOTAL','','',money(b['total'])]]
 t=Table(data,colWidths=[190,45,100,100]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#164e63')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('ALIGN',(1,0),(-1,-1),'RIGHT'),('LINEABOVE',(0,-1),(-1,-1),1,colors.grey),('BOTTOMPADDING',(0,0),(-1,-1),8)])); story += [t,Spacer(1,20),Paragraph('Demo only. Not a statutory tax invoice.',styles['Normal'])]; SimpleDocTemplate(buf).build(story); return buf.getvalue()
