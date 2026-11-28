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

| Phase | Input → output | Catches |
|---|---|---|
| Lexical | characters → tokens | bad characters, malformed tokens |
| Syntax | tokens → parse tree | wrong arrangement (missing `;`, `)`) |
| Semantic | tree → annotated tree | types, undeclared names, argument counts |
| Intermediate code | annotated tree → TAC | (nothing) |
| Optimizer | TAC → better TAC | (nothing) |
| Code generator | TAC → target code | (nothing) |

- Front end = analysis (source-dependent); back end = synthesis (machine-dependent). m languages × n machines: m + n pieces instead of m × n (§1.3).
- Preprocessor (macros, `#include`) → compiler → assembler → linker/loader. Linking is not a compiler phase (§1.2).
- Cross compiler: runs on machine A, writes code for machine B. T-diagram S –I→ T (§1.5).
- Panic-mode recovery: skip to a synchronizing token like `;` (§1.4).

**Lexing (chapter 2)**

- Token = `<name, attribute>`; lexeme = the actual characters; pattern = the rule (§2.1).
- Counting tokens: delete comments and spaces; **longest match**; a string literal is **1** token; `++ -- -> <= >= == != && || +=` are 1 token each (§2.2). `printf("i = %d, &i = %x", i, &i);` → **10**. `x+++++y` → `x ++ ++ + y` → **5**.
- Lex: longest match first, then the earlier rule. Keywords before the identifier rule (§2.7).
- Thompson NFA: ≤ 2 × (symbols + operators) states; one start, one accept; star needs a "skip" ε-arrow (§2.4). `(a|b)*abb` → 11 states.
- Subset construction: state = ε-closure(move(T, a)); up to 2ⁿ states. `(a|b)*abb` → 5 DFA states (§2.5).
- Minimization: split accepting / non-accepting, refine by where each state goes; add a dead state if partial. `(a|b)*abb` → 4 states (§2.6).
- "k-th symbol from the end is a" needs 2ᵏ DFA states.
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
- `E → E + E | id` with n operators: Catalan Cₙ trees: 1, 2, 5, 14, 42.
- Precedence: one nonterminal per level, lowest at the top. Left recursion → left associative; right recursion → right associative.

**Transformations (§3.3)**

```text
A → Aα | β           ⇒   A → βA'      A' → αA' | ε        (remove left recursion)
A → αβ₁ | αβ₂        ⇒   A → αA'      A' → β₁ | β₂        (left factor)
```

**FIRST (§3.4)**: first terminals of the string; look *through* symbols that can vanish; ε only if everything can vanish.

**FOLLOW (§3.4)**: `$` ∈ FOLLOW(start). In `A → αBβ`: FIRST(β) − ε ⊆ FOLLOW(B). If β can vanish (or is empty): FOLLOW(A) ⊆ FOLLOW(B). **Never ε.**

**LL(1) table (§3.5)**: `A → α` goes in M[A, a] for a ∈ FIRST(α); if ε ∈ FIRST(α), also in M[A, b] for every b ∈ FOLLOW(A).

**LL(1) test** for every `A → α | β`: FIRST sets disjoint; at most one can vanish; if β can vanish, FIRST(α) ∩ FOLLOW(A) = ∅.

**Quick kills**: left recursive ⇒ not LL(1). Ambiguous ⇒ not LL(1). Common prefix ⇒ not LL(1). Dangling else ⇒ conflict at M[S', else].

**Standard sets for E/T/F after left-recursion removal**

| | FIRST | FOLLOW |
|---|---|---|
| E, T, F | ( id | E: ) $; T: + ) $; F: * + ) $ |
| E' | + ε | ) $ |
| T' | * ε | + ) $ |

**Predictive parser (§3.6)**: pop nonterminal, push body **reversed**; match terminals; accept on `$`/`$`.

**Check yourself**

<!-- q: idea=cheat-ll type=apply -->
1. In the E/T/F LL(1) table, which production is in M[T', )], and why?

<details>
<summary>Answer</summary>

**T' → ε.** T' can vanish, and `)` ∈ FOLLOW(T') = { +, ), $ }, so the ε-production goes in that column.

</details>

## 10.3 Cheat sheet: the LR family

<!-- teaches: cheat-lr = LR cheat sheet -->
- Bottom-up = rightmost derivation **in reverse**. Moves: shift, reduce, accept, error. Reduce only at a **handle** (§4.1).
- LR(0) item: production + dot. Production with k body symbols → k + 1 items; `A → ε` → 1 item (§4.2).
- CLOSURE: dot before B ⇒ add all `B → ·γ`. GOTO(I, X): move dot over X, then CLOSURE. Always augment with `S' → S` first.
- Expression grammar: **12** LR(0) states (I0 to I11).

**Where reduces go (§4.3, §4.4, §4.5)**

| Table | Reduce `A → β·` under |
|---|---|
| LR(0) | every terminal |
| SLR(1) | FOLLOW(A) |
| CLR(1) | the item's own lookahead |
| LALR(1) | union of lookaheads of merged states |

- LR(1) item `[A → α·Bβ, a]` adds `[B → ·γ, b]` for b ∈ FIRST(βa).
- LALR = merge LR(1) states with the same **core**. States: **LR(0) = SLR = LALR ≤ CLR**. `S → CC, C → cC | d`: 7 vs **10**.
- Merging creates **only reduce/reduce** conflicts, never shift/reduce.
- LALR may do extra reductions before reporting an error; never shifts a wrong token.

**Classic grammars**

| Grammar | Status |
|---|---|
| `E → E+T` / `T → T*F` / `F → (E) \| id` | SLR, not LR(0), not LL(1) |
| `S → L=R \| R`, `L → *R \| id`, `R → L` | LALR, not SLR |
| `S → aAd \| bBd \| aBe \| bAe`, `A → c`, `B → c` | CLR, not LALR |
| `E → E+E \| E*E \| id` | ambiguous: no LR(k) |

**Hierarchy (§4.6)**: LR(0) ⊂ SLR ⊂ LALR ⊂ CLR; LL(1) ⊂ CLR; LL(1) ⊄ LALR.

**YACC (§4.7)**: S/R → **shift**; R/R → **earlier production**. Later `%left/%right` lines bind tighter; equal precedence: `%left` reduces, `%right` shifts.

**Operator precedence**: no ε-productions, no two adjacent nonterminals.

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
- Evaluation order = any topological sort of the dependency graph; a cycle means no order (§5.2).
- **S-attributed**: only synthesized. Evaluate during LR parsing (postfix SDT) (§5.3).
- **L-attributed**: inherited attribute of Xᵢ uses only the head's *inherited* attributes and attributes of X₁…Xᵢ₋₁ (to its **left**). Evaluate in one left-to-right depth-first pass; fits LL parsing.
- S-attributed ⊂ L-attributed.
- Not L-attributed if an inherited attribute uses: a symbol to the **right**, or the head's **synthesized** attribute.

**"What does this print?" (§5.4)**

1. Build the parse tree using *this* grammar's precedence (ignore what the symbols look like).
2. Put actions as leaves in their positions.
3. Walk left to right, depth first; for end-of-body actions this is the order of reductions.

- Postfix scheme (prints at the end of each body) turns infix into postfix: `2 + 3 * 4` → `2 3 4 * +`.
- Classic: `S → xxW {1} | y {2}`, `W → Sz {3}`, input `xxxxyzz` → **23131**.
- Mid-body action in LR parsing → marker `M → ε`; may cause conflicts.

**Types (§5.5)**: `int a[3][4]` → `array(3, array(4, integer))`; function `char × int → integer`. Coercion is implicit conversion. Structural vs name equivalence.

**Check yourself**

<!-- q: idea=cheat-sdt type=decide -->
1. `A → B C` with `C.i = B.s` and `B.i = A.i`. S-attributed? L-attributed?

<details>
<summary>Answer</summary>

Not S-attributed (it has inherited attributes). **L-attributed**: C.i uses its left sibling B, and B.i uses the head's inherited attribute.

</details>

## 10.5 Cheat sheet: intermediate code

<!-- teaches: cheat-icg = intermediate code cheat sheet -->
- Syntax tree: operators inside, operands at leaves. DAG: one node per distinct value; found by value numbers (op, left, right) (§6.1).
- `a + a*(b-c) + (b-c)*d`: tree 13 nodes, DAG 9. `((a+a)+(a+a))+((a+a)+(a+a))`: DAG **4**.
- TAC: at most one operator on the right; forms `x = y op z`, `x = op y`, `x = y`, `goto L`, `if x relop y goto L`, `param/call`, `x = y[i]`, `x[i] = y`, `&`, `*` (§6.2).
- Minimum temporaries = maximum number of temporaries alive at once.

**Storing TAC (§6.3)**

| | Fields | Reorder? | Temps in symbol table? |
|---|---|---|---|
| Quadruples | op, arg1, arg2, result | easy | yes |
| Triples | op, arg1, arg2 (refer by position) | hard | no |
| Indirect triples | triples + list of pointers | easy | no |

**SSA (§6.4)**: each name assigned once; new version per assignment; φ at joins. Count = versions + variables only read.

**Arrays (§6.5)**: row-major `base + ((i − l₁) × n₂ + (j − l₂)) × w`; column-major `base + ((j − l₂) × n₁ + (i − l₁)) × w`.

**Booleans (§6.6)**: short-circuit with jumps. Backpatching:

```text
B → B₁ || M B₂ : backpatch(B₁.false, M.instr); T = B₁.true ∪ B₂.true; F = B₂.false
B → B₁ && M B₂ : backpatch(B₁.true,  M.instr); T = B₂.true;            F = B₁.false ∪ B₂.false
relop: true = {next}, false = {next + 1}, emit "if … goto _" and "goto _"
```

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
- Activation record: actual parameters, return value, **control link** (caller's frame), **access link** (enclosing scope's frame), saved status (return address, registers), locals, temporaries (§7.2).
- Activation tree: calls in preorder, returns in postorder; stack = path from root to the current call. Max stack depth = tree height (+ main).
- fib(n) calls: 1, 1, 3, 5, 9, 15 for n = 0..5; depth n.

**Scope (§7.3)**: static = nearest declaration in the **text**; dynamic = most recent declaration in the **call chain**. Run both and compare.

**Non-locals (§7.4)**: follow n_p − n_x access links; a display gives one lookup at any depth.

**Parameter passing (§7.5)**

| Method | Passes | Caller sees changes? | Special case |
|---|---|---|---|
| Value | copy | no | |
| Reference | address | immediately | aliasing: f(a, a) |
| Value-result | copy in, copy out at return | at return | last copy-out wins |
| Name | the expression, re-evaluated at each use | yes | `a[i]` after `i` changes hits another element |

`p(a[i])` with `i = i + 1; x = x + 5`: value → nothing; reference / value-result → a[1] += 5; name → a[2] += 5.

**Heap (§7.6)**: first fit, best fit, fragmentation, coalescing. GC: reference counting (misses cycles), mark-and-sweep (pauses), copying (no fragmentation, half memory).

**Check yourself**

<!-- q: idea=cheat-runtime type=predict -->
1. `int x = 1; void f() { print(x); } void g() { int x = 2; f(); } main: g();` Output under static and dynamic scope?

<details>
<summary>Answer</summary>

Static: **1** (f's text sees the global). Dynamic: **2** (the most recent x on the call chain is g's).

</details>

## 10.7 Cheat sheet: code generation and optimization

<!-- teaches: cheat-backend = back-end cheat sheet -->
**Blocks (§8.1)**: leaders = first instruction, every jump target, every instruction after a jump. Block = leader up to the next leader. Flow graph edges: jumps and fall-through.

**Block DAG (§8.2)**: reuse nodes for common subexpressions; detach a variable when reassigned; stores to arrays/pointers kill. Dead roots → delete.

**Code generator (§8.3)**: next-use by backward scan (kill x, then mark y, z live). Register and address descriptors; getReg prefers: already there > empty > safe to overwrite > spill. Store live register-only values at block end.

**Registers**
- Sethi-Ullman: leaf 1; equal children → +1; else max (§8.4). `(a−b) + e*(c+d)` → 3.
- Straight-line minimum without spills = maximum number of simultaneously live values (§8.5).

**Peephole (§8.6)**: redundant LD/ST, unreachable code, jump-to-jump, `x+0`, `x*1`, `x*2 → x+x`, machine idioms (INC).

**Optimizations (§9.1, §9.2)**: CSE, copy propagation, dead code, constant folding; loop-invariant code motion (into a preheader), induction variables, strength reduction (`t = 4*i` → `t = t + 4`).

**Data flow (§9.3 to §9.6)**

| | Direction | Meet | Equation | Initial OUT/IN |
|---|---|---|---|---|
| Reaching definitions | forward | ∪ | OUT = gen ∪ (IN − kill) | ∅ |
| Live variables | backward | ∪ | IN = use ∪ (OUT − def) | ∅ |
| Available expressions | forward | ∩ | OUT = e_gen ∪ (IN − e_kill) | all (entry: ∅) |
| Constant propagation | forward | lattice meet | UNDEF ≥ constant ≥ NAC | UNDEF |

- use[B] = used before defined in B; def[B] = defined before used.
- Constant propagation is not distributive (x,y = 2,3 or 3,2 → z = x + y gives NAC, though 5 on both paths).

**Loops (§9.7)**: d dom n if every path to n passes d. Back edge a → b when b dom a. Natural loop = header + nodes reaching the tail without passing the header.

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

- Recite the six phases with input and output (§10.1).
- Write the FIRST/FOLLOW rules and the LL(1) test (§10.2).
- State where reduces go in LR(0), SLR, CLR, LALR, and the state-count facts (§10.3).
- Define S- and L-attributed and the "what does this print" method (§10.4).
- Write the three TAC storage layouts and the backpatching rules (§10.5).
- Fill the four-method parameter passing table (§10.6).
- Fill the data-flow table: direction, meet, equation (§10.7).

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

<!-- q: idea=cheat-front type=build unseen="own one-page sheet" -->
**Task 4 (project).** Write your own one-page sheet by hand, from memory only, then compare it with chapter 10. You are done when the checklist is yes.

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
