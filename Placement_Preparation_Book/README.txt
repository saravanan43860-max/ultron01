================================================================================
IT PLACEMENT PREPARATION MASTER BOOK (2026 EDITION)
A Complete 200-Page Study System for College Placements & National Qualifier Tests
================================================================================

Target Companies: TCS | Zoho | Wipro | Accenture | HCLTech

DELIVERABLE DIRECTORY CONTENTS:
--------------------------------------------------------------------------------
1. "IT_Placement_Aptitude_Coding_Masterbook.pdf"
   - The final, complete, publication-grade 200-page PDF study book.
   - Programmatically validated to contain EXACTLY 200 pages on standard A4 size.
   - Designed with consistent two-pass running headers, running footers ("Page X of 200"),
     chapter banners, styled tables, formula callouts, and clean Python code snippets.

2. "source/"
   - config.py                  : Master styling palette, dimensions, and MasterNumberedCanvas.
   - components.py              : Reusable UI widgets (banners, callout boxes, code blocks, problem cards).
   - verifier.py                : In-memory page-by-page QA verification script using PyPDF.
   - front_matter.py            : Pages 1 to 4 (Cover, Preface, Table of Contents Part 1 & 2).
   - chapter1_quant.py          : Pages 5 to 42 (Quantitative Aptitude - 38 Pages).
   - chapter2_reasoning.py      : Pages 43 to 66 (Logical & Analytical Reasoning - 24 Pages).
   - chapter3_verbal.py         : Pages 67 to 81 (Verbal Ability & English - 15 Pages).
   - chapter4_python.py         : Pages 82 to 101 (Python Programming Fundamentals - 20 Pages).
   - chapter5_coding.py         : Pages 102 to 145 (Coding Interview & Assessment Prep - 44 Pages, 105 distinct problems).
   - chapter6_cs_fundamentals.py: Pages 146 to 160 (Data Structures, Algorithms & CS Fundamentals - 15 Pages).
   - chapter7_companies.py      : Pages 161 to 175 (Company Guides: TCS, Zoho, Wipro, Accenture, HCLTech - 15 Pages).
   - chapter8_mock_tests.py     : Pages 176 to 200 (Mock Tests, Coding Sets, Formula Handbook, 30-Day Plan - 25 Pages).
   - build_master_book.py       : Master compilation script that generates and verifies the PDF.

3. "answer_keys/"
   - mock_test_answer_keys.txt  : Full answer keys and detailed mathematical step-by-step solutions
                                  for Mock Tests 1, 2, 3 and Coding Assessment Sets.

4. "README.txt"
   - This documentation file.

================================================================================
EXACT PAGE BREAKDOWN (TOTAL: EXACTLY 200 PAGES)
================================================================================
- Front Matter (Cover, Preface, Table of Contents)       :   4 Pages (Pages 1 - 4)
- Chapter 1: Quantitative Aptitude (19 major topics)     :  38 Pages (Pages 5 - 42)
- Chapter 2: Logical & Analytical Reasoning (12 topics)  :  24 Pages (Pages 43 - 66)
- Chapter 3: Verbal Ability & English (Grammar/Vocab/RC) :  15 Pages (Pages 67 - 81)
- Chapter 4: Python Programming Fundamentals             :  20 Pages (Pages 82 - 101)
- Chapter 5: Coding Interview Preparation (105 Problems) :  44 Pages (Pages 102 - 145)
- Chapter 6: Data Structures, Algorithms & CS Core       :  15 Pages (Pages 146 - 160)
- Chapter 7: Company-Wise Placement Playbooks            :  15 Pages (Pages 161 - 175)
- Chapter 8: Full-Length Mocks & Final Revision Handbook :  25 Pages (Pages 176 - 200)
--------------------------------------------------------------------------------
TOTAL                                                    : 200 PAGES (EXACT)
================================================================================

HOW TO REGENERATE THE MASTER PDF:
--------------------------------------------------------------------------------
Requirements:
- Python 3.10 or higher
- reportlab >= 4.0
- pypdf >= 4.0

Installation of Dependencies:
    pip install reportlab pypdf

Command to Recompile:
    python Placement_Preparation_Book/source/build_master_book.py

The build script will execute quality assurance tests, verify that every module
produces its calibrated page quota, compile the document using two-pass layout,
and print a validation report confirming the 200-page count.
