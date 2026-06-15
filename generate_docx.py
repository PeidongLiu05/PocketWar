import re
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

doc = Document()

# Page margins
for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(3)
    section.right_margin = Cm(3)

style = doc.styles['Normal']
font = style.font
font.name = '宋体'
font.size = Pt(12)
style.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
pf = style.paragraph_format
pf.line_spacing = 1.5

def add_title(text, level=1):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    if level == 0:
        run.font.size = Pt(16)
        run.bold = True
        run.font.name = '黑体'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif level == 1:
        run.font.size = Pt(15)
        run.bold = True
        run.font.name = '黑体'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    elif level == 2:
        run.font.size = Pt(14)
        run.bold = True
        run.font.name = '黑体'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    elif level == 3:
        run.font.size = Pt(12)
        run.bold = True
        run.font.name = '黑体'
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    return p

def add_body(text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = '宋体'
    run.font.size = Pt(12)
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.first_line_indent = Pt(24)

def add_cover():
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('海南大学计算机科学与技术学院')
    run.font.size = Pt(14)
    run.bold = True
    run.font.name = '黑体'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    
    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run('《劳动教育实践4-专业劳动实践》\n项目实践报告')
    run.font.size = Pt(18)
    run.bold = True
    run.font.name = '黑体'
    run.element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
    
    doc.add_paragraph()
    doc.add_paragraph()
    
    info_items = [
        '项目名称：PocketWar — 纯策略无随机兵棋推演平台',
        '班    级：__________________',
        '姓    名：__________________',
        '学    号：__________________',
        '指导老师：__________________',
        '完成日期：__________________',
    ]
    for item in info_items:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(item)
        run.font.name = '宋体'
        run.font.size = Pt(12)
        run.element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
    
    doc.add_page_break()

add_cover()

# Read markdown content and parse
with open('project_report_full.md', 'r', encoding='utf-8') as f:
    content = f.read()

# Split into sections
lines = content.split('\n')
in_code_block = False
i = 0
while i < len(lines):
    line = lines[i]
    
    if line.startswith('```'):
        in_code_block = not in_code_block
        i += 1
        continue
    
    if in_code_block:
        i += 1
        continue
    
    # Skip table of contents placeholder
    if '（正文开始前请自动生成目录' in line or line.strip() == '## 目  录':
        i += 1
        continue
    
    # Title detection
    if line.startswith('# '):
        add_title(line[2:].strip(), level=0)
    elif line.startswith('## '):
        add_title(line[3:].strip(), level=1)
    elif line.startswith('### '):
        add_title(line[4:].strip(), level=2)
    elif line.startswith('#### '):
        add_title(line[5:].strip(), level=3)
    elif line.strip() == '---':
        pass  # skip separators
    elif line.strip() == '':
        pass  # skip empty lines
    elif line.strip().startswith('- '):
        add_body(line.strip())
    elif line.strip().startswith('| '):
        # Table row - collect all rows
        table_lines = []
        while i < len(lines) and lines[i].strip().startswith(('| ', '|--')):
            if not lines[i].strip().startswith('|--'):
                table_lines.append(lines[i].strip())
            i += 1
        # Simple table rendering
        for tl in table_lines:
            add_body(tl)
        continue
    else:
        # Regular body text - check if it's a list item or numbered
        stripped = line.strip()
        if stripped:
            add_body(stripped)
    
    i += 1

# Save
output_path = 'PocketWar_项目实践报告.docx'
doc.save(output_path)
print(f'Saved to {output_path}')
