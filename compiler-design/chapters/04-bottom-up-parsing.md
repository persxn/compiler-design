# Chapter 4: Bottom-up parsing: the LR family

<!-- contents -->
- [4.1 Shift, reduce and handles](#41-shift-reduce-and-handles)
- [4.2 LR(0) items and the canonical automaton](#42-lr0-items-and-the-canonical-automaton)
- [4.3 LR(0) and SLR(1) tables](#43-lr0-and-slr1-tables)
- [4.4 Canonical LR(1)](#44-canonical-lr1)
- [4.5 LALR(1): merging look-alike states](#45-lalr1-merging-look-alike-states)
- [4.6 The power ladder](#46-the-power-ladder)
- [4.7 Operator precedence and YACC's tie-breaking](#47-operator-precedence-and-yaccs-tie-breaking)
- [4.8 Practice: the full LR workout](#48-practice-the-full-lr-workout)
<!-- /contents -->

## 4.1 Shift, reduce and handles

The top-down parser of chapter 3 had to guess the production *before* seeing what it covered, and it choked on left recursion. Bottom-up parsing turns this around: read tokens first, and only when you see a complete production body on top of a stack, squash it into its head. It waits until it knows. That patience is why bottom-up parsers handle far more grammars, and why almost every parser generator (YACC, Bison) is bottom-up (Dragon Book 4.5).

### The stack of plates

<!-- teaches: shift-reduce = shift-reduce parsing, shift, reduce, accept -->
Picture a stack of plates where you only touch the top. A **shift-reduce parser** has a stack and the remaining input, and four moves:

- **Shift**: move the next input token onto the top of the stack.
- **Reduce**: the top few symbols of the stack match the body of a production `A → β`; pop them and push A.
- **Accept**: the stack holds only the start symbol and the input is empty.
- **Error**: nothing else applies.

Parse `id * id` with `E → E + T | T`, `T → T * F | F`, `F → ( E ) | id`:

| Stack | Input | Action |
|---|---|---|
| $ | id * id $ | shift |
| $ id | * id $ | reduce F → id |
| $ F | * id $ | reduce T → F |
| $ T | * id $ | shift |
| $ T * | id $ | shift |
| $ T * id | $ | reduce F → id |
| $ T * F | $ | reduce T → T * F |
| $ T | $ | reduce E → T |
| $ E | $ | accept |

Read the reductions from bottom to top: E ⇒ T ⇒ T * F ⇒ T * id ⇒ F * id ⇒ id * id. That is a **rightmost derivation in reverse**, exactly as promised in §3.1.

### Handles: which body to squash

<!-- teaches: handle = handle, viable prefix -->
Look at row 4: stack `$ T`, input `* id`. T is the body of `E → T`. Why not reduce to E? Because `E * id` cannot be finished by any rightmost derivation: no sentential form starts with `E *`. Reducing there would be a dead end. The parser must reduce only at a **handle**: a substring that matches a production body *and* whose reduction is one step back along the rightmost derivation.

Formally, if `S ⇒* αAw ⇒ αβw` by rightmost derivation, then `A → β` at the position after α is a handle of `αβw`. In plates language: the handle is always a group of plates at the very top of the stack, never buried. That is the single fact that makes a stack enough.

A **viable prefix** is anything that can legally sit on the stack: a prefix of a right sentential form that does not run past the handle. `T *` is viable; `E *` is not.

### The two conflicts

The whole difficulty of bottom-up parsing is deciding, at each step, shift or reduce, and by which production. When the parser cannot decide:

- **Shift/reduce conflict**: both shifting and some reduction look possible.
- **Reduce/reduce conflict**: two different productions could be reduced.

Row 4 was a potential shift/reduce conflict (reduce E → T, or shift `*`?). The rest of this chapter is about building tables that make that decision correctly, with more and more precision: LR(0), SLR, LALR, canonical LR.

### Where it goes wrong

- Reducing too early because the top *matches* a body. Matching is necessary, not sufficient: it must be a handle.
- Thinking bottom-up parsers read right to left. They read left to right; it is the derivation that is rightmost (and reversed).

**Check yourself**

<!-- q: idea=shift-reduce type=apply -->
1. Show the shift-reduce parse of `id + id` with the same grammar. How many shifts and how many reductions?

<details>
<summary>Answer</summary>

| Stack | Input | Action |
|---|---|---|
| $ | id + id $ | shift |
| $ id | + id $ | reduce F → id |
| $ F | + id $ | reduce T → F |
| $ T | + id $ | reduce E → T |
| $ E | + id $ | shift |
| $ E + | id $ | shift |
| $ E + id | $ | reduce F → id |
| $ E + F | $ | reduce T → F |
| $ E + T | $ | reduce E → E + T |
| $ E | $ | accept |

**3 shifts** (one per token) and **6 reductions** (one per interior node of the parse tree). Here at `$ T` with `+` next, reducing to E is right, because `+` can follow E.

</details>

<!-- q: idea=handle type=explain wrong="any matching body is a handle" -->
2. In `$ E + T` with input `* id $`, the top `T` matches `E → T`, and `E + T` matches `E → E + T`. Why is neither a handle?

<details>
<summary>Answer</summary>

Because the next token is `*`, and `*` belongs to a term. The rightmost derivation being reversed must still build `T * F` first, so the correct move is to shift `*`. Reducing `E + T` to E would give `E * id`, which no rightmost derivation produces.

</details>

## 4.2 LR(0) items and the canonical automaton

How does the parser know whether the top of the stack is a handle? It keeps track of *where it is* inside every production it might be working on. That bookkeeping is the LR(0) item (Dragon Book 4.6.2).

### Items: a production with a bookmark

<!-- teaches: lr0-item = LR(0) item, augmented grammar -->
An **LR(0) item** is a production with a dot somewhere in its body. The dot is a bookmark: "I have seen what is to the left of the dot; I hope to see what is to the right".

`T → T * F` gives four items:

```text
T → · T * F     nothing seen yet
T → T · * F     seen a T, expecting *
T → T * · F     seen T *, expecting F
T → T * F ·     seen everything: ready to reduce
```

A production with k body symbols has k + 1 items. `A → ε` has exactly one item, `A → ·`.

First, **augment** the grammar with a new start production `E' → E`. Reducing by it is the signal to accept, and it gives the automaton one clear start.

### CLOSURE and GOTO

<!-- teaches: closure-goto = CLOSURE, GOTO, canonical LR(0) collection -->
**CLOSURE(I)**: if an item in I has the dot before a nonterminal B (`A → α · B β`), then the parser might be at the start of a B, so add every `B → · γ`. Repeat for the newly added items.

**GOTO(I, X)**: take every item in I with the dot before X, move the dot past X, then take the CLOSURE. It is "where am I after seeing an X?".

Starting from CLOSURE({E' → ·E}) and applying GOTO on every symbol until no new sets appear gives the **canonical collection of LR(0) items**: the states of a DFA that recognizes viable prefixes.

### Build it for the expression grammar

Productions: (1) E → E + T, (2) E → T, (3) T → T * F, (4) T → F, (5) F → ( E ), (6) F → id.

**I0** = CLOSURE({E' → ·E}). The dot is before E: add E's items, `E → ·E + T`, `E → ·T`. Dot before T: add `T → ·T * F`, `T → ·F`. Dot before F: add `F → ·( E )`, `F → ·id`.

```text
I0:  E' → ·E      E → ·E + T    E → ·T     T → ·T * F
     T → ·F       F → ·( E )    F → ·id
```

Now GOTO from I0 on each symbol after a dot:

```text
I1 = GOTO(I0, E):   E' → E·          E → E· + T
I2 = GOTO(I0, T):   E → T·           T → T· * F
I3 = GOTO(I0, F):   T → F·
I4 = GOTO(I0, ( ):  F → (·E )   + closure: E → ·E + T, E → ·T, T → ·T * F, T → ·F, F → ·( E ), F → ·id
I5 = GOTO(I0, id):  F → id·
I6 = GOTO(I1, +):   E → E + ·T  + closure: T → ·T * F, T → ·F, F → ·( E ), F → ·id
I7 = GOTO(I2, *):   T → T * ·F  + closure: F → ·( E ), F → ·id
I8 = GOTO(I4, E):   F → ( E·)        E → E· + T
I9 = GOTO(I6, T):   E → E + T·       T → T· * F
I10 = GOTO(I7, F):  T → T * F·
I11 = GOTO(I8, ) ): F → ( E )·
```

Several GOTOs lead to old states: GOTO(I4, T) = I2, GOTO(I4, F) = I3, GOTO(I4, ( ) = I4, GOTO(I4, id) = I5, GOTO(I6, F) = I3, GOTO(I6, ( ) = I4, GOTO(I6, id) = I5, GOTO(I7, ( ) = I4, GOTO(I7, id) = I5, GOTO(I8, +) = I6, GOTO(I9, *) = I7.

**12 states, I0 to I11** (Dragon Book Fig. 4.31).

<!-- risk: canonical LR(0) collection for the expression grammar, 12 states and the GOTO table; confirmed with a throwaway script -->

### Reading the automaton

- A state containing an item with the dot at the end (`A → β·`) says "a handle may be on top: reduce by A → β".
- A state with the dot before a terminal (`A → α · a β`) says "shift a".
- I2 contains both `E → T·` (reduce) and `T → T· * F` (shift `*`). That is the potential conflict from §4.1, now visible as a state. §4.3 shows how SLR settles it.

### Where it goes wrong

- Forgetting to take the closure after moving the dot: I6 would then be just `E → E + ·T`, and the parser could never start reading the T.
- Making a new state when GOTO gives a set you already have. Compare the *kernel* items (the ones the dot moved in): GOTO(I4, T) has kernel {E → T·, T → T· * F}, the same as I2.
- Counting states in a hurry. List each state with its kernel, then count.

**Check yourself**

<!-- q: idea=lr0-item type=apply -->
1. How many LR(0) items does the augmented expression grammar have in total (all productions, all dot positions)?

<details>
<summary>Answer</summary>

E' → E: 2. E → E + T: 4. E → T: 2. T → T * F: 4. T → F: 2. F → ( E ): 4. F → id: 2. Total **20**. Each production contributes (body length + 1).

</details>

<!-- q: idea=closure-goto type=apply -->
2. Compute GOTO(I4, E) and GOTO(I8, +). Are they new states?

<details>
<summary>Answer</summary>

GOTO(I4, E): items in I4 with the dot before E are `F → (·E )` and `E → ·E + T`. Moving the dot: `F → ( E·)`, `E → E· + T`. The dot is before terminals only, so the closure adds nothing. That is I8, new when first found.

GOTO(I8, +): `E → E + ·T`, closure adds T and F items: the same as I6. Not new.

</details>

## 4.3 LR(0) and SLR(1) tables

<!-- teaches: lr0-table = LR(0) parsing table, ACTION, GOTO table -->
An LR parsing table has two parts. **ACTION[state, terminal]** says shift (and to which state), reduce (by which production), accept, or error. **GOTO[state, nonterminal]** says which state to enter after a reduction.

### The LR(0) rule, and why it fails here

LR(0) fills the table like this:

1. If GOTO(Iᵢ, a) = Iⱼ for a terminal a: ACTION[i, a] = shift j (written `sj`).
2. If `A → β·` is in Iᵢ (not the augmented one): ACTION[i, a] = reduce by A → β (`rk`) for **every** terminal a.
3. If `E' → E·` is in Iᵢ: ACTION[i, $] = accept.
4. If GOTO(Iᵢ, A) = Iⱼ for a nonterminal A: GOTO[i, A] = j.

Rule 2 reduces whatever comes next, without looking. In I2 (`E → T·` and `T → T· * F`), the column `*` gets both s7 and r2: a **shift/reduce conflict**. Same in I9. So the expression grammar is **not LR(0)**.

<!-- teaches: sr-conflict = LR(0) grammar -->
An LR(0) grammar must have, in every state, either only shift items or exactly one complete item and nothing else. That is very strict; almost no practical grammar meets it.

### SLR(1): reduce only if the next token can follow

<!-- teaches: slr-table = SLR(1) parsing table -->
**SLR** (Simple LR) changes rule 2 only: reduce by `A → β` on terminal a **only if a ∈ FOLLOW(A)**. Everything else is as for LR(0). The intuition: after reducing to A, the next token must be something that can follow A; if it cannot, reducing is pointless.

From §3.4, FOLLOW(E) = { +, ), $ }, FOLLOW(T) = FOLLOW(F) = { +, *, ), $ }. In I2, reduce `E → T` goes only under +, ), $; shift 7 goes under `*`. **No conflict.** The full SLR table (Dragon Book Fig. 4.37):

| State | id | + | * | ( | ) | $ | E | T | F |
|---|---|---|---|---|---|---|---|---|---|
| 0 | s5 | | | s4 | | | 1 | 2 | 3 |
| 1 | | s6 | | | | acc | | | |
| 2 | | r2 | s7 | | r2 | r2 | | | |
| 3 | | r4 | r4 | | r4 | r4 | | | |
| 4 | s5 | | | s4 | | | 8 | 2 | 3 |
| 5 | | r6 | r6 | | r6 | r6 | | | |
| 6 | s5 | | | s4 | | | | 9 | 3 |
| 7 | s5 | | | s4 | | | | | 10 |
| 8 | | s6 | | | s11 | | | | |
| 9 | | r1 | s7 | | r1 | r1 | | | |
| 10 | | r3 | r3 | | r3 | r3 | | | |
| 11 | | r5 | r5 | | r5 | r5 | | | |

### Running the LR parser

The stack holds state numbers (with symbols beside them for us humans). Look up ACTION[top state, next token]:

- `sj`: push the token and state j.
- `rk` for `A → β`: pop |β| states, look at the new top state t, push A and GOTO[t, A].

Parse `id * id + id`:

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | id * id + id $ | s5 |
| 0 5 | id | * id + id $ | r6: F → id |
| 0 3 | F | * id + id $ | r4: T → F |
| 0 2 | T | * id + id $ | s7 |
| 0 2 7 | T * | id + id $ | s5 |
| 0 2 7 5 | T * id | + id $ | r6: F → id |
| 0 2 7 10 | T * F | + id $ | r3: T → T * F |
| 0 2 | T | + id $ | r2: E → T |
| 0 1 | E | + id $ | s6 |
| 0 1 6 | E + | id $ | s5 |
| 0 1 6 5 | E + id | $ | r6: F → id |
| 0 1 6 3 | E + F | $ | r4: T → F |
| 0 1 6 9 | E + T | $ | r1: E → E + T |
| 0 1 | E | $ | accept |

<!-- risk: SLR table and trace; trace confirmed with a throwaway SLR simulator, table matches Dragon Book Fig. 4.37 -->

Look at row 4: in state 2 with `*` next, the table says shift, not reduce. That is the conflict of §4.1 being settled correctly by FOLLOW. In row 8, state 2 with `+` next says reduce, because `+` ∈ FOLLOW(E).

The plates picture breaks here: the parser does not look at the plates' contents at all, only at the **state number** written under the top plate. The state summarizes everything below.

### When SLR is not enough

```text
S → L = R | R        L → * R | id        R → L
```

(L is an assignable location, R a value.) One state contains `S → L· = R` and `R → L·`. FOLLOW(R) contains `=` (from `S → L = R` and `R → L`, whatever follows L can follow R, and `=` follows L). So on `=`: shift (for S → L = R) and reduce R → L. **SLR conflict**, though the grammar is unambiguous. FOLLOW is too coarse: it says what can follow R *anywhere*, but in this state, an R followed by `=` is impossible. The cure is to carry the precise lookahead inside the item: §4.4.

<!-- risk: SLR shift/reduce conflict on = for the L = R grammar; confirmed with a throwaway script -->

### Where it goes wrong

- In SLR, writing a reduce under every column (that is LR(0)).
- Using FIRST instead of FOLLOW for reduce columns.
- Forgetting to pop *states* equal to the length of the body (pop 3 for E → E + T, 1 for F → id, 0 for A → ε).

**Check yourself**

<!-- q: idea=slr-table type=predict -->
1. With the SLR table, what happens on input `id )`? At which row does the parser stop?

<details>
<summary>Answer</summary>

0 →s5→ `0 5`; on `)`, r6 (F → id): `0 3`; r4: `0 2`; r2 (`)` ∈ FOLLOW(E)): `0 1`. ACTION[1, )] is empty: **error**, in state 1 with `)` next. The parser reduces all the way to E first, then notices that E cannot be followed by `)` at the top level.

</details>

<!-- q: idea=sr-conflict type=decide wrong="every left-recursive grammar is LR(0)" -->
2. `S → A`, `A → A b | b`. Is it LR(0)? SLR(1)?

<details>
<summary>Answer</summary>

GOTO(I0, A) = { S → A·, A → A· b }: a complete item together with a shift on `b`. LR(0) puts the reduce under every column, including b: conflict, **not LR(0)**. SLR reduces S → A only on FOLLOW(S) = { $ }, so b gets only the shift: **SLR(1)**. The automaton has 5 states.

</details>

## 4.4 Canonical LR(1)

<!-- teaches: lr1-item = LR(1) item, lookahead -->
SLR asked "can this token follow A *anywhere*?". Canonical LR asks "can this token follow A *right here*?". To answer, each item carries its own **lookahead**: an **LR(1) item** is `[A → α·β, a]`, meaning "I am in this production at this point, and once it is complete, a must be the next token". The lookahead matters only when the dot reaches the end: then reduce only on a (Dragon Book 4.7).

### CLOSURE with lookaheads

The one change: for an item `[A → α·Bβ, a]` and each production `B → γ`, add `[B → ·γ, b]` for **every b in FIRST(βa)**. In words: after B is done, what comes next is β, and if β vanishes, then a.

GOTO is unchanged: move the dot, keep the lookahead, take the closure.

### Build it: S → C C, C → c C | d

Augmented: (0) S' → S, (1) S → C C, (2) C → c C, (3) C → d.

**I0**: start with `[S' → ·S, $]`. Dot before S, β empty: lookahead FIRST($) = $: add `[S → ·C C, $]`. Dot before C, β = C: FIRST(C $) = FIRST(C) = { c, d }: add `[C → ·c C, c/d]` and `[C → ·d, c/d]` (c/d means two items, one for each lookahead).

```text
I0:  [S' → ·S, $]   [S → ·C C, $]   [C → ·c C, c/d]   [C → ·d, c/d]
I1 = GOTO(I0, S):  [S' → S·, $]
I2 = GOTO(I0, C):  [S → C·C, $]     [C → ·c C, $]     [C → ·d, $]
I3 = GOTO(I0, c):  [C → c·C, c/d]   [C → ·c C, c/d]   [C → ·d, c/d]
I4 = GOTO(I0, d):  [C → d·, c/d]
I5 = GOTO(I2, C):  [S → C C·, $]
I6 = GOTO(I2, c):  [C → c·C, $]     [C → ·c C, $]     [C → ·d, $]
I7 = GOTO(I2, d):  [C → d·, $]
I8 = GOTO(I3, C):  [C → c C·, c/d]
I9 = GOTO(I6, C):  [C → c C·, $]
```

(GOTO(I3, c) = I3, GOTO(I3, d) = I4, GOTO(I6, c) = I6, GOTO(I6, d) = I7.)

**10 states** (Dragon Book Fig. 4.41). Notice I3 and I6: the same items, different lookaheads. I3 is "a C inside the *first* C" (so c or d must follow); I6 is "inside the *second* C" (so only $ can follow). LR(0) would have one state for both; LR(1) splits them.

<!-- risk: LR(1) collection for S → CC has 10 states; confirmed with a throwaway script and Dragon Book Fig. 4.41 -->

<!-- teaches: clr-table = canonical LR(1) table -->
### The canonical LR(1) table

Same as SLR except the reduce rule: for `[A → α·, a]` in Iᵢ, ACTION[i, a] = reduce A → α, **only on its lookahead a**.

| State | c | d | $ | S | C |
|---|---|---|---|---|---|
| 0 | s3 | s4 | | 1 | 2 |
| 1 | | | acc | | |
| 2 | s6 | s7 | | | 5 |
| 3 | s3 | s4 | | | 8 |
| 4 | r3 | r3 | | | |
| 5 | | | r1 | | |
| 6 | s6 | s7 | | | 9 |
| 7 | | | r3 | | |
| 8 | r2 | r2 | | | |
| 9 | | | r2 | | |

Canonical LR(1) (CLR) is the most powerful of the family: on the `L = R` grammar of §4.3 it has no conflict (14 states). The price is size: a real language can need thousands of LR(1) states where LR(0) needs hundreds.

### Where it goes wrong

- Using FIRST(β) alone when β can vanish: you must use FIRST(βa), which brings in the parent's lookahead.
- Giving `[C → ·c C]` lookahead $ in I0 because "the item's parent had $". The parent was `S → ·C C, $`; what follows the *first* C is the second C, so the lookahead is FIRST(C) = {c, d}.

**Check yourself**

<!-- q: idea=lr1-item type=apply wrong="lookahead copied from parent" -->
1. In I2, why do `C → ·c C` and `C → ·d` have lookahead `$` and not `c/d`?

<details>
<summary>Answer</summary>

They come from `[S → C·C, $]`. The dot is before the second C, and nothing follows it in the body (β is empty), so the lookahead is FIRST(ε $) = { $ }. In I0 they came from the dot before the *first* C, followed by another C, giving FIRST(C $) = { c, d }.

</details>

## 4.5 LALR(1): merging look-alike states

<!-- teaches: lalr = LALR(1), core -->
Look at the 10 LR(1) states again. I3 and I6 have the same items with different lookaheads. So do I4 and I7, and I8 and I9. The part without lookaheads is called the **core**. **LALR(1)** (LookAhead LR) merges every group of LR(1) states with the same core, taking the union of their lookaheads (Dragon Book 4.7.4):

```text
I36: [C → c·C, c/d/$]   [C → ·c C, c/d/$]   [C → ·d, c/d/$]
I47: [C → d·, c/d/$]
I89: [C → c C·, c/d/$]
```

10 states become **7**, the same as the LR(0) automaton. That is the general rule: **LALR always has exactly as many states as LR(0) and SLR**, because merging by core gives back the LR(0) states. But the reduce entries carry real lookaheads, which are usually more precise than FOLLOW.

| State | c | d | $ | S | C |
|---|---|---|---|---|---|
| 0 | s36 | s47 | | 1 | 2 |
| 1 | | | acc | | |
| 2 | s36 | s47 | | | 5 |
| 36 | s36 | s47 | | | 89 |
| 47 | r3 | r3 | r3 | | |
| 5 | | | r1 | | |
| 89 | r2 | r2 | r2 | | |

On a bad input like `ccd` (one C instead of two), CLR reports the error at `$` in state 4 straight after reading `d`; LALR reduces by C → d first (r3 is in I47 under $), maybe a few more times, and then reports it. **LALR may make extra reductions before detecting an error, but never shifts an erroneous token.**

YACC and Bison build LALR tables: nearly the power of CLR, the size of SLR.

### What merging can break

<!-- teaches: merge-conflict = reduce/reduce conflict from merging -->
Merging can create conflicts the LR(1) table did not have. But only one kind:

- **Merging cannot create a shift/reduce conflict.** A shift depends only on the core (the dot before a terminal), so if a merged state had a shift/reduce clash on a, one of the original LR(1) states with that core already had both the shift on a and the reduce on a.
- **Merging can create a reduce/reduce conflict.** Two states with the same core may reduce by different productions on different lookaheads; after merging, both lookaheads sit together.

The standard example (Dragon Book Example 4.58):

```text
S → a A d | b B d | a B e | b A e        A → c        B → c
```

After `a c`, LR(1) has `[A → c·, d]` and `[B → c·, e]`: no conflict. After `b c`: `[A → c·, e]` and `[B → c·, d]`: no conflict. Same core {A → c·, B → c·}, so LALR merges them into `[A → c·, d/e]`, `[B → c·, d/e]`: on d, reduce to A or to B? **Reduce/reduce conflict.** The grammar is LR(1) but not LALR(1).

<!-- risk: LR(1)-but-not-LALR grammar; confirmed with a throwaway script (13 LALR states, reduce/reduce conflict on d and e) -->

### Where it goes wrong

- Merging states with the same lookaheads instead of the same *cores*.
- Saying "LALR can introduce shift/reduce conflicts". The precise answer is no.
- Saying "LALR has fewer states than SLR". Equal.

**Check yourself**

<!-- q: idea=merge-conflict type=decide wrong="merging can add shift-reduce conflicts" -->
1. A grammar's CLR table has no conflicts. Which kinds of conflict can its LALR table have?

<details>
<summary>Answer</summary>

Only reduce/reduce. A shift/reduce conflict in the merged state would need a shift on a and a reduce on a; the shift came with the core, so the LR(1) state that contributed the reduce on a also had the shift on a, which means CLR would already have had the conflict.

</details>

## 4.6 The power ladder

<!-- teaches: parser-hierarchy = parser hierarchy -->
Exams love "which of these is true about parsers?". All the answers come from one picture. For **grammars**:

```text
LR(0)  ⊂  SLR(1)  ⊂  LALR(1)  ⊂  LR(1)  (canonical LR)
                         LL(1)  ⊂  LR(1)
```

All inclusions are proper. LL(1) is not inside LALR(1): there are LL(1) grammars that are not LALR(1) (rare, but they exist).

| | LR(0) | SLR(1) | LALR(1) | CLR(1) |
|---|---|---|---|---|
| Items | LR(0) | LR(0) | LR(1), merged | LR(1) |
| Reduce on | every terminal | FOLLOW(A) | item lookahead | item lookahead |
| Number of states | n | n | n | ≥ n (often much more) |
| Conflicts it can have that CLR does not | many | S/R and R/R | only R/R | (none) |
| Used by | (theory) | simple hand tools | YACC, Bison | rare (size) |

For **languages**: LR(1) grammars generate exactly the deterministic context-free languages, and so do SLR(1) and LALR(1) grammars (every DCFL has an SLR(1) grammar). LR(0) grammars generate the DCFLs with the prefix property (no string is a proper prefix of another).

<!-- risk: language-level equivalences of SLR/LALR/LR(1) and the LR(0) prefix property; standard results -->

Four facts that settle most options:

1. Ambiguous ⇒ not LR(k) for any k (and not LL(k)).
2. Every LL(1) grammar is LR(1).
3. LR parsers detect an error as soon as the input read so far cannot be a prefix of a valid sentence (viable-prefix property); CLR detects it immediately, LALR and SLR may first do some reductions.
4. Left recursion is fine for LR, fatal for LL.

**Check yourself**

<!-- q: idea=parser-hierarchy type=decide -->
1. A grammar has an SLR(1) table with 15 states and no conflicts. How many states does its LALR(1) table have, and could it have a conflict?

<details>
<summary>Answer</summary>

15 states: LALR always has the same number of states as SLR/LR(0). No conflict: SLR(1) ⊂ LALR(1), and LALR's lookaheads are always subsets of the FOLLOW sets SLR uses, so a conflict-free SLR table guarantees a conflict-free LALR table.

</details>

## 4.7 Operator precedence and YACC's tie-breaking

<!-- teaches: operator-precedence = operator precedence parsing, operator grammar -->
### Operator-precedence parsing

Before LR parsers were practical, expressions were parsed by a cheaper trick. An **operator grammar** has no ε-productions and no body with two adjacent nonterminals (`E → E + E` is fine, `E → E E` is not). For such grammars, define three relations between terminals: a ⋖ b (a yields precedence to b), a ≐ b (same handle), a ⋗ b (a takes precedence). For `id`, `+`, `*`, `$` with the usual rules:

| | id | + | * | $ |
|---|---|---|---|---|
| id | | ⋗ | ⋗ | ⋗ |
| + | ⋖ | ⋗ | ⋖ | ⋗ |
| * | ⋖ | ⋗ | ⋗ | ⋗ |
| $ | ⋖ | ⋖ | ⋖ | accept |

The parser shifts while the top terminal ⋖ or ≐ the next token, and reduces when it is ⋗. Read row `+`, column `*`: ⋖, so on `a + b * c` the parser shifts `*` (multiplication first); row `+`, column `+`: ⋗, so `a + b + c` reduces the first `+` first (left associative). It is small and fast, but works for only a small class of grammars and cannot always tell which nonterminal to reduce to. Precedence functions f and g can replace the table (Dragon first edition), saving space but losing some error detection.

<!-- risk: operator precedence relations table for id + * $; standard construction -->

<!-- teaches: yacc-resolution = YACC conflict resolution, %left, %right -->
### YACC: keep the ambiguous grammar, add rules

The ambiguous `E → E + E | E * E | ( E ) | id` is shorter and gives smaller tables than E/T/F. Its LR automaton has shift/reduce conflicts, for example in the state with `E → E + E·` and `E → E· * E` on input `*`. YACC resolves them with declarations (Dragon Book 4.8 and 4.9):

```text
%left '+' '-'
%left '*' '/'
%right UMINUS
```

- Later lines have **higher precedence**. Conflict between reducing `E + E` and shifting `*`: `*` is higher, so shift.
- Same precedence: `%left` means reduce (group left), `%right` means shift.
- Without declarations, YACC's defaults: a **shift/reduce conflict is resolved in favour of shift** (which also fixes the dangling else correctly), and a **reduce/reduce conflict in favour of the production listed first** in the file. It reports how many conflicts it resolved by default.

**Check yourself**

<!-- q: idea=yacc-resolution type=predict -->
1. With no precedence declarations, YACC parses `a - b - c` using `E → E - E | id`. Which grouping results, and is it right?

<details>
<summary>Answer</summary>

In the state with `E → E - E·` and `E → E· - E`, next token `-`: shift/reduce conflict, resolved by default as **shift**. Shifting builds `a - (b - c)`, which is right associative: **wrong** for subtraction. Declaring `%left '-'` makes YACC reduce, giving `(a - b) - c`.

</details>

## 4.8 Practice: the full LR workout

You can now run a shift-reduce parse, build the LR(0) collection, fill LR(0) and SLR tables, build LR(1) items and the CLR table, merge to LALR, place each parser on the power ladder, and explain YACC's conflict rules.

**Revise this**

- Shift-reduce parse a string and list the reductions as a reversed rightmost derivation (§4.1).
- Build the canonical LR(0) collection with CLOSURE and GOTO; count states (§4.2).
- Fill the SLR table using FOLLOW; spot LR(0) and SLR conflicts (§4.3).
- Build LR(1) items with lookahead FIRST(βa) and the CLR table (§4.4).
- Merge same-core states into LALR; explain why only reduce/reduce conflicts can appear (§4.5).
- Recite the hierarchy and the state-count facts (§4.6).

<!-- q: idea=lr0-item type=apply -->
**Task 1 (guided).** For `S → A A`, `A → a A | b`, build the LR(0) collection. How many states? Is it LR(0)?

<details>
<summary>Answer</summary>

```text
I0: S' → ·S   S → ·A A   A → ·a A   A → ·b
I1 = GOTO(I0,S): S' → S·
I2 = GOTO(I0,A): S → A·A   A → ·a A   A → ·b
I3 = GOTO(I0,a): A → a·A   A → ·a A   A → ·b
I4 = GOTO(I0,b): A → b·
I5 = GOTO(I2,A): S → A A·
I6 = GOTO(I3,A): A → a A·
```

**7 states.** Every state with a complete item has nothing else, so there is no conflict: **LR(0)**. It is the S → C C grammar of §4.4 with new names, so LR(1) gives 10 states and LALR 7.

</details>

<!-- q: idea=slr-table type=apply -->
**Task 2 (guided).** Using the SLR table of §4.3, parse `( id )`. List the reductions.

<details>
<summary>Answer</summary>

| Stack | Input | Action |
|---|---|---|
| 0 | ( id ) $ | s4 |
| 0 4 | id ) $ | s5 |
| 0 4 5 | ) $ | r6: F → id |
| 0 4 3 | ) $ | r4: T → F |
| 0 4 2 | ) $ | r2: E → T |
| 0 4 8 | ) $ | s11 |
| 0 4 8 11 | $ | r5: F → ( E ) |
| 0 3 | $ | r4: T → F |
| 0 2 | $ | r2: E → T |
| 0 1 | $ | accept |

Reductions: F → id, T → F, E → T, F → ( E ), T → F, E → T. After r2 in state 4, GOTO[4, E] = 8, not 1: the state below decides where you go.

</details>

<!-- q: idea=lalr type=decide unseen="a A d grammar" -->
**Task 3 (on your own).** `S → a A d | b B d | a B e | b A e`, `A → c`, `B → c`. Decide LR(0), SLR(1), LALR(1), CLR(1), with a reason for each.

<details>
<summary>Answer</summary>

- **LR(0): no.** The state after `a c` has two complete items, `A → c·` and `B → c·`: reduce/reduce on every terminal.
- **SLR(1): no.** FOLLOW(A) = FOLLOW(B) = { d, e }: both reductions on d and on e.
- **CLR(1): yes.** After `a c`: `[A → c·, d]`, `[B → c·, e]`; after `b c`: `[A → c·, e]`, `[B → c·, d]`. Different lookaheads in each state.
- **LALR(1): no.** The two states share a core; merged lookaheads give `[A → c·, d/e]` and `[B → c·, d/e]`: reduce/reduce.

</details>

<!-- q: idea=sr-conflict type=decide unseen="ambiguous E+E grammar" -->
**Task 4 (on your own).** For `E → E + E | E * E | id`, how many LR(0) states are there, and in how many states are there conflicts? How does YACC with `%left '+'` then `%left '*'` settle each conflict?

<details>
<summary>Answer</summary>

7 LR(0) states. Two states have conflicts: the one with `E → E + E·` and the one with `E → E * E·`, each also containing `E → E· + E` and `E → E· * E`. That is 4 shift/reduce conflicts (on `+` and `*` in each), and no grammar-only method (SLR, LALR, CLR) removes them, because the grammar is ambiguous.

YACC: in the `E + E·` state, on `+`: same precedence, `%left` → reduce; on `*`: `*` is higher → shift. In the `E * E·` state, on `+`: `*` is higher than `+` → reduce; on `*`: same, left → reduce.

</details>

<!-- q: idea=clr-table type=build unseen="L = R grammar" -->
**Task 5 (chapter project).** For `S → L = R | R`, `L → * R | id`, `R → L`, build the LR(0) collection, show the SLR conflict, then show that the LR(1) state that replaces it has no conflict. You are done when the checklist is all yes.

<!-- checklist: id=lr-workout -->
- [ ] The grammar is augmented and its 6 productions are numbered.
- [ ] The LR(0) collection has 10 states.
- [ ] You found the state with `S → L· = R` and `R → L·` and wrote FOLLOW(R).
- [ ] You showed `=` ∈ FOLLOW(R), giving a shift/reduce conflict in SLR.
- [ ] In the LR(1) version, the item `R → L·` in that state has lookahead `$` only.
- [ ] You can say in one sentence why FOLLOW was too coarse here.

<details>
<summary>Answer</summary>

Productions: (0) S' → S, (1) S → L = R, (2) S → R, (3) L → * R, (4) L → id, (5) R → L.

LR(0) states:

```text
I0: S' → ·S  S → ·L = R  S → ·R  L → ·* R  L → ·id  R → ·L
I1: S' → S·
I2: S → L· = R   R → L·
I3: S → R·
I4: L → *·R  R → ·L  L → ·* R  L → ·id
I5: L → id·
I6: S → L = ·R  R → ·L  L → ·* R  L → ·id
I7: L → * R·
I8: R → L·
I9: S → L = R·
```

10 states. FOLLOW(S) = { $ }; FOLLOW(L) = { =, $ } (= from S → L = R; $ via R → L and S → R); FOLLOW(R) = FOLLOW(L) ∪ FOLLOW(S) = { =, $ }. In I2, on `=`: shift 6 and reduce R → L: **SLR conflict**.

LR(1): I0's closure gives `[S → ·L = R, $]`, `[S → ·R, $]`, `[R → ·L, $]`, and `[L → ·* R, =/$]`, `[L → ·id, =/$]`. GOTO(I0, L) = `[S → L· = R, $]`, `[R → L·, $]`. The reduce happens only on `$`; the shift is on `=`. **No conflict.** FOLLOW was too coarse because it is true that an R can be followed by `=` somewhere (inside `* R = ...`), but never an R that is the whole left side of a statement, which is the only R this state can produce.

</details>
