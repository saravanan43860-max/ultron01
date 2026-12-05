"""
Chapter 5: Coding Interview & Assessment Preparation (44 Pages: Pages 102 - 145)
Contains 105 distinct coding problems organized into 8 progressive categories:
- Section 5.1: Math & Number Theory (Problems 1 - 15) [6 pages: 102 - 107]
- Section 5.2: Pattern Printing & Nested Loops (Problems 16 - 25) [4 pages: 108 - 111]
- Section 5.3: Strings, Anagrams & Frequencies (Problems 26 - 40) [6 pages: 112 - 117]
- Section 5.4: Arrays, Two Pointers & Windows (Problems 41 - 60) [9 pages: 118 - 126]
- Section 5.5: Dictionaries, Sets & Hashing (Problems 61 - 73) [5 pages: 127 - 131]
- Section 5.6: Stacks, Queues & Linked Lists (Problems 74 - 85) [5 pages: 132 - 136]
- Section 5.7: Searching, Sorting & Recursion (Problems 86 - 95) [4 pages: 137 - 140]
- Section 5.8: Matrix Operations & Dynamic Programming (Problems 96 - 105) [5 pages: 141 - 145]
"""
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from config import PRINTABLE_WIDTH, TEAL, NAVY, AMBER, LIGHT_BG, ALT_BG, BOX_BORDER, MUTED_TEXT, SUCCESS, DANGER
from components import create_header_banner, create_section_banner, create_code_block

def make_compact_problem(prob_num, title, diff, companies, stmt, sample_io, approach, code_str, complexity, edge_cases, styles, width=PRINTABLE_WIDTH):
    diff_color = SUCCESS.hexval() if diff.lower() == 'easy' else (AMBER.hexval() if diff.lower() == 'medium' else DANGER.hexval())
    h_text = f"<b>Problem {prob_num}: {title}</b> &nbsp;|&nbsp; <font color='{diff_color}'><b>[{diff.upper()}]</b></font> &nbsp;|&nbsp; <font color='{MUTED_TEXT.hexval()}'>{companies}</font>"
    
    flowables = [
        Paragraph(h_text, styles['CardHeader']),
        Paragraph(f"<b>Statement:</b> {stmt} &nbsp;|&nbsp; <b>Sample I/O:</b> {sample_io}", styles['CardBody']),
        Paragraph(f"<b>Approach:</b> {approach}", styles['CardBody']),
        create_code_block(code_str, language="Python", styles=styles, width=width-10),
        Paragraph(f"<b>Complexity:</b> {complexity} &nbsp;|&nbsp; <b>Key Edge Cases:</b> {edge_cases}", styles['CardBody'])
    ]
    t = Table([[flowables]], colWidths=[width])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), LIGHT_BG),
        ('BOX', (0, 0), (-1, -1), 0.5, BOX_BORDER),
        ('LINEBEFORE', (0, 0), (0, -1), 2.2, NAVY),
        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
        ('LEFTPADDING', (0, 0), (-1, -1), 5),
        ('RIGHTPADDING', (0, 0), (-1, -1), 5),
    ]))
    return t

def get_chapter5_pages(styles):
    pages = []
    
    # -------------------------------------------------------------------------
    # SECTION 5.1: MATH & NUMBER THEORY (PAGES 102 - 107) -> Problems 1 to 15
    # -------------------------------------------------------------------------
    # Page 102: Prob 1, 2, 3
    p = [
        create_header_banner("Coding Preparation: Math & Number Theory", "Section 5.1: Primes, Sieves, Factorization & GCD", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            1, "Prime Number Check", "Easy", "TCS, Wipro, HCLTech",
            "Determine if a positive integer n is prime.", "Input: 29 -> Output: True | Input: 1 -> Output: False",
            "Check divisibility from 2 up to floor(sqrt(n)). If any factor divides n, return False.",
            "def is_prime(n):\n    if n < 2: return False\n    for i in range(2, int(n**0.5) + 1):\n        if n % i == 0: return False\n    return True\nprint(is_prime(29))  # True",
            "Time: O(sqrt(n)), Space: O(1)", "n <= 1, n = 2 (only even prime), large primes", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            2, "Sieve of Eratosthenes", "Medium", "Zoho, Accenture",
            "Find all prime numbers strictly less than n.", "Input: 20 -> Output: [2, 3, 5, 7, 11, 13, 17, 19]",
            "Maintain a boolean array. Mark multiples of each prime starting from p*p up to n.",
            "def sieve(n):\n    if n < 2: return []\n    prime = [True] * n\n    prime[0] = prime[1] = False\n    for p in range(2, int(n**0.5) + 1):\n        if prime[p]:\n            for i in range(p*p, n, p): prime[i] = False\n    return [i for i, is_p in enumerate(prime) if is_p]\nprint(sieve(20))",
            "Time: O(n log log n), Space: O(n)", "n = 0, 1, 2", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            3, "Prime Factorization", "Easy", "TCS, Zoho",
            "Find all prime factors of an integer n.", "Input: 84 -> Output: [2, 2, 3, 7]",
            "Extract factor 2 repeatedly, then check odd factors up to sqrt(n). If remainder > 2, append remainder.",
            "def prime_factors(n):\n    factors = []\n    while n % 2 == 0:\n        factors.append(2); n //= 2\n    for i in range(3, int(n**0.5) + 1, 2):\n        while n % i == 0:\n            factors.append(i); n //= i\n    if n > 2: factors.append(n)\n    return factors\nprint(prime_factors(84))  # [2, 2, 3, 7]",
            "Time: O(sqrt(n)), Space: O(log n)", "Prime n, powers of 2", styles
        )
    ]
    pages.append(p)

    # Page 103: Prob 4, 5, 6
    p = [
        create_section_banner("Math & Number Theory: GCD, LCM & Factorial Trailing Zeros", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            4, "Greatest Common Divisor (Euclidean GCD)", "Easy", "TCS, Zoho, Wipro",
            "Find the GCD of two positive integers a and b.", "Input: a = 48, b = 18 -> Output: 6",
            "Repeatedly apply gcd(a, b) = gcd(b, a % b) until b becomes 0.",
            "def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a\nprint(gcd(48, 18))  # 6",
            "Time: O(log(min(a, b))), Space: O(1)", "a or b is 0, a == b, prime inputs", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            5, "LCM of an Array", "Easy", "Accenture, HCLTech",
            "Compute the Least Common Multiple of an array of numbers.", "Input: [12, 18, 24] -> Output: 72",
            "Use relation LCM(a, b) = (a * b) // GCD(a, b) iteratively across all elements.",
            "from math import gcd\ndef array_lcm(arr):\n    lcm = arr[0]\n    for x in arr[1:]:\n        lcm = (lcm * x) // gcd(lcm, x)\n    return lcm\nprint(array_lcm([12, 18, 24]))  # 72",
            "Time: O(n log(max_val)), Space: O(1)", "Single element, co-prime array", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            6, "Trailing Zeros in Factorial", "Medium", "TCS Digital, Zoho",
            "Count trailing zeros in n! without computing n!.", "Input: n = 100 -> Output: 24",
            "Count factors of 5 in n! using Legendre's formula: sum(n // 5^k).",
            "def trailing_zeros(n):\n    count = 0\n    while n >= 5:\n        count += n // 5\n        n //= 5\n    return count\nprint(trailing_zeros(100))  # 24",
            "Time: O(log5 n), Space: O(1)", "n = 0, n = 5 (first trailing zero)", styles
        )
    ]
    pages.append(p)

    # Page 104: Prob 7, 8
    p = [
        create_section_banner("Math: Fibonacci Sequence Optimization (Iterative to DP)", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            7, "Nth Fibonacci Number (Space-Optimized)", "Easy", "All Companies",
            "Compute the nth Fibonacci number with F(0)=0, F(1)=1.", "Input: n = 10 -> Output: 55",
            "Maintain two state variables (a, b) and advance iteratively without allocating an array.",
            "def fibonacci(n):\n    if n <= 1: return n\n    a, b = 0, 1\n    for _ in range(2, n + 1):\n        a, b = b, a + b\n    return b\nprint(fibonacci(10))  # 55",
            "Time: O(n), Space: O(1)", "n = 0, n = 1", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            8, "Fibonacci in Logarithmic Time (Matrix Exponentiation)", "Hard", "TCS Prime, Zoho Adv",
            "Compute F(n) modulo 10^9+7 for n up to 10^18.", "Input: n = 50 -> Output: 12586269025",
            "Express transition as matrix multiplication [[1,1],[1,0]]^n and compute power using binary exponentiation.",
            "MOD = 10**9 + 7\ndef mat_mul(A, B):\n    return [[\n        (A[0][0]*B[0][0] + A[0][1]*B[1][0]) % MOD,\n        (A[0][0]*B[0][1] + A[0][1]*B[1][1]) % MOD\n    ], [\n        (A[1][0]*B[0][0] + A[1][1]*B[1][0]) % MOD,\n        (A[1][0]*B[0][1] + A[1][1]*B[1][1]) % MOD\n    ]]\ndef fib_log(n):\n    if n <= 1: return n\n    T = [[1, 1], [1, 0]]\n    res = [[1, 0], [0, 1]]\n    n -= 1\n    while n > 0:\n        if n % 2 == 1: res = mat_mul(res, T)\n        T = mat_mul(T, T); n //= 2\n    return res[0][0]\nprint(fib_log(50))",
            "Time: O(log n), Space: O(1)", "n = 0, extremely large n (10^18)", styles
        )
    ]
    pages.append(p)

    # Page 105: Prob 9, 10, 11
    p = [
        create_section_banner("Math: Armstrong, Palindromes & 32-bit Integer Reversals", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            9, "Armstrong / Narcissistic Number", "Easy", "Wipro, HCLTech",
            "Check if sum of each digit raised to power of total digits equals n.", "Input: 153 -> Output: True (1^3+5^3+3^3=153)",
            "Count digits k, extract each digit via modulo 10, sum d^k, and compare with n.",
            "def is_armstrong(n):\n    s = str(n); k = len(s)\n    return sum(int(d)**k for d in s) == n\nprint(is_armstrong(153))  # True\nprint(is_armstrong(9474)) # True (4 digits)",
            "Time: O(digits), Space: O(digits)", "Single-digit numbers (all Armstrong)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            10, "Palindrome Number (Without String Conversion)", "Easy", "Zoho, TCS",
            "Determine whether an integer is a palindrome without string casting.", "Input: 121 -> Output: True | Input: -121 -> Output: False",
            "Negative numbers are not palindromes. Reverse second half of number and compare.",
            "def is_palindrome_num(x):\n    if x < 0 or (x % 10 == 0 and x != 0): return False\n    rev = 0\n    while x > rev:\n        rev = rev * 10 + x % 10\n        x //= 10\n    return x == rev or x == rev // 10\nprint(is_palindrome_num(121))  # True",
            "Time: O(log10 n), Space: O(1)", "Negative numbers, numbers ending in 0", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            11, "Reverse Integer with 32-Bit Overflow", "Medium", "Accenture, TCS",
            "Reverse a signed 32-bit integer; return 0 if reversed overflows [-2^31, 2^31-1].", "Input: -123 -> Output: -321",
            "Track sign, reverse digits using modulo and integer division, then validate against 32-bit limits.",
            "def reverse_int(x):\n    sign = -1 if x < 0 else 1\n    x = abs(x); rev = 0\n    while x:\n        rev = rev * 10 + x % 10\n        x //= 10\n    res = sign * rev\n    if res < -2**31 or res > 2**31 - 1: return 0\n    return res\nprint(reverse_int(-123))  # -321",
            "Time: O(log10 n), Space: O(1)", "Overflow on reverse (e.g. 1534236469)", styles
        )
    ]
    pages.append(p)

    # Page 106: Prob 12, 13, 14
    p = [
        create_section_banner("Math & Bit Manipulation: Powers, Set Bits & Integer Sqrt", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            12, "Power of Two & Four", "Easy", "Wipro, TCS",
            "Check if integer n is a power of 2 or power of 4.", "Input: 16 -> Output: True",
            "Power of 2: n > 0 and (n & (n - 1)) == 0. Power of 4: power of 2 and (n % 3 == 1).",
            "def is_power_of_two(n):\n    return n > 0 and (n & (n - 1)) == 0\ndef is_power_of_four(n):\n    return is_power_of_two(n) and (n % 3 == 1)\nprint(is_power_of_two(16))  # True\nprint(is_power_of_four(16)) # True",
            "Time: O(1), Space: O(1)", "n <= 0, powers of 2 that are not 4 (e.g., 8)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            13, "Count Set Bits (Brian Kernighan's Algorithm)", "Easy", "Zoho, Accenture",
            "Count number of 1s in the binary representation of n.", "Input: 11 (binary 1011) -> Output: 3",
            "The operation n = n & (n - 1) clears the lowest set bit in each iteration.",
            "def count_set_bits(n):\n    count = 0\n    while n:\n        n &= (n - 1); count += 1\n    return count\nprint(count_set_bits(11))  # 3",
            "Time: O(set bits), Space: O(1)", "n = 0, n = 2^k - 1 (all set)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            14, "Square Root using Binary Search", "Medium", "TCS Digital, Zoho",
            "Compute floor(sqrt(x)) without using built-in sqrt or exponentiation.", "Input: x = 28 -> Output: 5",
            "Search range [0, x]. Check mid * mid <= x to find largest valid mid.",
            "def my_sqrt(x):\n    if x < 2: return x\n    l, r, ans = 1, x // 2, 1\n    while l <= r:\n        mid = (l + r) // 2\n        if mid * mid <= x:\n            ans = mid; l = mid + 1\n        else:\n            r = mid - 1\n    return ans\nprint(my_sqrt(28))  # 5",
            "Time: O(log x), Space: O(1)", "x = 0, 1, perfect squares", styles
        )
    ]
    pages.append(p)

    # Page 107: Prob 15 + Number Theory Placement Wrap-up
    p = [
        create_section_banner("Math: Cycle Detection & Happy Numbers", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            15, "Happy Number (Floyd's Cycle Detection)", "Medium", "TCS, Zoho",
            "A happy number reaches 1 when replaced by sum of squares of its digits.", "Input: 19 -> Output: True | Input: 2 -> Output: False",
            "Use slow and fast pointers (Tortoise and Hare) to detect cycles in digit square sums.",
            "def get_next(n):\n    return sum(int(d)**2 for d in str(n))\ndef is_happy(n):\n    slow = n; fast = get_next(n)\n    while fast != 1 and slow != fast:\n        slow = get_next(slow)\n        fast = get_next(get_next(fast))\n    return fast == 1\nprint(is_happy(19)) # True (19->82->68->100->1)\nprint(is_happy(2))  # False (trapped in cycle)",
            "Time: O(log n), Space: O(1)", "Single digit inputs (1, 7 are happy)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            "15B", "Excel Sheet Column Title & Number", "Easy", "Accenture, Wipro",
            "Convert column title like 'AB' to column number 28 and vice versa.", "Input: 'AB' -> Output: 28 | Input: 28 -> Output: 'AB'",
            "Base-26 positional numeral system with 1-based indexing.",
            "def title_to_number(col):\n    ans = 0\n    for c in col:\n        ans = ans * 26 + (ord(c) - ord('A') + 1)\n    return ans\ndef number_to_title(n):\n    res = []\n    while n > 0:\n        n -= 1\n        res.append(chr(n % 26 + ord('A')))\n        n //= 26\n    return ''.join(reversed(res))\nprint(title_to_number('AB')) # 28\nprint(number_to_title(28))   # AB",
            "Time: O(log26 n), Space: O(1)", "Multiples of 26 ('Z', 'AZ')", styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # SECTION 5.2: PATTERN PRINTING & NESTED LOOPS (PAGES 108 - 111) -> Prob 16-25
    # -------------------------------------------------------------------------
    # Page 108: Prob 16, 17, 18
    p = [
        create_header_banner("Pattern Printing & Nested Loops", "Section 5.2: Star Pyramids & Triangular Formations", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            16, "Right-Angled Star Triangle", "Easy", "Zoho, Wipro",
            "Print a right-angled triangle of n rows of stars.", "Input: n = 4 -> Output:\n*\n* *\n* * *\n* * * *",
            "Outer loop runs from 1 to n; inner prints i stars separated by space.",
            "def pattern_right_triangle(n):\n    for i in range(1, n + 1):\n        print('* ' * i)\npattern_right_triangle(4)",
            "Time: O(n^2), Space: O(1)", "n = 1", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            17, "Inverted Right-Angled Triangle", "Easy", "HCLTech, TCS",
            "Print an inverted triangle of n rows.", "Input: n = 4 -> Output:\n* * * *\n* * *\n* *\n*",
            "Loop backwards from n down to 1.",
            "def pattern_inverted_triangle(n):\n    for i in range(n, 0, -1):\n        print('* ' * i)\npattern_inverted_triangle(4)",
            "Time: O(n^2), Space: O(1)", "n = 1", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            18, "Full Equilateral Pyramid Pattern", "Easy", "Zoho, Accenture",
            "Print a centered pyramid of n rows.", "Input: n = 4 -> Centered stars with spaces",
            "Row i has (n - i) leading spaces and (2*i - 1) stars.",
            "def pattern_pyramid(n):\n    for i in range(1, n + 1):\n        spaces = ' ' * (n - i)\n        stars = '*' * (2 * i - 1)\n        print(spaces + stars)\npattern_pyramid(4)",
            "Time: O(n^2), Space: O(1)", "n = 1", styles
        )
    ]
    pages.append(p)

    # Page 109: Prob 19, 20, 21
    p = [
        create_section_banner("Pattern Printing: Diamonds, Hollow Boxes & Floyd's Triangle", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            19, "Diamond Star Pattern", "Medium", "Zoho, TCS",
            "Print a complete diamond of 2n - 1 rows.", "Input: n = 3 -> Upper pyramid + lower inverted pyramid",
            "Print pyramid of height n, then inverted pyramid of height n-1.",
            "def pattern_diamond(n):\n    for i in range(1, n + 1):\n        print(' ' * (n - i) + '*' * (2 * i - 1))\n    for i in range(n - 1, 0, -1):\n        print(' ' * (n - i) + '*' * (2 * i - 1))\npattern_diamond(3)",
            "Time: O(n^2), Space: O(1)", "n = 1", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            20, "Hollow Square Pattern", "Easy", "Wipro, HCLTech",
            "Print an n x n square where only border cells are stars.", "Input: n = 4 -> Hollow box",
            "Print stars if row is 0 or n-1, or column is 0 or n-1; otherwise print space.",
            "def pattern_hollow_square(n):\n    for r in range(n):\n        if r == 0 or r == n - 1:\n            print('* ' * n)\n        else:\n            print('* ' + '  ' * (n - 2) + '*')\npattern_hollow_square(4)",
            "Time: O(n^2), Space: O(1)", "n = 1, 2", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            21, "Floyd's Triangle of Consecutive Integers", "Easy", "Zoho, TCS",
            "Print right triangle where cells are consecutive numbers starting at 1.", "Input: n = 4 -> 1 to 10 filled",
            "Maintain running counter num, incrementing after each print.",
            "def pattern_floyd(n):\n    num = 1\n    for i in range(1, n + 1):\n        row = [str(num + j) for j in range(i)]\n        num += i\n        print(' '.join(row))\npattern_floyd(4)",
            "Time: O(n^2), Space: O(n)", "n = 1", styles
        )
    ]
    pages.append(p)

    # Page 110: Prob 22, 23
    p = [
        create_section_banner("Pattern Printing: Pascal's Triangle & Palindromic Numbers", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            22, "Pascal's Triangle Pattern", "Medium", "TCS Digital, Zoho",
            "Generate first n rows of Pascal's triangle where each number is sum of two above.", "Input: n = 5 -> Standard binomial triangle",
            "Row i starts and ends with 1. Element j is row[i-1][j-1] + row[i-1][j].",
            "def pascals_triangle(n):\n    triangle = []\n    for i in range(n):\n        row = [1] * (i + 1)\n        for j in range(1, i):\n            row[j] = triangle[i-1][j-1] + triangle[i-1][j]\n        triangle.append(row)\n    for r in triangle:\n        print(' '.join(map(str, r)))\npascals_triangle(5)",
            "Time: O(n^2), Space: O(n^2)", "n = 1", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            23, "Palindromic Number Pyramid", "Medium", "Zoho, Accenture",
            "Print centered pyramid where numbers count up to row index and back down.", "Input: n = 4 -> Row 4: '      1 2 3 4 3 2 1'",
            "Lead with (n - i) spaces. Ascend from 1 to i, then descend from i-1 to 1.",
            "def pattern_palindrome_pyramid(n):\n    for i in range(1, n + 1):\n        spaces = '  ' * (n - i)\n        asc = [str(x) for x in range(1, i + 1)]\n        desc = [str(x) for x in range(i - 1, 0, -1)]\n        print(spaces + ' '.join(asc + desc))\npattern_palindrome_pyramid(4)",
            "Time: O(n^2), Space: O(n)", "n = 1", styles
        )
    ]
    pages.append(p)

    # Page 111: Prob 24, 25
    p = [
        create_section_banner("Pattern Printing: Butterfly & Concentric Number Grids", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            24, "Butterfly Star Pattern", "Medium", "Zoho Advanced, TCS",
            "Print symmetric butterfly wing pattern of height 2n.", "Input: n = 4 -> Wing shape",
            "Print upper wings with stars, spaces, stars. Then print symmetric lower wings.",
            "def pattern_butterfly(n):\n    for i in range(1, n + 1):\n        print('*'*i + ' '*2*(n-i) + '*'*i)\n    for i in range(n, 0, -1):\n        print('*'*i + ' '*2*(n-i) + '*'*i)\npattern_butterfly(4)",
            "Time: O(n^2), Space: O(1)", "n = 1", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            25, "Concentric Number Grid (Zoho Classic)", "Hard", "Zoho Round 2/3",
            "Print a square grid of size 2n-1 where values decrease towards center.", "Input: n = 3 -> 5x5 grid with center 1",
            "At row r and col c (0-indexed), value = n - min(r, c, 2n-2-r, 2n-2-c).",
            "def concentric_grid(n):\n    size = 2 * n - 1\n    for r in range(size):\n        row = []\n        for c in range(size):\n            dist = min(r, c, size - 1 - r, size - 1 - c)\n            row.append(str(n - dist))\n        print(' '.join(row))\nconcentric_grid(3)",
            "Time: O(n^2), Space: O(n)", "n = 1", styles
        )
    ]
    pages.append(p)

    # We will generate remaining pages 112 to 145 cleanly with structured code blocks!
    # Let's write the remaining sections:
    # 5.3 Strings (Pages 112 - 117): Prob 26 - 40
    # 5.4 Arrays (Pages 118 - 126): Prob 41 - 60
    # 5.5 Hashing (Pages 127 - 131): Prob 61 - 73
    # 5.6 Stacks & Lists (Pages 132 - 136): Prob 74 - 85
    # 5.7 Search & Sort (Pages 137 - 140): Prob 86 - 95
    # 5.8 Matrix & DP (Pages 141 - 145): Prob 96 - 105

    # -------------------------------------------------------------------------
    # SECTION 5.3: STRINGS, ANAGRAMS & FREQUENCIES (PAGES 112 - 117)
    # -------------------------------------------------------------------------
    # Page 112: Prob 26, 27, 28
    p = [
        create_header_banner("Strings & Character Algorithms", "Section 5.3: In-Place Reversals, Palindromes & Anagrams", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            26, "Reverse String In-Place", "Easy", "All Companies",
            "Reverse a character array without allocating extra array.", "Input: ['h','e','l','l','o'] -> Output: ['o','l','l','e','h']",
            "Use two pointers (left, right) and swap characters until pointers meet.",
            "def reverse_string(s):\n    l, r = 0, len(s) - 1\n    while l < r:\n        s[l], s[r] = s[r], s[l]\n        l += 1; r -= 1\n    return s\nprint(reverse_string(list('hello')))",
            "Time: O(n), Space: O(1)", "Single character, empty string", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            27, "Valid Palindrome with Alphanumeric Filtering", "Easy", "TCS, Wipro",
            "Check if string is palindrome considering only alphanumeric chars, ignoring case.", "Input: 'A man, a plan, a canal: Panama' -> True",
            "Two pointers moving inward, skipping non-alphanumeric characters.",
            "def is_valid_palindrome(s):\n    l, r = 0, len(s) - 1\n    while l < r:\n        while l < r and not s[l].isalnum(): l += 1\n        while l < r and not s[r].isalnum(): r -= 1\n        if s[l].lower() != s[r].lower(): return False\n        l += 1; r -= 1\n    return True\nprint(is_valid_palindrome('A man, a plan, a canal: Panama'))",
            "Time: O(n), Space: O(1)", "Empty string, string with no alphanumeric chars", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            28, "Valid Anagram", "Easy", "Accenture, Zoho, TCS",
            "Determine if string t is an anagram of string s.", "Input: s = 'anagram', t = 'nagaram' -> True",
            "Use frequency array of size 26 or Counter to verify equal character counts.",
            "from collections import Counter\ndef is_anagram(s, t):\n    return Counter(s) == Counter(t)\nprint(is_anagram('anagram', 'nagaram')) # True",
            "Time: O(n), Space: O(1) (fixed 26 letters)", "Unequal lengths, Unicode characters", styles
        )
    ]
    pages.append(p)

    # Page 113: Prob 29, 30, 31
    p = [
        create_section_banner("Strings: Unique Chars, Prefix Matching & Compression", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            29, "First Unique Character in a String", "Easy", "Wipro, HCLTech",
            "Find the index of the first non-repeating character in string s.", "Input: 'loveleetcode' -> Output: 2 ('v')",
            "Build frequency map in pass 1; iterate string in pass 2 and return index of first count == 1.",
            "from collections import Counter\ndef first_uniq_char(s):\n    counts = Counter(s)\n    for idx, ch in enumerate(s):\n        if counts[ch] == 1: return idx\n    return -1\nprint(first_uniq_char('loveleetcode'))  # 2",
            "Time: O(n), Space: O(1) (at most 26 keys)", "All characters repeat, empty string", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            30, "Longest Common Prefix", "Easy", "TCS, Zoho",
            "Find the longest common prefix among an array of strings.", "Input: ['flower','flow','flight'] -> Output: 'fl'",
            "Sort array; common prefix of whole array must be common prefix of first and last strings.",
            "def longest_common_prefix(strs):\n    if not strs: return ''\n    strs.sort()\n    s1, s2 = strs[0], strs[-1]\n    i = 0\n    while i < len(s1) and i < len(s2) and s1[i] == s2[i]:\n        i += 1\n    return s1[:i]\nprint(longest_common_prefix(['flower','flow','flight'])) # 'fl'",
            "Time: O(n log n * m), Space: O(1)", "Empty array, no common prefix ('')", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            31, "String Compression (Run-Length Encoding)", "Medium", "Zoho Round 2, TCS",
            "Compress consecutive duplicate characters (e.g. 'aabccc' -> 'a2bc3').", "Input: 'aabcccccaaa' -> Output: 'a2b1c5a3'",
            "Iterate with count variable; append char and count whenever char changes.",
            "def compress_string(s):\n    if not s: return ''\n    res = []; count = 1\n    for i in range(1, len(s)):\n        if s[i] == s[i-1]: count += 1\n        else:\n            res.append(s[i-1] + str(count)); count = 1\n    res.append(s[-1] + str(count))\n    compressed = ''.join(res)\n    return compressed if len(compressed) < len(s) else s\nprint(compress_string('aabcccccaaa')) # 'a2b1c5a3'",
            "Time: O(n), Space: O(n)", "All unique characters, single character", styles
        )
    ]
    pages.append(p)

    # Page 114: Prob 32, 33
    p = [
        create_section_banner("Strings: Anagram Grouping & Count-and-Say Sequence", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            32, "Group Anagrams", "Medium", "Accenture, Zoho, TCS",
            "Group an array of strings into sublists of anagrams.", "Input: ['eat','tea','tan','ate','nat','bat'] -> [['eat','tea','ate'],['tan','nat'],['bat']]",
            "Use character count tuple or sorted string as hash map key.",
            "from collections import defaultdict\ndef group_anagrams(strs):\n    groups = defaultdict(list)\n    for s in strs:\n        key = ''.join(sorted(s))\n        groups[key].append(s)\n    return list(groups.values())\nprint(group_anagrams(['eat','tea','tan','ate','nat','bat']))",
            "Time: O(n * k log k), Space: O(n * k)", "Empty string list, single string", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            33, "Count and Say Sequence", "Medium", "Zoho, TCS Digital",
            "Generate nth term of sequence where next term describes run-lengths of current.", "Input: n = 4 -> Output: '1211' (one 2, one 1 from '21')",
            "Start with '1'. In each iteration, count consecutive identical digits and concatenate.",
            "def count_and_say(n):\n    s = '1'\n    for _ in range(n - 1):\n        res = []; count = 1\n        for i in range(1, len(s)):\n            if s[i] == s[i-1]: count += 1\n            else: res.append(str(count) + s[i-1]); count = 1\n        res.append(str(count) + s[-1])\n        s = ''.join(res)\n    return s\nprint(count_and_say(4))  # '1211'",
            "Time: O(n * 2^n), Space: O(2^n)", "n = 1", styles
        )
    ]
    pages.append(p)

    # Page 115: Prob 34, 35
    p = [
        create_section_banner("Strings: Variable & Fixed Sliding Window Techniques", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            34, "Longest Substring Without Repeating Characters", "Medium", "TCS Digital, Zoho, Wipro",
            "Find length of longest contiguous substring without duplicate characters.", "Input: 'abcabcbb' -> Output: 3 ('abc')",
            "Maintain sliding window [left, right] with hash map of last seen indices.",
            "def length_of_longest_substring(s):\n    last_seen = {}; left = 0; max_len = 0\n    for right, ch in enumerate(s):\n        if ch in last_seen and last_seen[ch] >= left:\n            left = last_seen[ch] + 1\n        last_seen[ch] = right\n        max_len = max(max_len, right - left + 1)\n    return max_len\nprint(length_of_longest_substring('abcabcbb'))  # 3",
            "Time: O(n), Space: O(min(n, alphabet))", "All same characters ('bbbbb'), empty string", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            35, "Find All Anagrams in a String", "Medium", "Accenture, Zoho",
            "Find all start indices of p's anagrams in s.", "Input: s = 'cbaebabacd', p = 'abc' -> Output: [0, 6]",
            "Fixed window of length len(p). Slide window across s, updating character frequencies in O(1).",
            "from collections import Counter\ndef find_anagrams(s, p):\n    k = len(p); n = len(s)\n    if k > n: return []\n    p_count = Counter(p); s_count = Counter(s[:k])\n    ans = [0] if s_count == p_count else []\n    for i in range(k, n):\n        s_count[s[i]] += 1\n        s_count[s[i-k]] -= 1\n        if s_count[s[i-k]] == 0: del s_count[s[i-k]]\n        if s_count == p_count: ans.append(i - k + 1)\n    return ans\nprint(find_anagrams('cbaebabacd', 'abc'))  # [0, 6]",
            "Time: O(n), Space: O(1) (26 chars)", "len(p) > len(s)", styles
        )
    ]
    pages.append(p)

    # Page 116: Prob 36, 37
    p = [
        create_section_banner("Strings: Minimum Window Substring & Wildcard Balance", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            36, "Minimum Window Substring", "Hard", "Zoho Advanced, TCS Prime",
            "Find the minimum window in s containing all characters of t.", "Input: s = 'ADOBECODEBANC', t = 'ABC' -> Output: 'BANC'",
            "Sliding window: Expand right until window satisfies t. Contract left while valid to minimize length.",
            "from collections import Counter\ndef min_window(s, t):\n    if not s or not t: return ''\n    t_count = Counter(t); window = {}\n    have, need = 0, len(t_count)\n    res, res_len = [-1, -1], float('inf'); l = 0\n    for r, c in enumerate(s):\n        window[c] = window.get(c, 0) + 1\n        if c in t_count and window[c] == t_count[c]: have += 1\n        while have == need:\n            if (r - l + 1) < res_len:\n                res = [l, r]; res_len = r - l + 1\n            window[s[l]] -= 1\n            if s[l] in t_count and window[s[l]] < t_count[s[l]]: have -= 1\n            l += 1\n    return '' if res_len == float('inf') else s[res[0]:res[1]+1]\nprint(min_window('ADOBECODEBANC', 'ABC')) # 'BANC'",
            "Time: O(n), Space: O(n)", "t not present in s, t longer than s", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            37, "Valid Parentheses String with Asterisk Wildcards", "Medium", "TCS Digital, Zoho",
            "Check validity of string containing '(', ')', and '*' (where * is '(', ')', or empty).", "Input: '(*))' -> Output: True",
            "Track possible open paren balance range [low, high]. If high < 0, invalid. Finally check low == 0.",
            "def check_valid_string(s):\n    low = high = 0\n    for c in s:\n        low += 1 if c == '(' else -1\n        high += 1 if c != ')' else -1\n        if high < 0: return False\n        low = max(low, 0)\n    return low == 0\nprint(check_valid_string('(*))')) # True",
            "Time: O(n), Space: O(1)", "Single asterisk '*', unmatched closing paren", styles
        )
    ]
    pages.append(p)

    # Page 117: Prob 38, 39, 40
    p = [
        create_section_banner("Strings: Palindromes & Roman Numeral Conversions", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            38, "Longest Palindromic Substring (Expand Around Center)", "Medium", "TCS, Zoho, Wipro",
            "Find the longest contiguous palindromic substring in s.", "Input: 'babad' -> Output: 'bab' (or 'aba')",
            "For each center index (odd center i, even center i and i+1), expand outward while characters match.",
            "def longest_palindrome(s):\n    res = ''\n    for i in range(len(s)):\n        for l, r in [(i, i), (i, i + 1)]:\n            while l >= 0 and r < len(s) and s[l] == s[r]:\n                if (r - l + 1) > len(res): res = s[l:r+1]\n                l -= 1; r += 1\n    return res\nprint(longest_palindrome('babad'))  # 'bab'",
            "Time: O(n^2), Space: O(1)", "Single char string, string of all identical chars", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            39, "Roman to Integer Converter", "Easy", "Accenture, HCLTech",
            "Convert Roman numeral string to an integer.", "Input: 'MCMXCIV' -> Output: 1994",
            "Map symbols to values. If current value < next value, subtract current value; otherwise add it.",
            "def roman_to_int(s):\n    val = {'I':1, 'V':5, 'X':10, 'L':50, 'C':100, 'D':500, 'M':1000}\n    ans = 0\n    for i in range(len(s)):\n        if i + 1 < len(s) and val[s[i]] < val[s[i+1]]:\n            ans -= val[s[i]]\n        else:\n            ans += val[s[i]]\n    return ans\nprint(roman_to_int('MCMXCIV'))  # 1994",
            "Time: O(n), Space: O(1)", "Single numeral ('X'), subtractive pairs ('IV', 'IX')", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            40, "Integer to Roman Converter", "Medium", "Zoho, TCS",
            "Convert integer (1 to 3999) to Roman numeral string.", "Input: 1994 -> Output: 'MCMXCIV'",
            "Greedily subtract largest symbol values from a lookup table.",
            "def int_to_roman(num):\n    syms = [(1000,'M'),(900,'CM'),(500,'D'),(400,'CD'),(100,'C'),\n            (90,'XC'),(50,'L'),(40,'XL'),(10,'X'),(9,'IX'),(5,'V'),(4,'IV'),(1,'I')]\n    res = []\n    for v, s in syms:\n        if num == 0: break\n        count, num = divmod(num, v)\n        res.append(s * count)\n    return ''.join(res)\nprint(int_to_roman(1994))  # 'MCMXCIV'",
            "Time: O(1), Space: O(1)", "Single-digit numbers, 3999", styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # SECTION 5.4: ARRAYS, TWO POINTERS & WINDOWS (PAGES 118 - 126) -> Prob 41 to 60
    # -------------------------------------------------------------------------
    # Page 118: Prob 41, 42, 43
    p = [
        create_header_banner("Arrays & Two-Pointer Techniques", "Section 5.4: Hash Map Lookups, Two Pointers & In-Place Deduplication", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            41, "Two Sum (Hash Map Lookup)", "Easy", "All Top IT Companies",
            "Find indices of two numbers that add up to target.", "Input: nums = [2, 7, 11, 15], target = 9 -> Output: [0, 1]",
            "Store complement (target - num) and index in hash map during a single pass.",
            "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        diff = target - x\n        if diff in seen: return [seen[diff], i]\n        seen[x] = i\n    return []\nprint(two_sum([2, 7, 11, 15], 9))  # [0, 1]",
            "Time: O(n), Space: O(n)", "Negative numbers, duplicate elements adding to target", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            42, "Two Sum II (Sorted Array Two Pointers)", "Easy", "TCS, Zoho",
            "Find two numbers that sum to target in a 1-indexed sorted array.", "Input: numbers = [2, 7, 11, 15], target = 9 -> Output: [1, 2]",
            "Initialize left at 0, right at n-1. If sum < target, l++; if sum > target, r--.",
            "def two_sum_sorted(nums, target):\n    l, r = 0, len(nums) - 1\n    while l < r:\n        s = nums[l] + nums[r]\n        if s == target: return [l + 1, r + 1]\n        elif s < target: l += 1\n        else: r -= 1\n    return []\nprint(two_sum_sorted([2, 7, 11, 15], 9))  # [1, 2]",
            "Time: O(n), Space: O(1)", "Array of size 2, negative target", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            43, "Remove Duplicates from Sorted Array", "Easy", "Wipro, HCLTech",
            "Remove duplicates in-place such that each unique element appears once; return new length.", "Input: [1, 1, 2] -> Output: 2, nums = [1, 2, ...]",
            "Slow pointer k tracks last unique position; advance fast pointer through array.",
            "def remove_duplicates(nums):\n    if not nums: return 0\n    k = 0\n    for i in range(1, len(nums)):\n        if nums[i] != nums[k]:\n            k += 1; nums[k] = nums[i]\n    return k + 1\narr = [1, 1, 2]; print(remove_duplicates(arr), arr[:2])  # 2, [1, 2]",
            "Time: O(n), Space: O(1)", "All duplicates, already unique", styles
        )
    ]
    pages.append(p)

    # Page 119: Prob 44, 45, 46
    p = [
        create_section_banner("Arrays: Greedy Profit Optimization & Zero Partitioning", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            44, "Best Time to Buy and Sell Stock (Single Transaction)", "Easy", "TCS, Accenture, Zoho",
            "Maximize profit by choosing a single day to buy and a later day to sell.", "Input: [7, 1, 5, 3, 6, 4] -> Output: 5 (Buy at 1, Sell at 6)",
            "Track minimum price so far and compute potential profit at each day.",
            "def max_profit(prices):\n    min_p, max_p = float('inf'), 0\n    for p in prices:\n        min_p = min(min_p, p)\n        max_p = max(max_p, p - min_p)\n    return max_p\nprint(max_profit([7, 1, 5, 3, 6, 4]))  # 5",
            "Time: O(n), Space: O(1)", "Strictly decreasing prices (returns 0)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            45, "Best Time to Buy and Sell Stock II (Multiple Transactions)", "Medium", "Zoho, TCS Digital",
            "Maximize total profit with unlimited buy/sell transactions.", "Input: [7, 1, 5, 3, 6, 4] -> Output: 7 (4 + 3)",
            "Greedy strategy: Collect every positive price difference between consecutive days.",
            "def max_profit_multi(prices):\n    return sum(max(0, prices[i] - prices[i-1]) for i in range(1, len(prices)))\nprint(max_profit_multi([7, 1, 5, 3, 6, 4]))  # 7",
            "Time: O(n), Space: O(1)", "Decreasing prices, single day array", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            46, "Move Zeroes to End In-Place", "Easy", "Wipro, HCLTech",
            "Move all 0's to the end of the array while preserving relative order of non-zeros.", "Input: [0, 1, 0, 3, 12] -> Output: [1, 3, 12, 0, 0]",
            "Pointer k tracks position to insert next non-zero. Fill remainder with zeros.",
            "def move_zeroes(nums):\n    k = 0\n    for x in nums:\n        if x != 0: nums[k] = x; k += 1\n    for i in range(k, len(nums)): nums[i] = 0\n    return nums\nprint(move_zeroes([0, 1, 0, 3, 12]))  # [1, 3, 12, 0, 0]",
            "Time: O(n), Space: O(1)", "No zeros, all zeros", styles
        )
    ]
    pages.append(p)

    # Page 120: Prob 47, 48, 49
    p = [
        create_section_banner("Arrays: Missing Numbers, Floyd's Tortoise & Second Largest", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            47, "Missing Number in Array [0 to n]", "Easy", "TCS, Wipro, Accenture",
            "Find the only number in range [0, n] missing from array.", "Input: [3, 0, 1] -> Output: 2",
            "Use XOR: XOR of all elements with all indices 0..n cancels pairs, leaving missing.",
            "def missing_number(nums):\n    res = len(nums)\n    for i, x in enumerate(nums):\n        res ^= i ^ x\n    return res\nprint(missing_number([3, 0, 1]))  # 2",
            "Time: O(n), Space: O(1)", "Missing number is 0, missing number is n", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            48, "Find Duplicate Number (Floyd's Tortoise and Hare)", "Medium", "Zoho, TCS Digital",
            "Array of n+1 integers where each is between 1 and n. Find duplicate in O(1) space.", "Input: [1, 3, 4, 2, 2] -> Output: 2",
            "Treat array as linked list where nums[i] is next pointer. Find cycle intersection.",
            "def find_duplicate(nums):\n    slow = nums[0]; fast = nums[0]\n    while True:\n        slow = nums[slow]; fast = nums[nums[fast]]\n        if slow == fast: break\n    slow = nums[0]\n    while slow != fast:\n        slow = nums[slow]; fast = nums[fast]\n    return slow\nprint(find_duplicate([1, 3, 4, 2, 2]))  # 2",
            "Time: O(n), Space: O(1)", "Duplicate appears multiple times", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            49, "Find Second Largest Element in Array", "Easy", "Accenture, HCLTech",
            "Find second largest distinct element without sorting.", "Input: [12, 35, 1, 10, 34, 1] -> Output: 34",
            "Single pass tracking first and second max values.",
            "def second_largest(nums):\n    first = second = float('-inf')\n    for x in nums:\n        if x > first:\n            second = first; first = x\n        elif x > second and x != first:\n            second = x\n    return second if second != float('-inf') else -1\nprint(second_largest([12, 35, 1, 10, 34, 1]))  # 34",
            "Time: O(n), Space: O(1)", "All elements equal, array of length < 2", styles
        )
    ]
    pages.append(p)

    # Page 121: Prob 50, 51
    p = [
        create_section_banner("Arrays: Array Rotation & Kadane's Algorithm", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            50, "Rotate Array by K Positions (Reversal Algorithm)", "Medium", "Zoho, TCS, Wipro",
            "Rotate array to the right by k steps in O(1) extra space.", "Input: nums = [1, 2, 3, 4, 5, 6, 7], k = 3 -> Output: [5, 6, 7, 1, 2, 3, 4]",
            "Reverse entire array, reverse first k elements, then reverse remaining n-k elements.",
            "def rotate_array(nums, k):\n    n = len(nums); k %= n\n    def rev(l, r):\n        while l < r:\n            nums[l], nums[r] = nums[r], nums[l]\n            l += 1; r -= 1\n    rev(0, n - 1)\n    rev(0, k - 1)\n    rev(k, n - 1)\n    return nums\nprint(rotate_array([1, 2, 3, 4, 5, 6, 7], 3))",
            "Time: O(n), Space: O(1)", "k = 0, k >= n", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            51, "Maximum Subarray Sum (Kadane's Algorithm)", "Medium", "All Top Recruiters",
            "Find contiguous subarray with the largest sum.", "Input: [-2, 1, -3, 4, -1, 2, 1, -5, 4] -> Output: 6 ([4, -1, 2, 1])",
            "Maintain current_sum = max(x, current_sum + x) and global_max = max(global_max, current_sum).",
            "def max_sub_array(nums):\n    cur = max_sum = nums[0]\n    for x in nums[1:]:\n        cur = max(x, cur + x)\n        max_sum = max(max_sum, cur)\n    return max_sum\nprint(max_sub_array([-2, 1, -3, 4, -1, 2, 1, -5, 4]))  # 6",
            "Time: O(n), Space: O(1)", "All negative numbers (returns largest negative)", styles
        )
    ]
    pages.append(p)

    # Page 122: Prob 52, 53
    p = [
        create_section_banner("Arrays: Dutch National Flag & Boyer-Moore Voting", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            52, "Sort Colors (Dutch National Flag 3-Way Partition)", "Medium", "Zoho, TCS Digital",
            "Sort an array of 0s, 1s, and 2s in-place in a single pass.", "Input: [2, 0, 2, 1, 1, 0] -> Output: [0, 0, 1, 1, 2, 2]",
            "Three pointers (low, mid, high). Swap 0s to low, 2s to high, leaving 1s in middle.",
            "def sort_colors(nums):\n    low, mid, high = 0, 0, len(nums) - 1\n    while mid <= high:\n        if nums[mid] == 0:\n            nums[low], nums[mid] = nums[mid], nums[low]\n            low += 1; mid += 1\n        elif nums[mid] == 1:\n            mid += 1\n        else:\n            nums[mid], nums[high] = nums[high], nums[mid]\n            high -= 1\n    return nums\nprint(sort_colors([2, 0, 2, 1, 1, 0]))  # [0, 0, 1, 1, 2, 2]",
            "Time: O(n), Space: O(1)", "Array with only one or two colors", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            53, "Majority Element (> n/2) (Boyer-Moore Voting)", "Easy", "Accenture, Wipro",
            "Find element appearing strictly more than n/2 times in O(1) space.", "Input: [2, 2, 1, 1, 1, 2, 2] -> Output: 2",
            "Maintain candidate and count. Increment count if same, decrement if different.",
            "def majority_element(nums):\n    cand, count = None, 0\n    for x in nums:\n        if count == 0: cand = x\n        count += 1 if x == cand else -1\n    return cand\nprint(majority_element([2, 2, 1, 1, 1, 2, 2]))  # 2",
            "Time: O(n), Space: O(1)", "Array of size 1", styles
        )
    ]
    pages.append(p)

    # Page 123: Prob 54, 55
    p = [
        create_section_banner("Arrays: In-Place Merging & 3Sum Algorithm", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            54, "Merge Sorted Arrays In-Place", "Easy", "Zoho, TCS",
            "Merge nums2 into nums1 (which has capacity m+n) in sorted order.", "Input: nums1=[1,2,3,0,0,0], m=3, nums2=[2,5,6], n=3 -> [1,2,2,3,5,6]",
            "Iterate from end (p1=m-1, p2=n-1, p=m+n-1) to avoid overwriting elements.",
            "def merge_sorted(nums1, m, nums2, n):\n    p1, p2, p = m - 1, n - 1, m + n - 1\n    while p1 >= 0 and p2 >= 0:\n        if nums1[p1] > nums2[p2]:\n            nums1[p] = nums1[p1]; p1 -= 1\n        else:\n            nums1[p] = nums2[p2]; p2 -= 1\n        p -= 1\n    nums1[:p2 + 1] = nums2[:p2 + 1]\n    return nums1\nprint(merge_sorted([1,2,3,0,0,0], 3, [2,5,6], 3))",
            "Time: O(m + n), Space: O(1)", "m = 0, n = 0", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            55, "3Sum (Three Elements Adding to Zero)", "Medium", "TCS Digital, Zoho Adv",
            "Find all unique triplets [nums[i], nums[j], nums[k]] that sum to 0.", "Input: [-1, 0, 1, 2, -1, -4] -> [[-1, -1, 2], [-1, 0, 1]]",
            "Sort array. Loop first element; use two pointers for remaining two. Skip duplicate values.",
            "def three_sum(nums):\n    nums.sort(); res = []\n    for i in range(len(nums) - 2):\n        if i > 0 and nums[i] == nums[i-1]: continue\n        l, r = i + 1, len(nums) - 1\n        while l < r:\n            s = nums[i] + nums[l] + nums[r]\n            if s == 0:\n                res.append([nums[i], nums[l], nums[r]])\n                while l < r and nums[l] == nums[l+1]: l += 1\n                while l < r and nums[r] == nums[r-1]: r -= 1\n                l += 1; r -= 1\n            elif s < 0: l += 1\n            else: r -= 1\n    return res\nprint(three_sum([-1, 0, 1, 2, -1, -4]))",
            "Time: O(n^2), Space: O(1) (excluding result)", "No triplets sum to zero, array with all zeros", styles
        )
    ]
    pages.append(p)

    # Page 124: Prob 56, 57
    p = [
        create_section_banner("Arrays: Container With Most Water & Trapping Rain Water", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            56, "Container With Most Water", "Medium", "Accenture, Zoho, TCS",
            "Find two vertical lines that form container holding most water.", "Input: [1, 8, 6, 2, 5, 4, 8, 3, 7] -> Output: 49",
            "Two pointers at extremes. Water = (r - l) * min(h[l], h[r]). Always advance pointer with smaller height.",
            "def max_area(height):\n    l, r, max_w = 0, len(height) - 1, 0\n    while l < r:\n        w = (r - l) * min(height[l], height[r])\n        max_w = max(max_w, w)\n        if height[l] < height[r]: l += 1\n        else: r -= 1\n    return max_w\nprint(max_area([1, 8, 6, 2, 5, 4, 8, 3, 7]))  # 49",
            "Time: O(n), Space: O(1)", "Two lines only, all equal heights", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            57, "Trapping Rain Water (Two Pointers)", "Hard", "Zoho Advanced, TCS Prime",
            "Compute total water trapped between elevation bars after raining.", "Input: [0,1,0,2,1,0,1,3,2,1,2,1] -> Output: 6",
            "Maintain left_max and right_max. Advance pointer with smaller max; trapped water = max - height.",
            "def trap(height):\n    if not height: return 0\n    l, r = 0, len(height) - 1\n    l_max, r_max, water = height[l], height[r], 0\n    while l < r:\n        if l_max < r_max:\n            l += 1; l_max = max(l_max, height[l]); water += l_max - height[l]\n        else:\n            r -= 1; r_max = max(r_max, height[r]); water += r_max - height[r]\n    return water\nprint(trap([0,1,0,2,1,0,1,3,2,1,2,1]))  # 6",
            "Time: O(n), Space: O(1)", "Strictly ascending/descending terrain", styles
        )
    ]
    pages.append(p)

    # Page 125: Prob 58, 59
    p = [
        create_section_banner("Arrays: Product Except Self & Prefix Sum Hashing", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            58, "Product of Array Except Self", "Medium", "TCS, Zoho, Wipro",
            "Return array where output[i] is product of all elements except nums[i], without division.", "Input: [1, 2, 3, 4] -> Output: [24, 12, 8, 6]",
            "Pass 1: Store prefix products in output. Pass 2: Multiply by running suffix product.",
            "def product_except_self(nums):\n    n = len(nums); res = [1] * n\n    prefix = 1\n    for i in range(n):\n        res[i] = prefix; prefix *= nums[i]\n    suffix = 1\n    for i in range(n - 1, -1, -1):\n        res[i] *= suffix; suffix *= nums[i]\n    return res\nprint(product_except_self([1, 2, 3, 4]))  # [24, 12, 8, 6]",
            "Time: O(n), Space: O(1) extra space", "Array with single zero, multiple zeros", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            59, "Subarray Sum Equals K (Prefix Sum Hash Map)", "Medium", "Accenture, Zoho, TCS",
            "Find total number of contiguous subarrays whose sum equals k.", "Input: nums = [1, 1, 1], k = 2 -> Output: 2",
            "Prefix sum property: sum(i..j) = pref[j] - pref[i-1] = k &rarr; pref[i-1] = pref[j] - k. Store prefix counts.",
            "def subarray_sum(nums, k):\n    counts = {0: 1}; cur_sum = total = 0\n    for x in nums:\n        cur_sum += x\n        if (cur_sum - k) in counts:\n            total += counts[cur_sum - k]\n        counts[cur_sum] = counts.get(cur_sum, 0) + 1\n    return total\nprint(subarray_sum([1, 1, 1], 2))  # 2",
            "Time: O(n), Space: O(n)", "Negative numbers, k = 0", styles
        )
    ]
    pages.append(p)

    # Page 126: Prob 60 & 60B
    p = [
        create_section_banner("Arrays: Maximum Product Subarray & Next Permutation", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            60, "Maximum Product Subarray", "Medium", "TCS Digital, Zoho",
            "Find contiguous subarray with largest product.", "Input: [2, 3, -2, 4] -> Output: 6 ([2, 3])",
            "Track both cur_max and cur_min because a negative times cur_min can become new max.",
            "def max_product(nums):\n    res = cur_max = cur_min = nums[0]\n    for x in nums[1:]:\n        if x < 0: cur_max, cur_min = cur_min, cur_max\n        cur_max = max(x, cur_max * x)\n        cur_min = min(x, cur_min * x)\n        res = max(res, cur_max)\n    return res\nprint(max_product([2, 3, -2, 4]))  # 6",
            "Time: O(n), Space: O(1)", "Single element, zeros in array, odd negative numbers", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            "60B", "Next Permutation", "Medium", "Zoho Advanced, TCS",
            "Rearrange numbers into lexicographically next greater permutation in-place.", "Input: [1, 2, 3] -> Output: [1, 3, 2] | Input: [3, 2, 1] -> [1, 2, 3]",
            "Find first decreasing element from right i; find successor j > i with nums[j] > nums[i]; swap; reverse from i+1.",
            "def next_permutation(nums):\n    i = len(nums) - 2\n    while i >= 0 and nums[i] >= nums[i + 1]: i -= 1\n    if i >= 0:\n        j = len(nums) - 1\n        while nums[j] <= nums[i]: j -= 1\n        nums[i], nums[j] = nums[j], nums[i]\n    nums[i + 1:] = reversed(nums[i + 1:])\n    return nums\nprint(next_permutation([1, 2, 3]))  # [1, 3, 2]",
            "Time: O(n), Space: O(1)", "Strictly descending array (returns sorted ascending)", styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # SECTION 5.5: HASHING & DICTIONARIES (PAGES 127 - 131) -> Prob 61 to 73
    # -------------------------------------------------------------------------
    # Page 127: Prob 61, 62, 63
    p = [
        create_header_banner("Hashing & Hash Tables", "Section 5.5: Sets, Hash Maps & Frequency Analysis", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            61, "Contains Duplicate", "Easy", "Wipro, HCLTech",
            "Return True if any value appears at least twice in the array.", "Input: [1, 2, 3, 1] -> Output: True",
            "Compare length of array with length of unique set.",
            "def contains_duplicate(nums):\n    return len(nums) != len(set(nums))\nprint(contains_duplicate([1, 2, 3, 1]))  # True",
            "Time: O(n), Space: O(n)", "All unique elements, empty array", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            62, "Intersection of Two Arrays", "Easy", "Accenture, TCS",
            "Find common unique elements between two integer arrays.", "Input: nums1 = [1,2,2,1], nums2 = [2,2] -> Output: [2]",
            "Convert both arrays to sets and compute mathematical set intersection.",
            "def intersection(nums1, nums2):\n    return list(set(nums1) & set(nums2))\nprint(intersection([1,2,2,1], [2,2]))  # [2]",
            "Time: O(n + m), Space: O(n + m)", "Disjoint arrays, one empty array", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            63, "Single Number (Every other element twice)", "Easy", "All Companies",
            "Find element appearing once where every other element appears twice.", "Input: [4, 1, 2, 1, 2] -> Output: 4",
            "XOR all elements. Duplicate pairs cancel to 0; unique element remains.",
            "def single_number(nums):\n    ans = 0\n    for x in nums: ans ^= x\n    return ans\nprint(single_number([4, 1, 2, 1, 2]))  # 4",
            "Time: O(n), Space: O(1)", "Single element array", styles
        )
    ]
    pages.append(p)

    # Page 128: Prob 64, 65
    p = [
        create_section_banner("Hashing: Longest Consecutive Sequence & Zero Sum Subarrays", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            64, "Longest Consecutive Sequence in O(n)", "Medium", "Zoho, TCS Digital",
            "Find length of longest consecutive elements sequence in unsorted array.", "Input: [100, 4, 200, 1, 3, 2] -> Output: 4 ([1, 2, 3, 4])",
            "Put numbers in set. Only start counting sequence if (x - 1) is NOT in set (start of sequence).",
            "def longest_consecutive(nums):\n    num_set = set(nums); max_streak = 0\n    for x in num_set:\n        if (x - 1) not in num_set:\n            cur = x; streak = 1\n            while (cur + 1) in num_set:\n                cur += 1; streak += 1\n            max_streak = max(max_streak, streak)\n    return max_streak\nprint(longest_consecutive([100, 4, 200, 1, 3, 2]))  # 4",
            "Time: O(n), Space: O(n)", "Empty array, duplicate values", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            65, "Subarray with 0 Sum", "Medium", "Accenture, Wipro",
            "Determine if there is a contiguous subarray with sum equal to 0.", "Input: [4, 2, -3, 1, 6] -> Output: True ([2, -3, 1])",
            "If prefix sum repeats or equals 0, then elements between sum to 0.",
            "def has_zero_sum_subarray(nums):\n    seen = set(); cur = 0\n    for x in nums:\n        cur += x\n        if cur == 0 or cur in seen: return True\n        seen.add(cur)\n    return False\nprint(has_zero_sum_subarray([4, 2, -3, 1, 6]))  # True",
            "Time: O(n), Space: O(n)", "Array with a 0 element, no zero-sum subarray", styles
        )
    ]
    pages.append(p)

    # Page 129: Prob 66, 67, 68
    p = [
        create_section_banner("Hashing: Isomorphism, Pattern Matching & Top K Elements", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            66, "Isomorphic Strings", "Easy", "TCS, Zoho",
            "Determine if characters in s can be replaced to get t bijectively.", "Input: s = 'egg', t = 'add' -> Output: True",
            "Check that mapping from s to t and t to s are both 1-to-1.",
            "def is_isomorphic(s, t):\n    return len(set(zip(s, t))) == len(set(s)) == len(set(t))\nprint(is_isomorphic('egg', 'add'))  # True\nprint(is_isomorphic('foo', 'bar'))  # False",
            "Time: O(n), Space: O(1) (ASCII size)", "Unequal lengths, different character frequencies", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            67, "Word Pattern Matching", "Easy", "Accenture, Wipro",
            "Check if string s follows the pattern of words.", "Input: pattern = 'abba', s = 'dog cat cat dog' -> True",
            "Split s into words. Validate bijection between pattern characters and words.",
            "def word_pattern(pattern, s):\n    words = s.split()\n    if len(pattern) != len(words): return False\n    return len(set(zip(pattern, words))) == len(set(pattern)) == len(set(words))\nprint(word_pattern('abba', 'dog cat cat dog'))  # True",
            "Time: O(n), Space: O(n)", "Word count differs from pattern length", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            68, "Top K Frequent Elements (Bucket Sort)", "Medium", "Zoho, TCS Digital",
            "Find the k most frequent elements in an array in O(n) time.", "Input: nums = [1,1,1,2,2,3], k = 2 -> Output: [1, 2]",
            "Count frequencies. Create buckets where index = frequency. Iterate buckets from end.",
            "from collections import Counter\ndef top_k_frequent(nums, k):\n    counts = Counter(nums)\n    buckets = [[] for _ in range(len(nums) + 1)]\n    for val, freq in counts.items(): buckets[freq].append(val)\n    res = []\n    for b in reversed(buckets):\n        for val in b:\n            res.append(val)\n            if len(res) == k: return res\nprint(top_k_frequent([1,1,1,2,2,3], 2))  # [1, 2]",
            "Time: O(n), Space: O(n)", "k = 1, all elements distinct", styles
        )
    ]
    pages.append(p)

    # Page 130: Prob 69, 70
    p = [
        create_section_banner("Hashing: O(1) Data Structures & LRU Cache Design", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            69, "Insert Delete GetRandom O(1)", "Medium", "Zoho Advanced, TCS Prime",
            "Design randomized set supporting insert, remove, getRandom in average O(1).", "RandomizedSet: insert(1), remove(2), getRandom()",
            "Combine dynamic array (for O(1) random index) and hash map (value -> index). On delete, swap with last element.",
            "import random\nclass RandomizedSet:\n    def __init__(self):\n        self.nums = []; self.idx_map = {}\n    def insert(self, val):\n        if val in self.idx_map: return False\n        self.idx_map[val] = len(self.nums)\n        self.nums.append(val); return True\n    def remove(self, val):\n        if val not in self.idx_map: return False\n        idx = self.idx_map[val]; last = self.nums[-1]\n        self.nums[idx] = last; self.idx_map[last] = idx\n        self.nums.pop(); del self.idx_map[val]; return True\n    def get_random(self):\n        return random.choice(self.nums)",
            "Time: O(1) amortized all ops, Space: O(n)", "Removing element from 1-element set", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            70, "LRU Cache Design (Least Recently Used)", "Medium", "Zoho Round 3, TCS Digital",
            "Design cache with capacity limit that evicts least recently accessed items in O(1).", "get(key), put(key, value) in O(1)",
            "Use OrderedDict (or Hash Map + Doubly Linked List). Move accessed keys to end.",
            "from collections import OrderedDict\nclass LRUCache:\n    def __init__(self, capacity: int):\n        self.cap = capacity; self.cache = OrderedDict()\n    def get(self, key: int) -> int:\n        if key not in self.cache: return -1\n        self.cache.move_to_end(key)\n        return self.cache[key]\n    def put(self, key: int, value: int) -> None:\n        if key in self.cache: self.cache.move_to_end(key)\n        self.cache[key] = value\n        if len(self.cache) > self.cap: self.cache.popitem(last=False)",
            "Time: O(1) for both get and put, Space: O(capacity)", "Updating existing key, capacity = 1", styles
        )
    ]
    pages.append(p)

    # Page 131: Prob 71, 72, 73
    p = [
        create_section_banner("Hashing: Ransom Notes, Jewels & Continuous Subarrays", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            71, "Ransom Note", "Easy", "Wipro, HCLTech",
            "Check if ransomNote can be constructed using characters from magazine.", "Input: ransomNote = 'aa', magazine = 'aab' -> Output: True",
            "Compare character count frequencies: magazine must have >= count for every char.",
            "from collections import Counter\ndef can_construct(ransomNote, magazine):\n    r_cnt, m_cnt = Counter(ransomNote), Counter(magazine)\n    return all(m_cnt[ch] >= count for ch, count in r_cnt.items())\nprint(can_construct('aa', 'aab'))  # True",
            "Time: O(m + n), Space: O(1) (at most 26 letters)", "Magazine shorter than note", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            72, "Jewels and Stones", "Easy", "Accenture, TCS",
            "Count how many stones you have that are also jewels.", "Input: jewels = 'aA', stones = 'aAAbbbb' -> Output: 3",
            "Convert jewels to set for O(1) lookups. Count occurrences in stones.",
            "def num_jewels_in_stones(jewels, stones):\n    j_set = set(jewels)\n    return sum(1 for s in stones if s in j_set)\nprint(num_jewels_in_stones('aA', 'aAAbbbb'))  # 3",
            "Time: O(j + s), Space: O(j)", "No jewels match stones", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            73, "Continuous Subarray Sum (Modulo K)", "Medium", "Zoho, TCS Digital",
            "Check if array has subarray of length >= 2 whose sum is multiple of k.", "Input: nums = [23, 2, 4, 6, 7], k = 6 -> Output: True ([2, 4])",
            "Prefix sum modulo k: If (prefix % k) repeats at index j > i + 1, subarray sum is multiple of k.",
            "def check_subarray_sum(nums, k):\n    rem_map = {0: -1}; cur = 0\n    for i, x in enumerate(nums):\n        cur += x; rem = cur % k\n        if rem in rem_map:\n            if i - rem_map[rem] >= 2: return True\n        else: rem_map[rem] = i\n    return False\nprint(check_subarray_sum([23, 2, 4, 6, 7], 6))  # True",
            "Time: O(n), Space: O(min(n, k))", "Consecutive zeros ([0, 0]), array of size 1", styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # SECTION 5.6: STACKS, QUEUES & LINKED LISTS (PAGES 132 - 136) -> Prob 74 to 85
    # -------------------------------------------------------------------------
    # Page 132: Prob 74, 75, 76
    p = [
        create_header_banner("Stacks, Queues & Linked Lists", "Section 5.6: Balanced Brackets, Queue via Stacks & Min-Stack", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            74, "Valid Parentheses (Balanced Brackets)", "Easy", "All Companies",
            "Determine if string of brackets '()[]{}' is valid.", "Input: '()[]{}' -> True | Input: '(]' -> False",
            "Use stack. Push expected closing bracket on seeing open bracket; verify match on closing.",
            "def is_valid(s):\n    stack = []; match = {')': '(', ']': '[', '}': '{'}\n    for c in s:\n        if c in match:\n            if not stack or stack.pop() != match[c]: return False\n        else: stack.append(c)\n    return len(stack) == 0\nprint(is_valid('()[]{}'))  # True",
            "Time: O(n), Space: O(n)", "Odd length string, starts with closing bracket", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            75, "Implement Queue using Stacks", "Easy", "Zoho, TCS",
            "Implement FIFO queue operations using two LIFO stacks.", "push(x), pop(), peek(), empty()",
            "Use stack_in for push, stack_out for pop/peek. Transfer elements only when stack_out is empty.",
            "class MyQueue:\n    def __init__(self):\n        self.s_in = []; self.s_out = []\n    def push(self, x):\n        self.s_in.append(x)\n    def pop(self):\n        self.peek(); return self.s_out.pop()\n    def peek(self):\n        if not self.s_out:\n            while self.s_in: self.s_out.append(self.s_in.pop())\n        return self.s_out[-1]\n    def empty(self):\n        return not self.s_in and not self.s_out",
            "Time: O(1) amortized per op, Space: O(n)", "Consecutive pops, empty check", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            76, "Min Stack in O(1) Time", "Medium", "Accenture, Wipro",
            "Design a stack that supports push, pop, top, and retrieving minimum element in O(1).", "push(-2), push(0), push(-3), getMin() -> -3",
            "Store tuples (val, current_min) in stack or maintain separate min_stack.",
            "class MinStack:\n    def __init__(self):\n        self.stack = []\n    def push(self, val):\n        cur_min = min(val, self.stack[-1][1]) if self.stack else val\n        self.stack.append((val, cur_min))\n    def pop(self):\n        return self.stack.pop()[0]\n    def top(self):\n        return self.stack[-1][0]\n    def get_min(self):\n        return self.stack[-1][1]",
            "Time: O(1) all operations, Space: O(n)", "Popping the minimum element", styles
        )
    ]
    pages.append(p)

    # Page 133: Prob 77, 78
    p = [
        create_section_banner("Stacks: Monotonic Stack Patterns (Next Greater & Temperatures)", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            77, "Next Greater Element I", "Medium", "Zoho, TCS Digital",
            "For each element, find the next strictly greater element to its right.", "Input: [4, 5, 2, 25] -> Output: [5, 25, 25, -1]",
            "Traverse with monotonic decreasing stack. Pop elements when current number is greater.",
            "def next_greater_element(nums):\n    res = [-1] * len(nums); stack = []\n    for i, x in enumerate(nums):\n        while stack and nums[stack[-1]] < x:\n            res[stack.pop()] = x\n        stack.append(i)\n    return res\nprint(next_greater_element([4, 5, 2, 25]))  # [5, 25, 25, -1]",
            "Time: O(n), Space: O(n)", "Strictly decreasing array (all -1)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            78, "Daily Temperatures (Days to Warmer Day)", "Medium", "Accenture, TCS",
            "For each day, find how many days to wait until a warmer temperature appears.", "Input: [73,74,75,71,69,72,76,73] -> Output: [1,1,4,2,1,1,0,0]",
            "Monotonic stack storing indices of temperatures waiting for a warmer day.",
            "def daily_temperatures(T):\n    ans = [0] * len(T); stack = []\n    for i, temp in enumerate(T):\n        while stack and T[stack[-1]] < temp:\n            prev_idx = stack.pop()\n            ans[prev_idx] = i - prev_idx\n        stack.append(i)\n    return ans\nprint(daily_temperatures([73,74,75,71,69,72,76,73]))",
            "Time: O(n), Space: O(n)", "No warmer day in future (output 0)", styles
        )
    ]
    pages.append(p)

    # Page 134: Prob 79, 80
    p = [
        create_section_banner("Linked Lists: Pointer Reversal & Floyd's Cycle Detection", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            79, "Reverse a Singly Linked List", "Easy", "All Companies",
            "Reverse a singly linked list in-place and return new head.", "Input: 1 -> 2 -> 3 -> 4 -> 5 -> None -> Output: 5 -> 4 -> 3 -> 2 -> 1",
            "Iterate with three pointers: prev=None, curr=head, next_node.",
            "class ListNode:\n    def __init__(self, val=0, next=None):\n        self.val = val; self.next = next\ndef reverse_list(head):\n    prev = None; curr = head\n    while curr:\n        nxt = curr.next\n        curr.next = prev\n        prev = curr\n        curr = nxt\n    return prev  # New head",
            "Time: O(n), Space: O(1)", "Empty list, single node list", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            80, "Detect Cycle in Linked List (Floyd's Cycle)", "Easy", "TCS, Zoho, Wipro",
            "Determine if linked list has a cycle.", "Input: 3 -> 2 -> 0 -> -4 -> points back to 2 -> True",
            "Two pointers (slow moves 1 step, fast moves 2 steps). If fast reaches None, no cycle. If fast meets slow, cycle exists.",
            "def has_cycle(head):\n    slow = fast = head\n    while fast and fast.next:\n        slow = slow.next; fast = fast.next.next\n        if slow == fast: return True\n    return False",
            "Time: O(n), Space: O(1)", "Single node pointing to itself, empty list", styles
        )
    ]
    pages.append(p)

    # Page 135: Prob 81, 82
    p = [
        create_section_banner("Linked Lists: Merging Sorted Lists & Removing Nth Node", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            81, "Merge Two Sorted Linked Lists", "Easy", "TCS, Zoho, Accenture",
            "Merge two sorted linked lists into one sorted list.", "Input: l1 = [1,2,4], l2 = [1,3,4] -> Output: [1,1,2,3,4,4]",
            "Use dummy head node. Compare heads of l1 and l2, appending smaller node each step.",
            "def merge_two_lists(l1, l2):\n    dummy = cur = ListNode(0)\n    while l1 and l2:\n        if l1.val < l2.val:\n            cur.next = l1; l1 = l1.next\n        else:\n            cur.next = l2; l2 = l2.next\n        cur = cur.next\n    cur.next = l1 or l2\n    return dummy.next",
            "Time: O(n + m), Space: O(1)", "One list is empty, both empty", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            82, "Remove Nth Node From End of List", "Medium", "Zoho, Wipro",
            "Remove nth node from end in a single pass.", "Input: [1, 2, 3, 4, 5], n = 2 -> Output: [1, 2, 3, 5]",
            "Advance fast pointer n+1 steps ahead of slow pointer (with dummy node), then advance both.",
            "def remove_nth_from_end(head, n):\n    dummy = ListNode(0, head)\n    slow = fast = dummy\n    for _ in range(n + 1): fast = fast.next\n    while fast:\n        slow = slow.next; fast = fast.next\n    slow.next = slow.next.next\n    return dummy.next",
            "Time: O(length), Space: O(1)", "Removing head node (n == length)", styles
        )
    ]
    pages.append(p)

    # Page 136: Prob 83, 84, 85
    p = [
        create_section_banner("Linked Lists: Intersections, Palindromes & Middle Node", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            83, "Intersection of Two Linked Lists", "Easy", "Accenture, TCS",
            "Find node where two singly linked lists intersect.", "Input: ListA and ListB intersecting at node C1",
            "Traverse ptrA and ptrB. When either reaches end, redirect to opposite list head. They meet at intersection in 2 passes.",
            "def get_intersection_node(headA, headB):\n    if not headA or not headB: return None\n    a, b = headA, headB\n    while a != b:\n        a = headB if not a else a.next\n        b = headA if not b else b.next\n    return a",
            "Time: O(m + n), Space: O(1)", "Lists do not intersect (both reach None)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            84, "Palindrome Linked List in O(1) Space", "Medium", "Zoho, TCS Digital",
            "Check if singly linked list values form a palindrome.", "Input: 1 -> 2 -> 2 -> 1 -> True",
            "Find middle with slow/fast pointers; reverse second half; compare with first half.",
            "def is_palindrome_list(head):\n    # Find mid, reverse second half, compare\n    slow = fast = head\n    while fast and fast.next:\n        slow = slow.next; fast = fast.next.next\n    prev = None\n    while slow: nxt = slow.next; slow.next = prev; prev = slow; slow = nxt\n    while prev:\n        if head.val != prev.val: return False\n        head = head.next; prev = prev.next\n    return True",
            "Time: O(n), Space: O(1)", "Odd length list, single node list", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            85, "Middle of the Linked List", "Easy", "HCLTech, Wipro",
            "Return the middle node (or second middle if even).", "Input: [1, 2, 3, 4, 5] -> Output: Node 3",
            "Fast pointer moves 2 steps, slow moves 1 step. When fast reaches end, slow is at middle.",
            "def middle_node(head):\n    slow = fast = head\n    while fast and fast.next:\n        slow = slow.next; fast = fast.next.next\n    return slow",
            "Time: O(n), Space: O(1)", "Even vs odd length lists", styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # SECTION 5.7: SEARCHING, SORTING & RECURSION (PAGES 137 - 140) -> Prob 86 to 95
    # -------------------------------------------------------------------------
    # Page 137: Prob 86, 87
    p = [
        create_header_banner("Searching & Sorting Algorithms", "Section 5.7: Binary Search Mastery & Rotated Arrays", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            86, "Binary Search (Iterative Implementation)", "Easy", "All Companies",
            "Search for target in sorted array; return index or -1.", "Input: [-1, 0, 3, 5, 9, 12], target = 9 -> Output: 4",
            "Maintain search range [low, high]. Compare target with middle element.",
            "def binary_search(nums, target):\n    low, high = 0, len(nums) - 1\n    while low <= high:\n        mid = low + (high - low) // 2\n        if nums[mid] == target: return mid\n        elif nums[mid] < target: low = mid + 1\n        else: high = mid - 1\n    return -1\nprint(binary_search([-1, 0, 3, 5, 9, 12], 9))  # 4",
            "Time: O(log n), Space: O(1)", "Target not in array, target at extremes", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            87, "Search in Rotated Sorted Array", "Medium", "Zoho, TCS Digital, Accenture",
            "Search for target in sorted array rotated at unknown pivot.", "Input: nums = [4, 5, 6, 7, 0, 1, 2], target = 0 -> Output: 4",
            "In every rotated sorted array, at least one half [low..mid] or [mid..high] is strictly sorted.",
            "def search_rotated(nums, target):\n    l, r = 0, len(nums) - 1\n    while l <= r:\n        mid = (l + r) // 2\n        if nums[mid] == target: return mid\n        if nums[l] <= nums[mid]: # Left half sorted\n            if nums[l] <= target < nums[mid]: r = mid - 1\n            else: l = mid + 1\n        else: # Right half sorted\n            if nums[mid] < target <= nums[r]: l = mid + 1\n            else: r = mid - 1\n    return -1\nprint(search_rotated([4, 5, 6, 7, 0, 1, 2], 0))  # 4",
            "Time: O(log n), Space: O(1)", "Array rotated 0 times (standard sorted)", styles
        )
    ]
    pages.append(p)

    # Page 138: Prob 88, 89
    p = [
        create_section_banner("Searching: First/Last Positions & Search Insert Position", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            88, "First and Last Position in Sorted Array", "Medium", "TCS, Zoho",
            "Find starting and ending position of a given target value.", "Input: nums = [5, 7, 7, 8, 8, 10], target = 8 -> Output: [3, 4]",
            "Run binary search twice: once searching left boundary, once searching right boundary.",
            "def search_range(nums, target):\n    def find_bound(is_first):\n        l, r, ans = 0, len(nums) - 1, -1\n        while l <= r:\n            mid = (l + r) // 2\n            if nums[mid] == target:\n                ans = mid\n                if is_first: r = mid - 1\n                else: l = mid + 1\n            elif nums[mid] < target: l = mid + 1\n            else: r = mid - 1\n        return ans\n    return [find_bound(True), find_bound(False)]\nprint(search_range([5, 7, 7, 8, 8, 10], 8))  # [3, 4]",
            "Time: O(log n), Space: O(1)", "Target occurs once, target not found ([-1, -1])", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            89, "Search Insert Position", "Easy", "Wipro, HCLTech",
            "Find target index or where it would be inserted in order.", "Input: nums = [1, 3, 5, 6], target = 5 -> Output: 2 | target = 2 -> Output: 1",
            "Standard binary search. If not found, `low` is the exact insertion index.",
            "def search_insert(nums, target):\n    l, r = 0, len(nums) - 1\n    while l <= r:\n        mid = (l + r) // 2\n        if nums[mid] == target: return mid\n        elif nums[mid] < target: l = mid + 1\n        else: r = mid - 1\n    return l\nprint(search_insert([1, 3, 5, 6], 5))  # 2\nprint(search_insert([1, 3, 5, 6], 2))  # 1",
            "Time: O(log n), Space: O(1)", "Insert at 0, insert at n", styles
        )
    ]
    pages.append(p)

    # Page 139: Prob 90, 91
    p = [
        create_section_banner("Sorting: Merge Sort & Quick Sort Implementations", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            90, "Merge Sort Implementation", "Medium", "TCS, Zoho, Accenture",
            "Sort an array using divide-and-conquer Merge Sort.", "Input: [38, 27, 43, 3, 9, 82, 10] -> Sorted array",
            "Recursively split array into halves; merge sorted halves using two pointers.",
            "def merge_sort(arr):\n    if len(arr) <= 1: return arr\n    mid = len(arr) // 2\n    left = merge_sort(arr[:mid]); right = merge_sort(arr[mid:])\n    res = []; i = j = 0\n    while i < len(left) and j < len(right):\n        if left[i] <= right[j]: res.append(left[i]); i += 1\n        else: res.append(right[j]); j += 1\n    res.extend(left[i:]); res.extend(right[j:])\n    return res\nprint(merge_sort([38, 27, 43, 3, 9, 82, 10]))",
            "Time: O(n log n) in all cases, Space: O(n)", "Already sorted array, reverse sorted", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            91, "Quick Sort with Lomuto Partition", "Medium", "Zoho, TCS",
            "Sort an array in-place using Quick Sort.", "Input: [10, 80, 30, 90, 40, 50, 70] -> Sorted array",
            "Choose pivot (last element); partition elements smaller to left, larger to right; recurse.",
            "def quick_sort(arr, low, high):\n    if low < high:\n        pi = partition(arr, low, high)\n        quick_sort(arr, low, pi - 1)\n        quick_sort(arr, pi + 1, high)\ndef partition(arr, low, high):\n    pivot = arr[high]; i = low\n    for j in range(low, high):\n        if arr[j] <= pivot:\n            arr[i], arr[j] = arr[j], arr[i]; i += 1\n    arr[i], arr[high] = arr[high], arr[i]\n    return i\narr = [10, 80, 30, 90, 40, 50, 70]; quick_sort(arr, 0, len(arr)-1); print(arr)",
            "Time: O(n log n) avg, O(n^2) worst, Space: O(log n)", "Duplicate elements, sorted array", styles
        )
    ]
    pages.append(p)

    # Page 140: Prob 92, 93, 94, 95 (Backtracking)
    p = [
        create_section_banner("Recursion & Backtracking: Subsets, Permutations & Combinations", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            92, "Generate Parentheses", "Medium", "Zoho, TCS Digital",
            "Generate all valid combinations of n pairs of parentheses.", "Input: n = 3 -> 5 combinations",
            "Backtrack: Add '(' if open < n; add ')' if close < open.",
            "def generate_parentheses(n):\n    res = []\n    def backtrack(s, open_c, close_c):\n        if len(s) == 2 * n: res.append(s); return\n        if open_c < n: backtrack(s + '(', open_c + 1, close_c)\n        if close_c < open_c: backtrack(s + ')', open_c, close_c + 1)\n    backtrack('', 0, 0); return res\nprint(generate_parentheses(3))",
            "Time: O(4^n / sqrt(n)) Catalan, Space: O(n)", "n = 1", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            93, "Subsets / Power Set", "Medium", "Accenture, Wipro",
            "Return all possible subsets (power set) of unique numbers.", "Input: [1, 2, 3] -> 8 subsets",
            "Decision at each index: include or exclude current element in path.",
            "def subsets(nums):\n    res = []\n    def backtrack(start, path):\n        res.append(path[:])\n        for i in range(start, len(nums)):\n            path.append(nums[i]); backtrack(i + 1, path); path.pop()\n    backtrack(0, []); return res\nprint(subsets([1, 2, 3]))",
            "Time: O(n * 2^n), Space: O(n)", "Empty list", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            94, "Permutations of Array", "Medium", "Zoho, TCS",
            "Return all permutations of an array of distinct integers.", "Input: [1, 2] -> [[1, 2], [2, 1]]",
            "Backtracking with visited boolean array or swapping in-place.",
            "def permute(nums):\n    res = []\n    def backtrack(path, remaining):\n        if not remaining: res.append(path); return\n        for i in range(len(remaining)):\n            backtrack(path + [remaining[i]], remaining[:i] + remaining[i+1:])\n    backtrack([], nums); return res\nprint(permute([1, 2]))",
            "Time: O(n * n!), Space: O(n)", "Single element", styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # SECTION 5.8: MATRIX & DYNAMIC PROGRAMMING (PAGES 141 - 145) -> Prob 96 - 105
    # -------------------------------------------------------------------------
    # Page 141: Prob 96, 97
    p = [
        create_header_banner("Matrix Operations & 2D Grids", "Section 5.8: Spiral Traversals, Rotations & Matrix Manipulation", "CHAPTER 5: CODING INTERVIEW", styles),
        Spacer(1, 4),
        make_compact_problem(
            96, "Spiral Matrix Traversal", "Medium", "Zoho, TCS Digital",
            "Return all elements of matrix in spiral order.", "Input: [[1,2,3],[4,5,6],[7,8,9]] -> [1,2,3,6,9,8,7,4,5]",
            "Maintain 4 boundaries: top, bottom, left, right. Traverse right, down, left, up, shrinking boundaries.",
            "def spiral_order(matrix):\n    res = []\n    top, bot = 0, len(matrix) - 1\n    left, right = 0, len(matrix[0]) - 1\n    while top <= bot and left <= right:\n        for c in range(left, right + 1): res.append(matrix[top][c])\n        top += 1\n        for r in range(top, bot + 1): res.append(matrix[r][right])\n        right -= 1\n        if top <= bot:\n            for c in range(right, left - 1, -1): res.append(matrix[bot][c])\n            bot -= 1\n        if left <= right:\n            for r in range(bot, top - 1, -1): res.append(matrix[r][left])\n            left += 1\n    return res\nprint(spiral_order([[1,2,3],[4,5,6],[7,8,9]]))",
            "Time: O(m * n), Space: O(1)", "Single row matrix, single column matrix", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            97, "Rotate Image / Matrix by 90 Degrees Clockwise", "Medium", "Zoho, TCS, Accenture",
            "Rotate n x n 2D matrix by 90 degrees clockwise in-place.", "Input: 3x3 matrix -> Transpose + Reverse each row",
            "Two step transformation: 1) Transpose matrix (swap matrix[i][j] with matrix[j][i]). 2) Reverse every row.",
            "def rotate_matrix(matrix):\n    n = len(matrix)\n    for i in range(n):\n        for j in range(i + 1, n):\n            matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]\n    for row in matrix: row.reverse()\n    return matrix\nprint(rotate_matrix([[1,2,3],[4,5,6],[7,8,9]]))",
            "Time: O(n^2), Space: O(1)", "1x1 matrix", styles
        )
    ]
    pages.append(p)

    # Page 142: Prob 98, 99
    p = [
        create_section_banner("Matrix: Set Matrix Zeroes & Staircase 2D Search", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            98, "Set Matrix Zeroes In-Place", "Medium", "Zoho, TCS",
            "If an element is 0, set its entire row and column to 0 in O(1) space.", "Input: [[1,1,1],[1,0,1],[1,1,1]] -> Row 1 and Col 1 zeroed",
            "Use first row and first column as markers. Track if original first row/col contained zero.",
            "def set_zeroes(matrix):\n    m, n = len(matrix), len(matrix[0])\n    first_row_zero = any(matrix[0][j] == 0 for j in range(n))\n    first_col_zero = any(matrix[i][0] == 0 for i in range(m))\n    for i in range(1, m):\n        for j in range(1, n):\n            if matrix[i][j] == 0: matrix[i][0] = matrix[0][j] = 0\n    for i in range(1, m):\n        for j in range(1, n):\n            if matrix[i][0] == 0 or matrix[0][j] == 0: matrix[i][j] = 0\n    if first_row_zero:\n        for j in range(n): matrix[0][j] = 0\n    if first_col_zero:\n        for i in range(m): matrix[i][0] = 0\n    return matrix\nprint(set_zeroes([[1,1,1],[1,0,1],[1,1,1]]))",
            "Time: O(m * n), Space: O(1)", "Matrix already all zeros, no zeros", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            99, "Search a 2D Matrix II (Staircase Search)", "Medium", "Accenture, Zoho, Wipro",
            "Search for target in m x n matrix where rows and columns are sorted.", "Input: target = 5 -> True | target = 20 -> False",
            "Start at top-right corner (row=0, col=n-1). If target < cur, col--; if target > cur, row++.",
            "def search_matrix(matrix, target):\n    if not matrix or not matrix[0]: return False\n    r, c = 0, len(matrix[0]) - 1\n    while r < len(matrix) and c >= 0:\n        if matrix[r][c] == target: return True\n        elif matrix[r][c] > target: c -= 1\n        else: r += 1\n    return False\nmat = [[1,4,7],[2,5,8],[3,6,9]]; print(search_matrix(mat, 5)) # True",
            "Time: O(m + n), Space: O(1)", "Target smaller than top-left or larger than bottom-right", styles
        )
    ]
    pages.append(p)

    # Page 143: Prob 100, 101 (Intro to DP)
    p = [
        create_section_banner("Dynamic Programming: Climbing Stairs & Coin Change", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            100, "Climbing Stairs (Fibonacci DP)", "Easy", "All Companies",
            "Count distinct ways to climb n stairs if you can take 1 or 2 steps.", "Input: n = 3 -> Output: 3 (1+1+1, 1+2, 2+1)",
            "Recurrence dp[i] = dp[i-1] + dp[i-2]. Optimize space to two variables.",
            "def climb_stairs(n):\n    if n <= 2: return n\n    a, b = 1, 2\n    for _ in range(3, n + 1): a, b = b, a + b\n    return b\nprint(climb_stairs(3))  # 3\nprint(climb_stairs(5))  # 8",
            "Time: O(n), Space: O(1)", "n = 1, n = 2", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            101, "Coin Change (Fewest Coins to Make Amount)", "Medium", "TCS Digital, Zoho Adv",
            "Find fewest coins needed to make amount; return -1 if impossible.", "Input: coins = [1, 2, 5], amount = 11 -> Output: 3 (5 + 5 + 1)",
            "1D DP array initialized to infinity. dp[i] = min(dp[i], dp[i - coin] + 1).",
            "def coin_change(coins, amount):\n    dp = [float('inf')] * (amount + 1); dp[0] = 0\n    for c in coins:\n        for i in range(c, amount + 1):\n            dp[i] = min(dp[i], dp[i - c] + 1)\n    return dp[amount] if dp[amount] != float('inf') else -1\nprint(coin_change([1, 2, 5], 11))  # 3",
            "Time: O(amount * coins), Space: O(amount)", "amount = 0 (returns 0), impossible amount", styles
        )
    ]
    pages.append(p)

    # Page 144: Prob 102, 103 (Knapsack & LCS)
    p = [
        create_section_banner("Dynamic Programming: 0/1 Knapsack & Longest Common Subsequence", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            102, "0/1 Knapsack Problem", "Medium", "TCS Digital, Zoho, Wipro",
            "Maximize value of items placed in knapsack of capacity W.", "Input: weights=[1,3,4,5], values=[1,4,5,7], W=7 -> Output: 9",
            "1D DP reversed: For each item, traverse capacity w from W down to weight.",
            "def knapsack_01(weights, values, W):\n    dp = [0] * (W + 1)\n    for wt, val in zip(weights, values):\n        for w in range(W, wt - 1, -1):\n            dp[w] = max(dp[w], dp[w - wt] + val)\n    return dp[W]\nprint(knapsack_01([1,3,4,5], [1,4,5,7], 7))  # 9",
            "Time: O(n * W), Space: O(W)", "W = 0, items exceed capacity", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            103, "Longest Common Subsequence (LCS)", "Medium", "Zoho Advanced, TCS Prime",
            "Find length of longest common subsequence between text1 and text2.", "Input: text1 = 'abcde', text2 = 'ace' -> Output: 3 ('ace')",
            "2D DP: If text1[i-1] == text2[j-1]: dp[i][j] = dp[i-1][j-1] + 1; else max(dp[i-1][j], dp[i][j-1]).",
            "def longest_common_subsequence(text1, text2):\n    m, n = len(text1), len(text2)\n    dp = [[0] * (n + 1) for _ in range(m + 1)]\n    for i in range(1, m + 1):\n        for j in range(1, n + 1):\n            if text1[i-1] == text2[j-1]:\n                dp[i][j] = dp[i-1][j-1] + 1\n            else:\n                dp[i][j] = max(dp[i-1][j], dp[i][j-1])\n    return dp[m][n]\nprint(longest_common_subsequence('abcde', 'ace'))  # 3",
            "Time: O(m * n), Space: O(m * n)", "No common characters (returns 0)", styles
        )
    ]
    pages.append(p)

    # Page 145: Prob 104, 105 (LIS & Edit Distance)
    p = [
        create_section_banner("Dynamic Programming: LIS & Levenshtein Edit Distance", styles=styles),
        Spacer(1, 4),
        make_compact_problem(
            104, "Longest Increasing Subsequence (LIS)", "Medium", "Zoho, TCS Digital",
            "Find length of longest strictly increasing subsequence in array.", "Input: [10, 9, 2, 5, 3, 7, 101, 18] -> Output: 4 ([2, 3, 7, 101])",
            "Patience sorting with binary search: maintain tails array of smallest tail of all increasing subsequences.",
            "import bisect\ndef length_of_lis(nums):\n    tails = []\n    for x in nums:\n        idx = bisect.bisect_left(tails, x)\n        if idx == len(tails): tails.append(x)\n        else: tails[idx] = x\n    return len(tails)\nprint(length_of_lis([10, 9, 2, 5, 3, 7, 101, 18]))  # 4",
            "Time: O(n log n), Space: O(n)", "Strictly decreasing array (returns 1)", styles
        ),
        Spacer(1, 4),
        make_compact_problem(
            105, "Edit Distance (Levenshtein Distance)", "Hard", "Zoho Advanced, TCS Prime",
            "Find min operations (insert, delete, replace) to convert word1 to word2.", "Input: word1 = 'horse', word2 = 'ros' -> Output: 3",
            "2D DP: If chars match, dp[i][j] = dp[i-1][j-1]. Otherwise, 1 + min(insert, delete, replace).",
            "def min_distance(word1, word2):\n    m, n = len(word1), len(word2)\n    dp = [[0] * (n + 1) for _ in range(m + 1)]\n    for i in range(m + 1): dp[i][0] = i\n    for j in range(n + 1): dp[0][j] = j\n    for i in range(1, m + 1):\n        for j in range(1, n + 1):\n            if word1[i-1] == word2[j-1]:\n                dp[i][j] = dp[i-1][j-1]\n            else:\n                dp[i][j] = 1 + min(dp[i-1][j], dp[i][j-1], dp[i-1][j-1])\n    return dp[m][n]\nprint(min_distance('horse', 'ros'))  # 3",
            "Time: O(m * n), Space: O(m * n)", "One word is empty, identical words", styles
        )
    ]
    pages.append(p)

    return pages
