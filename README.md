# Compiler Design, Explained Like a Story

Study material for compiler design, for **GATE CS** and **university semester exams**, written with [understudy](https://github.com/persxn/understudy).

**Read it online: https://persxn.github.io/compiler-design/**

13 chapters, 96 sections, about 171,000 words, every chapter written to understudy's standard and given its review pass:

| Part | Chapters |
|---|---|
| I · See the whole machine | 1 What a compiler does, phase by phase |
| II · The front end | 2 Lexical analysis · 3 Grammars and top-down parsing · 4 Bottom-up parsing (LR family) · 5 Syntax-directed translation · 6 Intermediate code |
| III · The back end | 7 Run-time environments · 8 Basic blocks and code generation · 9 Code optimization and data-flow analysis |
| IV · Exam kit | 10 Cheat sheets · 11 Flashcards (101 cards) · 12 GATE-pattern solved problems (70+ worked, plus a 20-question timed mock) · 13 Semester exam: 31 model answers and a mock paper |

Every section ends in **Check yourself** questions with hidden answers; every chapter ends in a practice ladder. Chapters 2 to 5 (lexical analysis to syntax-directed translation) were given a mastery revision on 29 November 2026: deeper inner mechanisms, 64 new figures (automata, LR item sets, annotated trees, parser models) and a full question bank each (GATE MCQ, MSQ and NAT; semester short and 10-mark long answers with model answers). Every numerical (token counts, FIRST/FOLLOW, LR tables and state counts, DFA sizes, DAGs, scope and parameter-passing outputs, data-flow sets, register counts) was computed by a throwaway program, and each chapter had an independent review that recomputed its answers. State diagrams are drawn by [`tools/fsm_draw.py`](tools/fsm_draw.py) (Graphviz, in the book's figure style). The review record is in [`compiler-design/REVIEW.md`](compiler-design/REVIEW.md).

Notation follows Aho, Lam, Sethi and Ullman, *Compilers: Principles, Techniques and Tools*, 2nd edition (the Dragon Book). Scope follows the GATE CS 2027 syllabus, Section 7.

The chapters are plain Markdown in [`compiler-design/chapters/`](compiler-design/chapters/), so they also read fine on GitHub or print straight from the site.
