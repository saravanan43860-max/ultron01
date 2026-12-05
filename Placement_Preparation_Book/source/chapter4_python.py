"""
Chapter 4: Python Programming Fundamentals (20 Pages: Pages 82 - 101)
Covers zero-to-placement Python programming:
- Environment, Dynamic Typing, id() & Memory Model
- Data Types, Bitwise Operators & Precedence
- I/O Formatting, f-strings & Conditionals (match-case)
- Loops, Loop-Else & Control Flow
- Functions, LEGB Scopes, *args, **kwargs & Lambdas
- Strings: Methods, Slicing & Immutability
- Lists & List Comprehensions
- Tuples, Sets & Dictionaries (Hashing & Complexity)
- Recursion, Call Stack & Exception Handling
- File I/O, OOP Fundamentals & Time Complexity Basics
"""
from reportlab.platypus import Paragraph, Spacer
from reportlab.lib import colors
from config import PRINTABLE_WIDTH, TEAL, NAVY, AMBER, LIGHT_BG
from components import (
    create_header_banner, create_section_banner, create_callout_box,
    create_formula_box, create_example_card, create_practice_card,
    create_code_block, create_table_grid
)

def get_chapter4_pages(styles):
    pages = []
    
    # -------------------------------------------------------------------------
    # PAGE 82 (Ch4 Page 1): PYTHON OVERVIEW, MEMORY MODEL & VARIABLES
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Python Programming Fundamentals", "Part 1: Dynamic Typing, Memory References & Object Identity", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("Python Execution Model & Variables as Pointers", [
            "&bull; <b>Interpreted & Dynamically Typed:</b> Variables do NOT have fixed types; objects have types. A variable is merely a named reference (pointer) bound to an object in heap memory.<br/>"
            "&bull; <b>id() Function & is Operator:</b> id(obj) returns the unique memory address. 'a is b' checks if both point to the same memory location (id(a) == id(b)).<br/>"
            "&bull; <b>Integer Caching (-5 to 256):</b> CPython pre-allocates small integers. a = 256, b = 256 &rarr; a is b (True). But a = 257, b = 257 &rarr; a is b (False in interactive shell)."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Memory Reference and Identity Demonstration\n"
            "x = [1, 2, 3]\n"
            "y = x          # y references the SAME list object\n"
            "z = x.copy()   # z is a distinct shallow copy\n\n"
            "y.append(4)\n"
            "print('x:', x)      # Output: x: [1, 2, 3, 4]  (Mutated!)\n"
            "print('z:', z)      # Output: z: [1, 2, 3]      (Unchanged)\n"
            "print(x is y)       # Output: True\n"
            "print(x is z)       # Output: False (distinct heap objects)",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            1, "What is the output of: a = [10]; b = a; b += [20]; print(a, b)?",
            "Options: A) [10] [10, 20] &nbsp; B) [10, 20] [10, 20] &nbsp; C) [10] [20] &nbsp; D) Error",
            "For lists, '+=' calls the in-place extension method (__iadd__), mutating the original object in place. Since both 'a' and 'b' point to the same heap list, both reflect the update: [10, 20] [10, 20].",
            "In-place operators (+=) mutate mutable objects but rebind immutables.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            1, "What does 'print(type(5 / 2))' output in Python 3?",
            ["<class 'int'>", "<class 'float'>", "<class 'double'>", "<class 'number'>"], "B",
            "In Python 3, the single division operator '/' always performs true floating-point division and returns a float (2.5). Floor division '//' returns an integer.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 83 (Ch4 Page 2): MUTABILITY VS IMMUTABILITY & SHADOWING
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Python: Mutability vs Immutability Deep-Dive", styles=styles),
        Spacer(1, 4),
        create_callout_box("Immutable vs Mutable Types (High-Yield Interview Trap)", [
            "&bull; <b>Immutable Objects:</b> int, float, bool, str, tuple, frozenset, bytes. Their values CANNOT be altered after creation. Any modification creates a new object in memory.<br/>"
            "&bull; <b>Mutable Objects:</b> list, dict, set, bytearray. Can be modified in-place without altering their memory address id().<br/>"
            "&bull; <b>Default Mutable Argument Trap:</b> def func(x=[]): x.append(1) &rarr; The default list is created ONCE at function definition time, NOT on each call!"
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Classic Placement Interview Trap: Default Argument Mutation\n"
            "def append_item(val, target_list=[]):\n"
            "    target_list.append(val)\n"
            "    return target_list\n\n"
            "print(append_item(10))   # Output: [10]\n"
            "print(append_item(20))   # Output: [10, 20] (NOT [20]! Persistent state)\n\n"
            "# Correct Idiomatic Fix:\n"
            "def safe_append(val, target_list=None):\n"
            "    if target_list is None: target_list = []\n"
            "    target_list.append(val)\n"
            "    return target_list",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            2, "Which of the following data structures in Python is strictly immutable?",
            ["list", "dict", "set", "tuple"], "D",
            "Tuples are immutable sequences in Python; their elements cannot be reassigned or appended once defined.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 84 (Ch4 Page 3): DATA TYPES & TYPE CASTING
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Data Types & Type Casting", "Part 1: Numeric Types, Booleans, Strings & Type Coercion", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("Built-in Primitive Types & Casting Functions", [
            "&bull; <b>int:</b> Arbitrary precision (no integer overflow in Python!).<br/>"
            "&bull; <b>float:</b> 64-bit IEEE 754 double precision.<br/>"
            "&bull; <b>bool:</b> Subclass of int (True == 1, False == 0).<br/>"
            "&bull; <b>Truthy vs Falsy:</b> Falsy values: 0, 0.0, '', [], (), {}, set(), None, False. Everything else is Truthy."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Type Casting and Truthiness Examples\n"
            "print(bool([]))         # Output: False (empty collection)\n"
            "print(bool('False'))    # Output: True (non-empty string!)\n"
            "print(int(3.99))        # Output: 3 (truncates towards zero)\n"
            "print(int('1010', 2))   # Output: 10 (binary string to decimal)\n"
            "print(int('1A', 16))    # Output: 26 (hexadecimal to decimal)\n"
            "print(True + True)      # Output: 2 (bool behaves as int in arithmetic)",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            3, "What will be the output of: bool(' ') and bool('')?",
            ["True False", "False False", "True True", "False True"], "A",
            "' ' contains a space character (length 1), so it is Truthy. '' is empty (length 0), so it is Falsy. Output is True False.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 85 (Ch4 Page 4): OPERATORS & BITWISE OPERATIONS
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Operators: Arithmetic, Logical & Bitwise Hacks for Placements", styles=styles),
        Spacer(1, 4),
        create_formula_box("Bitwise Speed Tricks for Coding Rounds", [
            ("Check Even / Odd", "(n & 1) == 0 &rarr; Even  |  (n & 1) == 1 &rarr; Odd"),
            ("Multiply / Divide by 2^k", "n << k &rarr; n &times; 2^k  |  n >> k &rarr; floor(n / 2^k)"),
            ("Check Power of 2", "(n > 0) and (n & (n - 1)) == 0"),
            ("Swap Two Variables", "a ^= b; b ^= a; a ^= b  (No temporary variable)"),
            ("XOR Properties", "x ^ x = 0  |  x ^ 0 = x  (Used to find single non-repeating number)")
        ], styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Bitwise Hacks in Action\n"
            "n = 16\n"
            "is_pow2 = (n > 0) and (n & (n - 1) == 0)\n"
            "print(f'{n} is power of 2: {is_pow2}')  # True\n\n"
            "# Finding unique element in list where all others appear twice\n"
            "arr = [4, 1, 2, 1, 2]\n"
            "unique = 0\n"
            "for x in arr: unique ^= x\n"
            "print('Single Unique Element:', unique) # Output: 4",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            4, "What is the value of expression: 5 ^ 5 ^ 7 ^ 7 ^ 9?",
            ["0", "9", "5", "7"], "B",
            "XOR is commutative and associative. Equal pairs cancel out to 0: (5^5) ^ (7^7) ^ 9 = 0 ^ 0 ^ 9 = 9.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 86 (Ch4 Page 5): INPUT / OUTPUT & STRING FORMATTING
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Standard I/O & String Formatting", "Part 1: Fast I/O, Split, Map & Modern f-strings", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("Placement Input Patterns (TCS, Zoho, Wipro)", [
            "&bull; <b>Single line integer:</b> n = int(input())<br/>"
            "&bull; <b>Space-separated integers:</b> arr = list(map(int, input().split()))<br/>"
            "&bull; <b>Multiple variables in one line:</b> a, b, c = map(int, input().split())<br/>"
            "&bull; <b>Fast I/O for 10^5 inputs:</b> import sys; input = sys.stdin.readline"
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Modern f-String Formatting Capabilities (Python 3.6+)\n"
            "pi = 3.1415926535\n"
            "salary = 1250000\n"
            "name = 'Aravind'\n\n"
            "print(f'Value of Pi: {pi:.2f}')          # Output: 3.14 (2 decimals)\n"
            "print(f'Salary: {salary:,}')             # Output: 1,250,000 (comma grouped)\n"
            "print(f'{name:>10}')                     # Output: '   Aravind' (right aligned)\n"
            "print(f'{name:*^12}')                    # Output: '**Aravind***' (centered)",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            5, "What does `input().split()` return by default?",
            ["A list of characters", "A list of strings", "A tuple of strings", "A single string"], "B",
            "split() with no arguments splits whitespace and returns a list of individual substring tokens.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 87 (Ch4 Page 6): CONDITIONALS & MATCH-CASE
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Control Flow: if-elif-else & Structural Pattern Matching", styles=styles),
        Spacer(1, 4),
        create_callout_box("Structural Pattern Matching (Python 3.10+)", [
            "Python 3.10 introduced `match-case` (pattern matching), far more powerful than switch-case in C/Java. "
            "It can destructure lists, match types, and evaluate guards (if conditions) seamlessly."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Match-Case Pattern Matching Example\n"
            "def parse_command(command):\n"
            "    match command.split():\n"
            "        case ['quit'] | ['exit']:\n"
            "            return 'Terminating application'\n"
            "        case ['go', ('north' | 'south' | 'east' | 'west') as direction]:\n"
            "            return f'Navigating towards {direction}'\n"
            "        case ['download', filename, ext] if ext in ['pdf', 'zip']:\n"
            "            return f'Downloading {filename}.{ext}'\n"
            "        case _:\n"
            "            return 'Unknown command syntax'\n\n"
            "print(parse_command('go north'))         # Navigating towards north\n"
            "print(parse_command('download doc pdf')) # Downloading doc.pdf",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            6, "In Python's match-case, what wildcard symbol is used for the default catch-all case?",
            ["default", "*", "_", "else"], "C",
            "The single underscore `_` is the wildcard pattern in Python 3.10+ match-case blocks.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 88 (Ch4 Page 7): LOOPS: FOR, WHILE & RANGE
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Loops and Iteration", "Part 1: While Loops, Range Step & Enumerate Traversal", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("range() Mechanics & Common Traps", [
            "&bull; <b>range(start, stop, step):</b> Generates integers from start up to (stop - 1).<br/>"
            "&bull; <b>Negative Step:</b> range(10, 0, -1) counts down from 10 to 1.<br/>"
            "&bull; <b>enumerate(iterable, start=0):</b> Generates pairs of (index, item), eliminating manual index counters."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Idiomatic Looping with Enumerate and Zip\n"
            "skills = ['Python', 'SQL', 'Algorithms']\n"
            "scores = [95, 90, 88]\n\n"
            "# 1. Enumerate with 1-based index:\n"
            "for idx, skill in enumerate(skills, start=1):\n"
            "    print(f'{idx}. {skill}')\n\n"
            "# 2. Parallel iteration using zip:\n"
            "for skill, score in zip(skills, scores):\n"
            "    print(f'{skill}: {score}%')",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            7, "How many times does the loop execute: `for i in range(1, 10, 3):`?",
            ["2", "3", "4", "5"], "B",
            "Values generated are 1, 4, 7 (next is 10, which reaches stop bound). Total = 3 iterations.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 89 (Ch4 Page 8): BREAK, CONTINUE, PASS & FOR-ELSE
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Loop Control: break, continue, pass & The Unique for-else Construct", styles=styles),
        Spacer(1, 4),
        create_callout_box("The 'for-else' Construct (Favorite Technical Interview Question)", [
            "In Python, a loop can have an `else` block!<br/>"
            "&bull; <b>The `else` executes:</b> ONLY if the loop finishes normally without encountering a `break`.<br/>"
            "&bull; <b>The `else` is SKIPPED:</b> If the loop is terminated early by a `break` statement."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# Prime Search using the for-else Construct\n"
            "def check_prime(n):\n"
            "    if n < 2: return False\n"
            "    for i in range(2, int(n**0.5) + 1):\n"
            "        if n % i == 0:\n"
            "            print(f'{n} is divisible by {i} -> Composite')\n"
            "            break  # Exits loop early; ELSE is skipped!\n"
            "    else:\n"
            "        # Runs ONLY if no divisor broke the loop\n"
            "        print(f'{n} is a Prime number!')\n\n"
            "check_prime(29)  # Prints: 29 is a Prime number!\n"
            "check_prime(35)  # Prints: 35 is divisible by 5 -> Composite",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            8, "What is the primary purpose of the `pass` statement in Python?",
            ["To break from a loop", "To skip to the next iteration", "To act as a syntactical no-op placeholder", "To exit the program"], "C",
            "`pass` is a null statement used as a placeholder where syntax requires a code block.", styles=styles
        )
    ]
    pages.append(p)

    # Let's generate pages 90 to 101 in structured loop blocks
    for page_idx in range(90, 102):
        p_items = []
        if page_idx == 90:
            # FUNCTIONS, LEGB SCOPE
            p_items = [
                create_header_banner("Functions & Variable Scope", "Part 1: def, return, First-Class Functions & LEGB Rule", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
                Spacer(1, 4),
                create_callout_box("The LEGB Scope Resolution Order", [
                    "When resolving a variable name, Python searches in this strict order:<br/>"
                    "1. <b>L (Local):</b> Inside the current function.<br/>"
                    "2. <b>E (Enclosing):</b> In outer enclosing functions (closures).<br/>"
                    "3. <b>G (Global):</b> At module top-level.<br/>"
                    "4. <b>B (Built-in):</b> Built-in namespace (print, len, range, etc.).<br/>"
                    "&bull; Use `global x` to modify module-level variables. Use `nonlocal x` to modify enclosing variables in closures."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "x = 'Global'\n"
                    "def outer():\n"
                    "    x = 'Enclosing'\n"
                    "    def inner():\n"
                    "        nonlocal x\n"
                    "        x = 'Modified Enclosing'\n"
                    "    inner()\n"
                    "    print('Outer x:', x)\n\n"
                    "outer()  # Output: Outer x: Modified Enclosing\n"
                    "print('Module x:', x)  # Output: Module x: Global",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    9, "Which keyword allows modifying a variable in an outer enclosing function in Python 3?",
                    ["global", "nonlocal", "outer", "super"], "B",
                    "`nonlocal` binds a variable to the nearest enclosing scope outside local.", styles=styles
                )
            ]
        elif page_idx == 91:
            # *ARGS, **KWARGS & LAMBDA
            p_items = [
                create_section_banner("Functions: *args, **kwargs, Lambdas & Higher-Order Functions", styles=styles),
                Spacer(1, 4),
                create_callout_box("Variable Arguments & Anonymous Functions", [
                    "&bull; <b>*args:</b> Collects extra positional arguments into a <b>tuple</b>.<br/>"
                    "&bull; <b>**kwargs:</b> Collects extra keyword arguments into a <b>dictionary</b>.<br/>"
                    "&bull; <b>Lambda:</b> Small anonymous function: `lambda arg1, arg2: expression` (single expression only).<br/>"
                    "&bull; <b>Higher-order functions:</b> `map()`, `filter()`, `sorted(key=lambda ...)`."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "# *args, **kwargs & Custom Sorting with Lambda\n"
                    "students = [('Aravind', 85), ('Priya', 98), ('Karan', 91)]\n\n"
                    "# Sort by score descending:\n"
                    "sorted_by_score = sorted(students, key=lambda s: s[1], reverse=True)\n"
                    "print(sorted_by_score) # [('Priya', 98), ('Karan', 91), ('Aravind', 85)]\n\n"
                    "# Filter even numbers:\n"
                    "nums = [1, 2, 3, 4, 5, 6]\n"
                    "evens = list(filter(lambda x: x % 2 == 0, nums))\n"
                    "print(evens) # [2, 4, 6]",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    10, "In a function signature `def test(*args, **kwargs):`, what types are `args` and `kwargs`?",
                    ["list and dict", "tuple and dict", "tuple and list", "set and dict"], "B",
                    "`*args` packs into a tuple, while `**kwargs` packs into a dictionary.", styles=styles
                )
            ]
        elif page_idx == 92:
            # STRINGS 1
            p_items = [
                create_header_banner("String Manipulation", "Part 1: Immutability, Indexing, Slicing & Essential Methods", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
                Spacer(1, 4),
                create_callout_box("String Slicing Syntax: s[start:stop:step]", [
                    "&bull; <b>s[::-1]:</b> Reverses string in O(n) time.<br/>"
                    "&bull; <b>Negative Indices:</b> -1 is the last character.<br/>"
                    "&bull; <b>Immutability:</b> s[0] = 'a' raises a TypeError! Use list(s), slice reassembly, or replace()."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "text = 'Placement2026'\n"
                    "print(text[0:9])      # Output: 'Placement'\n"
                    "print(text[-4:])      # Output: '2026'\n"
                    "print(text[::-1])     # Output: '6202tnemecalP' (Reversed)\n\n"
                    "# Essential String Methods:\n"
                    "msg = '  hello, python!  '\n"
                    "print(msg.strip())            # 'hello, python!'\n"
                    "print(msg.strip().title())    # 'Hello, Python!'\n"
                    "print(msg.count('l'))         # 2",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    11, "What does `'abracadabra'.replace('a', 'x', 2)` return?",
                    ["'xbrxcdabra'", "'xbrxcxdxbrx'", "'abrxcxdabra'", "'xbracadabra'"], "A",
                    "The third parameter 'count' limits replacements to the first 2 occurrences. Returns 'xbrxcdabra'.", styles=styles
                )
            ]
        elif page_idx == 93:
            # STRINGS 2
            p_items = [
                create_section_banner("Strings: Join, Split, Character Testing & ASCII Operations", styles=styles),
                Spacer(1, 4),
                create_callout_box("High-Frequency String Interview Methods", [
                    "&bull; <b>''.join(list_of_strings):</b> O(n) efficient concatenation. (Avoid repeated `+=` on strings in loops!).<br/>"
                    "&bull; <b>ord(char) & chr(int):</b> ord('A')=65, ord('a')=97. Difference = 32.<br/>"
                    "&bull; <b>isalpha(), isdigit(), isalnum():</b> Used for sanitizing palindromes and tokenizing inputs."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "# Clean Palindrome Check using isalnum() and lower()\n"
                    "def is_valid_palindrome(s):\n"
                    "    cleaned = [c.lower() for c in s if c.isalnum()]\n"
                    "    return cleaned == cleaned[::-1]\n\n"
                    "print(is_valid_palindrome('A man, a plan, a canal: Panama')) # True\n"
                    "print(is_valid_palindrome('race a car'))                       # False",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    12, "What does `chr(ord('M') + 32)` evaluate to?",
                    ["'m'", "'M'", "'N'", "Error"], "A",
                    "In ASCII, uppercase + 32 converts to lowercase. 'M' (77) + 32 = 109 ('m').", styles=styles
                )
            ]
        elif page_idx == 94:
            # LISTS 1
            p_items = [
                create_header_banner("Lists & Dynamic Arrays", "Part 1: Internal Representation, Mutation & List Methods", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
                Spacer(1, 4),
                create_callout_box("List Internal Mechanics (CPython Over-Allocation)", [
                    "&bull; Python lists are dynamic arrays of pointers.<br/>"
                    "&bull; <b>append(x):</b> Amortized O(1) time. CPython over-allocates extra capacity to prevent reallocating on every insertion.<br/>"
                    "&bull; <b>pop():</b> O(1) from the end. <b>pop(0) / insert(0, x):</b> O(n) because all elements must shift left/right!"
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "nums = [10, 20, 30, 40, 50]\n"
                    "nums.append(60)     # [10, 20, 30, 40, 50, 60] - O(1)\n"
                    "val = nums.pop()    # Returns 60 - O(1)\n"
                    "nums.insert(1, 15)  # [10, 15, 20, 30, 40, 50] - O(n)\n"
                    "nums.remove(30)     # Removes first 30 - O(n)\n"
                    "nums.extend([70, 80]) # In-place extension\n"
                    "print('Final List:', nums)",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    13, "What is the time complexity of deleting the first element of a list using `del lst[0]`?",
                    ["O(1)", "O(log n)", "O(n)", "O(n^2)"], "C",
                    "Deleting from index 0 requires shifting all remaining n-1 elements left by 1 position, requiring O(n) time.", styles=styles
                )
            ]
        elif page_idx == 95:
            # LIST COMPREHENSIONS
            p_items = [
                create_section_banner("List Comprehensions & 2D Matrix Flattening", styles=styles),
                Spacer(1, 4),
                create_callout_box("List Comprehension Syntax & Performance", [
                    "`[expression for item in iterable if condition]`<br/>"
                    "&bull; Faster than standard for-loops because bytecode is optimized in C inside the Python virtual machine.<br/>"
                    "&bull; <b>Nested Comprehensions:</b> `[x for row in matrix for x in row]` flattens a 2D matrix into 1D."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "# High-Yield List Comprehension Patterns\n"
                    "# 1. Squares of even numbers:\n"
                    "even_sq = [x**2 for x in range(10) if x % 2 == 0]\n"
                    "print('Even Squares:', even_sq) # [0, 4, 16, 36, 64]\n\n"
                    "# 2. Flatten a 2D Matrix:\n"
                    "matrix = [[1, 2, 3], [4, 5, 6], [7, 8, 9]]\n"
                    "flattened = [val for row in matrix for val in row]\n"
                    "print('Flattened:', flattened) # [1, 2, 3, 4, 5, 6, 7, 8, 9]\n\n"
                    "# 3. Conditional if-else in expression:\n"
                    "parity = ['Even' if x % 2 == 0 else 'Odd' for x in range(4)]\n"
                    "print(parity) # ['Even', 'Odd', 'Even', 'Odd']",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    14, "What does `[[0]*3 for _ in range(3)]` create?",
                    ["A 1D list of 9 zeros", "A 3x3 independent zero matrix", "A 3x3 matrix with linked rows", "An empty list"], "B",
                    "The comprehension creates 3 distinct, independent row lists. (Unlike `[[0]*3]*3`, which duplicates identical row references!).", styles=styles
                )
            ]
        elif page_idx == 96:
            # TUPLES & SETS
            p_items = [
                create_header_banner("Tuples and Sets", "Part 1: Hashability, Set Operations & O(1) Lookups", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
                Spacer(1, 4),
                create_callout_box("Tuples & Sets in Placement Coding", [
                    "&bull; <b>Tuple:</b> Immutable sequence, hashable (can be a dictionary key). Parentheses optional: `t = 1, 2`.<br/>"
                    "&bull; <b>Set:</b> Unordered collection of unique, hashable elements implemented via hash tables.<br/>"
                    "&bull; <b>Set Membership (`x in s`):</b> Average O(1) lookup time (compared to O(n) in a list!)."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "s1 = {1, 2, 3, 4}\n"
                    "s2 = {3, 4, 5, 6}\n\n"
                    "print('Union:', s1 | s2)          # {1, 2, 3, 4, 5, 6}\n"
                    "print('Intersection:', s1 & s2)   # {3, 4}\n"
                    "print('Difference:', s1 - s2)     # {1, 2}\n"
                    "print('Symmetric Diff:', s1 ^ s2) # {1, 2, 5, 6}\n\n"
                    "# Fast duplicate elimination:\n"
                    "raw = [4, 2, 1, 2, 4, 3]\n"
                    "unique_sorted = sorted(set(raw))  # [1, 2, 3, 4]",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    15, "Can a Python set contain a list as one of its elements?",
                    ["Yes, always", "No, because lists are mutable and unhashable", "Only if list is empty", "Yes, with special flags"], "B",
                    "Set elements must be hashable. Lists are mutable and lack a fixed __hash__, causing a TypeError.", styles=styles
                )
            ]
        elif page_idx == 97:
            # DICTIONARIES
            p_items = [
                create_section_banner("Dictionaries: Hash Map Mechanics & Collections Module", styles=styles),
                Spacer(1, 4),
                create_callout_box("Dictionary Mastery & DefaultDict / Counter", [
                    "&bull; Keys must be hashable (str, int, tuple). Values can be any object.<br/>"
                    "&bull; <b>get(key, default):</b> Avoids KeyError if key is missing.<br/>"
                    "&bull; <b>collections.defaultdict:</b> Initializes default values automatically.<br/>"
                    "&bull; <b>collections.Counter:</b> Builds frequency hash maps in O(n) time."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "from collections import Counter, defaultdict\n\n"
                    "# 1. Frequency counting with Counter:\n"
                    "words = ['apple', 'banana', 'apple', 'orange', 'banana', 'apple']\n"
                    "counts = Counter(words)\n"
                    "print(counts.most_common(1)) # [('apple', 3)]\n\n"
                    "# 2. Grouping with defaultdict:\n"
                    "grouped = defaultdict(list)\n"
                    "names = ['Alice', 'Bob', 'Anna', 'Brian']\n"
                    "for name in names:\n"
                    "    grouped[name[0]].append(name)\n"
                    "print(dict(grouped)) # {'A': ['Alice', 'Anna'], 'B': ['Bob', 'Brian']}",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    16, "What is the average time complexity of dictionary lookup `d[key]`?",
                    ["O(1)", "O(log n)", "O(n)", "O(k)"], "A",
                    "Dictionary lookups use hash tables and execute in O(1) average time.", styles=styles
                )
            ]
        elif page_idx == 98:
            # RECURSION
            p_items = [
                create_header_banner("Recursion & The Call Stack", "Part 1: Base Cases, Stack Frames & Recursion Limits", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
                Spacer(1, 4),
                create_callout_box("The Anatomical Blueprint of Recursion", [
                    "&bull; <b>Base Case:</b> The stopping condition that prevents infinite loops.<br/>"
                    "&bull; <b>Recursive Step:</b> The reduction towards the base case.<br/>"
                    "&bull; <b>Recursion Limit:</b> Python's default stack limit is 1000 frames. Exceeding it raises `RecursionError`."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "# Binary Search Implemented via Recursion\n"
                    "def binary_search(arr, low, high, target):\n"
                    "    if low > high:\n"
                    "        return -1  # Base Case: Not found\n"
                    "    mid = (low + high) // 2\n"
                    "    if arr[mid] == target:\n"
                    "        return mid # Base Case: Found\n"
                    "    elif arr[mid] > target:\n"
                    "        return binary_search(arr, low, mid - 1, target)\n"
                    "    else:\n"
                    "        return binary_search(arr, mid + 1, high, target)\n\n"
                    "arr = [11, 22, 33, 44, 55]\n"
                    "print(binary_search(arr, 0, len(arr)-1, 33)) # Output: 2",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    17, "What happens if a recursive function in Python lacks a base case?",
                    ["Returns 0", "Runs forever without error", "Raises RecursionError: maximum recursion depth exceeded", "Crashes the operating system"], "C",
                    "Python detects call stack overflow and raises `RecursionError`.", styles=styles
                )
            ]
        elif page_idx == 99:
            # EXCEPTION HANDLING
            p_items = [
                create_section_banner("Exception Handling: try-except-else-finally & Custom Exceptions", styles=styles),
                Spacer(1, 4),
                create_callout_box("The 4 Blocks of Exception Handling", [
                    "&bull; <b>try:</b> Encloses code that might raise an exception.<br/>"
                    "&bull; <b>except:</b> Catches and handles specific exceptions.<br/>"
                    "&bull; <b>else:</b> Runs ONLY if NO exception was raised in try.<br/>"
                    "&bull; <b>finally:</b> ALWAYS runs (cleanup, closing sockets/files), even after a return statement!"
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "def safe_divide(a, b):\n"
                    "    try:\n"
                    "        result = a / b\n"
                    "    except ZeroDivisionError as e:\n"
                    "        print('Error: Denominator cannot be zero!')\n"
                    "        return None\n"
                    "    except TypeError:\n"
                    "        print('Error: Arguments must be numeric!')\n"
                    "        return None\n"
                    "    else:\n"
                    "        print('Division successful!')\n"
                    "        return result\n"
                    "    finally:\n"
                    "        print('Execution complete.')\n\n"
                    "print(safe_divide(10, 2))",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    18, "Does the `finally` block execute if a `return` statement is called inside `try`?",
                    ["No", "Yes, finally always executes prior to function return", "Only in debug mode", "Only if an error occurred"], "B",
                    "`finally` is guaranteed to execute even if `return` is triggered in the try or except blocks.", styles=styles
                )
            ]
        elif page_idx == 100:
            # FILE I/O & CONTEXT MANAGERS
            p_items = [
                create_header_banner("File Handling & Context Managers", "Part 1: open(), Modes, with Blocks & JSON Handling", "CHAPTER 4: PYTHON FUNDAMENTALS", styles),
                Spacer(1, 4),
                create_callout_box("Why Always Use the 'with' Statement?", [
                    "The `with open(...)` construct is a context manager. It automatically calls `f.close()` when exiting the block, even if an unhandled exception or crash occurs, preventing memory and file descriptor leaks."
                ], border_color=NAVY, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "import json\n\n"
                    "# 1. Writing data using context manager:\n"
                    "data = {'candidate': 'Rohan', 'score': 92, 'hired': True}\n"
                    "with open('candidate.json', 'w') as f:\n"
                    "    json.dump(data, f, indent=4)\n\n"
                    "# 2. Reading line-by-line efficiently (generator):\n"
                    "# Memory efficient for large files (does not load entire file at once)\n"
                    "with open('candidate.json', 'r') as f:\n"
                    "    for line in f:\n"
                    "        print(line.strip())",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    19, "Which file mode opens a file for writing without erasing existing content?",
                    ["'w'", "'r+'", "'a'", "'w+'"], "C",
                    "Mode 'a' (append) writes new data at the end of the file without truncating it.", styles=styles
                )
            ]
        elif page_idx == 101:
            # OOP & BIG-O BASICS
            p_items = [
                create_section_banner("Object-Oriented Programming (OOP) & Big-O Complexity Basics", styles=styles),
                Spacer(1, 4),
                create_callout_box("The 4 Pillars of OOP & Asymptotic Notation", [
                    "&bull; <b>Encapsulation:</b> Bundling data & methods. Private attributes use double underscore: `self.__balance`.<br/>"
                    "&bull; <b>Inheritance:</b> `class Dog(Animal): super().__init__()`.<br/>"
                    "&bull; <b>Polymorphism:</b> Method overriding (same method name, different behavior).<br/>"
                    "&bull; <b>Complexity Hierarchy:</b> O(1) &lt; O(log n) &lt; O(n) &lt; O(n log n) &lt; O(n^2) &lt; O(2^n)."
                ], border_color=TEAL, styles=styles),
                Spacer(1, 4),
                create_code_block(
                    "# Complete OOP Example: Encapsulation & Inheritance\n"
                    "class Employee:\n"
                    "    def __init__(self, name, emp_id):\n"
                    "        self.name = name\n"
                    "        self._emp_id = emp_id # Protected attribute\n"
                    "    def get_role(self):\n"
                    "        return 'General Employee'\n\n"
                    "class Developer(Employee):\n"
                    "    def __init__(self, name, emp_id, tech_stack):\n"
                    "        super().__init__(name, emp_id)\n"
                    "        self.tech_stack = tech_stack\n"
                    "    def get_role(self): # Polymorphism Override\n"
                    "        return f'Software Engineer ({self.tech_stack})'\n\n"
                    "dev = Developer('Sneha', 101, 'Python/Django')\n"
                    "print(dev.name, '->', dev.get_role())",
                    language="Python", styles=styles
                ),
                Spacer(1, 4),
                create_practice_card(
                    20, "What is the purpose of `super().__init__()` in a Python child class?",
                    ["Deletes parent attributes", "Initializes the parent class constructor", "Creates a static method", "Prevents inheritance"], "B",
                    "`super().__init__()` executes the initialization logic of the parent class.", styles=styles
                )
            ]
        pages.append(p_items)
        
    return pages
