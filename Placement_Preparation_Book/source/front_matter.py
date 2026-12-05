"""
Front Matter generator for the Placement Preparation Master Book.
Generates exactly 4 pages:
Page 1: Cover Page
Page 2: Preface & Placement Cracking Strategy
Page 3: Table of Contents (Part 1: Chapters 1 & 2)
Page 4: Table of Contents (Part 2: Chapters 3 to 8 & Assessment Blueprint)
"""
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from config import (
    PRINTABLE_WIDTH, NAVY, DEEP_NAVY, SLATE_BLUE, TEAL, AMBER,
    LIGHT_BG, ALT_BG, BOX_BORDER, DARK_TEXT, MUTED_TEXT, WHITE, SUCCESS
)
from components import (
    create_header_banner, create_callout_box, create_table_grid
)

def get_front_matter_pages(styles):
    pages = []
    
    # -------------------------------------------------------------
    # PAGE 1: COVER PAGE
    # -------------------------------------------------------------
    p1 = []
    top_bar = Table([[""]], colWidths=[PRINTABLE_WIDTH], rowHeights=[6])
    top_bar.setStyle(TableStyle([('BACKGROUND', (0, 0), (-1, -1), AMBER)]))
    p1.append(top_bar)
    p1.append(Spacer(1, 14))
    
    title_markup = "<font size='24' color='#FFFFFF'><b>IT PLACEMENT PREPARATION<br/>MASTER BOOK</b></font>"
    sub_markup = "<font size='11' color='#38BDF8'><b>THE DEFINITIVE 200-PAGE CAMPUS RECRUITMENT BLUEPRINT</b></font>"
    tagline_markup = (
        "<font size='8.5' color='#E2E8F0'>"
        "Quantitative Aptitude &bull; Logical & Analytical Reasoning &bull; Verbal English<br/>"
        "Python Programming Fundamentals &bull; 100+ Complete Coding Interview Solutions<br/>"
        "Data Structures & Core CS &bull; Company Focus: TCS, Zoho, Wipro, Accenture, HCLTech<br/>"
        "3 Full-Length Placement Mock Tests &bull; Formula & Syntax Handbooks"
        "</font>"
    )
    
    cover_table = Table([
        [Paragraph(title_markup, styles['Normal'])],
        [Spacer(1, 6)],
        [Paragraph(sub_markup, styles['Normal'])],
        [Spacer(1, 10)],
        [Paragraph(tagline_markup, styles['Normal'])]
    ], colWidths=[PRINTABLE_WIDTH])
    cover_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), NAVY),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 16),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 16),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
    ]))
    p1.append(cover_table)
    p1.append(Spacer(1, 14))
    
    comp_data = [
        ["TCS", "ZOHO", "WIPRO", "ACCENTURE", "HCLTECH"],
        ["Ninja / Digital / Prime", "Rounds 1 - 4 Technical", "Elite NTH / Turbo", "Cognitive & Tech", "Career Shaper"]
    ]
    comp_table = Table([
        [Paragraph(f"<b>{comp_data[0][i]}</b><br/><font size='7' color='{MUTED_TEXT.hexval()}'>{comp_data[1][i]}</font>", styles['Normal']) for i in range(5)]
    ], colWidths=[PRINTABLE_WIDTH / 5.0] * 5)
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_BG),
        ('BOX', (0, 0), (-1, -1), 1, BOX_BORDER),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, BOX_BORDER),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    p1.append(comp_table)
    p1.append(Spacer(1, 14))
    
    hl_data = [
        ["<b>Feature</b>", "<b>Coverage in This Master Book</b>"],
        ["Exact Page Allocation", "200 Pages structured systematically from basics to advanced interview clearance."],
        ["Quantitative Aptitude", "38 Pages covering 19 major topics, formulas, speed shortcuts, and solved examples."],
        ["Logical Reasoning", "24 Pages covering series, relations, directions, syllogisms, seating & puzzles."],
        ["Verbal Ability", "15 Pages covering grammar, error spotting, vocabulary, para jumbles & reading passages."],
        ["Python Fundamentals", "20 Pages covering core syntax, data structures, recursion, file I/O & OOP."],
        ["100+ Coding Problems", "44 Pages featuring 105 distinct problems with sample I/O, approach, code & edge cases."],
        ["Core CS & DSA", "15 Pages covering OS, DBMS, SQL, Computer Networks, and Data Structures."],
        ["Company Handbooks", "15 Pages with vetted patterns & interview questions for TCS, Zoho, Wipro, Accenture, HCL."],
        ["Full Mocks & Handbooks", "25 Pages: 3 full-length 50-Q mocks, 2 coding sets, solutions, and formula handbook."]
    ]
    p1.append(create_table_grid(hl_data[0], hl_data[1:], col_widths=[130, PRINTABLE_WIDTH - 130], styles=styles))
    p1.append(Spacer(1, 14))
    
    meta_p = Paragraph(
        "<font size='7.5' color='#64748B'><b>Campus Placement & Career Training Division &bull; Academic Year 2026-2027</b><br/>"
        "Designed for Engineering & MCA Students preparing for On-Campus and Off-Campus National Qualifier Tests.</font>",
        styles['Normal']
    )
    meta_table = Table([[meta_p]], colWidths=[PRINTABLE_WIDTH])
    meta_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('LINEABOVE', (0, 0), (-1, -1), 0.8, BOX_BORDER),
    ]))
    p1.append(meta_table)
    pages.append(p1)
    
    # -------------------------------------------------------------
    # PAGE 2: PREFACE & PLACEMENT CRACKING STRATEGY
    # -------------------------------------------------------------
    p2 = []
    p2.append(create_header_banner("Preface & Placement Cracking Blueprint", "How to Use This Book to Secure 7+ LPA Offers", "PREFACE", styles))
    p2.append(Spacer(1, 5))
    
    p2.append(create_callout_box("The Modern IT Recruitment Landscape", [
        "In modern campus drives (TCS NQT, Zoho Recruitment, Wipro Elite, Accenture Discovery, HCLTech Career Shaper), recruitment is strictly multi-tiered. "
        "Over 80% of applicants are filtered out in Round 1 (Online Aptitude & Cognitive Test). Those who survive face automated coding assessments, "
        "followed by rigorous Technical and HR interviews. This book is engineered to eliminate guesswork by providing complete, verified study material."
    ], border_color=NAVY, styles=styles))
    p2.append(Spacer(1, 5))
    
    pillars = [
        ["<b>Pillar</b>", "<b>Weight</b>", "<b>Key Strategy & Mindset</b>"],
        ["<b>1. Aptitude & Logic</b>", "Round 1 Gatekeeper", "Speed and accuracy are paramount. Learn shortcuts for arithmetic, ratio methods, and deductive logic grids."],
        ["<b>2. Coding & DSA</b>", "Round 2 Filter", "Learn pattern recognition: Two Pointers, Sliding Window, Hash Maps, Recursion. Write edge-case proof code."],
        ["<b>3. CS Fundamentals</b>", "Technical Interview", "Interviewers test OS (threads/deadlocks), DBMS (SQL joins/indexing), and Computer Networks (TCP vs UDP)."],
        ["<b>4. Professional HR</b>", "Final Offer Stage", "Deliver structured answers using the STAR method (Situation, Task, Action, Result) for behavioral questions."]
    ]
    p2.append(create_table_grid(pillars[0], pillars[1:], col_widths=[95, 80, PRINTABLE_WIDTH - 175], styles=styles))
    p2.append(Spacer(1, 5))
    
    p2.append(create_callout_box("Recommended 30-Day Preparation Timetable Overview", [
        "&bull; <b>Days 1–8 (Quantitative Aptitude):</b> Cover 2-3 topics daily from Chapter 1. Solve at least 15 questions per topic without calculators.",
        "&bull; <b>Days 9–14 (Reasoning & Verbal):</b> Master syllogisms, seating arrangements, coding-decoding, and error spotting in Chapters 2 & 3.",
        "&bull; <b>Days 15–20 (Python & Algorithms):</b> Study Chapter 4 syntax, then solve Problems 1–50 in Chapter 5.",
        "&bull; <b>Days 21–25 (Advanced Coding & CS):</b> Complete Problems 51–105 in Chapter 5. Review OS, DBMS, SQL, and Networks in Chapter 6.",
        "&bull; <b>Days 26–28 (Company Specifics):</b> Review Chapter 7 for your target companies (TCS, Zoho, Wipro, Accenture, or HCLTech).",
        "&bull; <b>Days 29–30 (Full Mock Simulation):</b> Take Mock Tests 1, 2, and 3 in Chapter 8 under strict exam time limits."
    ], border_color=TEAL, styles=styles))
    p2.append(Spacer(1, 5))
    
    p2.append(create_callout_box("Pro-Tips for Platform-Specific Online Assessments", [
        "<b>TCS iON Platform:</b> No negative marking in Ninja, but severe penalty for unattempted questions in adaptive sections. On-screen calculator is provided for Quant, but mental shortcuts save critical minutes.",
        "<b>Zoho Written / Online Test:</b> Heavy emphasis on C / Python logic tracing with no compiler, followed by handwritten code or basic IDE tests where clean logic matters more than library calls.",
        "<b>Accenture (Wheebox/Aon CoCubes):</b> Sectional cutoffs apply! You must clear both Cognitive and Technical assessments before being allowed into the Coding assessment.",
        "<b>Wipro (Superset/Aon):</b> Strict timer per section; cannot navigate back to previous sections. Coding test requires handling large inputs within 1.0 second execution limits."
    ], border_color=AMBER, styles=styles))
    pages.append(p2)
    
    # -------------------------------------------------------------
    # PAGE 3: TABLE OF CONTENTS (PART 1: CHAPTERS 1 & 2)
    # -------------------------------------------------------------
    p3 = []
    p3.append(create_header_banner("Table of Contents (Part 1)", "Chapters 1 & 2: Quantitative Aptitude & Logical Reasoning", "CONTENTS", styles))
    p3.append(Spacer(1, 5))
    
    toc1_data = [
        ["<b>Chapter / Major Section</b>", "<b>Coverage Summary</b>", "<b>Page Range</b>"],
        ["<b>CHAPTER 1: QUANTITATIVE APTITUDE</b>", "<b>19 Complete Topics & Shortcuts</b>", "<b>Pages 5 – 42</b>"],
        ["1.1 Number Systems & Divisibility", "Divisibility tests (2-19), unit digits, remainders, factors", "Pages 5 – 7"],
        ["1.2 HCF, LCM & Factorization", "Prime factorization, Euclidean GCD, bell ringing models", "Pages 8 – 9"],
        ["1.3 Percentages & Successive Changes", "Fraction-percentage table, net change, depreciation", "Pages 10 – 11"],
        ["1.4 Profit, Loss, Marked Price & Discount", "Cost price, SP, MP, successive discounts, false weights", "Pages 12 – 13"],
        ["1.5 Ratios, Proportions & Variations", "Mean/third/fourth proportions, direct/inverse variation", "Pages 14 – 15"],
        ["1.6 Averages & Weighted Averages", "Arithmetic mean, age replacements, batting averages", "Pages 16 – 17"],
        ["1.7 Simple & Compound Interest", "SI formula, CI compounding, difference formulas", "Pages 18 – 19"],
        ["1.8 Problems on Ages", "Age ratios, past-present-future linear equations", "Pages 20 – 21"],
        ["1.9 Mixtures, Alligations & Replacements", "Rule of Alligation, mean price, successive dilution", "Pages 22 – 23"],
        ["1.10 Time and Work & Efficiency", "Man-days formula, LCM efficiency, alternate work", "Pages 24 – 25"],
        ["1.11 Pipes and Cisterns", "Inlet & outlet pipes, leak problems, tank filling time", "Pages 26 – 27"],
        ["1.12 Speed, Distance & Time", "Average speed, relative speed, meeting point problems", "Pages 28 – 29"],
        ["1.13 Problems on Trains", "Crossing poles/platforms, opposite/same direction", "Pages 30 – 31"],
        ["1.14 Boats, Streams & Escalators", "Downstream & upstream velocities, escalator steps", "Pages 32 – 33"],
        ["1.15 Permutations & Combinations", "Fundamental counting, nPr, nCr, word arrangements", "Pages 34 – 35"],
        ["1.16 Probability Theory", "Cards, dice, coins, independent events, Bayes basic", "Pages 36 – 37"],
        ["1.17 Progressions & Basic Algebra", "AP, GP, infinite GP, quadratic equations & roots", "Pages 38 – 39"],
        ["1.18 Geometry & Mensuration", "2D plane figures & 3D solid volumes/surfaces", "Pages 40 – 41"],
        ["1.19 Data Interpretation (DI)", "Tables, bar graphs, pie charts, line graphs, caselets", "Page 42"],
        ["<b>CHAPTER 2: LOGICAL & REASONING</b>", "<b>12 Core Analytical Domains</b>", "<b>Pages 43 – 66</b>"],
        ["2.1 Number, Letter & Symbol Series", "Difference, geometric, Fibonacci, alphanumeric patterns", "Pages 43 – 44"],
        ["2.2 Coding-Decoding Techniques", "Letter shifting, reverse order, matrix substitution", "Pages 45 – 46"],
        ["2.3 Blood Relations", "Family trees, coded relations, pointing problems", "Pages 47 – 48"],
        ["2.4 Direction Sense & Distances", "Cardinal directions, turns, shadow, Pythagoras", "Pages 49 – 50"],
        ["2.5 Analogies & Odd-One-Out", "Semantic, numerical, alphabetical analogies", "Pages 51 – 52"],
        ["2.6 Syllogisms & Venn Logic", "All, Some, No, Possibility, Either-Or conditions", "Pages 53 – 54"],
        ["2.7 Assumptions, Arguments & Conclusions", "Critical reasoning, strong/weak arguments, actions", "Pages 55 – 57"],
        ["2.8 Seating Arrangements (Linear)", "Single/double row facing North/South", "Pages 58 – 59"],
        ["2.9 Seating Arrangements (Circular/Poly)", "Circular table facing inside/outside, polygons", "Pages 60 – 61"],
        ["2.10 Complex Puzzles & Floor Matching", "Floor puzzles, scheduling, multi-variable grids", "Pages 62 – 63"],
        ["2.11 Clocks, Calendars & Cubes", "Clock angle formula, leap years, odd days, cubes", "Pages 64 – 65"],
        ["2.12 Data Sufficiency & Deductions", "Two-statement sufficiency, redundant data elimination", "Page 66"],
    ]
    p3.append(create_table_grid(toc1_data[0], toc1_data[1:], col_widths=[145, PRINTABLE_WIDTH - 215, 70], styles=styles))
    pages.append(p3)
    
    # -------------------------------------------------------------
    # PAGE 4: TABLE OF CONTENTS (PART 2: CHAPTERS 3 - 8 & BLUEPRINT)
    # -------------------------------------------------------------
    p4 = []
    p4.append(create_header_banner("Table of Contents (Part 2)", "Chapters 3 to 8 & Assessment Blueprint", "CONTENTS", styles))
    p4.append(Spacer(1, 5))
    
    toc2_data = [
        ["<b>Chapter / Major Section</b>", "<b>Coverage Summary</b>", "<b>Page Range</b>"],
        ["<b>CHAPTER 3: VERBAL ABILITY & ENGLISH</b>", "<b>Grammar, Vocabulary & Comprehension</b>", "<b>Pages 67 – 81</b>"],
        ["3.1 Grammar Rules & Subject-Verb Agreement", "Parts of speech, 12 verb tenses, parallelism", "Pages 67 – 70"],
        ["3.2 Articles, Prepositions & Error Spotting", "Preposition collocations, high-frequency errors", "Pages 71 – 74"],
        ["3.3 Vocabulary, Idioms & Jumbles", "Top 200 words, idioms, para jumbles, cloze test", "Pages 75 – 80"],
        ["3.4 Reading Comprehension Strategies", "Passage reading techniques, tone, inference", "Page 81"],
        ["<b>CHAPTER 4: PYTHON FUNDAMENTALS</b>", "<b>Core Syntax, Data Structures & OOP</b>", "<b>Pages 82 – 101</b>"],
        ["4.1 Syntax, Types, Operators & I/O", "Variables, bitwise ops, f-strings, match-case", "Pages 82 – 87"],
        ["4.2 Loops, Functions & Scopes", "for-else, *args, **kwargs, lambda functions", "Pages 88 – 91"],
        ["4.3 Strings, Lists, Dicts & Sets", "Comprehensions, slicing, hashing complexity", "Pages 92 – 97"],
        ["4.4 Recursion, Exceptions, Files & OOP", "Call stack, try-except, classes, Big-O basics", "Pages 98 – 101"],
        ["<b>CHAPTER 5: CODING INTERVIEW PREP</b>", "<b>105 Distinct, Complete Python Solutions</b>", "<b>Pages 102 – 145</b>"],
        ["5.1 Math, Number Theory & Patterns", "Problems 1 – 25: Primes, GCD, Armstrong, Pyramids", "Pages 102 – 111"],
        ["5.2 Strings, Arrays & Sliding Window", "Problems 26 – 60: Two Sum, Kadane, Rain Water", "Pages 112 – 126"],
        ["5.3 Hashing, Stacks, Queues & Linked Lists", "Problems 61 – 85: Subarrays, Next Greater, Lists", "Pages 127 – 136"],
        ["5.4 Search, Sort, Recursion, Matrix & DP", "Problems 86 – 105: Binary Search, Knapsack, LCS", "Pages 137 – 145"],
        ["<b>CHAPTER 6: CS & DSA FUNDAMENTALS</b>", "<b>Core Technical Interview Subjects</b>", "<b>Pages 146 – 160</b>"],
        ["6.1 Data Structures & Algorithms", "Linear/Non-linear DS, BST, Heaps, Sort Complexity", "Pages 146 – 154"],
        ["6.2 Operating Systems, DBMS & Networks", "Deadlocks, Paging, ACID, SQL Joins, OSI, TCP", "Pages 155 – 160"],
        ["<b>CHAPTER 7: COMPANY-WISE GUIDES</b>", "<b>TCS, Zoho, Wipro, Accenture, HCLTech</b>", "<b>Pages 161 – 175</b>"],
        ["7.1 TCS, Zoho, Wipro, Accenture, HCLTech", "Test patterns, syllabus, coding & HR rounds", "Pages 161 – 175"],
        ["<b>CHAPTER 8: MOCK TESTS & REVISION</b>", "<b>Full Mocks, Formulas & Cheat Sheets</b>", "<b>Pages 176 – 200</b>"],
        ["8.1 Placement Mock Tests 1, 2 & 3", "150 Questions with step-by-step solutions", "Pages 176 – 194"],
        ["8.2 Coding Sets 1 & 2 + Solutions", "6 Company-standard coding problems & test cases", "Pages 188 – 194"],
        ["8.3 Formula Handbook & Python Cheatsheet", "All Quant formulas, algorithms & syntax sheet", "Pages 195 – 198"],
        ["8.4 HR Checklist & 30-Day Timetable", "STAR HR method & 30-Day placement plan", "Pages 199 – 200"],
    ]
    p4.append(create_table_grid(toc2_data[0], toc2_data[1:], col_widths=[145, PRINTABLE_WIDTH - 215, 70], styles=styles))
    p4.append(Spacer(1, 5))
    
    comp_matrix = [
        ["<b>Company</b>", "<b>Round 1: Online Test</b>", "<b>Round 2: Coding</b>", "<b>Round 3: Tech HR</b>"],
        ["<b>TCS</b>", "Foundational (Quant, Verbal, Logic) + Advanced", "1 Easy + 1 Medium (Python/Java)", "DSA, SQL, Projects, Core CS"],
        ["<b>Zoho</b>", "General Aptitude + C/Python Tracing (MCQ)", "5 Basic Coding (Loops/Pointers)", "App Design (Taxi/Railway) + HR"],
        ["<b>Wipro</b>", "Aptitude + Logical + Verbal + Written Essay", "2 Coding Problems (Aon CoCubes)", "Projects, OOP, Java/Python, HR"],
        ["<b>Accenture</b>", "Cognitive (50Q) + Technical (40Q: Cloud/Net)", "2 Coding Problems (Wheebox)", "Communication + Learning agility"],
        ["<b>HCLTech</b>", "Quant + Logical + English + Tech Domain", "1-2 Coding Problems (Array/String)", "Domain basics, OOP, Final HR"]
    ]
    p4.append(create_table_grid(comp_matrix[0], comp_matrix[1:], col_widths=[65, 165, 140, PRINTABLE_WIDTH - 370], styles=styles))
    pages.append(p4)
    
    return pages
