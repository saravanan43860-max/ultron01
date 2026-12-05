"""
Chapter 7: Company-Wise Placement Preparation (15 Pages: Pages 161 - 175)
Provides individual 3-page preparation playbooks for 5 major IT recruiters:
1. TCS (Tata Consultancy Services - NQT Ninja, Digital, Prime) [Pages 161 - 163]
2. Zoho Corporation [Pages 164 - 166]
3. Wipro Technologies [Pages 167 - 169]
4. Accenture [Pages 170 - 172]
5. HCLTech [Pages 173 - 175]
"""
from reportlab.platypus import Paragraph, Spacer
from reportlab.lib import colors
from config import PRINTABLE_WIDTH, TEAL, NAVY, AMBER, LIGHT_BG
from components import (
    create_header_banner, create_section_banner, create_callout_box,
    create_table_grid, create_example_card, create_practice_card
)

def get_chapter7_pages(styles):
    pages = []
    
    # =========================================================================
    # TCS (PAGES 161 - 163)
    # =========================================================================
    # Page 161: TCS Pattern & Aptitude Breakdown
    p = [
        create_header_banner("TCS Placement Preparation Playbook", "Part 1: TCS NQT (Ninja, Digital & Prime) Pattern & Syllabus", "CHAPTER 7: COMPANY GUIDES", styles),
        Spacer(1, 4),
        create_callout_box("TCS Recruitment Hierarchy: Ninja vs Digital vs Prime", [
            "TCS recruits freshers into three distinct salary packages via the National Qualifier Test (NQT):<br/>"
            "&bull; <b>Ninja (3.36 - 3.6 LPA):</b> Foundation section clearance + basic coding (1 easy problem).<br/>"
            "&bull; <b>Digital (7.0 - 7.5 LPA):</b> High percentile in Advanced Cognitive + 2 full coding problems (Arrays, DP, Strings).<br/>"
            "&bull; <b>Prime (9.0 - 11.5 LPA):</b> Top 1-2% scorers; clearing complex algorithms (Graphs, DP, Trees) + advanced technical interview."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_table_grid(
            ["NQT Section", "Questions", "Duration", "Difficulty", "Cutoff Strategy"],
            [
                ["Numerical Ability (Quant)", "20 Questions", "25 Minutes", "Moderate", "Aim for 14+ correct (No negative marking)"],
                ["Reasoning Ability (Logic)", "20 Questions", "25 Minutes", "Moderate", "Aim for 15+ correct (Series, Syllogisms)"],
                ["Verbal Ability (English)", "25 Questions", "25 Minutes", "Easy-Mod", "Aim for 18+ correct (Grammar, Vocab)"],
                ["Advanced Quant & Logic", "15 Questions", "25 Minutes", "Hard (Digital)", "P&C, Probability, Advanced Puzzles"],
                ["Hands-on Coding", "2 Problems", "90 Minutes", "Easy + Medium", "Must pass ALL public and hidden test cases"]
            ],
            col_widths=[130, 80, 75, 85, PRINTABLE_WIDTH - 370],
            styles=styles
        ),
        Spacer(1, 4),
        create_callout_box("TCS Online Platform Guidelines (TCS iON)", [
            "1. <b>No Sectional Backtracking:</b> Once a section is submitted or time expires, you CANNOT revisit it.<br/>"
            "2. <b>On-Screen Calculator:</b> Provided during Quant; use it for cube roots and division, but rely on mental math for speed.<br/>"
            "3. <b>Zero Negative Marking:</b> Never leave any question unattempted in the Foundation Section!"
        ], border_color=TEAL, styles=styles)
    ]
    pages.append(p)

    # Page 162: TCS Coding Assessment Analysis
    p = [
        create_section_banner("TCS: Coding Assessment Strategy & High-Frequency Problem Patterns", styles=styles),
        Spacer(1, 4),
        create_callout_box("The 2 Coding Questions Blueprint (90 Minutes)", [
            "&bull; <b>Question 1 (Easy / Ninja Qualifier, ~15 Marks):</b> Typically array transformation, string reversal, basic number theory (primes, GCD, Armstrong), or simple hashing. Example: Counting unique vehicles entering a toll plaza.<br/>"
            "&bull; <b>Question 2 (Medium-Hard / Digital & Prime Qualifier, ~35 Marks):</b> Multi-dimensional arrays, Sliding Window, Kadane's algorithm, 0/1 Knapsack, or Breadth First Search."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            1, "TCS NQT Classic Coding Question: A washing machine takes 0 min for empty weight, 25 min for 0-2000g (low water), 35 min for 2001-4000g (medium water), and 45 min for 4001-7000g (high water). If weight exceeds 7000g, output 'OVERLOAD'. If weight < 0, output 'INVALID INPUT'. Write a program to print estimated time.",
            "Sample Input: 2500 -> Output: Time Estimated: 35 minutes",
            "Handle conditional range branches with strict boundary validation.\n```python\nw = int(input())\nif w < 0: print('INVALID INPUT')\nelif w == 0: print('Time Estimated: 0 minutes')\nelif 1 <= w <= 2000: print('Time Estimated: 25 minutes')\nelif 2001 <= w <= 4000: print('Time Estimated: 35 minutes')\nelif 4001 <= w <= 7000: print('Time Estimated: 45 minutes')\nelse: print('OVERLOAD')\n```",
            "TCS questions often wrap simple conditionals in real-world engineering stories.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            1, "In the TCS coding platform, what happens if your Python code exceeds the 1.0 second CPU time limit on hidden test cases?",
            ["Memory Limit Exceeded", "Time Limit Exceeded (TLE) - 0 marks for that test case", "Runtime Error", "Partial Marks"], "B",
            "Hidden test cases test scalability (e.g. n = 10^5). O(n^2) nested loops trigger TLE; replace with O(n) hash maps or two pointers.", styles=styles
        )
    ]
    pages.append(p)

    # Page 163: TCS Technical & HR Interview Rounds
    p = [
        create_section_banner("TCS: Technical & HR Interview Master Questions & Model Answers", styles=styles),
        Spacer(1, 4),
        create_example_card(
            2, "Technical Question: 'What is the difference between a Clustered and Non-Clustered index in SQL, and how many of each can exist on a table?'",
            "Asked in TCS Digital & Ninja Technical Interview",
            "A Clustered Index determines the physical order of data rows in the table. Because physical rows can only be sorted in one order, a table can have ONLY ONE clustered index (typically the Primary Key). A Non-Clustered Index is stored separately from table rows as a B-Tree containing sorted key values and pointers (RID) to actual data rows. A table can have MULTIPLE non-clustered indexes (up to 999 in SQL Server).",
            "Analogize: Clustered Index = Dictionary alphabetical order; Non-Clustered Index = Index pages at the back of a textbook.", styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            3, "HR Question: 'Are you comfortable working in rotational shifts and willing to relocate to any TCS delivery center across India?'",
            "TCS Mandatory HR Screening Question",
            "Winning Model Answer: 'Yes, absolutely. I understand that IT services operates globally with clients across multiple time zones, so working in rotational shifts is part of professional delivery excellence. Furthermore, relocating provides an invaluable opportunity to adapt to new team environments, build cross-cultural collaboration skills, and contribute directly to customer projects where business demand is highest.'",
            "Never express reluctance regarding location or shifts in TCS HR rounds.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            2, "Which software engineering model is most widely championed across TCS Agile projects?",
            ["Waterfall Model", "Scrum Framework with 2-3 week sprints", "V-Model", "Spiral Model"], "B",
            "TCS heavily operates on Scaled Agile Framework (SAFe) and Scrum with daily standups and bi-weekly sprint deliverables.", styles=styles
        )
    ]
    pages.append(p)

    # =========================================================================
    # ZOHO (PAGES 164 - 166)
    # =========================================================================
    # Page 164: Zoho Pattern & Aptitude / C Tracing
    p = [
        create_header_banner("Zoho Placement Preparation Playbook", "Part 1: Recruitment Process, Round 1 Aptitude & C/Python Tracing", "CHAPTER 7: COMPANY GUIDES", styles),
        Spacer(1, 4),
        create_callout_box("The Unique Zoho Recruitment Philosophy", [
            "Zoho evaluates candidate logic, fundamentals, and persistence rather than degrees or resume buzzwords.<br/>"
            "&bull; <b>Round 1:</b> General Aptitude (Speed math, Series) + C / Python Output Tracing MCQs (without compiler!).<br/>"
            "&bull; <b>Round 2 (Basic Programming):</b> 5 coding problems on basic loops, string manipulation, and matrices.<br/>"
            "&bull; <b>Round 3 (Advanced Programming / App Design):</b> 2.5 to 4 hours building a terminal-based system (Railway Reservation, Taxi Booking, Invoice Generator).<br/>"
            "&bull; <b>Round 4 & 5:</b> Technical HR & Cultural Fit Interview."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_table_grid(
            ["Round", "Format", "Key Skill Tested", "Elimination Rate", "Winning Preparation Focus"],
            [
                ["Round 1", "MCQ (Aptitude + Code)", "Mental calculation & pointer tracing", "~60% eliminated", "Number theory, pointer arithmetic, bitwise"],
                ["Round 2", "5 Coding Questions", "Pure algorithmic problem solving", "~50% eliminated", "String reversals, pattern printing, matrix 2D"],
                ["Round 3", "System Design Coding", "OOP, modular design, edge case logic", "~60% eliminated", "Build Railway/Taxi booking from scratch"],
                ["Round 4/5", "In-depth Technical HR", "Code walkthrough, puzzle solving, culture", "Final Offer", "Explain time complexity, clean mindset"]
            ],
            col_widths=[65, 110, 140, 95, PRINTABLE_WIDTH - 410],
            styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            4, "Zoho Round 1 Tracing MCQ: What is the output of the following Python code?\n```python\nx = [1, 2, 3]\ny = x\ny += [4]\nx = x + [5]\nprint(x, y)\n```",
            "Options: A) [1,2,3,4,5] [1,2,3,4] &nbsp; B) [1,2,3,4,5] [1,2,3,4,5] &nbsp; C) [1,2,3,5] [1,2,3,4] &nbsp; D) Error",
            "1) `y = x`: Both x and y point to the same list [1, 2, 3].<br/>"
            "2) `y += [4]`: In-place mutation! Both x and y now reference [1, 2, 3, 4].<br/>"
            "3) `x = x + [5]`: The '+' operator creates a BRAND NEW list [1, 2, 3, 4, 5] and rebinds variable x.<br/>"
            "4) Variable y still points to original list [1, 2, 3, 4]. Output: [1, 2, 3, 4, 5] [1, 2, 3, 4].",
            "Zoho tests whether you understand mutation (+=) versus reassignment (+).", styles=styles
        )
    ]
    pages.append(p)

    # Page 165: Zoho Round 2 & Round 3 Programming
    p = [
        create_section_banner("Zoho: Round 2 Basic Programming & Round 3 Application Design", styles=styles),
        Spacer(1, 4),
        create_callout_box("Top Round 2 Zoho Coding Problems (Frequent Repeats)", [
            "1. <b>Print string with frequencies:</b> 'a1b10' &rarr; Print 'a' 1 time, 'b' 10 times.<br/>"
            "2. <b>Alternate sorting:</b> Sort array such that 1st element is max, 2nd is min, 3rd is 2nd max, 4th is 2nd min.<br/>"
            "3. <b>Remove unbalanced parentheses:</b> Return valid expression with minimum removals.<br/>"
            "4. <b>Look-and-Say pattern</b> & <b>Spiral matrix rotation</b> without using extra space."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            5, "Zoho Round 3 Classic: Terminal-Based Taxi Booking System Architecture",
            "Problem Statement: Allocate taxis to customers across 6 points (A to F) spaced 15 km apart. Charges: Rs. 100 for first 5 km, Rs. 10 per km thereafter. Allocate free taxi located closest to pickup point; if tied, choose taxi with lowest total earnings.",
            "Class Design Blueprint:\n```python\nclass Taxi:\n    def __init__(self, taxi_id):\n        self.id = taxi_id; self.location = 'A'\n        self.free_time = 0; self.total_earnings = 0\n        self.trips = []\n\n    def calculate_fare(self, dist_km):\n        if dist_km <= 5: return 100\n        return 100 + (dist_km - 5) * 10\n\nclass TaxiBookingApp:\n    def __init__(self, num_taxis=4):\n        self.taxis = [Taxi(i) for i in range(1, num_taxis + 1)]\n        self.points = {'A':0, 'B':15, 'C':30, 'D':45, 'E':60, 'F':75}\n```",
            "In Zoho Round 3, write clean OOP classes with proper separation of concerns.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            3, "What is the single most important rule when writing code in Zoho Round 2 and 3?",
            ["Use built-in one-liner libraries (e.g. regex, eval)", "Write clear, manual logic from scratch without black-box magic functions", "Make code as short as possible", "Memorize previous year answers"], "B",
            "Zoho interviewers inspect your manual loop and pointer logic; over-reliance on high-level libraries (like regex) is strictly penalized.", styles=styles
        )
    ]
    pages.append(p)

    # Page 166: Zoho Technical HR & Culture
    p = [
        create_section_banner("Zoho: Technical Interview Q&A & Culture Fit Mastery", styles=styles),
        Spacer(1, 4),
        create_example_card(
            6, "Technical Interview: 'Why does Zoho build its own software stack (data centers, office suites, CRM) from scratch rather than relying on third-party cloud providers?'",
            "Zoho Core Culture Question",
            "Zoho's engineering ethos is founded on deep vertical integration and complete technological autonomy. By building their own software, databases, and private cloud infrastructure from bare metal, Zoho eliminates vendor lock-in, ensures zero user data monetization/tracking, dramatically reduces operational costs, and delivers robust, privacy-first software to global businesses profitably without venture debt.",
            "Demonstrating knowledge of Zoho's bootstrapping philosophy scores massive points.", styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            7, "Puzzle Question: 'You have 25 horses and a track that can race only 5 horses at a time. What is the minimum number of races needed to find the top 3 fastest horses?'",
            "Favorite Zoho Interview Puzzle",
            "1) Divide 25 horses into 5 groups of 5. Race each group &rarr; 5 races.<br/>"
            "2) Race the 5 group winners against each other &rarr; 1 race (Race 6). Let order of winners be A1 > B1 > C1 > D1 > E1. A1 is definitively the fastest horse overall.<br/>"
            "3) Horses eligible for 2nd and 3rd place: A2, A3, B1, B2, C1 (5 horses). Race them &rarr; 1 race (Race 7).<br/>"
            "Total minimum races = 5 + 1 + 1 = 7 races.",
            "Eliminate entire groups (D, E, and bottom tiers of C) systematically.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            4, "If your code in Zoho Round 3 has a minor bug during the demo, what is the best reaction?",
            ["Blame the IDE", "Calmly trace the code with a test print, explain the flaw, and fix it live", "Give up", "Say it worked on your machine"], "B",
            "Zoho values debugging tenacity and calm logical reasoning above flawless first-time execution.", styles=styles
        )
    ]
    pages.append(p)

    # =========================================================================
    # WIPRO (PAGES 167 - 169)
    # =========================================================================
    # Page 167: Wipro Elite Pattern & Syllabus
    p = [
        create_header_banner("Wipro Placement Preparation Playbook", "Part 1: Elite National Talent Hunt (NTH) & Turbo Hiring Pattern", "CHAPTER 7: COMPANY GUIDES", styles),
        Spacer(1, 4),
        create_callout_box("Wipro Hiring Streams: Elite vs Turbo", [
            "&bull; <b>Elite NTH (3.5 LPA):</b> Foundation online assessment (Aptitude, Verbal, Reasoning) + Written Essay + 2 Coding Problems.<br/>"
            "&bull; <b>Turbo (6.5 LPA):</b> Top percentile Elite qualifiers are invited to the Turbo upgrade coding assessment (Advanced DSA, Trees, Graphs, System concepts)."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_table_grid(
            ["Assessment Section", "Questions / Tasks", "Time Allotted", "Scoring Criteria", "Preparation Tips"],
            [
                ["Logical Reasoning", "14 Questions", "14 Minutes", "1 min/Q speed", "Blood relations, Coding-Decoding, Series"],
                ["Quantitative Aptitude", "16 Questions", "16 Minutes", "1 min/Q speed", "Percentages, Profit/Loss, Time & Work, Speed"],
                ["Verbal English", "22 Questions", "18 Minutes", "High accuracy", "Prepositions, Error spotting, Cloze test"],
                ["Written Communication", "1 Essay Topic", "20 Minutes", "AI Grammar & Flow", "150-200 words, zero spelling errors, formal tone"],
                ["Online Coding", "2 Coding Questions", "60 Minutes", "Aon CoCubes", "1 Easy string/array + 1 Medium math/array"]
            ],
            col_widths=[125, 95, 75, 95, PRINTABLE_WIDTH - 390],
            styles=styles
        ),
        Spacer(1, 4),
        create_callout_box("Wipro Essay Writing Guidelines (Evaluated by Automated AI)", [
            "1. Minimum 150 words, ideal range 180-220 words. Writing less than 150 words results in automatic disqualification.<br/>"
            "2. Structure: <b>Introduction (Topic thesis) &rarr; Body Paragraph 1 (Benefits/Arguments) &rarr; Body Paragraph 2 (Challenges) &rarr; Conclusion (Balanced forward view).</b><br/>"
            "3. Avoid colloquialisms, slang, and informal punctuation. Ensure zero grammatical or spelling mistakes."
        ], border_color=TEAL, styles=styles)
    ]
    pages.append(p)

    # Page 168: Wipro Coding & Essay Strategy
    p = [
        create_section_banner("Wipro: Coding Patterns & Automated Essay Scoring Model", styles=styles),
        Spacer(1, 4),
        create_example_card(
            8, "Wipro Frequently Asked Coding Question: Count the number of vowel pairs in a string (where two vowels appear adjacently).",
            "Sample Input: 'beautiful' -> Vowels: e-a, u, i, u -> 'ea' is pair -> Output: 1 pair",
            "Iterate up to len(s) - 1. Check if both s[i] and s[i+1] belong to vowel set.\n```python\ndef count_vowel_pairs(s):\n    vowels = set('aeiouAEIOU')\n    count = 0\n    for i in range(len(s) - 1):\n        if s[i] in vowels and s[i+1] in vowels:\n            count += 1\n    return count\nprint(count_vowel_pairs('beautiful'))  # 1 ('ea')\n```",
            "Use set membership for O(1) vowel lookups.", styles=styles
        ),
        Spacer(1, 4),
        create_callout_box("Model Essay Template: 'Impact of Remote Work on Employee Productivity'", [
            "The advent of advanced cloud infrastructure and digital communication platforms has revolutionized the global workplace, making remote and hybrid work models increasingly prevalent. "
            "On one hand, remote work eliminates tedious daily commutes, provides flexible working hours, and enhances work-life balance, leading to higher overall employee satisfaction and task completion rates. "
            "On the other hand, prolonged telecommuting can blur personal and professional boundaries, induce social isolation, and create communication silos if asynchronous collaboration tools are not actively utilized. "
            "In conclusion, while remote work presents distinct organizational challenges, adopting structured daily check-ins, ergonomic support, and milestone-driven performance evaluation enables enterprises to maximize productivity while safeguarding employee well-being."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_practice_card(
            5, "In the Wipro CoCubes coding test, what return value should be printed if no valid result exists according to problem conventions?",
            ["0", "-1", "None", "Empty string"], "B",
            "Most Wipro CoCubes questions mandate returning -1 when target elements or conditions are not found.", styles=styles
        )
    ]
    pages.append(p)

    # Page 169: Wipro Technical & HR Interviews
    p = [
        create_section_banner("Wipro: Technical Interview Rounds & Behavioral HR Preparation", styles=styles),
        Spacer(1, 4),
        create_example_card(
            9, "Technical Question: 'What is the difference between Abstract Class and Interface, and when should you use each in software development?'",
            "Standard Wipro Technical Interview Question",
            "An Abstract Class can contain both abstract methods (without bodies) and concrete methods (with implementations), as well as instance variables with state. A class can inherit from only ONE abstract class (single inheritance). An Interface (prior to Java 8) can contain ONLY abstract method declarations and constants; a class can implement MULTIPLE interfaces. Use an Abstract Class when classes share common code and identity (e.g. Dog is an Animal). Use an Interface to define a contract or common behavior across completely unrelated classes (e.g. both Car and File are 'Serializable').",
            "Focus on 'is-a' relationship (Abstract Class) vs 'can-do' contract (Interface).", styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            10, "HR Question: 'Where do you see yourself five years from now?'",
            "Wipro Standard Behavioral HR Question",
            "Winning Model Answer: 'Over the next five years, my goal is to evolve from an entry-level software engineer into a proficient Technical Lead or Subject Matter Expert at Wipro. In the initial two years, I plan to master full-stack cloud development and contribute to mission-critical customer deliverables. Over the subsequent three years, I look forward to taking ownership of module architecture, mentoring incoming graduates, and acquiring specialized certifications in cloud architecture to drive measurable business value for Wipro.'",
            "Demonstrates ambition aligned directly with organizational career progression.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            6, "What core business values form the foundation of Wipro's organizational culture ('The Spirit of Wipro')?",
            ["Profit, Speed, Aggression", "Be passionate about clients' success, Treat each person with respect, Be global and responsible, Unyielding integrity", "Coding speed, Independence", "Market domination"], "B",
            "The Spirit of Wipro emphasizes integrity, respect for individuals, client passion, and global responsibility.", styles=styles
        )
    ]
    pages.append(p)

    # =========================================================================
    # ACCENTURE (PAGES 170 - 172)
    # =========================================================================
    # Page 170: Accenture Pattern & Cognitive/Technical Breakdown
    p = [
        create_header_banner("Accenture Placement Preparation Playbook", "Part 1: Cognitive & Technical Assessment Pattern (Wheebox)", "CHAPTER 7: COMPANY GUIDES", styles),
        Spacer(1, 4),
        create_callout_box("Accenture Assessment Stages & Elimination Thresholds", [
            "Accenture's recruitment process is strictly sequential on the Wheebox / Aon platform:<br/>"
            "&bull; <b>Stage 1: Cognitive Assessment (50 Qs, 50 Mins):</b> Critical Thinking, Analytical Reasoning, Abstract Reasoning, English.<br/>"
            "&bull; <b>Stage 2: Technical Assessment (40 Qs, 40 Mins):</b> Pseudo-code tracing, Common Application & MS Office, Cloud Fundamentals & Network Security.<br/>"
            "&bull; <i>STAGE 1 & 2 ARE COMBINED (90 Mins, 90 Qs). You must clear BOTH sectional cutoffs to unlock Stage 3!</i><br/>"
            "&bull; <b>Stage 3: Coding Assessment (2 Qs, 45 Mins):</b> Unlocked immediately upon clearing Stage 1 & 2.<br/>"
            "&bull; <b>Stage 4: Communication Assessment (Automated AI Speech Test) &rarr; Final Interview.</b>"
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_table_grid(
            ["Section", "Topic Focus", "Question Count", "Key Strategy"],
            [
                ["Cognitive: English", "Grammar, Vocab, Reading Comp", "17 Questions", "Speed reading, subject-verb rules"],
                ["Cognitive: Critical Thinking", "Statements, Assumptions, Syllogisms", "18 Questions", "Venn diagrams, strong arguments"],
                ["Cognitive: Abstract Reasoning", "Visual series, pattern unfolding", "15 Questions", "Rotational symmetry, clockwise steps"],
                ["Technical: Pseudo-code", "Bitwise loops, recursion tracing", "18 Questions", "Manual variable tracing on paper"],
                ["Technical: Cloud & Security", "IaaS/PaaS/SaaS, Firewalls, Encryption", "12 Questions", "Cloud service models & security basics"],
                ["Technical: Common Applications", "MS Excel formulas, Outlook, Browsers", "10 Questions", "VLOOKUP, shortcuts, protocols"]
            ],
            col_widths=[110, 160, 95, PRINTABLE_WIDTH - 365],
            styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            7, "In cloud computing models, which category provides virtualized hardware, storage, and networking where the customer manages the OS and runtime?",
            ["SaaS (Software as a Service)", "PaaS (Platform as a Service)", "IaaS (Infrastructure as a Service)", "FaaS (Function as a Service)"], "C",
            "IaaS (e.g. AWS EC2, Azure VMs) provides raw compute/storage infrastructure; the user manages the OS, middleware, and application runtime.", styles=styles
        )
    ]
    pages.append(p)

    # Page 171: Accenture Pseudo-code & Coding Round
    p = [
        create_section_banner("Accenture: Pseudo-Code Tracing & Coding Assessment Strategy", styles=styles),
        Spacer(1, 4),
        create_example_card(
            11, "Accenture Pseudo-Code Tracing Question: What will be the output of the pseudo-code below?\n```text\nInteger a, b, c\nSet a = 2, b = 4, c = 6\nif ((a ^ b) > (b & c))\n    a = a + 2\nElse\n    b = b + 2\nEnd if\nPrint a + b + c\n```",
            "Options: A) 12 &nbsp; B) 14 &nbsp; C) 16 &nbsp; D) 18",
            "1) Compute `a ^ b`: 2 ^ 4 in binary is 0010 ^ 0100 = 0110 = 6.<br/>"
            "2) Compute `b & c`: 4 & 6 in binary is 0100 & 0110 = 0100 = 4.<br/>"
            "3) Condition check: (6 > 4) is TRUE.<br/>"
            "4) Execute if block: `a = a + 2` = 2 + 2 = 4.<br/>"
            "5) Calculate sum: a + b + c = 4 + 4 + 6 = 14.",
            "Accenture pseudo-codes frequently test bitwise XOR (^), AND (&), and OR (|).", styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            12, "Accenture Coding Problem: Write a function `def operations_binary_string(str)` that accepts a binary string containing digits 0, 1 and uppercase characters 'A' (AND), 'B' (OR), 'C' (XOR), and evaluates the expression left-to-right.",
            "Sample Input: '1C0C1C1A0B1' -> Output: 1",
            "Process left to right: initialize res = int(str[0]). Step through string with step=2.\n```python\ndef operations_binary_string(s):\n    if not s: return -1\n    res = int(s[0])\n    for i in range(1, len(s), 2):\n        op = s[i]; operand = int(s[i+1])\n        if op == 'A': res &= operand\n        elif op == 'B': res |= operand\n        elif op == 'C': res ^= operand\n    return res\nprint(operations_binary_string('1C0C1C1A0B1'))  # 1\n```",
            "Evaluate strictly left to right without operator precedence.", styles=styles
        )
    ]
    pages.append(p)

    # Page 172: Accenture Communication Test & HR
    p = [
        create_section_banner("Accenture: Communication Assessment & Interview Success", styles=styles),
        Spacer(1, 4),
        create_callout_box("The AI Communication Assessment (Pearson / Versant)", [
            "&bull; <b>Reading (Section A):</b> Read sentences displayed on screen clearly with natural pacing and rhythm.<br/>"
            "&bull; <b>Listening & Repeating (Section B):</b> Hear a spoken sentence and repeat it verbatim immediately.<br/>"
            "&bull; <b>Questions & Answers (Section C):</b> Answer short factual questions (e.g. 'Does a tree have leaves or feathers?' &rarr; 'Leaves').<br/>"
            "&bull; <b>Sentence Rearrangement (Section D):</b> Hear scrambled phrases and speak the grammatically correct sentence.<br/>"
            "&bull; <b>Story Retelling (Section E):</b> Listen to a 30-second story and summarize it with main characters and plot."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            13, "Accenture HR Behavioral Question: 'Tell me about a time when you had to work with a difficult team member to complete a project on time.'",
            "STAR Method Response (Situation, Task, Action, Result)",
            "<b>Situation:</b> During our final year IoT project, our team of four had a member who missed meetings and failed to deliver the database integration module.<br/>"
            "<b>Task:</b> As project coordinator, I had to ensure the module was built before the university submission deadline without creating team conflict.<br/>"
            "<b>Action:</b> I scheduled a private, non-confrontational conversation to understand his bottlenecks. I discovered he was struggling with SQL connector configurations. I paired with him for two focused afternoon sessions to walk through the schema and split the tasks into smaller milestones.<br/>"
            "<b>Result:</b> He completed the module three days ahead of schedule, our project scored an 'A' grade, and our team cohesion was strengthened.",
            "Always follow STAR: Situation &rarr; Task &rarr; Action &rarr; Result.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            8, "What speech attribute is MOST critical when speaking to the AI scoring system in the Accenture Communication Test?",
            ["Speaking with a foreign accent", "Clear articulation, moderate steady speed, and zero pauses/fillers", "Shouting loudly into the microphone", "Speaking as fast as possible"], "B",
            "Versant AI penalizes unnatural speed, mumbling, and fillers ('um', 'uh'). Maintain clear enunciation and steady pacing.", styles=styles
        )
    ]
    pages.append(p)

    # =========================================================================
    # HCLTECH (PAGES 173 - 175)
    # =========================================================================
    # Page 173: HCLTech Pattern & Aptitude Breakdown
    p = [
        create_header_banner("HCLTech Placement Preparation Playbook", "Part 1: Career Shaper Graduate Hiring Pattern & Test Structure", "CHAPTER 7: COMPANY GUIDES", styles),
        Spacer(1, 4),
        create_callout_box("HCLTech Hiring Process Overview", [
            "HCLTech recruits engineering and MCA graduates through its centralized Career Shaper program into software engineer, infrastructure analyst, and cloud specialist roles:<br/>"
            "&bull; <b>Online Assessment:</b> Aptitude (Quant, Logic, Verbal) + Technical Domain MCQs (OOP, OS, Networks, DBMS) + Hands-on Coding.<br/>"
            "&bull; <b>Technical Interview:</b> Fundamental programming tracing, project architecture, and core CS fundamentals.<br/>"
            "&bull; <b>HR Interview:</b> Communication, adaptability, company awareness, and professional willingness."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_table_grid(
            ["Section Name", "Question Count", "Duration", "Core Syllabus"],
            [
                ["Quantitative Aptitude", "15 Questions", "20 Minutes", "Time & Work, Percentages, Profit/Loss, Averages, Ratios"],
                ["Logical Reasoning", "15 Questions", "20 Minutes", "Deductions, Syllogisms, Series, Blood Relations, Directions"],
                ["Verbal English", "15 Questions", "15 Minutes", "Grammar correction, sentence completion, synonyms/antonyms"],
                ["Technical Domain MCQs", "20 Questions", "20 Minutes", "OOP (Java/C++/Python), DBMS, SQL, Operating Systems, Networking"],
                ["Coding Assessment", "1 - 2 Problems", "45 Minutes", "Arrays, Strings, Number checks, Basic Searching/Sorting"]
            ],
            col_widths=[125, 85, 75, PRINTABLE_WIDTH - 285],
            styles=styles
        ),
        Spacer(1, 4),
        create_callout_box("HCLTech Aptitude Preparation Priorities", [
            "1. <b>Speed Over Complexity:</b> Questions are direct and formula-based rather than multi-layered puzzles.<br/>"
            "2. <b>Technical Domain Weightage:</b> The 20 technical MCQs carry significant weight. Candidates with strong OS, DBMS, and OOP fundamentals consistently clear the cutoff even with average coding scores."
        ], border_color=TEAL, styles=styles)
    ]
    pages.append(p)

    # Page 174: HCLTech Technical Domain & Coding
    p = [
        create_section_banner("HCLTech: Technical Domain MCQs & Hands-on Coding Patterns", styles=styles),
        Spacer(1, 4),
        create_example_card(
            14, "HCLTech Frequent Coding Problem: Find the sum of all elements in an array that are greater than both their immediate left and right neighbors.",
            "Sample Input: [1, 3, 2, 4, 1, 5] -> Peaks: 3 (1<3>2), 4 (2<4>1) -> Output: 7",
            "Iterate from index 1 to n-2. Check if arr[i] > arr[i-1] and arr[i] > arr[i+1].\n```python\ndef sum_of_peaks(arr):\n    if len(arr) < 3: return 0\n    peak_sum = 0\n    for i in range(1, len(arr) - 1):\n        if arr[i] > arr[i - 1] and arr[i] > arr[i + 1]:\n            peak_sum += arr[i]\n    return peak_sum\nprint(sum_of_peaks([1, 3, 2, 4, 1, 5]))  # 7 (3 + 4)\n```",
            "Edge cases: Arrays of size < 3 have no interior peaks; return 0.", styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            15, "HCLTech Technical MCQ: Which of the following is true regarding static variables in Object-Oriented Programming?",
            "Technical Domain Question",
            "A static variable is shared among ALL instances of a class. It is allocated memory once in the class/method area at class load time, NOT when individual objects are instantiated. Modifying a static variable in one instance updates it across every other instance of that class.",
            "Static belongs to the CLASS, not to instances.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            9, "In an IP address class classification, which class is reserved for multicast addressing?",
            ["Class A", "Class B", "Class C", "Class D"], "D",
            "Class D IP addresses (range 224.0.0.0 to 239.255.255.255) are strictly reserved for multicast communications.", styles=styles
        )
    ]
    pages.append(p)

    # Page 175: HCLTech Interview & Final Strategy
    p = [
        create_section_banner("HCLTech: Technical Interview Questions & HR Strategy", styles=styles),
        Spacer(1, 4),
        create_example_card(
            16, "Technical Interview: 'Explain the difference between Primary Key, Unique Key, and Foreign Key in DBMS.'",
            "Classic HCLTech Technical Interview Question",
            "&bull; <b>Primary Key:</b> Uniquely identifies each record in a table. Does NOT allow NULL values. A table can have ONLY ONE primary key.<br/>"
            "&bull; <b>Unique Key:</b> Ensures all values in a column are distinct. Allows ONE NULL value (in SQL Server/Oracle). A table can have MULTIPLE unique keys.<br/>"
            "&bull; <b>Foreign Key:</b> A field in one table referencing the Primary Key of another table, enforcing referential integrity between related entities.",
            "Clear, concise definitions with NULL rules demonstrate strong database literacy.", styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            17, "HR Interview: 'Why do you want to join HCLTech specifically among all IT services companies?'",
            "HCLTech Standard HR Question",
            "Winning Model Answer: 'HCLTech stands out to me because of its unique 'Ideapreneurship' culture, which empowers employees at the grassroots level to innovate and create client value. Furthermore, HCLTech's market leadership in digital infrastructure, hybrid cloud services, and next-generation engineering aligns perfectly with my career aspiration to build robust, scalable enterprise software. Joining HCLTech offers me the ideal platform to contribute to global client projects while continuously expanding my technical capabilities.'",
            "Referencing HCLTech's 'Ideapreneurship' culture demonstrates genuine research and company alignment.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            10, "What is the primary role of an 'Infrastructure Analyst' at HCLTech?",
            ["Sales and marketing", "Monitoring, maintaining, and automating cloud, server, and network infrastructure for enterprise clients", "Pure hardware manufacturing", "Graphic design"], "B",
            "Infrastructure analysts oversee cloud, enterprise networks, cybersecurity monitoring, and server uptime across global client deployments.", styles=styles
        )
    ]
    pages.append(p)

    return pages
