"""
Reusable visual components and flowables for the Placement Preparation Master Book.
"""
from reportlab.platypus import (
    Paragraph, Table, TableStyle, Spacer, KeepTogether, ListFlowable, ListItem
)
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from config import (
    PRINTABLE_WIDTH, NAVY, DEEP_NAVY, SLATE_BLUE, TEAL, AMBER,
    LIGHT_BG, ALT_BG, BOX_BORDER, CARD_BORDER, DARK_TEXT,
    MUTED_TEXT, SUCCESS, DANGER, WHITE
)

def create_header_banner(title, subtitle, chapter_badge="", styles=None):
    """Creates a full-width stylish chapter/section banner with badge and subtitle."""
    title_p = Paragraph(f"<b>{chapter_badge.upper()}</b> &nbsp;|&nbsp; {title.upper()}", styles['ChapterHeader'])
    sub_p = Paragraph(subtitle, styles['ChapterSubHeader'])
    
    t = Table([[title_p], [sub_p]], colWidths=[PRINTABLE_WIDTH])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), NAVY),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]))
    return t

def create_section_banner(title, styles=None, bg_color=TEAL):
    """Creates a clean sub-section banner."""
    p = Paragraph(f"<b>{title.upper()}</b>", styles['ChapterHeader'])
    t = Table([[p]], colWidths=[PRINTABLE_WIDTH])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), bg_color),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    return t

def create_callout_box(title, paragraphs, border_color=TEAL, bg_color=LIGHT_BG, width=PRINTABLE_WIDTH, styles=None):
    """Draws a bordered container with a title and list of paragraphs."""
    flowables = []
    if title:
        header_p = Paragraph(f"<b>{title}</b>", styles['CardHeader'])
        flowables.append(header_p)
    
    for item in paragraphs:
        if isinstance(item, str):
            flowables.append(Paragraph(item, styles['CardBody']))
        else:
            flowables.append(item)
            
    t = Table([[flowables]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), bg_color),
        ('BOX', (0, 0), (-1, -1), 0.8, border_color),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    return t

def create_formula_box(title, formulas, width=PRINTABLE_WIDTH, styles=None):
    """Draws a high-impact formula callout box with amber/teal accents."""
    items = []
    if title:
        items.append(Paragraph(f"<b>KEY FORMULAS & SHORTCUTS: {title.upper()}</b>", styles['CardHeader']))
    for f in formulas:
        items.append(Paragraph(f"&bull; <b>{f[0]}:</b> {f[1]}", styles['FormulaText']))
    
    t = Table([[items]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#FEFCE8')), # soft amber/yellow
        ('BOX', (0, 0), (-1, -1), 0.8, AMBER),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    return t

def create_example_card(q_num, problem, options_or_details, solution, shortcut=None, width=PRINTABLE_WIDTH, styles=None):
    """Draws a solved example card with problem, solution, and placement shortcut."""
    content = []
    title_text = f"<b>Example {q_num}:</b> {problem}"
    content.append(Paragraph(title_text, styles['CardHeader']))
    
    if options_or_details:
        content.append(Paragraph(f"<b>Options / Given:</b> {options_or_details}", styles['CardBody']))
        
    content.append(Paragraph(f"<b>Step-by-Step Solution:</b> {solution}", styles['CardBody']))
    
    if shortcut:
        content.append(Paragraph(f"<font color='{AMBER.hexval()}'><b>Placement Shortcut / Speed Trick:</b></font> {shortcut}", styles['CardBody']))
        
    t = Table([[content]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_BG),
        ('BOX', (0, 0), (-1, -1), 0.6, BOX_BORDER),
        ('LINEBEFORE', (0, 0), (0, -1), 2.5, SLATE_BLUE),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    return t

def create_practice_card(q_num, question, options_list, answer, explanation, width=PRINTABLE_WIDTH, styles=None):
    """Draws a practice question card with inline explanation."""
    content = []
    content.append(Paragraph(f"<b>Q{q_num}.</b> {question}", styles['CardHeader']))
    opts_text = " &nbsp;&nbsp; ".join([f"<b>({chr(65+i)})</b> {opt}" for i, opt in enumerate(options_list)])
    content.append(Paragraph(opts_text, styles['CardBody']))
    ans_text = f"<font color='{SUCCESS.hexval()}'><b>Answer: ({answer})</b></font> &nbsp;|&nbsp; <b>Explanation:</b> {explanation}"
    content.append(Paragraph(ans_text, styles['CardBody']))
    
    t = Table([[content]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#FFFFFF')),
        ('BOX', (0, 0), (-1, -1), 0.5, BOX_BORDER),
        ('LINEBEFORE', (0, 0), (0, -1), 2.0, TEAL),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    return t

def create_table_grid(header_row, data_rows, col_widths=None, header_bg=NAVY, styles=None, width=PRINTABLE_WIDTH):
    """Draws a clean, styled table."""
    if not col_widths:
        n = len(header_row)
        col_widths = [width / n] * n
        
    formatted_data = []
    h_row = [Paragraph(f"<b>{cell}</b>", styles['ChapterSubHeader']) for cell in header_row]
    formatted_data.append(h_row)
    
    for row in data_rows:
        r = [Paragraph(str(cell), styles['CardBody']) for cell in row]
        formatted_data.append(r)
        
    t = Table(formatted_data, colWidths=col_widths)
    ts = [
        ('BACKGROUND', (0, 0), (-1, 0), header_bg),
        ('BOX', (0, 0), (-1, -1), 0.5, BOX_BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.4, BOX_BORDER),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
    ]
    # alternating rows
    for i in range(1, len(formatted_data)):
        if i % 2 == 0:
            ts.append(('BACKGROUND', (0, i), (-1, i), ALT_BG))
    t.setStyle(TableStyle(ts))
    return t

def create_code_block(code_str, language="Python", styles=None, width=PRINTABLE_WIDTH):
    """Draws an IDE-style code box."""
    code_lines = code_str.strip().split("\n")
    # escape XML characters for reportlab
    escaped_lines = []
    for line in code_lines:
        line_esc = line.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace(' ', '&nbsp;')
        escaped_lines.append(line_esc)
        
    code_flowables = [Paragraph("<br/>".join(escaped_lines), styles['CodeSnippet'])]
    
    t = Table([[code_flowables]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), ALT_BG),
        ('BOX', (0, 0), (-1, -1), 0.6, colors.HexColor('#94A3B8')),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    return t

def create_coding_problem_card(
    prob_num, title, difficulty, company_tags, statement, 
    sample_io, approach_text, code_str, complexity_str, 
    edge_cases_str, styles=None, width=PRINTABLE_WIDTH
):
    """
    Renders a complete, structured coding problem card with all required sections:
    1. Problem Statement
    2. Sample Input / Expected Output
    3. Approach / Intuition
    4. Complete Runnable Python Solution
    5. Time and Space Complexity
    6. Edge Cases
    """
    flowables = []
    
    # Header line: Number, Title, Difficulty, Tags
    diff_color = SUCCESS.hexval() if difficulty.lower() == 'easy' else (AMBER.hexval() if difficulty.lower() == 'medium' else DANGER.hexval())
    header_html = (
        f"<b>Problem {prob_num}: {title}</b> &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<font color='{diff_color}'><b>[{difficulty.upper()}]</b></font> &nbsp;&nbsp;|&nbsp;&nbsp; "
        f"<font color='{MUTED_TEXT.hexval()}'>Asked in: <b>{company_tags}</b></font>"
    )
    flowables.append(Paragraph(header_html, styles['CardHeader']))
    
    # Problem Statement
    flowables.append(Paragraph(f"<b>Statement:</b> {statement}", styles['CardBody']))
    
    # Sample I/O
    flowables.append(Paragraph(f"<b>Sample I/O:</b> {sample_io}", styles['CardBody']))
    
    # Approach
    flowables.append(Paragraph(f"<b>Approach:</b> {approach_text}", styles['CardBody']))
    
    # Python Solution Box
    flowables.append(create_code_block(code_str, language="Python", styles=styles, width=width-12))
    
    # Complexity & Edge Cases
    footer_text = f"<b>Complexity:</b> {complexity_str} &nbsp;|&nbsp; <b>Key Edge Cases:</b> {edge_cases_str}"
    flowables.append(Paragraph(footer_text, styles['CardBody']))
    
    t = Table([[flowables]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_BG),
        ('BOX', (0, 0), (-1, -1), 0.6, BOX_BORDER),
        ('LINEBEFORE', (0, 0), (0, -1), 2.5, NAVY),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ]))
    return t
