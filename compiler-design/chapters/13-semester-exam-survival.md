# Chapter 13: Semester exam survival

<!-- contents -->
- [13.1 How to write a long answer that scores](#131-how-to-write-a-long-answer-that-scores)
- [13.2 Model answers: front end](#132-model-answers-front-end)
- [13.3 Model answers: parsing](#133-model-answers-parsing)
- [13.4 Model answers: translation and intermediate code](#134-model-answers-translation-and-intermediate-code)
- [13.5 Model answers: run time, code generation and optimization](#135-model-answers-run-time-code-generation-and-optimization)
- [13.6 Practice: a full mock semester paper](#136-practice-a-full-mock-semester-paper)
<!-- /contents -->

## 13.1 How to write a long answer that scores

<!-- teaches: long-answer-shape = long-answer structure -->
GATE rewards a correct number. A university paper rewards a **complete, well-laid-out answer**: the examiner has a marking scheme with points, and gives marks for each point they can find quickly. The same knowledge scores very differently depending on the **long-answer structure** you use.

The shape that works for almost every 8 to 16 mark question:

1. **Definition** (1–2 lines). Say what the thing is, in the book's words.
2. **Diagram.** A labelled figure: the phase diagram, an activation record, a flow graph, a parse tree. Many schemes give a mark for the diagram alone.
3. **Mechanism in numbered steps.** The algorithm or the rules, numbered.
4. **Worked example.** A small, complete one. The examiner's own example (the Dragon Book's) is safest, because the scheme was written for it.
5. **Advantages / disadvantages or comparison table.** Two or three of each.
6. **One-line conclusion.**

Habits that add marks: underline key terms; write grammar productions and sets in a box; show every intermediate set in FIRST/FOLLOW and in item construction, not just the final table; state assumptions ("assume row-major order"). Habits that lose marks: one long paragraph; a table with no steps before it; an example that skips the "why".

Time: marks ÷ total marks × total minutes, minus 10% for checking. A 10-mark question in a 100-mark, 3-hour paper gets about 16 minutes.

**Check yourself**

<!-- q: idea=long-answer-shape type=decide -->
1. A 10-mark question asks "Explain the SLR parsing algorithm." You know the table construction well. What do you write first, and what must not be missing?

<details>
<summary>Answer</summary>

Start with a two-line definition (SLR = LR(0) items with reduces placed by FOLLOW), then the parser model diagram (input, stack, ACTION/GOTO table, output). Must not be missing: the numbered construction steps (augment, items, CLOSURE/GOTO, table rules), a worked example with the item sets and the table, and a short parse trace. Finish with its limitation (the `L = R` conflict). That covers every point a scheme can hold.

</details>

## 13.2 Model answers: front end

<!-- teaches: sem-front = front-end model answer -->
Each **front-end model answer** below is written the way to write it in the exam: skeleton first, then the content you should put in each part. The section numbers tell you where the full explanation lives.

### Q1. Explain the phases of a compiler with a neat diagram. Show the output of each phase for `position = initial + rate * 60`. (10–12 marks)

**Definition.** A compiler translates a source program into an equivalent target program and reports errors. It works in phases, each transforming one representation into the next.

**Diagram.** The six phases in a column, character stream at the top and target code at the bottom, with the symbol table and error handler drawn at the side connected to every phase (Figure 1.1a).

**Each phase (one short paragraph each, §1.1):** lexical (characters to tokens, white space removed, identifiers entered in the symbol table), syntax (tokens to syntax tree by the grammar), semantic (type checking; inserts `inttofloat`), intermediate code (three-address code with temporaries), optimization (machine-independent improvement), code generation (registers and instructions).

**Worked example.** Write all six outputs exactly as in §1.1: the 7 tokens, the tree, the tree with `inttofloat(60)`, the four TAC lines, the two optimized lines, the five machine instructions.

**Close with**: front end vs back end (§1.3) and the role of the symbol table and error handler (§1.4).

### Q2. What is the role of the lexical analyzer? Define token, pattern, lexeme with examples. (6 marks)

- Role: read characters, group into lexemes, produce tokens for the parser on demand (`getNextToken`); strip white space and comments; track line numbers for error messages; enter identifiers into the symbol table (§2.1).
- Why separate from the parser: simpler design, efficiency (specialised buffering), portability.
- Definitions with the table of §2.1 (`if`, `relop`, `id`, `number`, `literal`).
- Lexical errors and panic-mode recovery (§2.7).

### Q3. Explain input buffering with sentinels. (6 marks)

- Problem: reading one character at a time is slow; lookahead is needed (`>` vs `>=`).
- Buffer pair: two halves of N characters, reloaded alternately; pointers `lexemeBegin` and `forward` (§2.7). Draw the two halves with both pointers.
- Without sentinels: two tests per character (end of half? which character?). With a sentinel `eof` at the end of each half: one test per character; only on `eof` decide whether to reload or stop.
- Write the short algorithm: `switch (*forward++) { case eof: if at end of first half, reload second ...; else if end of second, reload first ...; else terminate }`.

### Q4. Convert `(a|b)*abb` to an NFA by Thompson's construction, then to a DFA, and minimize it. (12–16 marks)

- Thompson's rules with small diagrams for ε, a, union, concatenation, star (§2.4).
- The 11-state NFA (states 0 to 10).
- ε-closure and move defined; the subset construction table with A to E and their NFA state sets (§2.5).
- The DFA transition table and diagram; accepting state E.
- Minimization by partition: {A,B,C,D}{E} → {A,B,C}{D}{E} → {A,C}{B}{D}{E}; 4-state DFA (§2.6).
- Check: run `abb` and `aabb` (accepted), `abab` (rejected).

**Check yourself**

<!-- q: idea=sem-front type=apply -->
1. For Q1, which phase's output is most often written wrongly, and how?

<details>
<summary>Answer</summary>

The token stream: students write `id1 = id2 + id3 * 60` instead of token pairs, or forget that all three identifiers are entered in the symbol table. Write `<id,1> <=> <id,2> <+> <id,3> <*> <60>` exactly.

</details>

## 13.3 Model answers: parsing

<!-- teaches: sem-parsing = parsing model answer -->
Parsing questions are the biggest marks in most papers. Every **parsing model answer** has the same backbone: transform the grammar if needed, compute sets, build the table, decide, then parse a string.

### Q1. Construct the predictive parsing table for the expression grammar and parse `id + id * id`. (12–16 marks)

1. Write the grammar; remove left recursion (show the rule `A → Aα | β`) to get E → TE', E' → +TE' | ε, ... (§3.3).
2. FIRST and FOLLOW with every rule applied, in a table (§3.4).
3. Table construction rules (two rules), then the filled table (§3.5).
4. State "no cell has two entries, so the grammar is LL(1)".
5. Parser model diagram (input buffer, stack, table, output) and the 17-row trace (§3.6).

### Q2. What is a handle? Explain shift-reduce parsing with an example, and its conflicts. (8 marks)

- Handle: definition via rightmost derivation; "handle pruning" = repeatedly replacing the handle by its head reverses the rightmost derivation (§4.1).
- Stack implementation: four actions, the `id * id` trace.
- Conflicts: shift/reduce (dangling else) and reduce/reduce, each with a one-line example.

### Q3. Construct the SLR parsing table for E → E + T | T, T → T * F | F, F → ( E ) | id and parse `id * id + id`. (16 marks)

1. Augment; number productions 1 to 6.
2. CLOSURE and GOTO definitions, then the 12 item sets I0 to I11 with all items (§4.2). Draw the GOTO graph or list the transitions.
3. FOLLOW sets.
4. Table rules (shift, reduce on FOLLOW, accept, goto), then the 12-row table (§4.3).
5. The 14-row parse of `id * id + id`.

### Q4. Construct CLR and LALR tables for S → CC, C → cC | d. Compare. (16 marks)

1. LR(1) item definition; closure with FIRST(βa) (§4.4).
2. The 10 LR(1) states I0 to I9; CLR table.
3. Merge I3/I6, I4/I7, I8/I9 into 7 LALR states and table (§4.5).
4. Comparison table: states, power, error detection (LALR may reduce before detecting), conflicts (merging adds only reduce/reduce) (§4.6).

### Q5. Explain error recovery strategies in parsing. (6 marks)

Panic mode, phrase level, error productions, global correction: one paragraph each with an example (§1.4); add that LR parsers detect errors as early as possible (viable-prefix property, §4.6) and that YACC supports error productions with the `error` token.

**Check yourself**

<!-- q: idea=sem-parsing type=decide -->
1. A paper asks "Construct the LALR table" but gives only 10 minutes for it. Which route is faster and still correct?

<details>
<summary>Answer</summary>

For a small grammar, build the LR(1) states and merge by core: it is mechanical and the examiner can follow it. (Computing LALR lookaheads by propagation directly from the LR(0) kernels is faster for big grammars, but rarely expected and easy to get wrong under time pressure.) State the merge explicitly: "I3 and I6 have the same core; merged into I36 with lookaheads c/d/$".

</details>

## 13.4 Model answers: translation and intermediate code

<!-- teaches: sem-middle = translation model answer -->
### Q1. What is an SDD? Distinguish synthesized and inherited attributes. Draw the annotated parse tree for `3 * 5 + 4 n`. (10 marks)

- SDD definition; the desk calculator SDD table (§5.1).
- Synthesized vs inherited: definition, direction of flow, example each (`E.val`; `L.inh` in declarations); terminals only synthesized.
- The annotated tree with every `val` (§5.2), ending in "prints 19".
- Add: S-attributed (evaluate bottom-up, postfix SDT) and L-attributed definitions (§5.3) for a full-marks answer.

### Q2. Write the quadruples, triples and indirect triples for `a = b * -c + b * -c`. (8 marks)

- The six TAC lines (§6.3).
- The three tables exactly as in §6.3.
- The comparison table: space, reordering, temporaries.

### Q3. Explain backpatching with an example. (10 marks)

- The one-pass problem: jump targets unknown when the jump is emitted (§6.6).
- `makelist`, `merge`, `backpatch`; truelist and falselist; the marker M.
- The translation scheme for `||`, `&&`, `not`, relop.
- Example `x < 100 || x > 200 && x != y` from instruction 100: the six instructions, the two backpatches, the final lists, and the annotated parse tree with truelists and falselists at each node.

### Q4. Explain the different forms of intermediate code. (8 marks)

Syntax trees and DAGs (§6.1), postfix notation (§5.4), three-address code and its storage (§6.2, §6.3), SSA (§6.4). Give `a + a * (b - c) + (b - c) * d` as tree, DAG and TAC.

### Q5. What is type checking? Explain type expressions and type equivalence. (6 marks)

Static vs dynamic checking, coercion, overloading; type expressions with constructors; structural vs name equivalence with a `typedef` example (§5.5).

**Check yourself**

<!-- q: idea=sem-middle type=apply -->
1. In Q3's annotated parse tree, what are the truelist and falselist at the node for `x > 200 && x != y`?

<details>
<summary>Answer</summary>

truelist = **{104}**, falselist = **{103, 105}** (§6.6).

</details>

## 13.5 Model answers: run time, code generation and optimization

<!-- teaches: sem-backend = back-end model answer -->
### Q1. Explain the activation record and storage allocation strategies. (10 marks)

- Storage organization diagram: code, static, heap, free, stack (§7.1).
- Strategies: static allocation (Fortran; no recursion), stack allocation (activation records pushed and popped), heap allocation (data outliving calls) (§7.1, §7.6).
- The activation record diagram with all seven fields and who fills each (§7.2).
- Activation tree and calling sequence; the `fib(3)` tree.

### Q2. Explain parameter passing methods with examples. (8 marks)

Value, reference, value-result, name: definition, implementation (copy, address, copy-in/copy-out, thunk), and the one-program table of §7.5. Add the `swap(i, a[i])` failure of call by name.

### Q3. What are basic blocks? Give the algorithm to partition TAC into basic blocks and construct the flow graph. (10 marks)

Definition; the three leader rules; the algorithm; the 17-line matrix example with leaders, six blocks and the flow graph (§8.1); mention loops in the flow graph.

### Q4. Explain the issues in the design of a code generator. (8 marks)

<!-- risk: list of code generator design issues follows Dragon Book 8.1 headings from memory -->
The headings of Dragon Book 8.1, one paragraph each:

1. **Input**: the IR (TAC, trees) plus symbol-table information; assumed checked and free of errors.
2. **Target program**: RISC or CISC; absolute, relocatable or assembly output.
3. **Instruction selection**: choosing machine instructions for each IR pattern; uniformity and speed of the instruction set matter (`x = x + 1` as `INC`).
4. **Register allocation and assignment**: which values live in registers, and which register each gets; NP-complete in general (§8.5).
5. **Evaluation order**: the order of computations affects how many registers are needed (§8.4).

### Q5. Explain DAG representation of basic blocks and its applications. (8 marks)

Construction rules (leaves, nodes, attached variables, detach on reassign); the Example 8.10 DAG (§8.2); applications: common subexpressions, dead code, algebraic identities, deciding which names are used inside the block and which values are live outside; array and pointer stores kill nodes.

### Q6. Explain peephole optimization and loop optimization. (10 marks)

Peephole: the six patterns with before/after code (§8.6). Loops: code motion with a preheader, induction variables, strength reduction, induction variable elimination, with the `4 * i` example (§9.2). Mention how loops are found: dominators and back edges (§9.7).

### Q7. Explain data-flow analysis. Write the equations for reaching definitions and live variables. (10 marks)

The framework (domain, direction, transfer, meet); the three-problem table; equations; the iterative algorithm; the worked reaching-definitions example with bit vectors (§9.3 to §9.5).

**Check yourself**

<!-- q: idea=sem-backend type=decide -->
1. For Q4, which two issues does the rest of this book work out in detail, and where?

<details>
<summary>Answer</summary>

Register allocation (§8.3 descriptors and getReg, §8.5 graph coloring) and evaluation order (§8.4 Sethi-Ullman numbering). Pointing to them with one worked line each lifts a list answer into a full-marks one.

</details>

## 13.6 Practice: a full mock semester paper

Three hours, 100 marks. Attempt any five full questions, choosing at least two from Part A. Write each answer in the shape of §13.1, then compare with the outlines.

**Revise this**

- The phase diagram with the running line (§13.2).
- Thompson → subset → minimize for `(a|b)*abb` (§13.2).
- LL(1) table and trace for the expression grammar (§13.3).
- SLR table and trace; CLR and LALR for S → CC (§13.3).
- Annotated parse tree; quadruples/triples; backpatching (§13.4).
- Activation records, parameter passing, basic blocks, data flow (§13.5).

<!-- q: idea=sem-front type=build unseen="mock paper Q1" -->
**Q1 (Part A, 20 marks).** (a) Explain the phases of a compiler with the output of each for `sum = sum + i * 4`, all integers. (12) (b) Count the tokens in `printf("sum = %d\n", sum);` and explain your rule. (3) (c) Distinguish compiler, interpreter and cross compiler. (5)

<details>
<summary>Answer</summary>

(a) Tokens `<id,1> <=> <id,1> <+> <id,2> <*> <4>` (7 tokens, `sum` is entry 1 both times); tree with `*` under `+`; no conversion needed (all integers); TAC `t1 = id2 * 4; t2 = id1 + t1; id1 = t2`; optimized `t1 = id2 * 4; id1 = id1 + t1` (or `t1 = id2 << 2`, strength reduction); code `LD R1, id2 / MUL R1, R1, #4 / LD R2, id1 / ADD R2, R2, R1 / ST id1, R2`.

(b) `printf ( "sum = %d\n" , sum ) ;` = **7**: a string literal is one token whatever it contains.

(c) §1.2 table, plus cross compiler definition and T-diagram (§1.5).

</details>

<!-- q: idea=sem-parsing type=build unseen="mock paper Q2" -->
**Q2 (Part A, 20 marks).** For `S → A a | b A c | d c | b d a`, `A → d`: (a) compute FIRST and FOLLOW; is it LL(1)? (6) (b) Show that it is LALR(1) but not SLR(1). (14)

<details>
<summary>Answer</summary>

(a) FIRST(A) = {d}; FIRST(S) = {d, b}. FOLLOW(S) = {$}; FOLLOW(A) = {a, c}. Not LL(1): `S → A a` and `S → d c` both start with d; `b A c` and `b d a` both start with b.

(b) Two LR(0) states cause trouble. After `d` from I0: items `A → d·` and `S → d·c`. After `b d`: items `A → d·` and `S → b d·a`. SLR reduces A → d on FOLLOW(A) = {a, c}: in the first state that clashes with the shift on c, in the second with the shift on a. **Two shift/reduce conflicts: not SLR(1).**

In LR(1), the first state is `[A → d·, a]`, `[S → d·c, $]` (reduce only on a, shift on c) and the second is `[A → d·, c]`, `[S → b d·a, $]` (reduce only on c, shift on a): no conflict. The LR(1) automaton has 11 states, the same as LR(0), so no two LR(1) states share a core and LALR merges nothing: **LALR(1) = CLR(1) here, with no conflicts.**

</details>

<!-- q: idea=sem-middle type=build unseen="mock paper Q3" -->
**Q3 (Part B, 20 marks).** (a) Give quadruples, triples and indirect triples for `x = (a + b) * (c - d) + (a + b)`. (10) (b) Explain S-attributed and L-attributed definitions with an example each. (10)

<details>
<summary>Answer</summary>

(a) TAC (with sharing): `t1 = a + b; t2 = c - d; t3 = t1 * t2; t4 = t3 + t1; x = t4`. Quadruples: 5 rows with results t1 to t4 and x. Triples: (0) + a b; (1) − c d; (2) * (0) (1); (3) + (2) (0); (4) = x (3). Indirect: a pointer list 0 to 4.

(b) §5.3: desk calculator (S-attributed) and the declaration SDD with `L.inh` (L-attributed), with the rule for L-attribution and the inclusion S ⊂ L.

</details>

<!-- q: idea=sem-backend type=build unseen="mock paper Q4" -->
**Q4 (Part B, 20 marks).** (a) Partition into basic blocks and draw the flow graph (10):

```text
1) prod = 0
2) i = 1
3) t1 = 4 * i
4) t2 = a[t1]
5) t3 = 4 * i
6) t4 = b[t3]
7) t5 = t2 * t4
8) prod = prod + t5
9) i = i + 1
10) if i <= 20 goto (3)
```

(b) Apply common subexpression elimination and strength reduction to the loop. (10)

<details>
<summary>Answer</summary>

(a) Leaders: 1, 3 (target), and 11 if it existed. Blocks: **B1 = {1, 2}**, **B2 = {3–10}**. Edges: B1 → B2, B2 → B2 (back edge), B2 → exit.

(b) CSE: `t3 = 4 * i` is the same as t1 (i unchanged in between): replace with `t3 = t1`, then copy-propagate to `t4 = b[t1]` and delete t3. Strength reduction: t1 is an induction variable (4 per iteration): initialise `t1 = 4` in B1 (since i = 1), and in the loop replace `t1 = 4 * i` with `t1 = t1 + 4` placed after `i = i + 1`. Optionally eliminate i by testing `t1 <= 80`. Final loop:

```text
B1: prod = 0
    t1 = 4
B2: t2 = a[t1]
    t4 = b[t1]
    t5 = t2 * t4
    prod = prod + t5
    t1 = t1 + 4
    if t1 <= 80 goto B2
```

</details>

<!-- q: idea=sem-backend type=build unseen="mock paper Q5" -->
**Q5 (Part B, 20 marks).** (a) Explain call by value, reference, value-result and name, and give the output of `p(a[i])` from §7.5 under each. (10) (b) Explain the activation record and draw the stack while `fib(0)` runs inside `fib(3)`. (10)

<!-- checklist: id=mock-paper -->
- [ ] Each answer opens with a definition and has a diagram.
- [ ] Every algorithm is written as numbered steps.
- [ ] Every worked example shows intermediate sets or tables, not only the final answer.
- [ ] You finished five questions in three hours.
- [ ] You compared each with its outline and listed what you missed.

<details>
<summary>Answer</summary>

(a) The four definitions and the table of §7.5: value {i 2, a[1] 10, a[2] 20}; reference and value-result {2, 15, 20}; name {2, 10, 25}.

(b) The seven-field activation record (§7.2). Stack while fib(0) runs: main, fib(3), fib(2), fib(0) (bottom to top), each frame with its parameter n, control link to the frame below, return address; the path from the root of the activation tree to the fib(0) leaf.

</details>
