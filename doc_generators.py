import os
import sys
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from fpdf import FPDF

def clean_text(text):
    """
    Cleans Unicode text to ensure compatibility with Latin-1/CP-1252.
    Replaces smart quotes, em-dashes, and special symbols.
    """
    if not isinstance(text, str):
        return ""
    
    replacements = {
        '\u2019': "'",  # Smart apostrophe
        '\u2018': "'",  # Smart open single quote
        '\u201d': '"',  # Smart double quote
        '\u201c': '"',  # Smart open double quote
        '\u2013': '-',  # En dash
        '\u2014': '-',  # Em dash
        '\u2022': '*',  # Bullet point
        '\u2026': '...', # Ellipsis
        '\u00a0': ' ',  # Non-breaking space
        '\u00ad': '-',  # Soft hyphen
        '\u200b': '',   # Zero-width space
        '\uf0e0': '',   # Envelope icon / other symbols
        '\uf095': '',   # Telephone icon
        '\uf041': '',   # Map pin icon
        '📞': '',       # Phone emoji
        '📍': '',       # Pin emoji
        '🎉': '',       # Party emoji
    }
    
    for orig, rep in replacements.items():
        text = text.replace(orig, rep)
        
    # Fallback encoding to latin-1 to drop any unencodable characters
    return text.encode('latin-1', errors='replace').decode('latin-1')

# =====================================================================
# DOCX CV GENERATOR
# =====================================================================
def generate_cv_docx(cv_data, output_path):
    doc = Document()
    
    # Page Margins: 0.75" all around (excellent for ATS and density)
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)
        
    # Set default font to Calibri
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(10.5)
    
    # 1. Candidate Name
    name_p = doc.add_paragraph()
    name_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    name_p.paragraph_format.space_after = Pt(2)
    run = name_p.add_run(clean_text(cv_data.get("name", "SYED SAQUIB")))
    run.font.size = Pt(18)
    run.font.bold = True
    
    # 2. Contact Header
    contact = cv_data.get("contact", {})
    contact_parts = [
        contact.get("email", ""),
        contact.get("phone", ""),
        contact.get("location", ""),
        contact.get("linkedin", ""),
        contact.get("github", "")
    ]
    contact_parts = [clean_text(p) for p in contact_parts if p]
    contact_p = doc.add_paragraph()
    contact_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    contact_p.paragraph_format.space_after = Pt(12)
    contact_run = contact_p.add_run("   |   ".join(contact_parts))
    contact_run.font.size = Pt(9)
    
    def add_section_heading(title):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(clean_text(title.upper()))
        run.font.size = Pt(11.5)
        run.font.bold = True
        
    # 3. Professional Summary
    add_section_heading("PROFESSIONAL SUMMARY")
    summary_p = doc.add_paragraph()
    summary_p.paragraph_format.space_after = Pt(6)
    summary_p.add_run(clean_text(cv_data.get("professional_summary", "")))
    
    # 4. Technical Skills
    add_section_heading("TECHNICAL SKILLS")
    skills = cv_data.get("technical_skills", {})
    for category, skills_list in skills.items():
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.left_indent = Inches(0.2)
        run_cat = p.add_run(clean_text(f"{category}: "))
        run_cat.bold = True
        p.add_run(clean_text(", ".join(skills_list)))
        
    # 5. Projects
    add_section_heading("PROJECTS")
    projects = cv_data.get("projects", [])
    for proj in projects:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        
        run_name = p.add_run(clean_text(proj.get("name", "")))
        run_name.bold = True
        
        if proj.get("tech_stack"):
            run_stack = p.add_run(clean_text(f" | Tech Stack: {proj.get('tech_stack')}"))
            run_stack.italic = True
            
        for bp in proj.get("bullet_points", []):
            p_bp = doc.add_paragraph(style='List Bullet')
            p_bp.paragraph_format.space_after = Pt(2)
            p_bp.paragraph_format.left_indent = Inches(0.4)
            p_bp.add_run(clean_text(bp))
            
    # 6. Education
    add_section_heading("EDUCATION")
    education = cv_data.get("education", [])
    for edu in education:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        
        run_deg = p.add_run(clean_text(edu.get("degree", "")))
        run_deg.bold = True
        
        p_inst = doc.add_paragraph()
        p_inst.paragraph_format.space_after = Pt(4)
        p_inst.paragraph_format.left_indent = Inches(0.2)
        p_inst.add_run(clean_text(f"{edu.get('institution', '')}  |  {edu.get('duration', '')}"))
        
    # 7. Certifications
    add_section_heading("CERTIFICATIONS")
    certs = cv_data.get("certifications", [])
    for cert in certs:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.left_indent = Inches(0.4)
        p.add_run(clean_text(cert))
        
    # 8. Soft Skills
    add_section_heading("SOFT SKILLS")
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.left_indent = Inches(0.2)
    p.add_run(clean_text(", ".join(cv_data.get("soft_skills", []))))
    
    # Create directory if not exists
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc.save(output_path)


# =====================================================================
# PDF CV GENERATOR (FPDF2)
# =====================================================================
class ATS_CV_PDF(FPDF):
    def __init__(self):
        super().__init__()
        self.set_margins(19.05, 19.05, 19.05) # 0.75"
        self.set_auto_page_break(auto=True, margin=19.05)
        
    def add_section_heading(self, title):
        # Prevent orphan headings at bottom
        if self.h - self.get_y() < 30:
            self.add_page()
        self.ln(4)
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(0, 0, 0)
        self.cell(0, 5, clean_text(title.upper()))
        self.ln(5)
        self.line(19.05, self.get_y(), 210 - 19.05, self.get_y())
        self.ln(2.5)

def generate_cv_pdf(cv_data, output_path):
    pdf = ATS_CV_PDF()
    pdf.add_page()
    
    # 1. Name
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 6, clean_text(cv_data.get("name", "SYED SAQUIB")), align="C")
    pdf.ln(7)
    
    # 2. Contact Header
    contact = cv_data.get("contact", {})
    contact_parts = [
        contact.get("email", ""),
        contact.get("phone", ""),
        contact.get("location", ""),
        contact.get("linkedin", ""),
        contact.get("github", "")
    ]
    contact_parts = [p for p in contact_parts if p]
    pdf.set_font("Helvetica", "", 9)
    pdf.cell(0, 5, clean_text("   |   ".join(contact_parts)), align="C")
    pdf.ln(8)
    
    # 3. Professional Summary
    pdf.add_section_heading("PROFESSIONAL SUMMARY")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, clean_text(cv_data.get("professional_summary", "")))
    
    # 4. Technical Skills
    pdf.add_section_heading("TECHNICAL SKILLS")
    skills = cv_data.get("technical_skills", {})
    for category, skills_list in skills.items():
        pdf.set_font("Helvetica", "B", 10)
        category_label = clean_text(f"{category}: ")
        label_width = pdf.get_string_width(category_label) + 2
        pdf.cell(label_width, 5, category_label)
        
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 5, clean_text(", ".join(skills_list)))
        pdf.ln(1)
        
    # 5. Projects
    pdf.add_section_heading("PROJECTS")
    projects = cv_data.get("projects", [])
    for proj in projects:
        if pdf.h - pdf.get_y() < 25:
            pdf.add_page()
            
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 5, clean_text(proj.get("name", "")))
        pdf.ln(5)
        
        if proj.get("tech_stack"):
            pdf.set_font("Helvetica", "I", 9.5)
            pdf.cell(0, 5, clean_text(f"Tech Stack: {proj.get('tech_stack')}"))
            pdf.ln(4.5)
            
        pdf.set_font("Helvetica", "", 10)
        for bp in proj.get("bullet_points", []):
            pdf.cell(5, 5, "- ")
            pdf.multi_cell(0, 5, clean_text(bp))
            pdf.ln(0.5)
        pdf.ln(2)
        
    # 6. Education
    pdf.add_section_heading("EDUCATION")
    education = cv_data.get("education", [])
    for edu in education:
        if pdf.h - pdf.get_y() < 20:
            pdf.add_page()
            
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 5, clean_text(edu.get("degree", "")))
        pdf.ln(5)
        
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 5, clean_text(f"{edu.get('institution', '')}  |  {edu.get('duration', '')}"))
        pdf.ln(5)
        
    # 7. Certifications
    pdf.add_section_heading("CERTIFICATIONS")
    pdf.set_font("Helvetica", "", 10)
    certs = cv_data.get("certifications", [])
    for cert in certs:
        pdf.cell(5, 5, "- ")
        pdf.multi_cell(0, 5, clean_text(cert))
        pdf.ln(0.5)
        
    # 8. Soft Skills
    pdf.add_section_heading("SOFT SKILLS")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, clean_text(", ".join(cv_data.get("soft_skills", []))))
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pdf.output(output_path)


# =====================================================================
# DOCX COVER LETTER GENERATOR
# =====================================================================
def generate_cl_docx(cl_data, output_path):
    doc = Document()
    
    # Margins: 0.75"
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)
        
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)
    
    # Candidate Header
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p.paragraph_format.space_after = Pt(2)
    p.add_run("SYED SAQUIB\n").bold = True
    p.add_run("Syedsaquib121@gmail.com | 6204567257\nBhopal, Madhya Pradesh - 462022")
    
    # Recipient details and Date
    p_rec = doc.add_paragraph()
    p_rec.paragraph_format.space_before = Pt(12)
    p_rec.paragraph_format.space_after = Pt(12)
    import datetime
    today = datetime.date.today().strftime("%B %d, %Y")
    
    recipient = cl_data.get("recipient_name", "Hiring Manager")
    company = cl_data.get("company", "Target Company")
    job_title = cl_data.get("job_title", "Position")
    
    p_rec.add_run(f"Date: {today}\n\nTo,\n{clean_text(recipient)}\n{clean_text(company)}")
    
    # Subject Line
    p_sub = doc.add_paragraph()
    p_sub.paragraph_format.space_after = Pt(12)
    run_sub = p_sub.add_run(f"SUBJECT: Application for {clean_text(job_title)} role")
    run_sub.bold = True
    
    # Body Paragraphs
    body_text = cl_data.get("body", "")
    paragraphs = body_text.split('\n\n')
    for para in paragraphs:
        if para.strip():
            p_para = doc.add_paragraph()
            p_para.paragraph_format.space_after = Pt(10)
            p_para.add_run(clean_text(para.strip()))
            
    # Closing
    p_close = doc.add_paragraph()
    p_close.paragraph_format.space_before = Pt(12)
    p_close.add_run("Sincerely,\n\nSyed Saquib")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc.save(output_path)


# =====================================================================
# PDF COVER LETTER GENERATOR (FPDF2)
# =====================================================================
def generate_cl_pdf(cl_data, output_path):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_margins(19.05, 19.05, 19.05) # 0.75"
    
    # Candidate Header (Right Aligned)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 5, "SYED SAQUIB", align="R")
    pdf.ln(5)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 5, "Syedsaquib121@gmail.com | 6204567257", align="R")
    pdf.ln(5)
    pdf.cell(0, 5, "Bhopal, Madhya Pradesh - 462022", align="R")
    pdf.ln(12)
    
    # Date and Recipient
    import datetime
    today = datetime.date.today().strftime("%B %d, %Y")
    
    recipient = cl_data.get("recipient_name", "Hiring Manager")
    company = cl_data.get("company", "Target Company")
    job_title = cl_data.get("job_title", "Position")
    
    pdf.cell(0, 5, f"Date: {today}")
    pdf.ln(8)
    pdf.cell(0, 5, "To,")
    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, clean_text(recipient))
    pdf.ln(5)
    pdf.cell(0, 5, clean_text(company))
    pdf.ln(10)
    
    # Subject Line
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, clean_text(f"SUBJECT: Application for {job_title} role"))
    pdf.ln(8)
    
    # Body
    pdf.set_font("Helvetica", "", 10)
    body_text = cl_data.get("body", "")
    paragraphs = body_text.split('\n\n')
    for para in paragraphs:
        if para.strip():
            pdf.multi_cell(0, 5.5, clean_text(para.strip()))
            pdf.ln(4)
            
    # Closing
    pdf.ln(6)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 5, "Sincerely,")
    pdf.ln(10)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 5, "Syed Saquib")
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    pdf.output(output_path)
