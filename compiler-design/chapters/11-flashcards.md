# Chapter 11: Flashcards

<!-- contents -->
- [11.1 Flashcards: phases and lexing](#111-flashcards-phases-and-lexing)
- [11.2 Flashcards: parsing](#112-flashcards-parsing)
- [11.3 Flashcards: translation and intermediate code](#113-flashcards-translation-and-intermediate-code)
- [11.4 Flashcards: run time](#114-flashcards-run-time)
- [11.5 Flashcards: back end and optimization](#115-flashcards-back-end-and-optimization)
- [11.6 Practice: shuffle and go](#116-practice-shuffle-and-go)
<!-- /contents -->

## 11.1 Flashcards: phases and lexing

<!-- teaches: cards-front = flashcard -->
Fifteen cards on chapters 1 and 2. Say the answer out loud before opening it; a card you get wrong goes to the bottom of the pile and comes back tomorrow.

**Check yourself**

<!-- q: idea=cards-front type=recall -->
1. What does a compiler guarantee about its target program?

<details>
<summary>Answer</summary>

That it is **equivalent** to the source: it does exactly what the source program would do (§1.1).

</details>

<!-- q: idea=cards-front type=recall -->
2. Name the six phases in order.

<details>
<summary>Answer</summary>

Lexical analysis, syntax analysis, semantic analysis, intermediate code generation, code optimization, code generation (§1.1).

</details>

<!-- q: idea=cards-front type=recall -->
3. Which phase catches `int x = "hi";`?

<details>
<summary>Answer</summary>

**Semantic** analysis: the tokens and the arrangement are fine; the types do not match (§1.1).

</details>

<!-- q: idea=cards-front type=recall -->
4. Is macro expansion done by the lexer?

<details>
<summary>Answer</summary>

No. The **preprocessor** expands macros before the compiler runs (§1.2).

</details>

<!-- q: idea=cards-front type=recall -->
5. Phase versus pass?

<details>
<summary>Answer</summary>

A phase is a logical job; a pass is one full reading of the program. Several phases can share one pass (§1.3).

</details>

<!-- q: idea=cards-front type=recall -->
6. What is a cross compiler?

<details>
<summary>Answer</summary>

A compiler that runs on one machine and produces code for a different one (§1.5).

</details>

<!-- q: idea=cards-front type=recall -->
7. Token, lexeme, pattern: one line each.

<details>
<summary>Answer</summary>

Token: `<name, attribute>` category. Lexeme: the actual characters matched. Pattern: the rule (regular expression) a lexeme must match (§2.1).

</details>

<!-- q: idea=cards-front type=recall -->
8. How many tokens is a string literal such as `"a, b; c"`?

<details>
<summary>Answer</summary>

**One**, quotes included, whatever it contains (§2.2).

</details>

<!-- q: idea=cards-front type=recall -->
9. Tokens in `x+++++y`?

<details>
<summary>Answer</summary>

**5**: `x ++ ++ + y`, by longest match (§2.2).

</details>

<!-- q: idea=cards-front type=recall -->
10. Two rules Lex uses to pick a match?

<details>
<summary>Answer</summary>

Longest match first; on a tie, the rule listed first (§2.7).

</details>

<!-- q: idea=cards-front type=recall -->
11. Thompson NFA: maximum number of states?

<details>
<summary>Answer</summary>

At most **2 ×** the number of symbols and operators in the regular expression (§2.4).

</details>

<!-- q: idea=cards-front type=recall -->
12. What is ε-closure(T)?

<details>
<summary>Answer</summary>

All NFA states reachable from T using only ε-moves, including T itself (§2.5).

</details>

<!-- q: idea=cards-front type=recall -->
13. Worst-case DFA size from an n-state NFA?

<details>
<summary>Answer</summary>

**2ⁿ** states (§2.5).

</details>

<!-- q: idea=cards-front type=recall -->
14. Minimal DFA for `(a|b)*abb`: how many states?

<details>
<summary>Answer</summary>

**4** (the subset construction gives 5; A and C merge) (§2.6).

</details>

<!-- q: idea=cards-front type=recall -->
15. What is a sentinel in input buffering?

<details>
<summary>Answer</summary>

A special eof character at the end of each buffer half, so the scanner tests one condition per character instead of two (§2.7).

</details>

## 11.2 Flashcards: parsing

<!-- teaches: cards-parsing = parsing flashcard -->
Twenty cards on chapters 3 and 4: the most examined part of the subject.

**Check yourself**

<!-- q: idea=cards-parsing type=recall -->
1. Top-down parser builds which derivation? Bottom-up?

<details>
<summary>Answer</summary>

Top-down: **leftmost**. Bottom-up: **rightmost in reverse** (§3.1, §4.1).

</details>

<!-- q: idea=cards-parsing type=recall -->
2. Definition of an ambiguous grammar?

<details>
<summary>Answer</summary>

Some string has **two different parse trees** (equivalently two leftmost, or two rightmost, derivations) (§3.2).

</details>

<!-- q: idea=cards-parsing type=recall -->
3. Parse trees of `id+id+id+id` with `E → E+E | id`?

<details>
<summary>Answer</summary>

Catalan C₃ = **5** (§3.2).

</details>

<!-- q: idea=cards-parsing type=recall -->
4. Remove left recursion from `A → Aα | β`.

<details>
<summary>Answer</summary>

`A → βA'`, `A' → αA' | ε` (§3.3).

</details>

<!-- q: idea=cards-parsing type=recall -->
5. Does left factoring remove ambiguity?

<details>
<summary>Answer</summary>

**No.** It only postpones a choice; the dangling-else grammar stays ambiguous (§3.3).

</details>

<!-- q: idea=cards-parsing type=recall -->
6. Can FOLLOW contain ε?

<details>
<summary>Answer</summary>

**Never.** It can contain `$` (§3.4).

</details>

<!-- q: idea=cards-parsing type=recall -->
7. In `A → αBβ` with β able to vanish, what goes into FOLLOW(B)?

<details>
<summary>Answer</summary>

FIRST(β) − {ε} **and** all of FOLLOW(A) (§3.4).

</details>

<!-- q: idea=cards-parsing type=recall -->
8. Where does `A → ε` go in the LL(1) table?

<details>
<summary>Answer</summary>

Under every terminal in **FOLLOW(A)** (and `$` if present) (§3.5).

</details>

<!-- q: idea=cards-parsing type=recall -->
9. Three LL(1) conditions for `A → α | β`?

<details>
<summary>Answer</summary>

FIRST(α) ∩ FIRST(β) = ∅; not both derive ε; if β ⇒* ε then FIRST(α) ∩ FOLLOW(A) = ∅ (§3.5).

</details>

<!-- q: idea=cards-parsing type=recall -->
10. Is every LL(1) grammar unambiguous?

<details>
<summary>Answer</summary>

**Yes.** And every LL(1) grammar is LR(1) (§3.5, §4.6).

</details>

<!-- q: idea=cards-parsing type=recall -->
11. What is a handle?

<details>
<summary>Answer</summary>

A substring matching a production body whose reduction is one step back along the rightmost derivation; always on top of the stack (§4.1).

</details>

<!-- q: idea=cards-parsing type=recall -->
12. Number of LR(0) items of `T → T * F`?

<details>
<summary>Answer</summary>

**4** (body length + 1) (§4.2).

</details>

<!-- q: idea=cards-parsing type=recall -->
13. LR(0) states of the expression grammar?

<details>
<summary>Answer</summary>

**12** (I0 to I11) (§4.2).

</details>

<!-- q: idea=cards-parsing type=recall -->
14. SLR puts `A → β·` reduces where?

<details>
<summary>Answer</summary>

Under the terminals in **FOLLOW(A)** (§4.3).

</details>

<!-- q: idea=cards-parsing type=recall -->
15. LR(1) closure: lookahead for `[B → ·γ, ?]` from `[A → α·Bβ, a]`?

<details>
<summary>Answer</summary>

Every b in **FIRST(βa)** (§4.4).

</details>

<!-- q: idea=cards-parsing type=recall -->
16. LALR merges which states?

<details>
<summary>Answer</summary>

LR(1) states with the same **core** (same items ignoring lookaheads) (§4.5).

</details>

<!-- q: idea=cards-parsing type=recall -->
17. Can LALR merging cause a shift/reduce conflict?

<details>
<summary>Answer</summary>

**No**, only reduce/reduce (§4.5).

</details>

<!-- q: idea=cards-parsing type=recall -->
18. State counts: LR(0), SLR, LALR, CLR?

<details>
<summary>Answer</summary>

LR(0) = SLR = LALR ≤ CLR (§4.6).

</details>

<!-- q: idea=cards-parsing type=recall -->
19. YACC default for shift/reduce? reduce/reduce?

<details>
<summary>Answer</summary>

Shift; the production listed **first** (§4.7).

</details>

<!-- q: idea=cards-parsing type=recall -->
20. Two conditions of an operator grammar?

<details>
<summary>Answer</summary>

No ε-productions; no two adjacent nonterminals in any body (§4.7).

</details>

## 11.3 Flashcards: translation and intermediate code

<!-- teaches: cards-middle = translation flashcard -->
Fifteen cards on chapters 5 and 6.

**Check yourself**

<!-- q: idea=cards-middle type=recall -->
1. Synthesized vs inherited attribute?

<details>
<summary>Answer</summary>

Synthesized: computed from **children** (flows up). Inherited: from **parent and siblings** (flows down or sideways) (§5.1).

</details>

<!-- q: idea=cards-middle type=recall -->
2. Can a terminal have inherited attributes?

<details>
<summary>Answer</summary>

No; terminals have only synthesized attributes, supplied by the lexer (§5.1).

</details>

<!-- q: idea=cards-middle type=recall -->
3. What makes an evaluation order valid?

<details>
<summary>Answer</summary>

It is a **topological sort** of the dependency graph (§5.2).

</details>

<!-- q: idea=cards-middle type=recall -->
4. S-attributed means?

<details>
<summary>Answer</summary>

Only synthesized attributes; evaluable during LR parsing (§5.3).

</details>

<!-- q: idea=cards-middle type=recall -->
5. L-attributed means?

<details>
<summary>Answer</summary>

Each inherited attribute of Xᵢ uses only the head's inherited attributes and attributes of symbols **left** of Xᵢ (§5.3).

</details>

<!-- q: idea=cards-middle type=recall -->
6. Is every S-attributed SDD L-attributed?

<details>
<summary>Answer</summary>

**Yes** (§5.3).

</details>

<!-- q: idea=cards-middle type=recall -->
7. Postfix SDT on `2 + 3 * 4` prints?

<details>
<summary>Answer</summary>

`2 3 4 * +` (§5.4).

</details>

<!-- q: idea=cards-middle type=recall -->
8. How does an LR parser run a mid-body action?

<details>
<summary>Answer</summary>

Through a marker nonterminal `M → ε` whose reduction runs the action (§5.4).

</details>

<!-- q: idea=cards-middle type=recall -->
9. Type expression for `int a[3][4]`?

<details>
<summary>Answer</summary>

`array(3, array(4, integer))` (§5.5).

</details>

<!-- q: idea=cards-middle type=recall -->
10. DAG nodes of `((a+a)+(a+a))+((a+a)+(a+a))`?

<details>
<summary>Answer</summary>

**4**: a, a+a, (a+a)+(a+a), and the top (§6.1).

</details>

<!-- q: idea=cards-middle type=recall -->
11. At most how many operators on the right of a TAC instruction?

<details>
<summary>Answer</summary>

**One** (§6.2).

</details>

<!-- q: idea=cards-middle type=recall -->
12. Quadruples vs triples: which needs temporaries in the symbol table?

<details>
<summary>Answer</summary>

**Quadruples** (they name results); triples refer by position (§6.3).

</details>

<!-- q: idea=cards-middle type=recall -->
13. Why indirect triples?

<details>
<summary>Answer</summary>

Instructions can be reordered by reordering the pointer list, without renumbering the triples (§6.3).

</details>

<!-- q: idea=cards-middle type=recall -->
14. What does a φ-function do in SSA?

<details>
<summary>Answer</summary>

At a join, it picks the version of a variable from the path actually taken (§6.4).

</details>

<!-- q: idea=cards-middle type=recall -->
15. Backpatching rule for `B₁ || M B₂`?

<details>
<summary>Answer</summary>

backpatch(B₁.falselist, M.instr); truelist = B₁.true ∪ B₂.true; falselist = B₂.false (§6.6).

</details>

## 11.4 Flashcards: run time

<!-- teaches: cards-runtime = run-time flashcard -->
Twelve cards on chapter 7.

**Check yourself**

<!-- q: idea=cards-runtime type=recall -->
1. Why can static allocation not support recursion?

<details>
<summary>Answer</summary>

Each name has one fixed location, but a recursive call needs a second live copy of the locals (§7.1).

</details>

<!-- q: idea=cards-runtime type=recall -->
2. Control link vs access link?

<details>
<summary>Answer</summary>

Control link: the **caller's** frame. Access link: the **enclosing scope's** frame (§7.2).

</details>

<!-- q: idea=cards-runtime type=recall -->
3. Calls and returns follow which walks of the activation tree?

<details>
<summary>Answer</summary>

Calls: **preorder**. Returns: **postorder** (§7.2).

</details>

<!-- q: idea=cards-runtime type=recall -->
4. Maximum stack depth from the activation tree?

<details>
<summary>Answer</summary>

The tree's **height** (number of nodes on the longest root-to-leaf path) (§7.2).

</details>

<!-- q: idea=cards-runtime type=recall -->
5. Static scope looks where? Dynamic scope?

<details>
<summary>Answer</summary>

Static: the program **text** (nearest enclosing declaration). Dynamic: the **call chain** (most recent active declaration) (§7.3).

</details>

<!-- q: idea=cards-runtime type=recall -->
6. Access links followed from depth n_p to a variable at depth n_x?

<details>
<summary>Answer</summary>

**n_p − n_x** (§7.4).

</details>

<!-- q: idea=cards-runtime type=recall -->
7. What does a display buy?

<details>
<summary>Answer</summary>

One memory access to reach a non-local at any nesting depth (§7.4).

</details>

<!-- q: idea=cards-runtime type=recall -->
8. Call by value-result in one line?

<details>
<summary>Answer</summary>

Copy in at the call, work on the copy, copy out at return (§7.5).

</details>

<!-- q: idea=cards-runtime type=recall -->
9. Call by name in one line?

<details>
<summary>Answer</summary>

The actual is textually substituted and **re-evaluated at every use** (a thunk) (§7.5).

</details>

<!-- q: idea=cards-runtime type=recall -->
10. `f(a, a)` with `x = x+1; y = y+10`, a = 1: reference? value-result?

<details>
<summary>Answer</summary>

Reference: **12**. Value-result (copy out x then y): **11** (§7.5).

</details>

<!-- q: idea=cards-runtime type=recall -->
11. What can reference counting not collect?

<details>
<summary>Answer</summary>

**Cycles** of garbage (§7.6).

</details>

<!-- q: idea=cards-runtime type=recall -->
12. First fit vs best fit?

<details>
<summary>Answer</summary>

First fit: first hole big enough (fast). Best fit: smallest hole big enough (less waste, tiny leftovers) (§7.6).

</details>

## 11.5 Flashcards: back end and optimization

<!-- teaches: cards-backend = back-end flashcard -->
Fifteen cards on chapters 8 and 9.

**Check yourself**

<!-- q: idea=cards-backend type=recall -->
1. Three leader rules?

<details>
<summary>Answer</summary>

First instruction; any jump target; any instruction right after a jump (§8.1).

</details>

<!-- q: idea=cards-backend type=recall -->
2. Successors of a block ending in a conditional jump?

<details>
<summary>Answer</summary>

**Two**: the target and the fall-through block (§8.1).

</details>

<!-- q: idea=cards-backend type=recall -->
3. In a block DAG, what happens on `x = ...` to x's old node?

<details>
<summary>Answer</summary>

x is **detached** from it and attached to the new node (§8.2).

</details>

<!-- q: idea=cards-backend type=recall -->
4. Why does `a[j] = y` kill DAG nodes reading `a`?

<details>
<summary>Answer</summary>

j might equal another index, so any earlier `a[i]` value may have changed (§8.2).

</details>

<!-- q: idea=cards-backend type=recall -->
5. Next-use scan direction and order of updates?

<details>
<summary>Answer</summary>

**Backward**; for `x = y op z`: mark x dead first, then y and z live (§8.3).

</details>

<!-- q: idea=cards-backend type=recall -->
6. Sethi-Ullman label of a node with children 2 and 2? 3 and 1?

<details>
<summary>Answer</summary>

**3**; **3** (§8.4).

</details>

<!-- q: idea=cards-backend type=recall -->
7. Minimum registers for straight-line code without spills?

<details>
<summary>Answer</summary>

The maximum number of values **live at the same time** (§8.5).

</details>

<!-- q: idea=cards-backend type=recall -->
8. Three peephole optimizations?

<details>
<summary>Answer</summary>

Redundant load/store removal; unreachable code removal; jump-to-jump; also algebraic simplification, strength reduction, machine idioms (§8.6).

</details>

<!-- q: idea=cards-backend type=recall -->
9. What is loop-invariant code motion?

<details>
<summary>Answer</summary>

Moving a computation whose value does not change in the loop to a preheader before it (§9.2).

</details>

<!-- q: idea=cards-backend type=recall -->
10. Strength reduction of `t = 4 * i` in a loop?

<details>
<summary>Answer</summary>

Initialise t before the loop, then `t = t + 4` each time i increases by 1 (§9.2).

</details>

<!-- q: idea=cards-backend type=recall -->
11. Reaching definitions: direction, meet?

<details>
<summary>Answer</summary>

**Forward, union** (§9.4).

</details>

<!-- q: idea=cards-backend type=recall -->
12. Live variables: direction, meet, equation?

<details>
<summary>Answer</summary>

**Backward, union**; IN = use ∪ (OUT − def) (§9.5).

</details>

<!-- q: idea=cards-backend type=recall -->
13. Available expressions: direction, meet, initial value?

<details>
<summary>Answer</summary>

**Forward, intersection**; initialise OUT to **all** expressions (entry: ∅) (§9.6).

</details>

<!-- q: idea=cards-backend type=recall -->
14. Why is constant propagation not distributive?

<details>
<summary>Answer</summary>

Meeting before applying loses correlations: x,y = 2,3 or 3,2 gives z = x+y = NAC though it is 5 on both paths (§9.6).

</details>

<!-- q: idea=cards-backend type=recall -->
15. Back edge definition?

<details>
<summary>Answer</summary>

An edge a → b where **b dominates a** (§9.7).

</details>
## 11.6 Practice: shuffle and go

The cards above are for recall; this practice turns recall into speed. In GATE, a one-mark compiler question should take under a minute, and these cards are the facts those questions test.

**Revise this**

- Go through all 77 cards; mark each one you missed (§11.1 to §11.5).
- Redo only the marked cards the next day, then three days later.
- For every card you miss twice, reread the section it points to.

<!-- q: idea=cards-parsing type=apply -->
**Task 1.** Without the cards: list every fact about state counts and conflicts in the LR family that you can, then check against §11.2.

<details>
<summary>Answer</summary>

LR(0) = SLR = LALR states ≤ CLR states. LR(0) reduces everywhere; SLR on FOLLOW; CLR and LALR on lookaheads. LALR merging adds only reduce/reduce conflicts. Ambiguous grammars are never LR(k). LL(1) ⊂ LR(1). YACC: shift on S/R, earlier rule on R/R.

</details>

<!-- q: idea=cards-runtime type=apply unseen="speed round runtime" -->
**Task 2.** Speed round, 30 seconds each: (a) access links from depth 5 to a depth-2 variable; (b) the scope rule that C uses; (c) which method makes `swap(i, a[i])` fail.

<details>
<summary>Answer</summary>

(a) **3**. (b) **Static** (lexical) scope. (c) **Call by name**.

</details>

<!-- q: idea=cards-front type=build unseen="own flashcards" -->
**Task 3 (project).** Make ten flashcards of your own for the facts you missed most, in the same question/answer style, each pointing to its section. You are done when the checklist is yes.

<!-- checklist: id=own-cards -->
- [ ] Ten cards, each with one question and a one-line answer.
- [ ] Each card names the section it comes from.
- [ ] At least three cards are numerical (a count, a state number, an address).
- [ ] You answered all ten correctly on two different days.

<details>
<summary>Answer</summary>

No single right set. Good cards ask for one fact and make you produce it ("FOLLOW of the start symbol always contains?" → `$`), rather than recognise it from a list.

</details>
