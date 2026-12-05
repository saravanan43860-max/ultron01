"""
Fast in-memory page-count verifier for chapters.
"""
import io
import pypdf
from reportlab.platypus import SimpleDocTemplate
from reportlab.lib.pagesizes import A4
from config import LEFT_MARGIN, RIGHT_MARGIN, TOP_MARGIN, BOTTOM_MARGIN

def verify_pages(pages, chapter_name="Chapter", start_page=1):
    """
    Renders each page to an in-memory buffer and asserts that each page produces exactly 1 PDF page.
    Returns list of overflow tuples (page_idx, actual_page_count).
    """
    overflows = []
    for i, p in enumerate(pages):
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4,
            leftMargin=LEFT_MARGIN, rightMargin=RIGHT_MARGIN,
            topMargin=TOP_MARGIN, bottomMargin=BOTTOM_MARGIN
        )
        doc.build(p)
        buf.seek(0)
        reader = pypdf.PdfReader(buf)
        cnt = len(reader.pages)
        if cnt != 1:
            overflows.append((start_page + i, cnt))
            
    print(f"[{chapter_name}] Total pages: {len(pages)}. Overflows: {len(overflows)}")
    if overflows:
        print(f"  -> Problematic pages: {overflows}")
    else:
        print(f"  -> SUCCESS! All {len(pages)} pages render to exactly 1 page each.")
    return overflows
