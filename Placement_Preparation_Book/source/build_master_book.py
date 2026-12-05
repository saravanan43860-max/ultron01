"""
Master PDF Generator for 200-Page IT Placement Preparation Master Book.
Compiles all 8 chapters and front matter into a single publication-grade PDF.
"""
import os
import sys
import time
import pypdf
from reportlab.platypus import SimpleDocTemplate, PageBreak
from reportlab.lib.pagesizes import A4

# Add source directory to path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from config import (
    LEFT_MARGIN, RIGHT_MARGIN, TOP_MARGIN, BOTTOM_MARGIN,
    PAGE_WIDTH, PAGE_HEIGHT, build_styles, MasterNumberedCanvas,
    PAGE_RANGES, CHAPTER_TITLES
)
from front_matter import get_front_matter_pages
from chapter1_quant import get_chapter1_pages
from chapter2_reasoning import get_chapter2_pages
from chapter3_verbal import get_chapter3_pages
from chapter4_python import get_chapter4_pages
from chapter5_coding import get_chapter5_pages
from chapter6_cs_fundamentals import get_chapter6_pages
from chapter7_companies import get_chapter7_pages
from chapter8_mock_tests import get_chapter8_pages

def build_pdf(output_pdf_path=None):
    start_time = time.time()
    if output_pdf_path is None:
        output_pdf_path = os.path.join(os.path.dirname(BASE_DIR), "IT_Placement_Aptitude_Coding_Masterbook.pdf")
        
    print("=" * 70)
    print("BUILDING 200-PAGE IT PLACEMENT PREPARATION MASTER BOOK")
    print("=" * 70)
    print(f"Target Output Path: {output_pdf_path}")
    
    styles = build_styles()
    
    # 1. Gather all pages from each module
    print("\n[1/4] Loading chapter page flows...")
    modules = [
        ("Front Matter & TOC", get_front_matter_pages, 4),
        ("Chapter 1: Quantitative Aptitude", get_chapter1_pages, 38),
        ("Chapter 2: Logical & Analytical Reasoning", get_chapter2_pages, 24),
        ("Chapter 3: Verbal Ability & English", get_chapter3_pages, 15),
        ("Chapter 4: Python Programming Fundamentals", get_chapter4_pages, 20),
        ("Chapter 5: Coding Interview & Assessment Prep", get_chapter5_pages, 44),
        ("Chapter 6: Data Structures, Algorithms & CS Fundamentals", get_chapter6_pages, 15),
        ("Chapter 7: Company-Wise Placement Preparation", get_chapter7_pages, 15),
        ("Chapter 8: Mock Tests & Final Revision Handbook", get_chapter8_pages, 25),
    ]
    
    all_pages = []
    total_planned = 0
    for name, func, expected_cnt in modules:
        mod_pages = func(styles)
        cnt = len(mod_pages)
        status = "OK" if cnt == expected_cnt else f"MISMATCH! (Got {cnt})"
        print(f"  - {name:<55}: {cnt:2d} pages [{status}]")
        assert cnt == expected_cnt, f"Expected {expected_cnt} pages for {name}, got {cnt}"
        all_pages.extend(mod_pages)
        total_planned += cnt
        
    print(f"\nTotal planned pages across all modules: {total_planned} (Target: Exactly 200)")
    assert total_planned == 200, f"Total planned pages is {total_planned}, must be exactly 200!"
    
    # 2. Assemble Master Document Story with explicit PageBreaks
    print("\n[2/4] Assembling unified Flowable story...")
    master_story = []
    for i, p_flowables in enumerate(all_pages):
        master_story.extend(p_flowables)
        if i < len(all_pages) - 1:
            master_story.append(PageBreak())
            
    # 3. Build Document using ReportLab SimpleDocTemplate + MasterNumberedCanvas
    print("\n[3/4] Compiling PDF via ReportLab MasterNumberedCanvas (Two-Pass Layout)...")
    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=A4,
        leftMargin=LEFT_MARGIN,
        rightMargin=RIGHT_MARGIN,
        topMargin=TOP_MARGIN,
        bottomMargin=BOTTOM_MARGIN
    )
    
    doc.build(master_story, canvasmaker=MasterNumberedCanvas)
    
    # 4. Programmatic Verification of Generated PDF
    print("\n[4/4] Performing Programmatic Quality Assurance on Final PDF...")
    reader = pypdf.PdfReader(output_pdf_path)
    actual_page_count = len(reader.pages)
    file_size_mb = os.path.getsize(output_pdf_path) / (1024 * 1024)
    elapsed = time.time() - start_time
    
    print(f"  - Actual PDF Page Count: {actual_page_count} Pages")
    print(f"  - Final File Size      : {file_size_mb:.2f} MB")
    print(f"  - Generation Time      : {elapsed:.2f} seconds")
    
    # Verify dimensions of every page
    for i, page in enumerate(reader.pages):
        w = float(page.mediabox.width)
        h = float(page.mediabox.height)
        assert abs(w - PAGE_WIDTH) < 1.0 and abs(h - PAGE_HEIGHT) < 1.0, f"Page {i+1} has invalid dimensions: ({w}, {h})"
        
    if actual_page_count == 200:
        print("\n" + "=" * 70)
        print("VERIFICATION SUCCESSFUL: EXACTLY 200 PAGES GENERATED AND VALIDATED!")
        print("=" * 70)
    else:
        raise AssertionError(f"Quality Control Failure: Expected exactly 200 pages, got {actual_page_count} pages!")
        
    return output_pdf_path, actual_page_count

if __name__ == "__main__":
    build_pdf()
