import os
from pathlib import Path
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

SAMPLES_DIR = Path(__file__).resolve().parent
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)

def generate_torquenado_pdf():
    pdf_path = SAMPLES_DIR / "TorqueNADO_W44260.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor("#0f172a"))
    subtitle_style = ParagraphStyle('SubStyle', parent=styles['Heading2'], fontSize=12, textColor=colors.HexColor("#475569"))
    body_style = ParagraphStyle('BodyStyle', parent=styles['Normal'], fontSize=10, leading=14)

    elements = [
        Paragraph("GraviPower TorqueNADO W44260 High-Torque DC Servo Motor", title_style),
        Paragraph("Document Part Number: W44260 | Manufacturer: GraviPower | Revision v2.1", subtitle_style),
        Spacer(1, 15),
        Paragraph("The GraviPower TorqueNADO W44260 is a heavy-duty planetary gear DC motor engineered for mobile robotics and heavy-payload actuators. Features dual quadrature encoders and high heat dissipation steel casing.", body_style),
        Spacer(1, 15),
        Paragraph("Key Electrical & Mechanical Specifications", styles['Heading3']),
        Spacer(1, 5)
    ]

    data = [
        ["Parameter", "Specification Value", "Unit", "Condition / Notes"],
        ["Operating Voltage", "6.0 - 12.0", "V", "Recommended operating range"],
        ["Stall Torque", "36.5", "kg·cm", "@ 12V DC, max stall current"],
        ["Rated Torque", "12.0", "kg·cm", "@ 12V DC, continuous duty"],
        ["No-Load Speed", "310", "RPM", "@ 12V DC, no load"],
        ["Stall Current", "11.5", "A", "@ 12V DC, locked rotor"],
        ["No-Load Current", "450", "mA", "@ 12V DC, free running"],
        ["Encoder Resolution", "1440", "CPR", "Quadrature Hall Effect"],
        ["Weight", "340", "g", "Excludes mounting hardware"]
    ]

    t = Table(data, colWidths=[150, 120, 80, 160])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 6),
        ('BACKGROUND', (0,1), (-1,-1), colors.HexColor('#f8fafc')),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
    ]))
    elements.append(t)
    doc.build(elements)
    print(f"Generated {pdf_path.name}")

def generate_servo_pdf():
    pdf_path = SAMPLES_DIR / "HTS-35H_Servo.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("Hi-Tec HTS-35H High-Precision Digital Servo Motor", styles['Heading1']),
        Paragraph("Document Part Number: HTS-35H | Manufacturer: Hi-Tec | Revision v1.0", styles['Heading2']),
        Spacer(1, 15),
        Paragraph("The HTS-35H is a metal-geared coreless digital servo designed for autonomous steering and high-torque robotic arms.", styles['Normal']),
        Spacer(1, 15),
        Paragraph("Technical Specifications Table", styles['Heading3']),
        Spacer(1, 5)
    ]

    data = [
        ["Specification Name", "Value", "Unit", "Operating Condition"],
        ["Operating Voltage Range", "4.8 - 7.4", "V", "DC Power Supply"],
        ["Stall Torque @ 6.0V", "14.5", "kg·cm", "@ 6.0V DC, stall"],
        ["Stall Torque @ 7.4V", "18.2", "kg·cm", "@ 7.4V DC, stall"],
        ["No Load Speed", "60", "RPM", "@ 7.4V DC"],
        ["Idle Current", "12", "mA", "@ 6.0V DC"],
        ["Stall Current", "2.8", "A", "@ 7.4V DC"],
        ["Gear Material", "Titanium-Alloy", "-", "Precision CNC Machined"],
        ["Operating Temp", "-20 to +70", "°C", "Ambient environment"]
    ]

    t = Table(data, colWidths=[150, 120, 80, 160])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0284c7')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#93c5fd')),
    ]))
    elements.append(t)
    doc.build(elements)
    print(f"Generated {pdf_path.name}")

def generate_driver_pdf():
    pdf_path = SAMPLES_DIR / "BTS7960_Driver.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("Infineon BTS7960 High Current Motor Driver Module", styles['Heading1']),
        Paragraph("Document Part Number: BTS7960 | Manufacturer: Infineon | Revision v3.2", styles['Heading2']),
        Spacer(1, 15),
        Paragraph("The BTS7960 is a fully integrated high current H-bridge for motor drive applications incorporating one p-channel high-side MOSFET and one n-channel low-side MOSFET with integrated driver IC.", styles['Normal']),
        Spacer(1, 15),
        Paragraph("Module Rating & Parameters", styles['Heading3']),
        Spacer(1, 5)
    ]

    data = [
        ["Parameter", "Min / Typ / Max", "Unit", "Condition"],
        ["Supply Voltage VCC", "6.0 - 28.0", "V", "Operating limits"],
        ["Peak Output Current", "43.0", "A", "Short term pulse"],
        ["Continuous Current", "15.0", "A", "With active heatsink"],
        ["PWM Frequency", "25", "kHz", "Maximum switching rate"],
        ["Logic Input Level", "3.3 - 5.0", "V", "Microcontroller compatible"],
        ["Quiescent Current", "7", "mA", "@ VCC = 12V, disabled"]
    ]

    t = Table(data, colWidths=[150, 120, 80, 160])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#059669')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#a7f3d0')),
    ]))
    elements.append(t)
    doc.build(elements)
    print(f"Generated {pdf_path.name}")

if __name__ == "__main__":
    generate_torquenado_pdf()
    generate_servo_pdf()
    generate_driver_pdf()
