"""
Chapter 6: Data Structures, Algorithms, and CS Fundamentals (15 Pages: Pages 146 - 160)
Covers all core technical interview subjects:
- Linear Data Structures (Arrays, Linked Lists, Stacks, Queues)
- Non-Linear Data Structures (Trees, BSTs, Graphs, Hash Tables)
- Algorithm Design & Master Complexity Matrix
- Operating Systems Core (Processes, Threads, Scheduling, Deadlocks, Paging)
- DBMS & SQL (ACID, Normalization, Joins, Indexing, Essential Queries)
- Computer Networks (OSI Layers, TCP/IP, Protocols) & Software Engineering (Agile, Git)
"""
from reportlab.platypus import Paragraph, Spacer
from reportlab.lib import colors
from config import PRINTABLE_WIDTH, TEAL, NAVY, AMBER, LIGHT_BG
from components import (
    create_header_banner, create_section_banner, create_callout_box,
    create_formula_box, create_example_card, create_practice_card,
    create_table_grid, create_code_block
)

def get_chapter6_pages(styles):
    pages = []
    
    # -------------------------------------------------------------------------
    # PAGE 146 (Ch6 Page 1): LINEAR DATA STRUCTURES: ARRAYS & STRINGS
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Data Structures & Algorithms", "Section 6.1: Array Internals, Memory Layout & Dynamic Resizing", "CHAPTER 6: CS FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("Array Memory Layout & Address Calculation", [
            "&bull; <b>Contiguous Memory:</b> Elements stored sequentially in RAM. Base address = B, element size = S.<br/>"
            "&bull; <b>1D Array Address:</b> Address(A[i]) = B + (i - lower_bound) &times; S &rarr; Provides O(1) random access.<br/>"
            "&bull; <b>Row-Major (C/Python) vs Column-Major (Fortran/MATLAB):</b><br/>"
            "Row-Major 2D: Address(A[i][j]) = B + (i &times; cols + j) &times; S.<br/>"
            "&bull; <b>Spatial Locality:</b> Arrays leverage CPU L1/L2 cache prefetching far more effectively than linked structures."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_table_grid(
            ["Operation", "Static Array", "Dynamic Array (Python List)", "Singly Linked List"],
            [
                ["Access by Index", "O(1)", "O(1)", "O(n)"],
                ["Append to End", "N/A (Fixed)", "O(1) amortized", "O(1) with tail pointer"],
                ["Insert at Beginning", "O(n)", "O(n)", "O(1)"],
                ["Search (Unsorted)", "O(n)", "O(n)", "O(n)"],
                ["Search (Sorted)", "O(log n) (Binary)", "O(log n)", "O(n)"]
            ],
            col_widths=[125, 120, 140, PRINTABLE_WIDTH - 385],
            styles=styles
        ),
        Spacer(1, 4),
        create_example_card(
            1, "Why does a dynamically resized array (like Python's list or C++ std::vector) achieve O(1) amortized append time despite occasional O(n) reallocations?",
            "Technical Interview Question (TCS Digital / Zoho)",
            "Dynamic arrays use a geometric growth factor (usually 1.5x or 2x). When capacity C is reached, allocating 2C and copying takes C operations. But this cost is amortized over the C previous insertions that cost O(1). Total work for N elements = N + N/2 + N/4 + ... &le; 2N = O(N). Dividing by N yields O(1) amortized cost per insertion.",
            "Geometric doubling guarantees O(1) amortized time, whereas arithmetic growth (+k) degrades to O(N^2) total work.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 147 (Ch6 Page 2): LINKED LISTS (SINGLY, DOUBLY, CIRCULAR)
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Linked Lists: Singly, Doubly, Circular & Pointer Patterns", styles=styles),
        Spacer(1, 4),
        create_callout_box("Linked List Architectures & Pointer Tricks", [
            "&bull; <b>Singly Linked List:</b> Each node has data and `next` pointer. Non-contiguous; dynamic memory.<br/>"
            "&bull; <b>Doubly Linked List (DLL):</b> Each node has `prev` and `next`. Enables O(1) node deletion if node pointer is known, and bidirectional traversal.<br/>"
            "&bull; <b>Circular Linked List:</b> Last node points back to `head`. Ideal for round-robin CPU scheduling.<br/>"
            "&bull; <b>Dummy / Sentinel Head Node:</b> Eliminates edge cases when inserting or deleting the head."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            2, "How do you find the starting node of a cycle in a linked list? Prove Floyd's Cycle Finding Algorithm.",
            "Technical Interview Question (Zoho, TCS, Accenture)",
            "1) Slow pointer moves 1 step; fast moves 2 steps. Let distance from head to cycle start = L, distance from cycle start to meeting point = d, cycle length = C.<br/>"
            "2) Fast travels twice slow's distance: 2(L + d) = L + d + kC &rarr; L + d = kC &rarr; L = kC - d.<br/>"
            "3) Reset slow to head; keep fast at meeting point. Move both at 1 step per turn. When slow travels L steps, fast travels kC - d steps, meeting precisely at the cycle start node!",
            "Mathematical proof: L = kC - d guarantees meeting at cycle entrance.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            1, "What is the primary memory disadvantage of a Doubly Linked List compared to an Array?",
            ["Slower indexing", "Extra pointer overhead per node (prev and next) and poor cache locality", "Cannot store strings", "Fixed capacity"], "B",
            "Each DLL node requires two pointers (16 bytes on 64-bit systems) in addition to data, and non-contiguous nodes defeat CPU hardware cache lines.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 148 (Ch6 Page 3): STACKS & EVALUATION OF EXPRESSIONS
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Stacks and Expressions", "Section 6.2: LIFO Mechanics, Call Stack & Infix/Postfix Conversions", "CHAPTER 6: CS FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("Stack Fundamentals & Notation Systems", [
            "&bull; <b>LIFO (Last In First Out):</b> Operations: push(x), pop(), peek()/top() all execute in O(1) time.<br/>"
            "&bull; <b>Infix Notation:</b> A + B (Operator between operands). Requires operator precedence and parentheses.<br/>"
            "&bull; <b>Postfix (Reverse Polish):</b> A B + (Operator follows operands). Evaluated unambiguously with a stack without parentheses.<br/>"
            "&bull; <b>Prefix (Polish):</b> + A B (Operator precedes operands)."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            3, "Evaluate the Postfix Expression using a Stack: '2 3 1 * + 9 -'",
            "Technical Interview Question (Zoho, Wipro, TCS)",
            "1) Push 2 &rarr; Stack: [2]<br/>"
            "2) Push 3 &rarr; Stack: [2, 3]<br/>"
            "3) Push 1 &rarr; Stack: [2, 3, 1]<br/>"
            "4) Encounter '*' &rarr; Pop 1, Pop 3 &rarr; 3 * 1 = 3 &rarr; Push 3 &rarr; Stack: [2, 3]<br/>"
            "5) Encounter '+' &rarr; Pop 3, Pop 2 &rarr; 2 + 3 = 5 &rarr; Push 5 &rarr; Stack: [5]<br/>"
            "6) Push 9 &rarr; Stack: [5, 9]<br/>"
            "7) Encounter '-' &rarr; Pop 9, Pop 5 &rarr; 5 - 9 = -4 &rarr; Push -4.<br/>"
            "Result: -4.",
            "Always: Operand 1 = second pop, Operand 2 = first pop &rarr; Op1 [operator] Op2.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            2, "Which data structure is inherently used by operating systems for tracking function calls and local variables?",
            ["Queue", "Call Stack", "Binary Heap", "Hash Map"], "B",
            "The Call Stack manages activation records (stack frames) for active function calls in LIFO order.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 149 (Ch6 Page 4): QUEUES, CIRCULAR QUEUES & DEQUES
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Queues: FIFO, Circular Buffers & Monotonic Deques", styles=styles),
        Spacer(1, 4),
        create_callout_box("Queue Architectures & Circular Buffer Math", [
            "&bull; <b>FIFO (First In First Out):</b> enqueue(x) at rear, dequeue() at front.<br/>"
            "&bull; <b>Circular Queue (Ring Buffer):</b> Eliminates memory drift in linear array queues.<br/>"
            "Advance rear: `rear = (rear + 1) % Capacity`. Advance front: `front = (front + 1) % Capacity`.<br/>"
            "Queue Full condition: `(rear + 1) % Capacity == front`. Queue Empty: `front == rear == -1`.<br/>"
            "&bull; <b>Deque (Double-Ended Queue):</b> O(1) push and pop from both ends (`collections.deque` in Python)."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            4, "Why is Python's `collections.deque` preferred over `list` for implementing queues in placement coding?",
            "Technical Interview Question (TCS Digital, Zoho)",
            "Python's `list` is a contiguous dynamic array. Calling `list.pop(0)` takes O(n) time because all n-1 remaining elements must shift left in memory. In contrast, `collections.deque` is implemented as a doubly-linked list of fixed-size memory blocks, providing true O(1) append and popleft operations without shifting.",
            "Always use `from collections import deque` for queue algorithms in interviews.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            3, "In a circular queue of size N, what indicates that the queue is completely full?",
            ["front == rear", "(rear + 1) % N == front", "rear == N - 1", "front == 0"], "B",
            "When the next position of rear wraps around and collides with front, the circular queue is full.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 150 (Ch6 Page 5): TREES & BINARY SEARCH TREES
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Trees & Binary Search Trees (BST)", "Section 6.3: Properties, Traversals & BST Verification", "CHAPTER 6: CS FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("Tree Properties & Mathematical Formulas", [
            "&bull; <b>Binary Tree:</b> Each node has at most 2 children (left and right).<br/>"
            "&bull; Maximum nodes at level i = 2^i (level 0 is root).<br/>"
            "&bull; Maximum nodes in binary tree of height h = 2^(h+1) - 1.<br/>"
            "&bull; Minimum height of binary tree with n nodes = floor(log2(n)).<br/>"
            "&bull; <b>BST Property:</b> For every node X: all nodes in Left Subtree &lt; X &lt; all nodes in Right Subtree.<br/>"
            "&bull; <b>CRITICAL PROPERTY:</b> Inorder traversal of a BST ALWAYS yields keys in strictly sorted ascending order!"
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            5, "Given preorder traversal [F, B, A, D, C, E, G, I, H] and inorder traversal [A, B, C, D, E, F, G, H, I], reconstruct the root and its subtrees.",
            "Technical Interview Question (Zoho, TCS, Accenture)",
            "1) Preorder visits [Root, Left, Right]. First element F is the ROOT.<br/>"
            "2) Inorder visits [Left, Root, Right]. Locate F in inorder: elements to left [A, B, C, D, E] form Left Subtree; elements to right [G, H, I] form Right Subtree.<br/>"
            "3) Recurse on left preorder [B, A, D, C, E] with left inorder [A, B, C, D, E] &rarr; Root of left subtree is B.",
            "Preorder gives root; Inorder partitions Left and Right subtrees.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            4, "What is the worst-case time complexity of searching for an element in an unbalanced Binary Search Tree of n nodes?",
            ["O(1)", "O(log n)", "O(n)", "O(n log n)"], "C",
            "In a skewed BST (e.g. inserting 1, 2, 3, 4, 5 in sorted order), the tree degenerates into a linear linked list of height n, giving O(n) search time.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 151 (Ch6 Page 6): BALANCED TREES & HEAPS
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Self-Balancing Trees (AVL/Red-Black) & Binary Heaps", styles=styles),
        Spacer(1, 4),
        create_callout_box("AVL Trees, Red-Black Trees & Binary Heaps", [
            "&bull; <b>AVL Tree:</b> Strictly balanced BST where Balance Factor = |height(left) - height(right)| &le; 1 for every node. Rebalanced via 4 rotations (LL, RR, LR, RL). Guarantee O(log n) lookups.<br/>"
            "&bull; <b>Red-Black Tree:</b> Relaxed balance using node coloring (Red/Black). Used internally in C++ `std::map` and Java `TreeMap`.<br/>"
            "&bull; <b>Binary Heap:</b> Complete binary tree. Max-Heap: Parent &ge; Children. Min-Heap: Parent &le; Children.<br/>"
            "Array representation: For node at index i: Left Child = 2i+1, Right Child = 2i+2, Parent = (i-1)//2."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            6, "What is the time complexity of building a Binary Heap from an arbitrary array of n elements?",
            "Technical Interview Question (Zoho, TCS Digital)",
            "Building a heap using bottom-up `heapify` on all non-leaf nodes takes O(n) time, NOT O(n log n). The sum of heights across all nodes is bounded by &sum; (n / 2^(h+1)) &times; h = n &times; &sum;(h / 2^(h+1)) = O(n).",
            "Bottom-up heap construction is linear O(n). Inserting one by one is O(n log n).", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            5, "What is the minimum number of swaps required to convert array [10, 15, 20, 25, 30] into a Max-Heap?",
            ["1", "2", "3", "4"], "B",
            "Node 1 (15) has children 25 and 30. Swap 15 with 30. Root 10 has children 30 and 20. Swap 10 with 30. Total = 2 swaps.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 152 (Ch6 Page 7): HASH TABLES, COLLISIONS & GRAPHS
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Hashing Collisions & Graph Traversals", "Section 6.4: Collision Resolution & BFS / DFS Graph Algorithms", "CHAPTER 6: CS FUNDAMENTALS", styles),
        Spacer(1, 4),
        create_callout_box("Hash Collision Resolution & Graph Representations", [
            "&bull; <b>Separate Chaining:</b> Each hash bucket contains a linked list of collided key-value pairs.<br/>"
            "&bull; <b>Open Addressing:</b> Linear Probing: `h(k, i) = (h(k) + i) % m`. Quadratic Probing: `(h(k) + c1*i + c2*i^2) % m`.<br/>"
            "&bull; <b>Load Factor &alpha; = n / m:</b> In Python, when &alpha; &gt; 2/3, table is automatically resized and rehashed.<br/>"
            "&bull; <b>Graph BFS (Breadth First Search):</b> Uses a <b>Queue</b>; finds shortest path in unweighted graphs.<br/>"
            "&bull; <b>Graph DFS (Depth First Search):</b> Uses a <b>Stack / Recursion</b>; used for cycle detection and topological sort."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_code_block(
            "# BFS and DFS on Adjacency List Graph\n"
            "from collections import deque\n"
            "graph = {'A': ['B', 'C'], 'B': ['D', 'E'], 'C': ['F'], 'D': [], 'E': [], 'F': []}\n\n"
            "def bfs(start):\n"
            "    visited = {start}; q = deque([start]); order = []\n"
            "    while q:\n"
            "        node = q.popleft(); order.append(node)\n"
            "        for neighbor in graph[node]:\n"
            "            if neighbor not in visited:\n"
            "                visited.add(neighbor); q.append(neighbor)\n"
            "    return order\n"
            "print('BFS Order:', bfs('A')) # ['A', 'B', 'C', 'D', 'E', 'F']",
            language="Python", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            6, "What is the time complexity of BFS or DFS on a graph with V vertices and E edges using adjacency lists?",
            ["O(V)", "O(E)", "O(V + E)", "O(V * E)"], "C",
            "Every vertex is visited once and every edge is explored once, giving O(V + E) complexity.", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGES 153 & 154: SEARCHING, SORTING & COMPLEXITY MATRIX
    # -------------------------------------------------------------------------
    for page_idx in [153, 154]:
        sub_title = "Part 1: Asymptotic Notations & Comparison Sorts" if page_idx == 153 else "Part 2: Master Algorithm Complexity Matrix & Stability"
        p_items = [
            create_header_banner("Algorithm Complexities & Master Matrix", sub_title, "CHAPTER 6: CS FUNDAMENTALS", styles),
            Spacer(1, 4),
            create_table_grid(
                ["Algorithm", "Best Time", "Average Time", "Worst Time", "Space", "Stable?"],
                [
                    ["Bubble Sort", "O(n)", "O(n^2)", "O(n^2)", "O(1)", "Yes"],
                    ["Selection Sort", "O(n^2)", "O(n^2)", "O(n^2)", "O(1)", "No"],
                    ["Insertion Sort", "O(n)", "O(n^2)", "O(n^2)", "O(1)", "Yes"],
                    ["Merge Sort", "O(n log n)", "O(n log n)", "O(n log n)", "O(n)", "Yes"],
                    ["Quick Sort", "O(n log n)", "O(n log n)", "O(n^2)", "O(log n)", "No"],
                    ["Heap Sort", "O(n log n)", "O(n log n)", "O(n log n)", "O(1)", "No"],
                    ["Counting Sort", "O(n + k)", "O(n + k)", "O(n + k)", "O(k)", "Yes"],
                    ["Radix Sort", "O(d*(n+k))", "O(d*(n+k))", "O(d*(n+k))", "O(n+k)", "Yes"]
                ] if page_idx == 153 else [
                    ["Linear Search", "O(1)", "O(n)", "O(n)", "O(1)", "N/A"],
                    ["Binary Search", "O(1)", "O(log n)", "O(log n)", "O(1)", "N/A"],
                    ["BST Search", "O(1)", "O(log n)", "O(n)", "O(h)", "N/A"],
                    ["AVL Search", "O(1)", "O(log n)", "O(log n)", "O(log n)", "N/A"],
                    ["Hash Table Lookup", "O(1)", "O(1)", "O(n)", "O(n)", "N/A"],
                    ["Dijkstra (Heap)", "O((V+E)log V)", "O((V+E)log V)", "O((V+E)log V)", "O(V)", "N/A"],
                    ["Bellman-Ford", "O(V * E)", "O(V * E)", "O(V * E)", "O(V)", "N/A"],
                    ["Floyd-Warshall", "O(V^3)", "O(V^3)", "O(V^3)", "O(V^2)", "N/A"]
                ],
                col_widths=[110, 85, 95, 95, 75, PRINTABLE_WIDTH - 460],
                styles=styles
            ),
            Spacer(1, 4),
            create_example_card(
                7 if page_idx == 153 else 8,
                "What defines a 'Stable' sorting algorithm, and why does stability matter in real-world database queries?" if page_idx == 153 else "Explain the difference between Big-O, Big-Omega, and Big-Theta notations.",
                "Technical Interview Question (Zoho, TCS, Wipro)",
                "A sorting algorithm is stable if it preserves the relative order of elements with equal keys. For example, if a list of employees is already sorted by Name and is subsequently sorted by Department using a stable sort, employees within the same department remain alphabetically sorted by name!" if page_idx == 153 else "Big-O (O) represents an asymptotic Upper Bound (worst-case growth rate). Big-Omega (&Omega;) represents a Lower Bound (best possible growth rate). Big-Theta (&Theta;) represents a Tight Bound where both upper and lower bounds match within constant factors (f(n) = &Theta;(g(n))).",
                "Merge Sort and TimSort are stable; QuickSort and HeapSort are unstable.", styles=styles
            ),
            Spacer(1, 4),
            create_practice_card(
                7 if page_idx == 153 else 8,
                "Which sorting algorithm achieves O(n) best-case performance on an already sorted array?" if page_idx == 153 else "What is the worst-case time complexity of QuickSort and when does it occur?",
                ["Selection Sort", "Insertion Sort", "Merge Sort", "Heap Sort"] if page_idx == 153 else ["O(n log n)", "O(n)", "O(n^2), when pivot is always extreme element", "O(2^n)"],
                "B" if page_idx == 153 else "C",
                "Insertion Sort checks if previous element is smaller; on sorted input, it makes 1 comparison per element and zero shifts &rarr; O(n)." if page_idx == 153 else "When pivot divides partition into 0 and n-1 elements (e.g. sorted array with last element as pivot), QuickSort degrades to O(n^2).",
                styles=styles
            )
        ]
        pages.append(p_items)

    # -------------------------------------------------------------------------
    # PAGES 155 & 156: OPERATING SYSTEMS CORE
    # -------------------------------------------------------------------------
    for page_idx in [155, 156]:
        sub_title = "Part 1: Processes, Threads, CPU Scheduling & Context Switching" if page_idx == 155 else "Part 2: Deadlocks, Coffman Conditions, Memory Management & Paging"
        p_items = [
            create_header_banner("Operating Systems Core Fundamentals", sub_title, "CHAPTER 6: CS FUNDAMENTALS", styles),
            Spacer(1, 4),
            create_callout_box("Core Operating Systems Concepts", [
                "&bull; <b>Process vs Thread:</b> Process is an independent program in execution with isolated memory space (code, data, heap, stack). A thread is a lightweight execution unit sharing the parent process's memory space and file descriptors.<br/>"
                "&bull; <b>Context Switching:</b> Saving state of current process/thread in PCB/TCB and loading another. Involves CPU overhead and cache invalidation.<br/>"
                "&bull; <b>CPU Scheduling:</b> FCFS (convoy effect), SJF/SRTF (optimal average waiting time, risk of starvation), Round Robin (time quantum based; pre-emptive, fair)."
            ] if page_idx == 155 else [
                "&bull; <b>Deadlock:</b> Two or more processes blocked indefinitely, each holding a resource the other needs.<br/>"
                "&bull; <b>The 4 Coffman Conditions (Must hold simultaneously for Deadlock):</b><br/>"
                "1) Mutual Exclusion, 2) Hold and Wait, 3) No Preemption, 4) Circular Wait.<br/>"
                "&bull; <b>Banker's Algorithm:</b> Resource allocation algorithm for deadlock avoidance by verifying Safe State.<br/>"
                "&bull; <b>Virtual Memory & Paging:</b> Translates virtual addresses to physical frames via Page Tables. <b>Thrashing:</b> High paging activity where OS spends more time swapping pages than executing instructions."
            ], border_color=NAVY, styles=styles),
            Spacer(1, 4),
            create_example_card(
                9 if page_idx == 155 else 10,
                "What is the difference between Multiprocessing and Multithreading, and when is each preferred in Python?" if page_idx == 155 else "What causes Thrashing in an operating system, and how can the OS mitigate it?",
                "Technical Interview Question (TCS, Zoho, Accenture)",
                "Multithreading runs multiple threads in a single process sharing memory. In Python, due to the Global Interpreter Lock (GIL), multithreading cannot achieve true CPU parallelism; it is used for I/O-bound tasks (network, disk). Multiprocessing spawns separate processes with independent memory spaces and GILs, enabling true multi-core parallel execution for CPU-heavy tasks." if page_idx == 155 else "Thrashing occurs when the total memory demand of active processes exceeds physical RAM capacity. The OS repeatedly encounters Page Faults, swapping pages between RAM and swap disk continuously, driving CPU utilization near zero. Mitigation: Reduce the degree of multiprogramming using the Working Set Model or Page Fault Frequency (PFF).",
                "Python GIL impacts CPU-bound threads, not multiprocessing.", styles=styles
            ),
            Spacer(1, 4),
            create_practice_card(
                9 if page_idx == 155 else 10,
                "Which CPU scheduling algorithm is non-preemptive and provably minimizes average waiting time?" if page_idx == 155 else "Which of the following is NOT a necessary Coffman condition for a deadlock to occur?",
                ["Round Robin", "Shortest Job First (SJF)", "Priority Preemptive", "FCFS"] if page_idx == 155 else ["Mutual Exclusion", "Circular Wait", "Preemption allowed", "Hold and Wait"],
                "B" if page_idx == 155 else "C",
                "Shortest Job First (SJF) gives the mathematically optimal minimum average waiting time." if page_idx == 155 else "Deadlocks require NO preemption. Allowing preemption breaks the deadlock condition.",
                styles=styles
            )
        ]
        pages.append(p_items)

    # -------------------------------------------------------------------------
    # PAGES 157 & 158: DBMS & SQL MASTER GUIDE
    # -------------------------------------------------------------------------
    for page_idx in [157, 158]:
        sub_title = "Part 1: Relational Model, ACID Properties & Normalization (1NF to BCNF)" if page_idx == 157 else "Part 2: SQL Joins, Indexing, Transactions & 10 Essential Placement Queries"
        p_items = [
            create_header_banner("DBMS & SQL Interview Master Guide", sub_title, "CHAPTER 6: CS FUNDAMENTALS", styles),
            Spacer(1, 4),
            create_callout_box("DBMS Theoretical Foundations", [
                "&bull; <b>ACID Properties:</b><br/>"
                "&bull; <b>Atomicity:</b> 'All or nothing'. Managed via transaction logs & rollback.<br/>"
                "&bull; <b>Consistency:</b> Database transitions from one valid state to another, preserving integrity constraints.<br/>"
                "&bull; <b>Isolation:</b> Concurrent transactions execute as if sequential. Levels: Read Uncommitted, Read Committed, Repeatable Read, Serializable.<br/>"
                "&bull; <b>Durability:</b> Committed transactions survive system crashes (WAL - Write-Ahead Logging).<br/>"
                "&bull; <b>Normalization:</b> 1NF (Atomic attributes), 2NF (No partial dependency on composite PK), 3NF (No transitive dependency X &rarr; Y &rarr; Z), BCNF (For every X &rarr; Y, X must be a super key)."
            ] if page_idx == 157 else [
                "&bull; <b>SQL Joins:</b> INNER JOIN (matches only), LEFT JOIN (all left + matched right), RIGHT JOIN, FULL OUTER JOIN.<br/>"
                "&bull; <b>B-Tree / B+Tree Indexing:</b> Indexes allow O(log n) lookups instead of O(n) full table scans. Primary index (clustered) physically orders rows; secondary index (non-clustered) holds pointers to rows.<br/>"
                "&bull; <b>HAVING vs WHERE:</b> WHERE filters individual rows before grouping; HAVING filters aggregated groups."
            ], border_color=NAVY, styles=styles),
            Spacer(1, 4),
            create_code_block(
                "-- High-Frequency Placement SQL Queries\n"
                "-- 1. Find 2nd Highest Salary in Employee table:\n"
                "SELECT MAX(salary) FROM Employee \n"
                "WHERE salary < (SELECT MAX(salary) FROM Employee);\n\n"
                "-- 2. Find Nth Highest Salary using DENSE_RANK():\n"
                "WITH RankedSalaries AS (\n"
                "    SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) as rnk\n"
                "    FROM Employee\n"
                ")\n"
                "SELECT salary FROM RankedSalaries WHERE rnk = 2;\n\n"
                "-- 3. Find duplicate emails in a table:\n"
                "SELECT email FROM Person GROUP BY email HAVING COUNT(email) > 1;\n\n"
                "-- 4. Find employees earning more than their managers:\n"
                "SELECT e.name AS Employee FROM Employee e\n"
                "JOIN Employee m ON e.managerId = m.id WHERE e.salary > m.salary;",
                language="SQL", styles=styles
            ),
            Spacer(1, 4),
            create_practice_card(
                11 if page_idx == 157 else 12,
                "Which normal form eliminates transitive dependencies between non-prime attributes?" if page_idx == 157 else "What is the difference between DELETE and TRUNCATE in SQL?",
                ["1NF", "2NF", "3NF", "BCNF"] if page_idx == 157 else ["DELETE is DDL, TRUNCATE is DML", "DELETE removes rows one-by-one with rollback; TRUNCATE deallocates pages (DDL, fast)", "No difference", "TRUNCATE takes WHERE clause"],
                "C" if page_idx == 157 else "B",
                "3NF eliminates transitive dependencies (A &rarr; B and B &rarr; C where C is non-prime)." if page_idx == 157 else "DELETE is a logged DML operation that supports WHERE clauses; TRUNCATE is a fast DDL command that resets the table by deallocating storage pages.",
                styles=styles
            )
        ]
        pages.append(p_items)

    # -------------------------------------------------------------------------
    # PAGES 159 & 160: COMPUTER NETWORKS & SOFTWARE ENGINEERING
    # -------------------------------------------------------------------------
    for page_idx in [159, 160]:
        sub_title = "Part 1: OSI 7 Layers, TCP/IP Suite, TCP vs UDP & Handshake" if page_idx == 159 else "Part 2: DNS, HTTP/HTTPS, Agile, Scrum & Git Version Control"
        p_items = [
            create_header_banner("Computer Networks & Software Engineering", sub_title, "CHAPTER 6: CS FUNDAMENTALS", styles),
            Spacer(1, 4),
            create_callout_box("Networking & Protocol Blueprint", [
                "&bull; <b>OSI 7 Layers (All People Seem To Need Data Processing):</b><br/>"
                "7. Application (HTTP, FTP, DNS) | 6. Presentation (SSL/TLS, ASCII) | 5. Session | 4. Transport (TCP, UDP, Ports) | 3. Network (IP, Routers, ICMP) | 2. Data Link (Ethernet, MAC, Switches) | 1. Physical (Cables, Bits).<br/>"
                "&bull; <b>TCP vs UDP:</b> TCP is connection-oriented, reliable (acknowledgments, retransmission), flow-controlled, slower (3-way handshake: SYN &rarr; SYN-ACK &rarr; ACK). UDP is connectionless, unreliable, low-latency (streaming, VoIP, DNS, gaming)."
            ] if page_idx == 159 else [
                "&bull; <b>DNS (Domain Name System):</b> Translates domain names (google.com) to IP addresses (142.250.x.x) via hierarchical resolution: Local Cache &rarr; Root Server &rarr; TLD Server &rarr; Authoritative Name Server.<br/>"
                "&bull; <b>HTTP vs HTTPS:</b> HTTP transfers plain text over port 80. HTTPS encrypts data using TLS/SSL over port 443 with asymmetric public-key certificate verification and symmetric session encryption.<br/>"
                "&bull; <b>Agile & Scrum:</b> Iterative development in sprints (1-4 weeks). Ceremonies: Daily Standup, Sprint Planning, Review, Retrospective.<br/>"
                "&bull; <b>Git Essentials:</b> `git merge` vs `git rebase` (rebase rewrites commit history linearly; merge preserves branch history with merge commit)."
            ], border_color=NAVY, styles=styles),
            Spacer(1, 4),
            create_example_card(
                13 if page_idx == 159 else 14,
                "What happens step-by-step when you type 'https://www.google.com' into your browser and press Enter?" if page_idx == 159 else "Explain the difference between Symmetric and Asymmetric encryption.",
                "Classic Placement Interview Question (All Top Recruiters)",
                "1) Browser checks browser cache & OS DNS cache. If missed, queries DNS resolver to get Google's IP address.<br/>2) Browser initiates TCP 3-Way Handshake (SYN, SYN-ACK, ACK) with the web server on Port 443.<br/>3) TLS Handshake executes: client verifies server's SSL certificate and negotiates symmetric session keys.<br/>4) Browser sends HTTP GET request over encrypted TLS tunnel.<br/>5) Server processes request, queries database, and returns HTTP 200 OK with HTML payload.<br/>6) Browser parses DOM, fetches CSS/JS, and renders the webpage." if page_idx == 159 else "Symmetric encryption uses a single shared secret key for both encryption and decryption (AES). Very fast, but secure key exchange is difficult. Asymmetric encryption uses a mathematically linked key pair: a Public Key (freely shared to encrypt) and a Private Key (kept secret to decrypt, e.g. RSA). HTTPS uses asymmetric encryption to exchange a temporary symmetric session key, then uses symmetric encryption for high-speed data transmission.",
                "Comprehensive answer demonstrates end-to-end full-stack networking understanding.", styles=styles
            ),
            Spacer(1, 4),
            create_practice_card(
                13 if page_idx == 159 else 14,
                "At which OSI layer do Routers operate?" if page_idx == 159 else "What HTTP status code indicates that the requested resource was moved permanently?",
                ["Data Link Layer (Layer 2)", "Network Layer (Layer 3)", "Transport Layer (Layer 4)", "Application Layer (Layer 7)"] if page_idx == 159 else ["200", "301", "404", "500"],
                "B" if page_idx == 159 else "B",
                "Routers inspect IP packet headers and operate at Network Layer 3." if page_idx == 159 else "HTTP 301 signifies 'Moved Permanently'. HTTP 302 signifies 'Found' (Temporary redirect).",
                styles=styles
            )
        ]
        pages.append(p_items)

    return pages
