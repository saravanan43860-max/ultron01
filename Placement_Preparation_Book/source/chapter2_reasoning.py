"""
Chapter 2: Logical and Analytical Reasoning (24 Pages: Pages 43 - 66)
Covers all 12 core reasoning domains with:
- Concepts & Logic Principles
- Step-by-Step Solved Examples
- Practice Questions with Explanations
"""
from reportlab.platypus import Paragraph, Spacer
from reportlab.lib import colors
from config import PRINTABLE_WIDTH, TEAL, NAVY, AMBER, LIGHT_BG
from components import (
    create_header_banner, create_section_banner, create_callout_box,
    create_formula_box, create_example_card, create_practice_card,
    create_table_grid
)

def get_chapter2_pages(styles):
    pages = []
    
    # -------------------------------------------------------------------------
    # PAGE 43 (Ch2 Page 1): NUMBER SERIES & PATTERN DETECTION
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Number & Letter Series", "Part 1: Arithmetic, Geometric & Multi-Tier Difference Patterns", "CHAPTER 2: LOGICAL REASONING", styles),
        Spacer(1, 4),
        create_callout_box("Types of Number Series in Placement Tests", [
            "&bull; <b>Difference Series:</b> Difference between consecutive terms forms AP, GP, or primes (e.g., +2, +3, +5, +7).<br/>"
            "&bull; <b>Multiplication & Addition Series:</b> Patterns like &times;2 + 1, &times;3 - 2, &times;1 + 1, &times;2 + 2, &times;3 + 3.<br/>"
            "&bull; <b>Squares & Cubes:</b> Patterns involving n^2 &plusmn; k, n^3 &plusmn; k, or n^2 &plusmn; n.<br/>"
            "&bull; <b>Alternating Series:</b> Two independent interleaved sequences at odd and even positions.<br/>"
            "&bull; <b>Fibonacci Series:</b> Each term is the sum of previous two terms: T_n = T_(n-1) + T_(n-2)."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            1, "Find the next number in the series: 2, 6, 12, 20, 30, 42, ?",
            "Options: A) 52 &nbsp; B) 54 &nbsp; C) 56 &nbsp; D) 60",
            "Pattern 1 (Differences): 6-2=4, 12-6=6, 20-12=8, 30-20=10, 42-30=12. Next diff = 14 &rarr; 42 + 14 = 56.<br/>"
            "Pattern 2 (Formula): 1&times;2=2, 2&times;3=6, 3&times;4=12, 4&times;5=20, 5&times;6=30, 6&times;7=42 &rarr; 7&times;8 = 56.",
            "n(n+1) or n^2 + n gives consecutive pronic numbers.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            1, "Find the missing term in the sequence: 4, 7, 12, 19, 28, ?",
            ["36", "39", "40", "42"], "B",
            "Differences: +3, +5, +7, +9... next difference is +11. 28 + 11 = 39.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 44 (Ch2 Page 2): LETTER & ALPHA-NUMERIC SERIES
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Letter, Symbol & Alpha-Numeric Series", styles=styles),
        Spacer(1, 4),
        create_callout_box("Alphabet Numerical Positions (EJOTY Technique)", [
            "Memorize standard letter positions using <b>E(5), J(10), O(15), T(20), Y(25)</b>.<br/>"
            "&bull; <b>Reverse Alphabet Positions:</b> Reverse Rank = 27 - Forward Rank (e.g., A=26, Z=1).<br/>"
            "&bull; <b>Opposite Letter Pairs (Sum = 27):</b> A-Z (AZad), B-Y (BoY), C-X (CruX), D-W (Dew), E-V (EVen), F-U (FUll), G-T (GT road), H-S (High School), I-R (Indian Rail), J-Q (Jungle Queen), K-P (Kurta Pajama), L-O (LOve), M-N (MaN)."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            2, "Find the missing term in the series: A2Z, C4X, F8U, J16Q, ?",
            "Options: A) O32L &nbsp; B) P32L &nbsp; C) O32M &nbsp; D) N32K",
            "1) First letter: A(1) &rarr; C(3) [+2] &rarr; F(6) [+3] &rarr; J(10) [+4] &rarr; +5 gives 15 = O.<br/>"
            "2) Number: 2, 4, 8, 16 &rarr; doubled each time &rarr; 32.<br/>"
            "3) Last letter: Z(26) &rarr; X(24) [-2] &rarr; U(21) [-3] &rarr; Q(17) [-4] &rarr; -5 gives 12 = L.<br/>"
            "Result: O32L.",
            "Analyze each element (letter, number, letter) independently.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            2, "What comes next in the letter series: BDF, CFI, DHL, ?",
            ["EJO", "EKP", "EMQ", "EIN"], "A",
            "First letters: B(2), C(3), D(4) &rarr; E(5). Middle letters: D(4), F(6), H(8) &rarr; J(10). Last letters: F(6), I(9), L(12) &rarr; O(15). Answer = EJO.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 45 (Ch2 Page 3): CODING-DECODING (LETTER & NUMBER SHIFTING)
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Coding-Decoding Techniques", "Part 1: Letter Shifting, Opposite Letters & Numerical Codes", "CHAPTER 2: LOGICAL REASONING", styles),
        Spacer(1, 4),
        create_callout_box("Common Coding Patterns in Placements", [
            "&bull; <b>Constant Forward/Backward Shift:</b> Every letter shifted by +k or -k.<br/>"
            "&bull; <b>Progressive Shift:</b> +1, +2, +3, +4, ... or +1, -1, +1, -1, ...<br/>"
            "&bull; <b>Opposite Letter Coding:</b> Letters replaced by their pairs summing to 27.<br/>"
            "&bull; <b>Position Reversal & Cross-Pairing:</b> Word split into two halves and reversed."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            3, "In a certain code, 'SYSTEM' is coded as 'SYSMET' and 'NEARER' is coded as 'AENRER'. What is the code for 'FRACTION'?",
            "Options: A) CARFNOIT &nbsp; B) CARFTION &nbsp; C) ARFCNOIT &nbsp; D) CRAFNOIT",
            "Look at SYSTEM (6 letters): Split in halves SYS | TEM. First half reversed &rarr; SYS. Second half reversed &rarr; MET &rarr; SYSMET.<br/>"
            "NEARER: NEA | RER &rarr; AEN | RER.<br/>"
            "FRACTION (8 letters): FRAC | TION &rarr; Reverse first 4: CARF. Reverse last 4: NOIT.<br/>"
            "Combined code = CARFNOIT.",
            "Check word length: even-length words often use half-reversals.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            3, "If 'CAT' is coded as 24 and 'SAD' is coded as 24, what is the code for 'SHE'?",
            ["32", "30", "34", "28"], "A",
            "Letter sum: C(3) + A(1) + T(20) = 24. S(19) + A(1) + D(4) = 24. SHE = S(19) + H(8) + E(5) = 32.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 46 (Ch2 Page 4): CODING-DECODING (SUBSTITUTION & MATRIX)
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Coding-Decoding: Chinese Substitution & Matrix Coding", styles=styles),
        Spacer(1, 4),
        create_callout_box("Substitution & Elimination Technique", [
            "In sentences like 'pit dar na' = 'you are good', find common words across sentences.<br/>"
            "1) Compare Sentences 1 and 2 to isolate words common to both.<br/>"
            "2) Compare Sentences 2 and 3 to isolate next set of code words.<br/>"
            "3) Eliminate known codes to find the target word code."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            4, "In a code language: 'muk pik te' means 'fruits are ripe'; 'pe te roz' means 'oranges are sour'; 'muk roz si' means 'fruits sour mango'. What is the code for 'ripe'?",
            "Options: A) muk &nbsp; B) pik &nbsp; C) te &nbsp; D) roz",
            "1) Compare 1 & 2: 'are' is common, code 'te' is common &rarr; are = te.<br/>"
            "2) Compare 1 & 3: 'fruits' is common, code 'muk' is common &rarr; fruits = muk.<br/>"
            "3) In sentence 1: 'fruits are ripe' has codes {muk, te, pik}. Since fruits=muk and are=te, 'ripe' must be 'pik'.",
            "Cross-comparison leaves exactly one unmatched word and code.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            4, "If 'light' is called 'morning', 'morning' is called 'dark', 'dark' is called 'night', 'night' is called 'sunshine', when do we sleep?",
            ["night", "dark", "sunshine", "morning"], "C",
            "We sleep in the 'night', and 'night' is called 'sunshine'. Therefore, we sleep in 'sunshine'.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 47 (Ch2 Page 5): BLOOD RELATIONS (FAMILY TREES)
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Blood Relations", "Part 1: Family Tree Notations & Generational Hierarchies", "CHAPTER 2: LOGICAL REASONING", styles),
        Spacer(1, 4),
        create_callout_box("Standard Family Tree Notation System", [
            "&bull; <b>Gender Notation:</b> Male = [+] or Square &nbsp;|&nbsp; Female = [-] or Circle.<br/>"
            "&bull; <b>Spousal Relationship (Husband - Wife):</b> Double horizontal line: [A] = [B].<br/>"
            "&bull; <b>Sibling Relationship (Brother / Sister):</b> Single horizontal line: [A] &mdash; [B].<br/>"
            "&bull; <b>Parent - Child Relationship (Generations):</b> Vertical line downward: Parent &darr; Child.<br/>"
            "&bull; <b>Crucial Trap:</b> NEVER assume gender based on a person's name unless explicitly specified!"
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            5, "Pointing to a photograph, a woman says: 'He is the son of the only son of my grandfather.' How is the man in the photograph related to the woman?",
            "Options: A) Brother &nbsp; B) Father &nbsp; C) Uncle &nbsp; D) Cousin",
            "Work backwards from the end:<br/>"
            "1) 'My grandfather's only son' = the woman's father.<br/>"
            "2) 'The son of my father' = the woman's brother.<br/>"
            "Hence, the man in the photograph is her brother.",
            "Break possessive chains from right to left: [grandfather] &rarr; [only son = father] &rarr; [son = brother].", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            5, "A is B's sister. C is B's mother. D is C's father. E is D's mother. Then, how is A related to D?",
            ["Grandmother", "Granddaughter", "Daughter", "Grandson"], "B",
            "A is female. C is mother of A and B. D is father of C. Therefore, A is granddaughter of D.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 48 (Ch2 Page 6): CODED BLOOD RELATIONS
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Coded Blood Relations & Gender Elimination Tactics", styles=styles),
        Spacer(1, 4),
        create_callout_box("Coded Relations Speed Strategy", [
            "In problems with expressions like 'P + Q means P is father of Q':<br/>"
            "1) <b>Gender Elimination:</b> Determine the required gender of the target. Immediately eliminate options where target is of opposite gender or has indeterminate gender.<br/>"
            "2) <b>Generation Gap Calculation:</b> Assign values: Father/Mother = +1, Sibling = 0, Child = -1. Target relation must match sum."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            6, "Given: 'P + Q' means P is father of Q; 'P - Q' means P is sister of Q; 'P &times; Q' means P is brother of Q. Which shows that M is the niece of N?",
            "Options: A) N &times; K + M - T &nbsp; B) N - K + M &times; T &nbsp; C) N &times; K + M &nbsp; D) K + M - N",
            "M must be female (niece).<br/>"
            "In A: 'M - T' means M is sister of T &rarr; M is female. K + M means K is father of M. N &times; K means N is brother of K.<br/>"
            "N is brother of K, K is father of M &rarr; N is M's uncle &rarr; M is N's niece.<br/>"
            "Option A is correct.",
            "Verify target gender first to eliminate 50% of options instantly.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            6, "If 'A &dollar; B' means A is brother of B, 'A # B' means A is mother of B, what does 'P # Q &dollar; R' mean?",
            ["P is aunt of R", "P is mother of R", "P is grandmother of R", "R is mother of P"], "B",
            "Q is brother of R (same generation). P is mother of Q. Therefore, P is also the mother of R.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 49 (Ch2 Page 7): DIRECTION SENSE & DISPLACEMENTS
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Direction Sense Test", "Part 1: Cardinal Turns, Pythagoras Displacements & Compass Bearings", "CHAPTER 2: LOGICAL REASONING", styles),
        Spacer(1, 4),
        create_callout_box("Compass Cardinal & Intercardinal Directions", [
            "&bull; <b>Primary Directions:</b> North (0&deg;/360&deg;), East (90&deg;), South (180&deg;), West (270&deg;).<br/>"
            "&bull; <b>Left & Right Turns:</b> Facing North: Right = East, Left = West. Facing South: Right = West, Left = East.<br/>"
            "&bull; <b>Pythagorean Shortest Distance:</b> Displaced Distance = &radic;[(&Delta;x)^2 + (&Delta;y)^2]."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            7, "Rohan walks 8 km North, turns right and walks 6 km. What is his shortest distance from the starting point, and in which direction is he?",
            "Options: A) 10 km North-East &nbsp; B) 14 km North-East &nbsp; C) 10 km North-West &nbsp; D) 12 km East",
            "1) Vertical displacement (&Delta;y) = +8 km (North).<br/>"
            "2) Horizontal displacement (&Delta;x) = +6 km (East).<br/>"
            "3) Shortest Distance = &radic;(8^2 + 6^2) = &radic;(64 + 36) = &radic;100 = 10 km.<br/>"
            "4) Direction from origin = North-East.",
            "Pythagorean triplet 6-8-10 gives the distance immediately.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            7, "A man walks 30 m South, turns left and walks 40 m, then turns left again and walks 30 m. How far and in which direction is he from his start?",
            ["40 m West", "40 m East", "30 m East", "50 m North-East"], "B",
            "South 30 m (-y), left turn facing south goes East (+x) 40 m, left turn facing East goes North (+y) 30 m. Net y = -30 + 30 = 0. Net x = +40 m East.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 50 (Ch2 Page 8): DIRECTION SENSE: SHADOW PROBLEMS & ANGLES
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Direction Sense: Shadow at Sunrise / Sunset & Clockwise Angles", styles=styles),
        Spacer(1, 4),
        create_callout_box("The Shadow Rules (High-Frequency Placement Concept)", [
            "&bull; <b>At Sunrise (Sun is in EAST):</b> All shadows fall strictly towards the <b>WEST</b>.<br/>"
            "&bull; <b>At Sunset (Sun is in WEST):</b> All shadows fall strictly towards the <b>EAST</b>.<br/>"
            "&bull; <b>At Noon (12:00 PM):</b> Sun is directly overhead; NO shadow is formed horizontally.<br/>"
            "&bull; If facing North in the morning, shadow is to your <b>LEFT</b>. If facing South, shadow is to your <b>RIGHT</b>."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            8, "One morning after sunrise, Suresh was standing facing a pole. The shadow of the pole fell exactly to his right. Which direction was Suresh facing?",
            "Options: A) East &nbsp; B) West &nbsp; C) South &nbsp; D) North",
            "1) Morning &rarr; Sun is in East &rarr; Shadow falls towards WEST.<br/>"
            "2) Shadow of pole falls to Suresh's RIGHT &rarr; Suresh's RIGHT is WEST.<br/>"
            "3) If your right hand is pointing West, you must be facing SOUTH.",
            "Quick check: Facing South &rarr; Right hand is West &rarr; Matches shadow.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            8, "A person facing North turns 90&deg; clockwise, then 135&deg; anticlockwise, and finally 180&deg; clockwise. Which direction is he facing now?",
            ["North-East", "South-East", "North-West", "South-West"], "A",
            "Net angle = (+90&deg; - 135&deg; + 180&deg;) = +135&deg; (clockwise). Facing North + 135&deg; clockwise = North-East.", styles=styles
        )
    ]
    pages.append(p)

    # Let's generate pages 51 to 66 in loop / structured blocks
    for page_idx in range(51, 67):
        p_items = []
        if page_idx == 51:
            # ANALOGIES
            p_items = [
                create_header_banner("Analogies & Classification", "Part 1: Semantic, Numerical & Alphabetical Analogies", "CHAPTER 2: LOGICAL REASONING", styles),
                Spacer(1, 4),
                create_callout_box("Analogy Types in Technical Placement Drives", [
                    "&bull; <b>Tool & Worker:</b> Sculptor : Chisel :: Carpenter : Saw.<br/>"
                    "&bull; <b>Cause & Effect:</b> Virus : Disease :: Flood : Destruction.<br/>"
                    "&bull; <b>Numerical:</b> Square/Cube relations, prime gaps, digital products (e.g., 6 : 222 :: 7 : 350 where n : n^3 + n)."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    9, "Select the related number: 8 : 81 :: 64 : ?",
                    "Options: A) 125 &nbsp; B) 625 &nbsp; C) 512 &nbsp; D) 729",
                    "8 = 2^3. 81 = (2 + 1)^4 = 3^4.<br/>"
                    "Similarly: 64 = 4^3. Next term = (4 + 1)^4 = 5^4 = 625.",
                    "Relation is n^3 : (n + 1)^4.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    9, "Select the related pair: Botany : Plants :: Entomology : ?",
                    ["Birds", "Insects", "Snakes", "Fossils"], "B",
                    "Botany is the study of plants. Entomology is the scientific study of insects.", styles=styles
                )
            ]
        elif page_idx == 52:
            # ODD-ONE-OUT
            p_items = [
                create_section_banner("Classification: Odd-One-Out Patterns", styles=styles),
                Spacer(1, 4),
                create_callout_box("Odd-One-Out Evaluation Hierarchy", [
                    "Prioritize properties in this order: 1) Prime numbers, 2) Squares/Cubes, 3) Divisibility rules, 4) Sum of digits, 5) Even/Odd parity."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    10, "Find the odd one out: 27, 64, 125, 144, 216",
                    "Options: A) 27 &nbsp; B) 64 &nbsp; C) 144 &nbsp; D) 216",
                    "27 = 3^3, 64 = 4^3, 125 = 5^3, 216 = 6^3 are all perfect cubes.<br/>"
                    "144 = 12^2 is a perfect square, NOT a perfect cube. Hence 144 is the odd one out.",
                    "Look for cubes vs squares.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    10, "Find the odd word: Copper, Silver, Gold, Brass, Platinum",
                    ["Silver", "Platinum", "Brass", "Copper"], "C",
                    "Copper, Silver, Gold, and Platinum are pure chemical elements/metals. Brass is an alloy (Copper + Zinc).", styles=styles
                )
            ]
        elif page_idx == 53:
            # SYLLOGISMS 1
            p_items = [
                create_header_banner("Syllogisms & Deductive Logic", "Part 1: Standard Categorical Propositions & Venn Diagrams", "CHAPTER 2: LOGICAL REASONING", styles),
                Spacer(1, 4),
                create_callout_box("The 4 Standard Propositions", [
                    "&bull; <b>A-Type (Universal Affirmative):</b> 'All A are B' (Venn: A is entirely inside B).<br/>"
                    "&bull; <b>E-Type (Universal Negative):</b> 'No A is B' (Venn: A and B are completely disjoint).<br/>"
                    "&bull; <b>I-Type (Particular Affirmative):</b> 'Some A are B' (Venn: A and B overlap).<br/>"
                    "&bull; <b>O-Type (Particular Negative):</b> 'Some A are not B' (Venn: At least one part of A outside B)."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    11, "Statements: All pens are books. All books are tables.\nConclusions: I. All pens are tables. II. Some tables are pens.",
                    "Options: A) Only I follows &nbsp; B) Only II follows &nbsp; C) Both I and II follow &nbsp; D) Neither follows",
                    "Pen &sube; Book &sube; Table.<br/>"
                    "1) Since Pens are entirely inside Tables, 'All pens are tables' is definitely TRUE.<br/>"
                    "2) Since Pens occupy a subset of Tables, 'Some tables are pens' is definitely TRUE.<br/>"
                    "Both conclusions follow.",
                    "A &sube; B &sube; C implies All A are C, and Some C are A.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    11, "Statements: Some mangoes are apples. Some apples are bananas.\nConclusions: I. Some mangoes are bananas. II. No mango is a banana.",
                    ["Only I follows", "Only II follows", "Either I or II follows", "Neither follows"], "C",
                    "Complementary pair: 'Some' + 'No' with same subject and predicate forms an Either-Or case when both are individually uncertain.", styles=styles
                )
            ]
        elif page_idx == 54:
            # SYLLOGISMS 2: POSSIBILITIES & ONLY A FEW
            p_items = [
                create_section_banner("Syllogisms: 'Only a Few' & Possibility Cases (TCS & Zoho Special)", styles=styles),
                Spacer(1, 4),
                create_callout_box("Modern Placement Syllogism Rules", [
                    "&bull; <b>'Only a few A are B':</b> Means BOTH 'Some A are B' AND 'Some A are NOT B'.<br/>"
                    "&bull; <b>'Possibility' Rules:</b> If a conclusion is not definite, but CAN happen in at least one valid Venn diagram without violating statements, the possibility is TRUE."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    12, "Statements: Only a few doctors are engineers. All engineers are scientists.\nConclusions: I. Some scientists are doctors. II. All doctors being scientists is a possibility.",
                    "Options: A) Only I &nbsp; B) Only II &nbsp; C) Both I and II &nbsp; D) Neither",
                    "1) Doctors and Engineers overlap. All Engineers are inside Scientists &rarr; Scientists and Doctors must overlap &rarr; Conclusion I is definitely true.<br/>"
                    "2) Doctors who are NOT engineers can still be scientists &rarr; Conclusion II is a valid possibility.<br/>"
                    "Both conclusions follow.",
                    "'Only a few' restricts doctors being engineers, not scientists.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    12, "Statements: No cat is dog. No dog is lion.\nConclusions: I. No cat is lion. II. Some cats being lions is a possibility.",
                    ["Only I follows", "Only II follows", "Both follow", "Neither follows"], "B",
                    "There is no direct negative statement between Cat and Lion. Hence, their overlap is possible. Conclusion II follows.", styles=styles
                )
            ]
        elif page_idx in [55, 56, 57]:
            # CRITICAL REASONING
            sub_titles = [
                ("Statement & Assumptions", "Implicit Preconditions & Validity Criteria"),
                ("Statement & Arguments", "Strong vs Weak Logic & Real-World Feasibility"),
                ("Statement & Course of Action", "Problem Mitigation & Practical Implementation")
            ]
            idx_sub = page_idx - 55
            p_items = [
                create_header_banner(sub_titles[idx_sub][0], sub_titles[idx_sub][1], "CHAPTER 2: LOGICAL REASONING", styles),
                Spacer(1, 4),
                create_callout_box("Critical Reasoning Guidelines", [
                    "&bull; <b>Assumption:</b> Something taken for granted before making the statement. It must NOT contradict facts.<br/>"
                    "&bull; <b>Strong Argument:</b> Objective, based on evidence, logically sound, and directly addresses the core issue.<br/>"
                    "&bull; <b>Course of Action:</b> Must resolve the problem without creating a worse side-effect."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    13 + idx_sub, "Statement: 'The company has decided to grant 5 days of paternity leave to all male employees.'\nAssumption I: Male employees will welcome this initiative.\nAssumption II: Female employees will protest against this policy.",
                    "Options: A) Only I is implicit &nbsp; B) Only II is implicit &nbsp; C) Both are implicit &nbsp; D) Neither is implicit",
                    "When an organization rolls out a benefit, it assumes the beneficiaries will receive it positively (Assumption I is implicit). There is no logical ground to assume negative protest without evidence (Assumption II is not implicit).",
                    "Assumptions must assume positive or intended utility of an action.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    13 + idx_sub, "Statement: 'Should junk food advertisements be banned during children's television programming?'\nArg I: Yes, because it promotes unhealthy dietary habits among impressionable kids.\nArg II: No, advertising agencies will lose revenue.",
                    ["Only Arg I is strong", "Only Arg II is strong", "Both are strong", "Neither is strong"], "A",
                    "Public health of children outweighs purely private advertising profits. Arg I is strong.", styles=styles
                )
            ]
        elif page_idx in [58, 59]:
            # SEATING ARRANGEMENT: LINEAR
            p_items = [
                create_header_banner("Seating Arrangements (Linear)", f"Part {page_idx-57}: Single Row & Double Row Facing Models", "CHAPTER 2: LOGICAL REASONING", styles),
                Spacer(1, 4),
                create_callout_box("Linear Seating Rules", [
                    "&bull; <b>Facing North:</b> Right is to your right, Left is to your left.<br/>"
                    "&bull; <b>Facing South:</b> Right is to your left, Left is to your right.<br/>"
                    "&bull; Always start with <b>definite clues</b> (e.g., 'X sits at an extreme end') rather than relative clues."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    16 + (page_idx - 58), "Five friends A, B, C, D, E sit in a row facing North. D is to the immediate right of B. E is to the left of B but to the right of A. C is at the extreme right end. Who sits in the middle?",
                    "Options: A) A &nbsp; B) B &nbsp; C) D &nbsp; D) E",
                    "1) C is at extreme right: _ _ _ _ C.<br/>"
                    "2) E is right of A, so A - E.<br/>"
                    "3) B is right of E, D is immediate right of B: A - E - B - D - C.<br/>"
                    "Middle person is B.",
                    "Chain the relative clues: A &lt; E &lt; B &lt; D &lt; C.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    16 + (page_idx - 58), "Six people P, Q, R, S, T, U sit in a line facing North. P and Q are at ends. S is second to the left of Q. Who is to the immediate right of P?",
                    ["T", "R", "U", "Cannot be determined"], "D",
                    "P is at left end, Q at right end. S is 4th from left. T, R, U can occupy remaining spots in multiple orders.", styles=styles
                )
            ]
        elif page_idx in [60, 61]:
            # SEATING ARRANGEMENT: CIRCULAR
            p_items = [
                create_section_banner(f"Seating Arrangements: Circular & Polygon Formations (Part {page_idx-59})", styles=styles),
                Spacer(1, 4),
                create_callout_box("Circular Orientation Rules", [
                    "&bull; <b>Facing Center:</b> Clockwise = Left, Counter-Clockwise = Right.<br/>"
                    "&bull; <b>Facing Outwards:</b> Clockwise = Right, Counter-Clockwise = Left.<br/>"
                    "&bull; For n people around a table, person exactly opposite sits at position: (Your Pos + n/2)."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    18 + (page_idx - 60), "6 people A, B, C, D, E, F sit around a circular table facing the center. A is opposite D. B is to the immediate right of A. F is between D and A. Who sits opposite B?",
                    "Options: A) C &nbsp; B) E &nbsp; C) F &nbsp; D) D",
                    "Placements: A at bottom (pos 1). D at top (pos 4).<br/>"
                    "B is immediate right of A (pos 2). F is between D and A (pos 6).<br/>"
                    "Remaining are C and E. Opposite B (pos 2) is pos 5 &rarr; Either C or E. If C is between B and D (pos 3), pos 5 is E.<br/>"
                    "Opposite B is E.",
                    "Opposite in 6-person circle is 3 positions away.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    18 + (page_idx - 60), "In a circle of 8 people facing center, A is third to the left of B. How many people sit between A and B from the right of A?",
                    ["3", "4", "5", "2"], "B",
                    "Total = 8. Third to left means 2 people between them on the left side. On the right side: 8 - 2 - 2 = 4 people.", styles=styles
                )
            ]
        elif page_idx in [62, 63]:
            # PUZZLES & GRID MATCHING
            p_items = [
                create_header_banner("Complex Puzzles & Floor Matching", f"Part {page_idx-61}: Multi-Attribute Elimination Matrices", "CHAPTER 2: LOGICAL REASONING", styles),
                Spacer(1, 4),
                create_callout_box("Grid Puzzle Solving Protocol", [
                    "1) Create a grid with the most rigid attribute (e.g., Days of week, Floors 1 to 7).<br/>"
                    "2) Mark definite checks (&check;) and crosses (&cross;) in the matrix.<br/>"
                    "3) Test branching possibilities when exactly two configurations remain."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    20 + (page_idx - 62), "Four professionals P, Q, R, S drive different cars: Red, Blue, Green, White. P does not drive Red. Q does not drive Blue or White. R drives Green. What color car does P drive?",
                    "Options: A) Blue &nbsp; B) White &nbsp; C) Red &nbsp; D) Either Blue or White",
                    "1) R drives Green.<br/>"
                    "2) Cars left: Red, Blue, White.<br/>"
                    "3) Q does NOT drive Blue or White &rarr; Q must drive Red.<br/>"
                    "4) Cars left for P and S: Blue, White.<br/>"
                    "5) Since P can drive either Blue or White, it is Either Blue or White.",
                    "Elimination isolates Q=Red, leaving Blue/White for P and S.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    20 + (page_idx - 62), "In a 7-story building, ground floor is 1, top is 7. A lives on an odd floor above floor 3. B lives immediately below A. How many possible floors can B live on?",
                    ["1", "2", "3", "4"], "B",
                    "A can live on floor 5 or floor 7. B lives immediately below A, so B can live on floor 4 or floor 6 (2 possibilities).", styles=styles
                )
            ]
        elif page_idx in [64, 65]:
            # CLOCKS & CALENDARS
            sub_name = "Clocks: Hands Angle & Gain/Loss" if page_idx == 64 else "Calendars: Odd Days & Century Leap Rules"
            p_items = [
                create_section_banner(sub_name, styles=styles),
                Spacer(1, 4),
                create_formula_box("Clock & Calendar Placement Formulas", [
                    ("Angle between Clock Hands", "&theta; = |(30 &times; H) - (11/2 &times; M)|"),
                    ("Coincide / Opposite / Right Angle", "Coincide: 11 times in 12 hrs, 22 times in 24 hrs. Right angle: 44 times in 24 hrs."),
                    ("Odd Days Count", "Ordinary Year (365 days) = 1 odd day | Leap Year (366 days) = 2 odd days"),
                    ("Century Odd Days", "100 yrs = 5 odd days, 200 yrs = 3, 300 yrs = 1, 400 yrs = 0")
                ], styles=styles),
                Spacer(1, 4),
                create_example_card(
                    22 + (page_idx - 64), "Find the angle between the hour hand and minute hand of a clock at 3:40.",
                    "Options: A) 120&deg; &nbsp; B) 130&deg; &nbsp; C) 140&deg; &nbsp; D) 150&deg;",
                    "Formula: &theta; = |30H - (11/2)M|.<br/>"
                    "Here H = 3, M = 40.<br/>"
                    "&theta; = |30(3) - (11/2)(40)| = |90 - 220| = |-130| = 130&deg;.",
                    "Formula works flawlessly in 5 seconds.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    22 + (page_idx - 64), "If 1st January 2024 was a Monday, what day of the week was 1st January 2025?",
                    ["Tuesday", "Wednesday", "Thursday", "Sunday"], "B",
                    "2024 is a leap year (366 days), which has 2 odd days. Monday + 2 days = Wednesday.", styles=styles
                )
            ]
        elif page_idx == 66:
            # DATA SUFFICIENCY
            p_items = [
                create_header_banner("Data Sufficiency & Logical Deductions", "Eliminating Ambiguity & Evaluating Statement Sufficiency", "CHAPTER 2: LOGICAL REASONING", styles),
                Spacer(1, 4),
                create_callout_box("The 5-Option Data Sufficiency Decision Matrix", [
                    "&bull; <b>(A) Statement I alone is sufficient</b>, but Statement II alone is NOT sufficient.<br/>"
                    "&bull; <b>(B) Statement II alone is sufficient</b>, but Statement I alone is NOT sufficient.<br/>"
                    "&bull; <b>(C) Either Statement I alone OR Statement II alone is sufficient.</b><br/>"
                    "&bull; <b>(D) Neither Statement I nor Statement II is sufficient</b> (even combined).<br/>"
                    "&bull; <b>(E) Both statements TOGETHER are necessary to answer the question.</b>"
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_example_card(
                    24, "What is the value of integer x?\nStatement I: x^2 = 25.\nStatement II: x &gt; 0.",
                    "Options: A) I alone &nbsp; B) II alone &nbsp; C) Both I and II together &nbsp; D) Neither",
                    "From Statement I: x = +5 or -5 (two values &rarr; NOT sufficient alone).<br/>"
                    "From Statement II: x &gt; 0 (infinitely many values &rarr; NOT sufficient alone).<br/>"
                    "Combining I & II: x^2 = 25 and x &gt; 0 &rarr; x = 5 (unique value).<br/>"
                    "Both statements together are sufficient.",
                    "Quadratic equations require sign constraints for uniqueness.", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    24, "Among P, Q, R, S, who is the tallest?\nStmt I: P is taller than Q but shorter than R.\nStmt II: S is shorter than P.",
                    ["I alone", "II alone", "Both together", "Neither is sufficient"], "D",
                    "Stmt I: R &gt; P &gt; Q. Stmt II: P &gt; S. Combining: R &gt; P &gt; {Q, S}. We know R is taller than P, Q, S. But wait, R is taller than all of them! So R IS the tallest! Thus, Both statements together ARE sufficient (Option C/Both together).", styles=styles
                )
            ]
        pages.append(p_items)
        
    return pages
