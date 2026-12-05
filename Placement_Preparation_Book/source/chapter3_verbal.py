"""
Chapter 3: Verbal Ability and English (15 Pages: Pages 67 - 81)
Covers all core verbal ability and English concepts for IT placements:
- Grammar Rules & Parts of Speech
- Subject-Verb Agreement & Tenses
- Articles, Prepositions & Conjunctions
- Sentence Correction & Error Spotting
- High-Frequency Placement Vocabulary (Synonyms & Antonyms)
- Idioms, Phrases & One-Word Substitutions
- Para Jumbles & Sentence Completion
- Reading Comprehension Strategies & Passages
"""
from reportlab.platypus import Paragraph, Spacer
from reportlab.lib import colors
from config import PRINTABLE_WIDTH, TEAL, NAVY, AMBER, LIGHT_BG
from components import (
    create_header_banner, create_section_banner, create_callout_box,
    create_formula_box, create_example_card, create_practice_card,
    create_table_grid
)

def get_chapter3_pages(styles):
    pages = []
    
    # -------------------------------------------------------------------------
    # PAGE 67 (Ch3 Page 1): ESSENTIAL GRAMMAR RULES & PARTS OF SPEECH
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("English Grammar Fundamentals", "Part 1: 8 Parts of Speech & Common Structural Traps", "CHAPTER 3: VERBAL ABILITY", styles),
        Spacer(1, 4),
        create_callout_box("The 8 Parts of Speech & Placement Pitfalls", [
            "&bull; <b>Nouns:</b> Collective nouns (team, jury, committee) take singular verbs when operating as a unit, plural when divided.<br/>"
            "&bull; <b>Pronouns:</b> Ensure pronoun-antecedent agreement in number and gender. Between you and <i>me</i> (objective case, NOT <i>I</i>).<br/>"
            "&bull; <b>Adjectives vs Adverbs:</b> 'He ran quick' is incorrect &rarr; 'He ran <i>quickly</i>' (adverb modifies verb).<br/>"
            "&bull; <b>Dangling Modifiers:</b> 'Walking down the street, the trees were beautiful' &rarr; Incorrect (trees weren't walking!). Correct: 'Walking down the street, <i>I noticed</i> the beautiful trees.'"
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            1, "Identify the grammatical error: 'Each of the students (A) / are required to submit (B) / their assignment by Monday (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "1) 'Each' is an indefinite pronoun that is strictly SINGULAR.<br/>"
            "2) Therefore, the auxiliary verb must be singular: 'is required' (not 'are required').<br/>"
            "3) Correct sentence: 'Each of the students <i>is required</i> to submit <i>his or her</i> assignment...'<br/>"
            "Error is in part (B).",
            "'Each of' / 'Either of' / 'Neither of' always takes a singular verb.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            1, "Find the incorrect part: 'Between you and I (A) / neither of the candidates (B) / is suitable for this technical role (C) / No error (D).'",
            ["A", "B", "C", "D"], "A",
            "'Between' is a preposition, and prepositions govern objective pronouns. It must be 'Between you and me' (not 'I'). Error in (A).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 68 (Ch3 Page 2): NOUNS, PRONOUNS & PARALLEL STRUCTURE
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Grammar: Parallelism & Pronoun Case Agreement", styles=styles),
        Spacer(1, 4),
        create_callout_box("The Law of Parallel Structure", [
            "Elements in a list or comparison must share the same grammatical form:<br/>"
            "&bull; Incorrect: 'She likes coding, designing, and to test apps.'<br/>"
            "&bull; Correct: 'She likes <i>coding</i>, <i>designing</i>, and <i>testing</i> apps.' (All gerunds).<br/>"
            "&bull; Correlative Conjunctions (Either...or, Neither...nor, Not only...but also) must precede identical grammatical structures."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            2, "Identify the error: 'He not only lost (A) / his smartphone (B) / but also his wallet during the commute (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "In correlative conjunctions, 'not only' and 'but also' must balance grammatically.<br/>"
            "'but also' is followed by a noun phrase ('his wallet'). Therefore, 'not only' must be followed by a noun phrase ('his smartphone').<br/>"
            "Correct: 'He lost <i>not only his smartphone but also his wallet</i>...'<br/>"
            "Error is in part (A).",
            "Balance the placements of 'not only' and 'but also'.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            2, "Spot the error: 'The manager asked the team to work efficiently (A) / and that they should complete (B) / the sprint on time (C) / No error (D).'",
            ["A", "B", "C", "D"], "B",
            "Faulty parallelism. 'To work efficiently and that they should complete' &rarr; Should be: 'to work efficiently and <i>to complete</i> the sprint on time'. Error in (B).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 69 (Ch3 Page 3): SUBJECT-VERB AGREEMENT
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Subject-Verb Agreement", "Part 1: The 10 Golden Rules for Technical Placement Tests", "CHAPTER 3: VERBAL ABILITY", styles),
        Spacer(1, 4),
        create_callout_box("The 5 Most Tested Subject-Verb Rules", [
            "1. <b>Intervening Phrases:</b> Words coming between subject and verb (as well as, along with, together with, accompanied by) do NOT change the number of the subject.<br/>"
            "2. <b>Proximity Rule:</b> With 'Either...or', 'Neither...nor', the verb agrees with the CLOSER subject.<br/>"
            "3. <b>'A number of' vs 'The number of':</b> 'A number of' = Plural verb. 'The number of' = Singular verb.<br/>"
            "4. <b>Plural-looking Singular Nouns:</b> Mathematics, Physics, News, Politics take SINGULAR verbs.<br/>"
            "5. <b>Quantities & Amounts:</b> 50 kilometers, 100 dollars, 5 years take SINGULAR verbs when viewed as a single unit."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            3, "'The CEO, along with the vice presidents, (A) / have arrived at the auditorium (B) / for the annual shareholder meeting (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "The subject is 'The CEO' (singular). The phrase 'along with the vice presidents' is parenthetical and does not make the subject plural.<br/>"
            "Therefore, verb must be singular: 'has arrived' (not 'have arrived').<br/>"
            "Error is in part (B).",
            "Ignore phrases enclosed by 'along with', 'as well as', 'in addition to'.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            3, "'Neither the software engineers nor the project manager (A) / were aware of the production bug (B) / before deployment (C) / No error (D).'",
            ["A", "B", "C", "D"], "B",
            "Under Neither...nor, the verb agrees with the nearer subject ('the project manager' = singular). Verb must be 'was aware'. Error in (B).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 70 (Ch3 Page 4): TENSES & CONDITIONAL CLAUSES
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Verb Tenses & The 3 Conditional Clauses (If-Then Logic)", styles=styles),
        Spacer(1, 4),
        create_callout_box("The 3 English Conditionals in Placement Tests", [
            "&bull; <b>Type 1 (Probable):</b> If + Simple Present &rarr; will + V1 (e.g., 'If it rains, we will cancel the match').<br/>"
            "&bull; <b>Type 2 (Hypothetical):</b> If + Simple Past (were) &rarr; would + V1 (e.g., 'If I were you, I would accept the offer').<br/>"
            "&bull; <b>Type 3 (Impossible Past):</b> If + Past Perfect (had + V3) &rarr; would have + V3 (e.g., 'If he had studied, he would have cleared the test').<br/>"
            "&bull; <b>Since / For:</b> 'Since' specifies a starting point in time (since 2020); 'For' specifies a duration (for 5 years)."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            4, "'If she would have prepared well (A) / she would have cleared (B) / the TCS Digital interview with ease (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "In a past conditional (Type 3), the 'if-clause' CANNOT take 'would have'. It must take 'had + V3'.<br/>"
            "Correct: 'If she <i>had prepared</i> well, she would have cleared...'<br/>"
            "Error is in part (A).",
            "Never use 'would have' in the if-clause!", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            4, "'The server is down since 6:00 AM this morning (A) / causing severe latency (B) / for all active client sessions (C) / No error (D).'",
            ["A", "B", "C", "D"], "A",
            "An action starting in the past and continuing into the present requires Present Perfect Continuous: 'has been down' (not 'is down'). Error in (A).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 71 (Ch3 Page 5): ARTICLES & DETERMINERS
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Articles & Determiners", "Part 1: Definite, Indefinite & Omission of Articles", "CHAPTER 3: VERBAL ABILITY", styles),
        Spacer(1, 4),
        create_callout_box("Article Rules & Traps", [
            "&bull; <b>A vs An:</b> Depends on SOUND, not the written letter! 'An honest man' (silent h), 'A university' (starts with 'yoo' consonant sound), 'An MBA' (starts with 'em' vowel sound), 'A European' (consonant sound).<br/>"
            "&bull; <b>The Definite Article 'The':</b> Used before superlative degrees (the best), unique entities (the sun), rivers, oceans, mountain ranges, and countries with plural/union names (The USA, The Netherlands).<br/>"
            "&bull; <b>Omission of 'The':</b> Do NOT use before proper nouns, sports, meals, or abstract concepts."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            5, "'He is a honorable member (A) / of the technical advisory committee (B) / appointed by the university (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "'Honorable' begins with a silent 'h' and produces a vowel sound ('on-er-able').<br/>"
            "Therefore, the article must be 'an' (not 'a').<br/>"
            "Error is in part (A).",
            "Listen to the phonetic pronunciation, not the spelling.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            5, "'The higher you climb (A) / the colder it gets (B) / on the Mount Everest (C) / No error (D).'",
            ["A", "B", "C", "D"], "C",
            "The definite article 'the' is used before mountain ranges (The Himalayas, The Alps), but NEVER before individual mountain peaks (Mount Everest, Mount Fuji). Error in (C).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 72 (Ch3 Page 6): PREPOSITIONS & CONJUNCTIONS
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Prepositions: Fixed Collocations & Subtle Distinctions", styles=styles),
        Spacer(1, 4),
        create_callout_box("High-Frequency Preposition Pairs in Placements", [
            "&bull; <b>Absolve FROM</b> &nbsp;|&nbsp; <b>Accustomed TO</b> &nbsp;|&nbsp; <b>Abide BY</b> &nbsp;|&nbsp; <b>Adhere TO</b><br/>"
            "&bull; <b>Congratulate ON</b> (NOT for!) &nbsp;|&nbsp; <b>Cope WITH</b> (NOT cope up with!)<br/>"
            "&bull; <b>Differ FROM</b> (an object) &nbsp;|&nbsp; <b>Differ WITH</b> (a person on views)<br/>"
            "&bull; <b>Between</b> (two entities) vs <b>Among</b> (three or more entities)<br/>"
            "&bull; <b>Beside</b> (by the side of) vs <b>Besides</b> (in addition to)"
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            6, "'The developer could not (A) / cope up with the heavy workload (B) / during the final release cycle (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "'Cope up with' is a widespread Indian English colloquial error. The correct English idiom is strictly 'cope with'.<br/>"
            "Correct: 'The developer could not <i>cope with</i> the heavy workload...'<br/>"
            "Error is in part (B).",
            "'Cope with' is the only correct standard English form.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            6, "'I congratulated him (A) / for his outstanding performance (B) / in the national hackathon (C) / No error (D).'",
            ["A", "B", "C", "D"], "B",
            "One congratulates someone ON an achievement, never FOR. Correct: 'congratulated him ON his outstanding performance'. Error in (B).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 73 (Ch3 Page 7): SENTENCE CORRECTION & ERROR SPOTTING 1
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Sentence Correction & Error Spotting", "Part 1: Redundancy, Word Choice & Modifier Misplacement", "CHAPTER 3: VERBAL ABILITY", styles),
        Spacer(1, 4),
        create_callout_box("Redundancy Traps in Placement Tests", [
            "&bull; 'Return back' &rarr; Incorrect (Use only <i>return</i>).<br/>"
            "&bull; 'Revert back' &rarr; Incorrect (Use only <i>revert</i>).<br/>"
            "&bull; 'Repeat again' &rarr; Incorrect (Use only <i>repeat</i>).<br/>"
            "&bull; 'Sufficient enough' &rarr; Incorrect (Use either <i>sufficient</i> or <i>enough</i>).<br/>"
            "&bull; 'Reason is because' &rarr; Incorrect (Use <i>reason is that</i>)."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_example_card(
            7, "'Kindly revert back to this email (A) / with the revised project proposal (B) / before the close of business today (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "'Revert' means 'to return to a previous state or reply'. Adding 'back' is completely redundant.<br/>"
            "Correct: 'Kindly <i>revert to this email</i>...'<br/>"
            "Error is in part (A).",
            "Never append 'back' to revert, return, or retreat.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            7, "'The reason why he failed the coding test (A) / was because he did not practice (B) / algorithmic problems regularly (C) / No error (D).'",
            ["A", "B", "C", "D"], "B",
            "'The reason why... was because' is redundant. Use 'The reason why... was <i>that</i>...'. Error in (B).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGE 74 (Ch3 Page 8): SENTENCE CORRECTION & ERROR SPOTTING 2
    # -------------------------------------------------------------------------
    p = [
        create_section_banner("Sentence Correction: Advanced Subject Clashes & Inversion", styles=styles),
        Spacer(1, 4),
        create_callout_box("Inversion Rules (Hard Placement Questions)", [
            "When negative or restrictive adverbs begin a sentence, the auxiliary verb precedes the subject:<br/>"
            "&bull; 'Hardly had I opened the laptop <b>when</b> the battery died.' (NOT than!).<br/>"
            "&bull; 'Scarcely had the test started <b>when</b> the connection dropped.'<br/>"
            "&bull; 'No sooner did the train arrive <b>than</b> the passengers rushed.' (NOT when!)."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            8, "'No sooner had the interviewer (A) / asked the question (B) / when the candidate answered with confidence (C) / No error (D).'",
            "Options: A) A &nbsp; B) B &nbsp; C) C &nbsp; D) D",
            "'No sooner' is ALWAYS paired with 'than', never 'when'.<br/>"
            "'Hardly' and 'Scarcely' take 'when'.<br/>"
            "Correct: 'No sooner had the interviewer asked the question <i>than</i> the candidate answered...'<br/>"
            "Error is in part (C).",
            "Remember: No sooner... THAN. Hardly/Scarcely... WHEN.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            8, "'Seldom we have seen (A) / such dedication and resilience (B) / among fresh college graduates (C) / No error (D).'",
            ["A", "B", "C", "D"], "A",
            "Negative adverb 'Seldom' at the beginning requires subject-verb inversion: 'Seldom <i>have we seen</i>...'. Error in (A).", styles=styles
        )
    ]
    pages.append(p)

    # -------------------------------------------------------------------------
    # PAGES 75 & 76: HIGH-FREQUENCY PLACEMENT VOCABULARY
    # -------------------------------------------------------------------------
    for page_idx in [75, 76]:
        sub_title = "Part 1: High-Frequency Placement Synonyms & Antonyms (A - M)" if page_idx == 75 else "Part 2: High-Frequency Placement Synonyms & Antonyms (N - Z)"
        p_items = [
            create_header_banner("Placement Vocabulary Master List", sub_title, "CHAPTER 3: VERBAL ABILITY", styles),
            Spacer(1, 4),
            create_table_grid(
                ["Word", "Meaning / Context", "Synonyms", "Antonyms"],
                [
                    ["Aberration", "Departure from normal/expected", "Anomaly, deviation", "Normality, conformity"],
                    ["Alacrity", "Brisk and cheerful readiness", "Eagerness, enthusiasm", "Lethargy, apathy"],
                    ["Candor", "Quality of being open and honest", "Frankness, sincerity", "Deceit, evasion"],
                    ["Ephemeral", "Lasting for a very short time", "Transient, fleeting", "Permanent, enduring"],
                    ["Fastidious", "Very attentive to accuracy/detail", "Meticulous, punctilious", "Careless, sloppy"],
                    ["Gregarious", "Fond of company, sociable", "Outgoing, companionable", "Introverted, solitary"],
                    ["Meticulous", "Showing great care and precision", "Scrupulous, painstaking", "Careless, negligent"],
                    ["Pragmatic", "Dealing with things sensibly", "Practical, realistic", "Idealistic, impractical"],
                    ["Tenacious", "Holding fast, persistent", "Resolute, unyielding", "Fickle, weak"],
                    ["Venerate", "Regard with great respect", "Revere, worship", "Disdain, despise"]
                ] if page_idx == 75 else [
                    ["Nebulous", "Unclear, vague, or ill-defined", "Ambiguous, obscure", "Clear, distinct"],
                    ["Obdurate", "Stubbornly refusing to change", "Obstinate, intransigent", "Compliant, malleable"],
                    ["Paucity", "The presence of something in small quantity", "Scarcity, dearth, lack", "Abundance, surfeit"],
                    ["Quixotic", "Exceedingly idealistic; unrealistic", "Visionary, utopian", "Pragmatic, sensible"],
                    ["Rancor", "Bitterness or resentfulness", "Malice, hostility", "Benevolence, goodwill"],
                    ["Spurious", "Not genuine, authentic, or true", "Bogus, counterfeit", "Genuine, authentic"],
                    ["Tantamount", "Equivalent in seriousness or value", "Commensurate, equal", "Different, unequal"],
                    ["Ubiquitous", "Present, appearing, or found everywhere", "Omnipresent, pervasive", "Rare, scarce"],
                    ["Vacillate", "Waver between opinions or actions", "Hesitate, oscillate", "Decide, resolve"],
                    ["Zealous", "Having or showing passion and zeal", "Fervent, ardent", "Apathetic, indifferent"]
                ],
                col_widths=[75, 170, 140, PRINTABLE_WIDTH - 385],
                styles=styles
            ),
            Spacer(1, 4),
            create_example_card(
                9 if page_idx == 75 else 10,
                "Choose the word closest in meaning to 'METICULOUS':" if page_idx == 75 else "Choose the antonym of 'PAUCITY':",
                "Options: A) Careless &nbsp; B) Painstaking &nbsp; C) Hasty &nbsp; D) Indifferent" if page_idx == 75 else "Options: A) Scarcity &nbsp; B) Dearth &nbsp; C) Surfeit &nbsp; D) Poverty",
                "'Meticulous' means extremely thorough and showing great attention to detail. Closest is 'Painstaking'." if page_idx == 75 else "'Paucity' means extreme shortage or scarcity. Its opposite is 'Surfeit' (excess or abundance).",
                "Break words into Latin roots where possible.", styles=styles
            ),
            Spacer(1, 4),
            create_practice_card(
                9 if page_idx == 75 else 10,
                "Select the antonym for 'EPHEMERAL':" if page_idx == 75 else "Select the synonym for 'SPURIOUS':",
                ["Transient", "Permanent", "Short-lived", "Evanevolent"] if page_idx == 75 else ["Authentic", "Counterfeit", "Original", "Honest"],
                "B",
                "'Ephemeral' means short-lived. Opposite is 'Permanent'." if page_idx == 75 else "'Spurious' means false or fake. Synonym is 'Counterfeit'.",
                styles=styles
            )
        ]
        pages.append(p_items)

    # -------------------------------------------------------------------------
    # PAGES 77 & 78: IDIOMS, PHRASAL VERBS & ONE-WORD SUBSTITUTIONS
    # -------------------------------------------------------------------------
    for page_idx in [77, 78]:
        sub_name = "Essential Idioms & Common Phrasal Verbs" if page_idx == 77 else "One-Word Substitutions & Technical Jargon"
        p_items = [
            create_section_banner(sub_name, styles=styles),
            Spacer(1, 4),
            create_callout_box("High-Frequency Expressions", [
                "&bull; <b>Burn the midnight oil:</b> Work late into the night. &nbsp;|&nbsp; <b>Bite the bullet:</b> Face a difficult situation with courage.<br/>"
                "&bull; <b>At the drop of a hat:</b> Instantly, without hesitation. &nbsp;|&nbsp; <b>Back to the drawing board:</b> Start over after failure.<br/>"
                "&bull; <b>Call it a day:</b> Stop working on something. &nbsp;|&nbsp; <b>Hit the nail on the head:</b> Exactly right."
            ] if page_idx == 77 else [
                "&bull; <b>Altruist:</b> One who works unselfishly for the welfare of others.<br/>"
                "&bull; <b>Panacea:</b> A remedy for all diseases or problems.<br/>"
                "&bull; <b>Polyglot:</b> A person who knows and uses several languages.<br/>"
                "&bull; <b>Infallible:</b> Incapable of making mistakes or being wrong."
            ], border_color=TEAL, styles=styles),
            Spacer(1, 4),
            create_example_card(
                11 if page_idx == 77 else 12,
                "What does the idiom 'Break the ice' mean?" if page_idx == 77 else "A person who can use both hands with equal skill is known as:",
                "Options: A) To shatter glass &nbsp; B) To initiate conversation in a tense atmosphere &nbsp; C) To feel cold &nbsp; D) To quit" if page_idx == 77 else "Options: A) Ambivalent &nbsp; B) Ambidextrous &nbsp; C) Ambiguous &nbsp; D) Amphibian",
                "'Break the ice' means to relieve social tension and get conversation started." if page_idx == 77 else "'Ambi' (both) + 'dexter' (right hand) = 'Ambidextrous'.",
                "Idioms must be interpreted figuratively, never literally.", styles=styles
            ),
            Spacer(1, 4),
            create_practice_card(
                11 if page_idx == 77 else 12,
                "Choose the meaning of 'To beat around the bush':" if page_idx == 77 else "A solution or remedy for all difficulties is called:",
                ["To avoid the main topic", "To clean the garden", "To seek guidance", "To run away"] if page_idx == 77 else ["Antidote", "Panacea", "Antibiotic", "Placebo"],
                "A" if page_idx == 77 else "B",
                "'To beat around the bush' means speaking evasively without getting to the point." if page_idx == 77 else "'Panacea' is a universal remedy for all difficulties.",
                styles=styles
            )
        ]
        pages.append(p_items)

    # -------------------------------------------------------------------------
    # PAGES 79 & 80: PARA JUMBLES & SENTENCE COMPLETION
    # -------------------------------------------------------------------------
    for page_idx in [79, 80]:
        sub_name = "Para Jumbles: Mandatory Pairs & Chronology Techniques" if page_idx == 79 else "Sentence Completion & Cloze Test Strategies"
        p_items = [
            create_header_banner("Sentence Structure & Jumbles", sub_name, "CHAPTER 3: VERBAL ABILITY", styles),
            Spacer(1, 4),
            create_callout_box("Tactics for Para Jumbles (Sentence Rearrangement)", [
                "1) <b>Find the Opening Sentence:</b> Must be an independent statement introducing a noun or topic. (Cannot start with 'However', 'Therefore', 'This', 'He').<br/>"
                "2) <b>Identify Mandatory Pairs:</b> Look for Noun-Pronoun linkages, Cause-and-Effect connectors, or Chronological time markers.<br/>"
                "3) <b>Use Options:</b> Check the starting and ending letters given in the 4 options to eliminate 2 choices immediately."
            ] if page_idx == 79 else [
                "1) <b>Read the whole passage first</b> to understand the overarching tone and theme.<br/>"
                "2) <b>Predict the missing word</b> mentally before looking at the options.<br/>"
                "3) <b>Check Grammar Constraints:</b> Look at the parts of speech required (noun, verb, adjective, preposition)."
            ], border_color=NAVY, styles=styles),
            Spacer(1, 4),
            create_example_card(
                13 if page_idx == 79 else 14,
                "Arrange sentences into a coherent paragraph:\nP: This rapid digitization creates vast employment opportunities.\nQ: Information technology has transformed modern economies.\nR: However, it also demands continuous upskilling from engineers.\nS: In particular, cloud computing and AI lead this transformation.",
                "Options: A) QSPR &nbsp; B) PQRS &nbsp; C) QPSR &nbsp; D) SQPR" if page_idx == 79 else "Fill in the blank: 'Despite facing numerous obstacles, the startup _____ and achieved profitability.'",
                "1) Q introduces the general theme (IT transforming modern economies) &rarr; Opening sentence.<br/>2) S elaborates on Q ('In particular, cloud computing and AI') &rarr; QS is a mandatory pair.<br/>3) P highlights the positive outcome ('creates employment').<br/>4) R introduces the contrasting challenge with 'However' &rarr; Conclusion.<br/>Sequence = QSPR." if page_idx == 79 else "The transition word 'Despite' indicates contrast with 'obstacles'. The verb must denote perseverance: 'persevered'.",
                "Look for QS pair and ending contrast R.", styles=styles
            ),
            Spacer(1, 4),
            create_practice_card(
                13 if page_idx == 79 else 14,
                "Arrange: P: He decided to study Python. Q: Rohan wanted to become a software engineer. R: Today, he builds automation tools. S: He enrolled in an online boot camp.",
                ["QPSR", "PQRS", "RQPS", "SPQR"] if page_idx == 79 else ["persevered", "collapsed", "hesitated", "withdrew"],
                "A",
                "Q introduces Rohan's goal &rarr; P action decided &rarr; S enrollment &rarr; R current result. Sequence = QPSR." if page_idx == 79 else "'Persevered' correctly fits the contrast required by 'Despite'.",
                styles=styles
            )
        ]
        pages.append(p_items)

    # -------------------------------------------------------------------------
    # PAGE 81 (Ch3 Page 15): READING COMPREHENSION
    # -------------------------------------------------------------------------
    p = [
        create_header_banner("Reading Comprehension (RC)", "Speed Reading, Central Idea Extraction & Question Types", "CHAPTER 3: VERBAL ABILITY", styles),
        Spacer(1, 4),
        create_callout_box("RC Strategy: The Skim-Scan Method", [
            "&bull; <b>Skim the First & Last Paragraphs:</b> Identifies the central thesis and the author's concluding viewpoint.<br/>"
            "&bull; <b>Read the Questions First (Key-word spotting):</b> Note names, dates, technical terms before reading the body paragraphs.<br/>"
            "&bull; <b>Question Types:</b> Direct factual questions, Vocabulary in context, Author's tone (Optimistic, Critical, Skeptical), Main idea, Inference."
        ], border_color=NAVY, styles=styles),
        Spacer(1, 4),
        create_callout_box("Practice Passage: The Rise of Generative AI in Enterprise", [
            "Artificial intelligence is no longer restricted to research laboratories; it has transitioned into an enterprise imperative. "
            "Large language models (LLMs) and automated workflows allow businesses to generate code, automate customer interactions, "
            "and synthesize complex data within seconds. However, this acceleration brings significant governance challenges. Issues of data privacy, "
            "algorithmic bias, and hallucinated outputs demand robust engineering safeguards. Organizations that implement rigorous testing, "
            "human-in-the-loop validation, and continuous ethical auditing will gain lasting competitive advantages, while those rushing unverified models "
            "risk catastrophic security breaches and reputational damage."
        ], border_color=TEAL, styles=styles),
        Spacer(1, 4),
        create_example_card(
            15, "According to the passage, what distinguishes successful organizations adopting Generative AI?",
            "Options: A) Completely eliminating human workers &nbsp; B) Implementing human-in-the-loop validation and rigorous auditing &nbsp; C) Deploying models without delay &nbsp; D) Avoiding large language models",
            "The passage explicitly states: 'Organizations that implement rigorous testing, human-in-the-loop validation, and continuous ethical auditing will gain lasting competitive advantages.' Hence option B.",
            "Match key phrases directly back to the text.", styles=styles
        ),
        Spacer(1, 4),
        create_practice_card(
            15, "What is the primary tone of the author in the passage?",
            ["Cynical and dismissive", "Pragmatic and balanced", "Purely promotional", "Aggressive"], "B",
            "The author highlights both benefits (acceleration, automation) and risks (hallucinations, bias) while proposing balanced solutions. The tone is pragmatic and balanced.", styles=styles
        )
    ]
    pages.append(p)

    return pages
