# Chapter 10: Cheat sheets

<!-- contents -->
- [10.1 Cheat sheet: phases and lexical analysis](#101-cheat-sheet-phases-and-lexical-analysis)
- [10.2 Cheat sheet: grammars, FIRST, FOLLOW and LL(1)](#102-cheat-sheet-grammars-first-follow-and-ll1)
- [10.3 Cheat sheet: the LR family](#103-cheat-sheet-the-lr-family)
- [10.4 Cheat sheet: syntax-directed translation](#104-cheat-sheet-syntax-directed-translation)
- [10.5 Cheat sheet: intermediate code](#105-cheat-sheet-intermediate-code)
- [10.6 Cheat sheet: run-time environments](#106-cheat-sheet-run-time-environments)
- [10.7 Cheat sheet: code generation and optimization](#107-cheat-sheet-code-generation-and-optimization)
- [10.8 Practice: the one-page recall test](#108-practice-the-one-page-recall-test)
<!-- /contents -->

## 10.1 Cheat sheet: phases and lexical analysis

<!-- teaches: cheat-front = cheat sheet -->
Each **cheat sheet** in this chapter is one screen you read the night before the exam. It is a memory hook, not a lesson: every line points back to the section that explains it. If a line means nothing to you, go to that section first.

**The six desks (§1.1)**

| Phase | Reads → writes | Catches errors like |
|---|---|---|
| Lexical | characters → tokens | `int 9x;` (bad identifier), illegal `@` |
| Syntax | tokens → tree | missing `;`, unbalanced `(` |
| Semantic | tree → checked tree | type mismatch, undeclared variable, wrong number of arguments |
| Intermediate code | checked tree → simple instructions | (none: input already checked) |
| Optimization | instructions → better instructions | (none) |
| Code generation | instructions → target code | (none in theory; resource limits in practice) |

- "Which phase?": lexical = badly formed words; syntax = wrong arrangement of good words (`x = a + / b;` is syntax: every token is fine, `+ /` is not); semantic = good arrangement that means nothing (§1.1).
- Running line `position = initial + rate * 60`: **7** tokens from 30 characters (§1.1).
- Front end = analysis (depends on the source language); back end = synthesis (depends on the machine). 3 languages on 4 machines: 3 + 4 = 7 pieces instead of 3 × 4 = 12 (§1.3).
- Phase = a logical job; pass = one full reading of the program. Six phases may be one pass or several (§1.3).
- Preprocessor (macros, `#include`) → compiler → assembler → linker/loader. Macro expansion is not the lexer's job; linking is not a compiler phase (§1.2).
- Panic mode: discard tokens up to a synchronizing token like `;`, then carry on; a second error inside the skipped stretch goes unreported (§1.4).
- T-diagram S –I→ T. Compiling B's source with A (A's source = B's foot) changes only B's foot, to A's target; B's arms stay. Cross compiler: foot ≠ target (§1.5).

**Lexing (chapter 2)**

- Token = `<name, attribute>`; lexeme = the actual characters; pattern = the rule (§2.1).
- Counting tokens: delete comments and spaces, write the tokens in a list, then count; **longest match**; a string literal or a character constant is **1** token, quotes included; `++ -- -> <= >= == != && || += <<=` are 1 token each (§2.2). `printf("i = %d, &i = %x", i, &i);` → **10**. `x+++++y` → `x ++ ++ + y` → **5**. `a = b---c;` → `b -- - c` → **7**.
- `fi (a == b)` is not a lexical error: `fi` is a good identifier (§2.7).
- Lex: longest match first, then the rule listed first. Keywords before the identifier rule; `ifx` is still an identifier (§2.7).
- Thompson NFA: at most 2 × (symbols + operators) states; one start, one accept; star needs a "skip" ε-arrow (§2.4). Count without drawing: 2 × symbols + 2 × (number of `|` and `*`) − concatenations. `(a|b)*abb` → **11** (14 if a figure glues concatenations with ε-arrows).
- Subset construction: state = ε-closure(move(T, a)); up to 2ⁿ states. `(a|b)*abb` → **5** DFA states. "k-th symbol from the end is a" needs 2ᵏ (§2.5).
- Minimization: first remove unreachable states, then split accepting / non-accepting and refine by target *groups*; add a dead state if the DFA is partial. `(a|b)*abb` → **4** states (§2.6).
- Buffer pair with sentinels: one test per character (§2.7).

**Check yourself**

<!-- q: idea=cheat-front type=apply -->
1. Without looking up: how many tokens in `a[i] += *p++;`?

<details>
<summary>Answer</summary>

`a | [ | i | ] | += | * | p | ++ | ;` = **9**. `+=` and `++` are single tokens; the unary `*` is its own token.

</details>

## 10.2 Cheat sheet: grammars, FIRST, FOLLOW and LL(1)

<!-- teaches: cheat-ll = LL(1) cheat sheet -->
**Grammars (§3.1, §3.2)**

- One parse tree ↔ one leftmost derivation ↔ one rightmost derivation.
- Ambiguous = some string has two parse trees (two *leftmost* derivations). Undecidable in general.
- Top-down builds the leftmost derivation; bottom-up the rightmost **in reverse** (§3.1).
- `E → E + E | id` with n operators: Catalan Cₙ trees: 1, 2, 5, 14, 42 for n = 1 to 5. Only the number of operators matters: `id + id * id + id` with `E → E + E | E * E | id` also has **5**.
- Precedence: one nonterminal per level, lowest at the top. Left recursion → left associative; right recursion → right associative (`P → F ^ P | F`).

**Transformations (§3.3)**

```text
A → Aα | β           ⇒   A → βA'      A' → αA' | ε        (remove left recursion)
A → αβ₁ | αβ₂        ⇒   A → αA'      A' → β₁ | β₂        (left factor)
```

- Indirect left recursion (`S → A a`, `A → S d`): substitute S's bodies into A first, then remove the direct recursion. A β of ε gives `A → A'`, not nothing (§3.3).
- Left factoring does not remove ambiguity: the factored dangling else is still ambiguous (§3.3).

**FIRST (§3.4)**: first terminals of the string; look *through* symbols that can vanish; ε only if everything can vanish.

**FOLLOW (§3.4)**: `$` ∈ FOLLOW(start), always first. In `A → αBβ`: FIRST(β) − ε ⊆ FOLLOW(B). If β can vanish (or is empty): FOLLOW(A) ⊆ FOLLOW(B). **Never ε.** Forgetting the "can vanish" rule is the most common lost mark.

**LL(1) table (§3.5)**: `A → α` goes in M[A, a] for a ∈ FIRST(α); if ε ∈ FIRST(α), also in M[A, b] for every b ∈ FOLLOW(A), `$` included. Empty cell = error. An ε-production put under FIRST lands nowhere, and the parser then rejects even `id` at `$`.

**LL(1) test** for every `A → α | β`: FIRST sets disjoint; at most one can vanish; if β can vanish, FIRST(α) ∩ FOLLOW(A) = ∅. `S → A a`, `A → a | ε` fails only the third: two entries in M[A, a], with no ambiguity.

**Quick kills**: left recursive ⇒ not LL(1). Ambiguous ⇒ not LL(1). Common prefix ⇒ not LL(1). Removing both does not guarantee LL(1): the dangling else (`S' → e S | ε`) still clashes at M[S', e]. LL(1) ⇒ unambiguous, and LL(1) ⇒ LR(1).

**Standard sets for E/T/F after left-recursion removal**

| | FIRST | FOLLOW |
|---|---|---|
| E, T, F | ( id | E: ) $; T: + ) $; F: * + ) $ |
| E' | + ε | ) $ |
| T' | * ε | + ) $ |

Careful: these are for the E' grammar. In the left-recursive E/T/F grammar of chapter 4, FOLLOW(E) = { +, ), $ } and FOLLOW(T) = FOLLOW(F) = { +, *, ), $ } (§4.3).

**Predictive parser (§3.6)**: start with `$ E`; pop a nonterminal and push its body **reversed**; match terminals; accept on `$`/`$`. `id + id * id`: **11** productions and **5** matches; the productions, in order, are the leftmost derivation.

**Check yourself**

<!-- q: idea=cheat-ll type=apply -->
1. In the E/T/F LL(1) table, which production is in M[T', )], and why?

<details>
<summary>Answer</summary>

**T' → ε.** T' can vanish, and `)` ∈ FOLLOW(T') = { +, ), $ }, so the ε-production goes in that column.

</details>

## 10.3 Cheat sheet: the LR family

<!-- teaches: cheat-lr = LR cheat sheet -->
- Bottom-up = rightmost derivation **in reverse**. Moves: shift, reduce, accept, error. Reduce only at a **handle**, which is always on top of the stack. Number of reductions = interior nodes of the parse tree (§4.1).
- LR(0) item: production + dot. Production with k body symbols → k + 1 items; `A → ε` → 1 item (§4.2).
- CLOSURE: dot before B ⇒ add all `B → ·γ`. GOTO(I, X): move dot over X, then CLOSURE. Always augment with `S' → S` and number the productions first.
- Expression grammar: **12** LR(0) states (I0 to I11). Its SLR table: **13** shifts, **22** reduces, **1** accept, **36** blank ACTION cells of 72, **9** GOTO entries (§4.3).
- Pointer grammar `S → L = R | R`, `L → * R | id`, `R → L`: I0 has **6** items; LR(0) automaton **10** states (§4.2, §4.3).
- LR(0) grammar: every state with a complete item holds nothing else (the accept item `S' → S·` excepted). An LR parser finds errors only in ACTION, never in GOTO (§4.3).

**Where reduces go (§4.3, §4.4, §4.5)**

| Table | Reduce `A → β·` under |
|---|---|
| LR(0) | every terminal |
| SLR(1) | FOLLOW(A) |
| CLR(1) | the item's own lookahead |
| LALR(1) | union of lookaheads of merged states |

- LR(1) item `[A → α·Bβ, a]` adds `[B → ·γ, b]` for b ∈ FIRST(βa) (§4.4).
- LALR = merge LR(1) states with the same **core** (§4.5). States: **LR(0) = SLR = LALR ≤ CLR**. `S → CC, C → cC | d`: 7 vs **10**. Pointer grammar: 14 LR(1) states merge to 10.
- Same number of states does **not** mean the same table: LALR lookaheads are subsets of FOLLOW, so LALR can fill fewer reduce cells than SLR.
- Merging creates **only reduce/reduce** conflicts, never shift/reduce (the shift comes with the core, so every twin already had it).
- LALR may do extra reductions before reporting an error; it never shifts a wrong token.

**Classic grammars**

| Grammar | Status |
|---|---|
| `E → E+T` / `T → T*F` / `F → (E) \| id` | SLR, not LR(0) (conflicts in states 2 and 9), not LL(1) |
| `S → L=R \| R`, `L → *R \| id`, `R → L` | LALR, not SLR (s/r on `=`; FOLLOW(R) = { =, $ }) |
| `S → aAd \| bBd \| aBe \| bAe`, `A → c`, `B → c` | CLR (14 states), not LALR (13 states, r/r on d and e) |
| `E → E+E \| E*E \| id` | ambiguous: no LR(k) |

Unambiguous is necessary for every LR class, never sufficient: the pointer grammar is unambiguous and not SLR. Left recursion is fine for LR.

**Hierarchy (§4.6)**: LR(0) ⊂ SLR ⊂ LALR ⊂ CLR, all proper; LL(1) ⊂ CLR; LL(1) ⊄ LALR.

**YACC (§4.7)**: S/R → **shift**; R/R → **production listed first**. Later `%left/%right` lines bind tighter; equal precedence: `%left` reduces, `%right` shifts. Default shift on `e : e '-' e` groups `10 - 4 - 3` as `10 - (4 - 3)`; `%left '-'` fixes it. YACC and Bison build LALR tables by default (§4.5).

**Operator grammar**: no ε-productions, no two adjacent nonterminals; shift on ⋖ or ≐, reduce on ⋗ (§4.7).

**Check yourself**

<!-- q: idea=cheat-lr type=decide -->
1. A grammar's CLR(1) table has 20 states and its LR(0) automaton has 12. How many states does LALR(1) have? SLR(1)?

<details>
<summary>Answer</summary>

Both **12**: LALR merges LR(1) states by core, which gives back exactly the LR(0) states, and SLR uses the LR(0) automaton directly.

</details>

## 10.4 Cheat sheet: syntax-directed translation

<!-- teaches: cheat-sdt = SDT cheat sheet -->
- SDD = grammar + attributes + semantic rules. SDT = actions placed at positions inside bodies (§5.1, §5.4).
- **Synthesized**: computed at the head from children (flows up). **Inherited**: computed for a body symbol from parent/siblings (flows down/sideways). Terminals: synthesized only (from the lexer).
- Synthesized or inherited? Find the rule that computes it: owner is the head → synthesized; owner is in the body → inherited (§5.1).
- Needing inherited attributes depends on where the information sits: the same declaration job can be rewritten all-synthesized (§5.1).
- Dependency graph: one node per attribute *instance*, arrow from what is used to its user. Evaluation order = any topological sort; a cycle (`A.s` needs `B.i`, `B.i` needs `A.s`) means a circular SDD with no order (§5.2).
- **S-attributed**: only synthesized. Evaluate during LR parsing, at each reduction (§5.3).
- **L-attributed**: inherited attribute of Xᵢ uses only the head's *inherited* attributes and attributes of X₁…Xᵢ₋₁ (to its **left**). Evaluate in one left-to-right depth-first pass; fits LL parsing: inherited = parameter, synthesized = return value.
- S-attributed ⊂ L-attributed: "not L-attributed" implies "not S-attributed".
- Not L-attributed if an inherited attribute uses: a symbol to the **right**, or the head's **synthesized** attribute. Seeing an inherited attribute is not enough to say "not L".

**"What does this print?" (§5.4)**

1. Build the parse tree using *this* grammar's precedence (ignore what the symbols look like).
2. Put actions as leaves in their positions.
3. Walk left to right, depth first; for end-of-body actions this is the order of reductions.

- Postfix scheme (prints at the end of each body) turns infix into postfix: `2 + 3 * 4` → `2 3 4 * +`. Actions at the front give prefix: `+ 2 * 3 4` (§5.4; prefix in §5.6).
- Classic: `S → xxW {1} | y {2}`, `W → Sz {3}`, input `xxxxyzz` → **23131**. Move `{1}` to just after the first `x` → **11233**.
- Invented operators: `#` at the E level means ×, `&` at the T level means +: `2 # 3 & 5 # 6 & 4` = `2 # 8 # 10` = **160**.
- Mid-body action in LR parsing → marker `M → ε`; it can cause shift/reduce or reduce/reduce conflicts. End-of-body actions are free.

**Types (§5.5)**: `int a[3][4]` → `array(3, array(4, integer))`; `float *m[5]` → `array(5, pointer(float))`; `int f(char, int)` → `char × int → integer`. Coercion = implicit conversion (`inttofloat`). Name vs structural equivalence: Pascal's `type Row = ...` names are compared by name; in C, `typedef` names are only synonyms (`typedef int A; typedef int B;` gives the same type), but `struct` tags are compared by name (§5.5).

**Check yourself**

<!-- q: idea=cheat-sdt type=decide -->
1. `A → B C` with `C.i = B.s` and `B.i = A.i`. S-attributed? L-attributed?

<details>
<summary>Answer</summary>

Not S-attributed (it has inherited attributes). **L-attributed**: C.i uses its left sibling B, and B.i uses the head's inherited attribute.

</details>

## 10.5 Cheat sheet: intermediate code

<!-- teaches: cheat-icg = intermediate code cheat sheet -->
- Syntax tree: operators inside, operands at leaves. DAG: one node per distinct value; found by value numbers, signature (op, left, right) looked up before every `new` (§6.1).
- `a + a*(b-c) + (b-c)*d`: tree **13** nodes, DAG **9** nodes and **10** edges. Write `(c - b)` for the second `(b - c)` and the DAG has 10 nodes: different signature.
- `((x + y) − ((x + y) * (x − y))) + ((x + y) * (x − y))`: DAG **7** nodes, **10** edges (two per binary operator); its tree has 19 nodes.
- TAC: at most one operator on the right; nine forms: `x = y op z`, `x = op y`, `x = y`, `goto L`, `if x goto L` / `ifFalse x goto L`, `if x relop y goto L`, `param x` / `call p, n`, `x = y[i]` / `x[i] = y`, `x = &y` / `x = *y` / `*x = y` (§6.2).
- Minimum temporaries = maximum number of temporaries waiting at once (source variables never count). Given code: keep its order. Given only the expression: do the bigger branch first. `a * b + (c * d + e * f)`: 3 left-first, **2** right-first (§6.2).

**Storing TAC (§6.3)**

| | Fields | Reorder? | Temps in symbol table? |
|---|---|---|---|
| Quadruples | op, arg1, arg2, result | easy | yes |
| Triples | op, arg1, arg2 (refer by position) | hard | no |
| Indirect triples | triples + list of pointers | easy | no |

Reordering in quadruples: move rows, names stay. In indirect triples: rewrite only the pointer list. Triples and indirect triples have no result field.

**SSA (§6.4)**: each name assigned once; new version per assignment; φ at joins (turned into copies by the back end). Count = versions + inputs (variables read before any assignment). `x = u - t; y = x * v; x = y + w; y = t - z; y = x * y` → 5 versions + 5 inputs = **10**. Read whether the question wants only the versions.

**Arrays (§6.5)**: row-major `base + ((i − l₁) × n₂ + (j − l₂)) × w`; column-major `base + ((j − l₂) × n₁ + (i − l₁)) × w`. Row-major multiplies the row index by the number of **columns**. `float A[10][20]`, w = 4, base 1000: A[5][7] = **1428** row-major, **1300** column-major.

**Booleans (§6.6)**: short-circuit with jumps. Backpatching:

```text
B → B₁ || M B₂ : backpatch(B₁.false, M.instr); T = B₁.true ∪ B₂.true; F = B₂.false
B → B₁ && M B₂ : backpatch(B₁.true,  M.instr); T = B₂.true;            F = B₁.false ∪ B₂.false
B → ! B₁       : swap the lists; emit nothing
relop: true = {nextinstr}, false = {nextinstr + 1}, emit "if … goto _" and "goto _"
M → ε          : M.instr = nextinstr
```

`a < b && c < d` from 200: truelist **{202}**, falselist **{201, 203}**. The usual slip: patching B₁'s truelist in an `||`.

**Check yourself**

<!-- q: idea=cheat-icg type=apply -->
1. Row-major `int A[0..9][0..19]`, 4 bytes, base 0: offset of A[2][3]?

<details>
<summary>Answer</summary>

(2 × 20 + 3) × 4 = 43 × 4 = **172**.

</details>

## 10.6 Cheat sheet: run-time environments

<!-- teaches: cheat-runtime = run-time cheat sheet -->
- Memory: code | static | heap ↓ … ↑ stack (§7.1). Static allocation forbids recursion and dynamic sizes.
- Activation record: actual parameters, returned value, **control link** (caller's frame), **access link** (enclosing function's frame), saved machine status (return address, registers), locals, temporaries (§7.2).
- Activation tree: calls in preorder, returns in postorder; stack = path from root to the current call. Max stack depth = tree height (+ main). Total calls = nodes of the tree: do not mix the two up.
- fib calls: C(n) = 1 + C(n−1) + C(n−2), C(0) = C(1) = 1: 1, 1, 3, 5, 9, 15, 25 for n = 0..6; at most n fib frames for n ≥ 1. `f(n-1) + f(n-1)`: 1, 3, 7, 15 calls for n = 1..4, depth still n.

**Scope (§7.3)**: static = nearest declaration in the **text**; dynamic = most recent declaration in the **call chain**: search the stack from the top. Run both and compare.

**Non-locals (§7.4)**: nesting depth comes from the text (top-level functions: 1). Follow n_p − n_x access links, counted from the source, never from stack positions; a display d[i] gives one lookup at any depth.

**Parameter passing (§7.5)**

| Method | Passes | Caller sees changes? | Special case |
|---|---|---|---|
| Value | copy | no | |
| Reference | address | immediately | aliasing: f(a, a) |
| Value-result | copy in, copy out at return | at return | last copy-out wins |
| Name | the expression, re-evaluated at each use | yes | `a[i]` after `i` changes hits another element |

`p(a[i])` with i = 1 and `i = i + 1; x = x + 5`: value → nothing; reference / value-result → a[1] += 5; name → a[2] += 5.

`int x = 5; P(y) { y = y + 1; x = x + y; }`, `P(x)`: main then prints 11 (value), 12 (reference), **6** (value-result: copy-out overwrites), 12 (name). `f(a, a)` with `x = x + 1; y = y + 10`, a = 1: reference 12, value-result 11. `swap(i, a[i])` fails under name (§7.7 Task 5).

**Heap (§7.6)**: first fit, best fit, next fit, fragmentation, coalescing. Holes 100, 500, 200, 300, 600 and requests 212, 417, 112, 426: first fit fails on 426 with 959 bytes free; best fit succeeds. GC: reference counting (misses cycles), mark-and-sweep (pauses), copying (no fragmentation, half the heap).

**Check yourself**

<!-- q: idea=cheat-runtime type=predict -->
1. `int x = 1; void f() { print(x); } void g() { int x = 2; f(); } main: g();` Output under static and dynamic scope?

<details>
<summary>Answer</summary>

Static: **1** (f's text sees the global). Dynamic: **2** (the most recent x on the call chain is g's).

</details>

## 10.7 Cheat sheet: code generation and optimization

<!-- teaches: cheat-backend = back-end cheat sheet -->
**Blocks (§8.1)**: leaders = first instruction, every jump target (conditional or not), every instruction right after a jump. Block = leader up to the next leader. Edges: jumps and fall-through (none after an unconditional jump). Matrix code: leaders 1, 2, 3, 10, 12, 13 → **6** blocks, **10** edges with ENTRY and EXIT. Check whether a question counts ENTRY and EXIT.

**Block DAG (§8.2)**: reuse nodes for common subexpressions; detach a variable when reassigned (`x = a + b; a = 5; y = a + b` is *not* common); a copy makes no node; stores to arrays/pointers kill. Dead roots → delete.

**Code generator (§8.3)**: cost = 1 per instruction + 1 per memory address or constant; the running line's five instructions cost **9**. Next-use by backward scan (kill x, then mark y, z live). Register and address descriptors; getReg prefers: already there > empty > safe to overwrite (in memory too, or dead) > spill. Store live register-only values at block end.

**Registers**
- Sethi-Ullman (Ershov) labels: leaf 1; equal children → +1; else max; evaluate the larger label first (§8.4). `(a−b) + e*(c+d)` → **3**; running line → 2. Never add labels.
- Expression tree → labels; sequence of TAC → maximum number of simultaneously live values (§8.4, §8.5).
- Graph coloring: interference edge between variables live at the same time; k colours = k registers; cannot colour → spill (§8.5).

**Peephole (§8.6)**: redundant LD/ST (delete the `LD` only if it has no label), unreachable code, jump-to-jump, `x+0`, `x*1`, `x*2 → x+x`, machine idioms (INC). Repeat: one fix exposes another.

**Optimizations (§9.1, §9.2)**: local (one block) or global (flow graph). Name the tool by its condition: reused a value (CSE), variable replaced by a variable (copy propagation), by a constant (constant propagation), computed at compile time (constant folding), unused or unreachable deleted (dead code). Loops: loop-invariant code motion into a preheader (only if it would have run anyway: hoisting `100 / y` crashes on y = 0); induction variables; strength reduction (`t = 4*i` → `t = t + 4`, initialised in the preheader). Matrix code: 210 → 110 multiplications.

**Data flow (§9.3 to §9.6)**

| | Direction | Meet | Equation | Initial OUT/IN |
|---|---|---|---|---|
| Reaching definitions | forward | ∪ | OUT = gen ∪ (IN − kill) | ∅ |
| Live variables | backward | ∪ | IN = use ∪ (OUT − def) | ∅ |
| Available expressions | forward | ∩ | OUT = e_gen ∪ (IN − e_kill) | all (entry: ∅) |
| Constant propagation | forward | lattice meet | UNDEF ≥ constant ≥ NAC | UNDEF |

- Say direction and meet before any equation. ∪ = "on some path" (may); ∩ = "on every path" (must). Starting a ∩ problem at ∅ gives a wrong, too-small answer (§9.3).
- gen[B] = last definition of each variable in B; kill[B] = every *other* definition of those variables, anywhere in the program (§9.4).
- Dragon Book Example 9.12 (§9.4): IN[B2] = {d1, d2, d3, d5, d6, d7}; the definitions of i reaching B2 are **d1 and d7**, not d4 (B4 reassigns i on the way round).
- use[B] = used before defined in B; def[B] = defined before used. `i = i + 1` puts i in **use**; a too-small liveness answer is unsafe (§9.5).
- e_gen: computed in B and not killed after; `c = c + 1` generates nothing (§9.6).
- Constant propagation: meet c ∧ c = c, c₁ ∧ c₂ = NAC; substitute only when a whole pass changes nothing. Not distributive (x,y = 2,3 or 3,2 → z = x + y gives NAC, though 5 on both paths) (§9.6).

**Loops (§9.7)**: d dom n if every path from ENTRY to n passes d. Back edge a → b when b dom a. Natural loop = header + nodes reaching the tail without passing the header. Matrix code: back edges B3 → B3, B4 → B2, B6 → B6; loop of B4 → B2 = {B2, B3, B4}.

**Check yourself**

<!-- q: idea=cheat-backend type=decide -->
1. Which data-flow analysis tells the register allocator which variables can share a register?

<details>
<summary>Answer</summary>

**Live variables** (backward, union): two variables that are never live at the same time do not interfere and can share a register.

</details>

## 10.8 Practice: the one-page recall test

This practice checks that the cheat sheets live in your head, not on the page. Cover the chapter and answer each from memory, then check.

**Revise this**

- Recite the six phases with what each reads, writes and catches (§10.1).
- Write the FIRST/FOLLOW rules and the LL(1) test, and say which FOLLOW(E) belongs to which grammar (§10.2).
- State where reduces go in LR(0), SLR, CLR, LALR, and the state-count facts (§10.3).
- Define S- and L-attributed and the "what does this print" method (§10.4).
- Write the three TAC storage layouts, the SSA count and the backpatching rules (§10.5).
- Fill the four-method parameter passing table (§10.6).
- Fill the data-flow table: direction, meet, equation, start value (§10.7).

<!-- q: idea=cheat-lr type=apply -->
**Task 1.** From memory: in which LR tables does `E → T·` reduce on `*` for the expression grammar?

<details>
<summary>Answer</summary>

Only **LR(0)** (which reduces on everything, causing the conflict with shift `*`). SLR uses FOLLOW(E) = { +, ), $ }, without `*`; CLR and LALR use lookaheads, which are subsets of FOLLOW.

</details>

<!-- q: idea=cheat-backend type=apply -->
**Task 2.** From memory: direction and meet of live variables and of available expressions.

<details>
<summary>Answer</summary>

Live: **backward, union**. Available: **forward, intersection**.

</details>

<!-- q: idea=cheat-runtime type=apply unseen="name vs value-result quiz" -->
**Task 3.** `int i = 0; int a[2] = {5, 6}; void f(int x) { i = 1; x = 9; }` called as `f(a[i])`. Final a under value-result and under name?

<details>
<summary>Answer</summary>

Value-result (address fixed at the call, a[0]): a = **{9, 6}**. Name: `a[i] = 9` with i = 1: a = **{5, 9}**.

</details>

<!-- q: idea=cheat-lr type=recall look="the error Bison prints for bison -Dlr.type=foo, and the Bison manual's %define summary" unseen="Bison lr.type" -->
**Task 4 (find it yourself).** §10.3 says YACC and Bison build LALR tables by default. Bison can build other kinds too, chosen with `%define lr.type`. Ask the tool, not this book: run `bison -Dlr.type=foo` on any grammar file and read the error, then look up `lr.type` in the Bison manual. Which values are accepted, which one is canonical LR(1) (CLR), and which is the default?

<details>
<summary>Answer</summary>

Bison 3.8.2 answers with four "accepted value" notes: `lr(0)`, `lalr`, `ielr` and `canonical-lr`. `canonical-lr` builds the CLR(1) table; the default is `lalr`. You can watch the difference on the CLR-but-not-LALR grammar of §10.3 (`S → aAd | bBd | aBe | bAe`, `A → c`, `B → c`): plain `bison` warns `2 reduce/reduce conflicts`, and `bison -Dlr.type=canonical-lr` builds it with no warning. Other Bison versions may list other values, which is why you ask your own copy.

</details>

<!-- q: idea=cheat-front type=build unseen="own one-page sheet" -->
**Task 5 (project).** Write your own one-page sheet by hand, from memory only, then compare it with chapter 10. You are done when the checklist is yes.

<!-- checklist: id=own-sheet -->
- [ ] It has the six phases with what each catches.
- [ ] It has the FIRST/FOLLOW rules including `$` and "can vanish".
- [ ] It has the LR reduce-placement table and the state-count facts.
- [ ] It has the S/L-attributed definitions.
- [ ] It has the parameter-passing table.
- [ ] It has the data-flow direction/meet table.
- [ ] Every item you missed is marked, and you reread its section.

<details>
<summary>Answer</summary>

There is no single right sheet; the checklist is the finish line. The usual gaps, in order of how often they cost marks: FOLLOW's "can vanish" rule, the LALR "only reduce/reduce" fact, call by name re-evaluating at each use, and the meet of available expressions being intersection.

</details>
