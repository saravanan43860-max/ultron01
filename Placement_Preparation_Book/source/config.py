"""
Configuration and styling for 200-Page IT Placement Preparation Master Book.
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfgen import canvas

# Page Geometry
PAGE_WIDTH, PAGE_HEIGHT = A4  # 595.27 x 841.89 pt
LEFT_MARGIN = 36.0
RIGHT_MARGIN = 36.0
TOP_MARGIN = 40.0
BOTTOM_MARGIN = 40.0
PRINTABLE_WIDTH = PAGE_WIDTH - LEFT_MARGIN - RIGHT_MARGIN  # 523.27 pt
PRINTABLE_HEIGHT = PAGE_HEIGHT - TOP_MARGIN - BOTTOM_MARGIN  # 761.89 pt

# Color Palette
NAVY = colors.HexColor('#1E3A8A')       # Primary Brand
DEEP_NAVY = colors.HexColor('#0F172A')  # Dark Slate
SLATE_BLUE = colors.HexColor('#3B82F6') # Secondary Blue
TEAL = colors.HexColor('#0D9488')       # Accent Teal
AMBER = colors.HexColor('#D97706')      # Formula / Shortcut Highlight
DARK_TEXT = colors.HexColor('#1F2937')  # Body Charcoal
MUTED_TEXT = colors.HexColor('#64748B') # Subtle Slate
LIGHT_BG = colors.HexColor('#F8FAFC')   # Card Background
ALT_BG = colors.HexColor('#F1F5F9')     # Code Background
BOX_BORDER = colors.HexColor('#CBD5E1') # Subtle Border
CARD_BORDER = colors.HexColor('#94A3B8')# Card Border
SUCCESS = colors.HexColor('#15803D')    # Correct / Optimal
DANGER = colors.HexColor('#B91C1C')     # Trap / Pitfall
WHITE = colors.HexColor('#FFFFFF')

# Page Range Constants (Total: Exactly 200 Pages)
PAGE_RANGES = {
    'FRONT_MATTER': (1, 4),      # 4 pages
    'CHAPTER_1': (5, 42),        # 38 pages: Quantitative Aptitude
    'CHAPTER_2': (43, 66),       # 24 pages: Logical & Analytical Reasoning
    'CHAPTER_3': (67, 81),       # 15 pages: Verbal Ability & English
    'CHAPTER_4': (82, 101),      # 20 pages: Python Programming Fundamentals
    'CHAPTER_5': (102, 145),     # 44 pages: Coding Interview & Assessment Prep
    'CHAPTER_6': (146, 160),     # 15 pages: Data Structures, Algorithms & CS Fundamentals
    'CHAPTER_7': (161, 175),     # 15 pages: Company-Wise Placement Preparation
    'CHAPTER_8': (176, 200),     # 25 pages: Mock Tests & Final Revision Handbook
}

CHAPTER_TITLES = {
    (1, 4): "FRONT MATTER & TABLE OF CONTENTS",
    (5, 42): "CHAPTER 1: QUANTITATIVE APTITUDE",
    (43, 66): "CHAPTER 2: LOGICAL & ANALYTICAL REASONING",
    (67, 81): "CHAPTER 3: VERBAL ABILITY & ENGLISH",
    (82, 101): "CHAPTER 4: PYTHON PROGRAMMING FUNDAMENTALS",
    (102, 145): "CHAPTER 5: CODING INTERVIEW & ASSESSMENT PREPARATION",
    (146, 160): "CHAPTER 6: DATA STRUCTURES, ALGORITHMS & CS FUNDAMENTALS",
    (161, 175): "CHAPTER 7: COMPANY-WISE PLACEMENT PREPARATION",
    (176, 200): "CHAPTER 8: MOCK TESTS & FINAL REVISION HANDBOOK",
}

def get_chapter_title_for_page(page_num):
    for (start, end), title in CHAPTER_TITLES.items():
        if start <= page_num <= end:
            return title
    return "IT PLACEMENT PREPARATION MASTER BOOK"

def build_styles():
    styles = getSampleStyleSheet()
    
    # Custom / Modified Styles
    styles.add(ParagraphStyle(
        'CoverTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=30,
        textColor=NAVY,
        alignment=1, # Center
        spaceAfter=10
    ))
    
    styles.add(ParagraphStyle(
        'CoverSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=TEAL,
        alignment=1,
        spaceAfter=20
    ))
    
    styles.add(ParagraphStyle(
        'ChapterHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=17,
        textColor=WHITE,
        alignment=0,
    ))
    
    styles.add(ParagraphStyle(
        'ChapterSubHeader',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=WHITE,
        alignment=0,
    ))
    
    styles.add(ParagraphStyle(
        'SectionHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=14,
        textColor=NAVY,
        spaceBefore=4,
        spaceAfter=3,
        keepWithNext=True
    ))
    
    styles.add(ParagraphStyle(
        'TopicHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9.5,
        leading=12,
        textColor=TEAL,
        spaceBefore=3,
        spaceAfter=2,
        keepWithNext=True
    ))
    
    styles['Normal'].fontName = 'Helvetica'
    styles['Normal'].fontSize = 8.5
    styles['Normal'].leading = 11
    styles['Normal'].textColor = DARK_TEXT
    
    styles.add(ParagraphStyle(
        'BookBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11,
        textColor=DARK_TEXT,
        spaceAfter=2
    ))
    
    styles.add(ParagraphStyle(
        'BookBodyBold',
        parent=styles['BookBody'],
        fontName='Helvetica-Bold',
    ))

    styles.add(ParagraphStyle(
        'BulletItem',
        parent=styles['BookBody'],
        leftIndent=10,
        firstLineIndent=-10,
        spaceAfter=1.5
    ))
    
    styles.add(ParagraphStyle(
        'FormulaText',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.2,
        leading=10.5,
        textColor=DEEP_NAVY
    ))

    styles.add(ParagraphStyle(
        'CodeSnippet',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=7.2,
        leading=8.8,
        textColor=DEEP_NAVY
    ))
    
    styles.add(ParagraphStyle(
        'CodeSnippetBold',
        parent=styles['CodeSnippet'],
        fontName='Courier-Bold',
    ))

    styles.add(ParagraphStyle(
        'TOCItem',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=DARK_TEXT
    ))

    styles.add(ParagraphStyle(
        'TOCItemBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=12,
        textColor=NAVY
    ))
    
    styles.add(ParagraphStyle(
        'CardHeader',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11,
        textColor=NAVY
    ))

    styles.add(ParagraphStyle(
        'CardBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.0,
        leading=10.2,
        textColor=DARK_TEXT
    ))

    return styles

class MasterNumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas that renders running headers and footers with total page count.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, total_pages):
        page_num = self._pageNumber
        if page_num == 1:
            return  # Skip cover page
        
        self.saveState()
        self.setFont('Helvetica-Bold', 7.5)
        self.setFillColor(colors.HexColor('#64748B'))
        
        # Header text
        chapter_title = get_chapter_title_for_page(page_num)
        self.drawString(LEFT_MARGIN, PAGE_HEIGHT - 28, "IT PLACEMENT PREPARATION MASTER BOOK")
        self.drawRightString(PAGE_WIDTH - RIGHT_MARGIN, PAGE_HEIGHT - 28, chapter_title)
        
        # Header line
        self.setStrokeColor(BOX_BORDER)
        self.setLineWidth(0.6)
        self.line(LEFT_MARGIN, PAGE_HEIGHT - 32, PAGE_WIDTH - RIGHT_MARGIN, PAGE_HEIGHT - 32)
        
        # Footer line
        self.line(LEFT_MARGIN, 34, PAGE_WIDTH - RIGHT_MARGIN, 34)
        
        # Footer text
        self.setFont('Helvetica', 7.5)
        self.drawString(LEFT_MARGIN, 24, "TCS | Zoho | Wipro | Accenture | HCLTech — Placement Training Workbook")
        page_str = f"Page {page_num} of {total_pages}"
        self.setFont('Helvetica-Bold', 7.5)
        self.drawRightString(PAGE_WIDTH - RIGHT_MARGIN, 24, page_str)
        
        self.restoreState()
