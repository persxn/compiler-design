# Compiler design practices worth teaching

Sources read 2026-11-29 as reading material only:
- [Dragon] Aho, Lam, Sethi, Ullman, Compilers: Principles, Techniques and Tools, 2nd ed., Pearson 2007 (chapters 1 to 9 read for notation and algorithms)
- [GATE27] GATE 2027 CS syllabus, IIT Madras, https://gate2027.iitm.ac.in/static/doc/GATE2027_Syllabus/CS_GATE2027_Syllabus.pdf (Section 7)

## Habits

1. Write the augmented production S' → S before drawing any LR automaton, and number every production before filling a table. From chapter 4. [Dragon, 2026-11-29]
2. Before answering a counting question (tokens, states, temporaries, registers), write the items being counted in a list, then count the list, never in your head. From chapter 2. [Dragon, 2026-11-29]
3. In a FOLLOW computation, always put $ in FOLLOW of the start symbol first. From chapter 3. [Dragon, 2026-11-29]
4. In data-flow questions, say the direction (forward or backward) and the meet (union or intersection) before writing any equation. From chapter 9. [Dragon, 2026-11-29]

## Facts that change

- GATE CS 2027 Section 7 (Compiler Design) lists: lexical analysis, parsing, syntax-directed translation, runtime environments, intermediate code generation, local optimisation, data flow analyses (constant propagation, liveness analysis, common subexpression elimination). [GATE27, 2026-11-29]
- Bison 3.8.2 lists one more state than the textbook LR(0)/LR(1) count (rule 0 is `$accept: S $end`, with a state after `$end`): E/T/F 13, canonical-lr 23. `-Wall` suggests `%precedence` instead of `%right` for a token used only in `%prec`, and warns `useless precedence and associativity` when a `%prec` is missing. [Bison 3.8.2 run, 2026-11-29]
- Bison 3.8.2 compiles `$k` in a rule with r body symbols to `yyvsp[k − r]` (so `$0` is the value just below the body) and sets `$$ = $1` (`yyval = yyvsp[1-yylen]`) before every action; with `-Wall` it warns `unused value: $N [-Wmidrule-values]` when a mid-rule value is read only through `$0`. [Bison 3.8.2 run, 2026-11-29]
- C (gcc 13): typedef names are synonyms (`typedef int A; typedef int B; A x; B y = x;` compiles); struct types with identical members but different tags are incompatible (`incompatible types when assigning to type 'struct Q' from type 'struct P'`). [gcc 13 run, 2026-11-29]
- Semester syllabi differ by university; most also include code generation, register allocation, peephole optimization, loop optimization and symbol tables, which GATE does not list by name. [Dragon, 2026-11-29]

## Handle with care

- Exam answers that quote a "standard" table size (for example "SLR and LALR always have the same number of states"): true for the state count, not for the entries in the table. Say which. [Dragon, 2026-11-29]
