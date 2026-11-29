# Chapter 4: Bottom-up parsing: the LR family

<!-- contents -->
- [4.1 Shift, reduce and handles](#41-shift-reduce-and-handles)
- [4.2 LR(0) items and the canonical automaton](#42-lr0-items-and-the-canonical-automaton)
- [4.3 LR(0) and SLR(1) tables](#43-lr0-and-slr1-tables)
- [4.4 Canonical LR(1)](#44-canonical-lr1)
- [4.5 LALR(1): merging look-alike states](#45-lalr1-merging-look-alike-states)
- [4.6 The power ladder](#46-the-power-ladder)
- [4.7 Operator precedence, YACC and error recovery](#47-operator-precedence-yacc-and-error-recovery)
- [4.8 Practice: the full LR workout](#48-practice-the-full-lr-workout)
- [4.9 Question bank](#49-question-bank)
<!-- /contents -->

## 4.1 Shift, reduce and handles

### The parser that guesses, and the one that waits

The predictive parser of chapter 3 had one awkward habit. Standing at E with the token `id` in front of it, it had to pick a production for E *before* it had read any of the tokens that E would cover. It made that choice with one token of lookahead and nothing else. That is why the grammar had to be bent to suit it: the left recursion in `E → E + T` had to go (§3.3), the trees came out leaning the wrong way, and any grammar where two productions start alike had to be factored first.

Bottom-up parsing turns the job around. It reads tokens first, keeps them on a stack, and only decides which production was used once the whole body of that production is sitting on top of the stack. By then it has seen everything the production covers, plus one more token of lookahead. It waits until it knows. That patience is why bottom-up parsers accept far more grammars, left recursion included, and why the parser generators you will meet in practice (YACC, Bison) build bottom-up parsers (Dragon Book 4.5).
<!-- checked: how=run date=2026-11-29 ref="bison 3.8.2 -v on scratch/ch04/bison/etf.y: the .output file lists LR states with shift/reduce/goto actions (LALR(1) by default)" h=3822495f -->

Back to the running line. The lexer of chapter 2 turned `position = initial + rate * 60` into seven tokens. This chapter zooms into the right-hand side, `initial + rate * 60`, and parses it with the book's expression grammar:

```text
E → E + T | T        T → T * F | F        F → ( E ) | id
```

The grammar has no production for numbers, so for now treat `60` as one more operand and write it `id`, as the Dragon Book does. The parser receives `id + id * id`, followed by the end marker `$`. (The `position =` part needs §3.1's statement production `S → id = E`; it comes back at the end of the walk.)

### The stack of plates

<!-- teaches: shift-reduce = shift-reduce parsing, shift, reduce, accept -->
Picture a stack of plates in a canteen, where you may only touch the top one. Every token is a plate. A **shift-reduce parser** owns such a stack and the rest of the input, and it has exactly four moves:

- **Shift**: take the next input token and put it on top of the stack.
- **Reduce**: the top few plates spell the body of some production `A → β`; take those plates off and put down one plate labelled A.
- **Accept**: the stack holds only the start symbol and the input is used up.
- **Error**: none of the above applies.

At the start the stack holds only `$`, a marker for the bottom, and the input ends with another `$`. The picture holds well, with one exception, which the next two sections deal with: a real LR parser writes a small number under every plate, so that it never has to read anything but the top one.

### Walk it: `initial + rate * 60`

Here is the whole parse. Do not worry yet about *how* the parser knows which move to make; for now, follow what each move does to the stack.

| Step | Stack | Input | Action |
|---|---|---|---|
| 1 | $ | id + id * id $ | shift |
| 2 | $ id | + id * id $ | reduce F → id |
| 3 | $ F | + id * id $ | reduce T → F |
| 4 | $ T | + id * id $ | reduce E → T |
| 5 | $ E | + id * id $ | shift |
| 6 | $ E + | id * id $ | shift |
| 7 | $ E + id | * id $ | reduce F → id |
| 8 | $ E + F | * id $ | reduce T → F |
| 9 | $ E + T | * id $ | shift |
| 10 | $ E + T * | id $ | shift |
| 11 | $ E + T * id | $ | reduce F → id |
| 12 | $ E + T * F | $ | reduce T → T * F |
| 13 | $ E + T | $ | reduce E → E + T |
| 14 | $ E | $ | accept |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_etf.py and lr.py trace: id + id * id, 14 rows, 5 shifts, 8 reductions, same moves as the SLR driver" h=a88a75d6 -->

Steps 1 to 4: `initial` arrives as `id` and climbs a ladder. It becomes an F, then a T, then an E. Why does it climb all the way to E right now? Because the next token is `+`, and the only production with a `+` in it is `E → E + T`, where the thing to the left of `+` must be a whole E. Before step 2 the stack holds a raw token; after step 4 it holds one finished operand of the addition.

Steps 5 to 8: the `+` and `rate` are shifted, and `rate` climbs to T. Now look at step 9 carefully, because it is the moment this whole chapter is about. The stack is `$ E + T`, and the next token is `*`. Two reductions look possible. The top three plates, `E + T`, spell the body of `E → E + T`. The top plate alone, `T`, spells the body of `E → T`. A careless parser would grab one of them. The right move is neither: `rate` must first be multiplied by `60`, so the parser shifts `*` and keeps the `T` waiting underneath.

Steps 10 to 13: `60` arrives, becomes F, and now `T * F` sits on top. That is reduced to a single T (the product `rate * 60`), and only then is `E + T` reduced to E (the sum). Step 14: one E and an empty input. Accept.

Count the moves, because exam questions do: **5 shifts**, one per token, and **8 reductions**, one per interior node of the parse tree (the nodes that are not tokens). A shift-reduce parse of a valid input always has exactly one shift per token and one reduction per interior node.

Now read the reductions from the last one back to the first, writing the sentential form after each:

```text
E ⇒ E + T ⇒ E + T * F ⇒ E + T * id ⇒ E + F * id ⇒ E + id * id
  ⇒ T + id * id ⇒ F + id * id ⇒ id + id * id
```

At every arrow the nonterminal replaced is the rightmost one. A bottom-up parser traces out a **rightmost derivation in reverse** (§3.1): it builds the parse tree from the leaves up, and the last production it uses is the first one the derivation used.

Here is the running line drawn as the tree that grows. Each interior node is one reduction, labelled with the order in which the walk above made it:

<!-- fsm: id=running-tree
title: Reductions, in the order made
dir: TB
kind: tree
ordering: out
shape: box
node e1: E  (8th)
node e2: E  (3rd)
node t1: T  (2nd)
node f1: F  (1st)
node i1: id\ninitial
node p: +
node t2: T  (7th)
node t3: T  (5th)
node f2: F  (4th)
node i2: id\nrate
node s: *
node f3: F  (6th)
node i3: id\n60
e1 -> e2
e1 -> p
e1 -> t2
e2 -> t1
t1 -> f1
f1 -> i1
t2 -> t3
t2 -> s
t2 -> f3
t3 -> f2
f2 -> i2
f3 -> i3
hot: t2
-->

![Tree, top to bottom. e1 holds E  (8th). e2 holds E  (3rd). t1 holds T  (2nd). f1 holds F  (1st). i1 holds id; initial. p holds +. t2 holds T  (7th). t3 holds T  (5th). f2 holds F  (4th). i2 holds id; rate. s holds *. f3 holds F  (6th). i3 holds id; 60. e1 goes to e2. e1 goes to p. e1 goes to t2. e2 goes to t1. t1 goes to f1. f1 goes to i1. t2 goes to t3. t2 goes to s. t2 goes to f3. t3 goes to f2. f2 goes to i2. f3 goes to i3. t2 is highlighted.](fig/04-bottom-up-parsing/running-tree.svg)

*Figure 4.1a: `initial + rate * 60` built from the leaves up. Each interior node is one reduction, numbered in the order of the walk above: 8 nodes, 8 reductions. The highlighted T (7th) is the product; its left child T (5th) waits on the stack while `*` and `60` arrive, and that wait is step 9. Read from 8th down to 1st, the nodes replay the rightmost derivation.*

### The whole statement

§3.1 added one production so that the whole line is a sentence: `S → id = E`, with S the start symbol. The tokens are now `id = id + id * id`. A table-driven run of the parser (§4.3 builds such tables) makes 7 shifts and 9 reductions. The first two shifts put `position` and `=` on the stack, and there they wait, untouched at the bottom, while the walk above runs exactly as before on top of them. When `$` arrives and the stack reads `id = E`, one last reduction, by `S → id = E`, makes the root. Two more tokens, two more shifts; one more interior node, one more reduction. The rest of this chapter keeps to `id + id * id`, because the expression is where every decision is made.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u1.py: S -> id = E plus E/T/F, SLR table (15 LR(0) states, no conflict), trace of id = id + id * id: 7 shifts, 9 reductions, last r1 S -> id = E" h=cd2ff7e8 -->

### Change one thing: `initial + rate + 60`

Replace the `*` with a second `+`. Steps 1 to 8 are identical, because the parser has not yet seen the changed token. At step 9 the stack is again `$ E + T`, but the next token is now `+`:

| Step | Stack | Input | Action |
|---|---|---|---|
| 9 | $ E + T | + id $ | reduce E → E + T |
| 10 | $ E | + id $ | shift |
| 11 | $ E + | id $ | shift |

This time the parser reduces at once. The first sum `initial + rate` is finished before the second `+` is touched, which is exactly left associativity: `(initial + rate) + 60`. The same stack, a different next token, a different move. Every decision a shift-reduce parser makes depends on just these two things: what is on the stack, and the one token it peeks at. The rest of this chapter builds tables that turn those two into the right move.

### Handles: the only safe thing to squash

<!-- teaches: handle = handle, viable prefix, handle pruning -->
The group of plates the parser should reduce has a name. A **handle** is a substring of the stack top that matches the body of a production *and* whose reduction is one step back along the rightmost derivation. Formally: if `S ⇒* αAw ⇒ αβw` by a rightmost derivation, then the body β at the position just after α, with its production `A → β`, is a handle of the sentential form `αβw`. Such a form, one that appears in some rightmost derivation, is a **right-sentential form** (§3.1 tells them from left-sentential forms). In the derivation above, the handle of `E + T * id` is the `id` (reduced by F → id); the handle of `E + T * F` is `T * F` (by T → T * F), not the lone `F`.

Here is the fact that makes the whole method work: **the handle is always the top group of plates, never buried**. Why? In a rightmost derivation, the nonterminal expanded at each step is the rightmost one, so everything to the right of the newly made body is terminals. Those terminals have not been read yet: they are still in the input. So the handle's right end is always the top plate, and touching only the top is enough. Parsing by finding and reducing handles one after another is called **handle pruning**. For the running line it is eight prunings, one per row:

| Right-sentential form | Handle | Reduce by |
|---|---|---|
| id + id * id | the first `id` | F → id |
| F + id * id | F | T → F |
| T + id * id | T | E → T |
| E + id * id | the second `id` | F → id |
| E + F * id | F | T → F |
| E + T * id | the third `id` | F → id |
| E + T * F | T * F | T → T * F |
| E + T | E + T | E → E + T |

Each row's form is the stack of the walk followed by the unread input, and each handle sits at the right end of the stack part. Read the last column upwards and you have the rightmost derivation again.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_etf.py trace of id + id * id: stack + input at each reduce gives these 8 forms and handles" h=4b8c9fb3 -->

A **viable prefix** is anything that can legally sit on the stack during a parse: a prefix of a right-sentential form that does not run past the right end of its handle. `E + T *` is viable (it appeared at step 10). `E *` is not: no right-sentential form starts with `E *`, because the grammar never lets a `*` follow a whole E.

### Make the mistake: reduce because it matches

Suppose a parser reduces whenever the top of the stack matches some body. Feed it `id * id`:

| Stack | Input | Action |
|---|---|---|
| $ | id * id $ | shift |
| $ id | * id $ | reduce F → id |
| $ F | * id $ | reduce T → F |
| $ T | * id $ | reduce E → T (matches, so reduce: the mistake) |
| $ E | * id $ | shift |
| $ E * | id $ | shift |
| $ E * id | $ | reduce F → id |
| $ E * F | $ | reduce T → F |
| $ E * T | $ | stuck |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/lr.py: E * T is not a viable prefix (no arrow from I1 on *); the greedy run stops at $ E * T" h=3b6493b6 -->

The stack `$ E * T` matches nothing useful. `E → T` would give `$ E * E`, which matches nothing either. There is no production with `*` after an E, so the parser reports a syntax error on a perfectly good input. The symptom of a premature reduction is always this one: a valid program rejected a few tokens later, far from where the real mistake happened. The parser cannot back up and try again; an LR parser never backtracks. Matching a body is necessary, not sufficient. The `T` at the fourth row was not a handle, because `$ E *` is not a viable prefix.

### The two conflicts

The whole difficulty of bottom-up parsing is choosing, at each step, between shifting and reducing, and choosing which production to reduce by. When the method you use to build the parser cannot make that choice from the stack and the next token, the table cell gets two entries, a **conflict**:

- **Shift/reduce conflict**: shifting and some reduction both look possible. Step 9 above was one, until we used the next token to decide.
- **Reduce/reduce conflict**: two different productions could be reduced. If a grammar had both `A → c` and `B → c`, a `c` on top could become either; a grammar later in this chapter does exactly this.

A grammar with a conflict in its table is "not LR(0)", "not SLR(1)" and so on, depending on which method built the table. The rest of the chapter builds four methods, each with more precise information for that decision: LR(0), SLR(1), canonical LR(1) and LALR(1) (§4.3 to §4.5).

The name LR(k) says how all of them work. **L**: the input is read left to right, once. **R**: the parser builds a rightmost derivation, in reverse. **(k)**: it may peek at k tokens of lookahead before deciding. In practice k is 1; LR(0) uses no lookahead to decide whether to reduce. Chapter 3's LL(1) reads the same way: left to right, a **l**eftmost derivation, one token.

### Why build parsers this way

The gain is generality. An LR parser can handle left recursion, needs no left factoring, and covers almost every construct of real programming languages. It also finds a syntax error as early as any left-to-right parser can: at the first token that cannot continue a valid prefix (Dragon Book 4.6.1). The cost is that its tables are far too big and fiddly to build by hand for a real language. Nobody writes an LR parser for C by hand; a generator builds the tables from the grammar. Exam questions use small grammars precisely so you can do it on paper.
<!-- checked: how=source date=2026-11-29 ref="Dragon Book 4.6.1: an LR parser can detect a syntactic error as soon as it is possible to do so on a left-to-right scan; 4.5: YACC/Bison build bottom-up parsers; Bison 3.8.2 builds LALR(1) by default" h=03e779e9 -->

> **GATE radar.** Two quick numericals come straight from this section. "How many reductions does a shift-reduce parser make on this input?": count the interior nodes of the parse tree. "What is the handle of this right-sentential form?": write the rightmost derivation, and the handle is the body made by its last step.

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
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_etf.py trace id + id: 10 rows, 3 shifts, 6 reductions; ( id + id ) * id: 7 shifts, 11 reductions" h=c6006745 -->

</details>

<!-- q: idea=handle type=explain wrong="any matching body is a handle" -->
2. In `$ E + T` with input `* id $`, the top `T` matches `E → T`, and `E + T` matches `E → E + T`. Why is neither a handle?

<details>
<summary>Answer</summary>

Because the next token is `*`, and `*` belongs to a term. The rightmost derivation being reversed must still build `T * F` first, so the correct move is to shift `*`. Reducing `E + T` to E would give `E * id`, which no rightmost derivation produces.

</details>

<!-- q: idea=handle type=apply wrong="the handle is the last symbol" -->
3. GATE style. What is the handle of the right-sentential form `E + T * F`, and of `T + id * id`?

<details>
<summary>Answer</summary>

`E + T * F`: the handle is `T * F`, reduced by T → T * F, giving `E + T`. The lone `F` matches T → F, but reducing it gives `E + T * T`, which is not a right-sentential form of this grammar. `T + id * id`: the handle is `T`, reduced by E → T, giving `E + id * id`. Check both against the derivation written out in the walk above: each appears there, one step after the result.

</details>

<!-- q: idea=shift-reduce type=apply -->
4. Without writing the whole trace, how many shifts and how many reductions does a shift-reduce parse of `( id + id ) * id` make?

<details>
<summary>Answer</summary>

Shifts: one per token, and there are 7 tokens: **7 shifts**. Reductions: one per interior node of the parse tree. The tree has F, T, E for the first `id` (3), F, T for the second (2), then E → E + T (1), F → ( E ) (1), T → F above it (1), F for the last `id` (1), T → T * F (1) and E → T at the root (1): **11 reductions**. A full trace has 7 + 11 = 18 moves before accept.

</details>

## 4.2 LR(0) items and the canonical automaton

### What did you know at step 9?

At step 9 of §4.1 the stack was `$ E + T` with `*` next, and you knew to shift. You knew because you know arithmetic: a `*` binds to the operand just before it. The parser knows no arithmetic. It needs a mechanical way to tell, from the stack alone, which productions it might be in the middle of and how far through each one it has got. If it knew "I am partway through `T → T * F`, and I have seen the `T`", shifting `*` would be obvious. That bookkeeping is the LR(0) item, and the machine that keeps it up to date is the LR(0) automaton (Dragon Book 4.6.2).

### Items: a production with a bookmark

<!-- teaches: lr0-item = LR(0) item, augmented grammar, kernel item -->
An **LR(0) item** is a production with a dot somewhere in its body. The dot is a bookmark in a recipe: "I have seen what is to the left of the dot; I hope to see what is to the right".

`T → T * F` gives four items:

```text
T → · T * F     nothing seen yet
T → T · * F     seen a T, expecting *
T → T * · F     seen T *, expecting F
T → T * F ·     seen everything: ready to reduce
```

A production with k body symbols has k + 1 items. `A → ε` has exactly one item, written `A → ·`, which is complete the moment it appears.

Before anything else, **augment** the grammar: add a new start symbol E' and one production `E' → E`. It gives the automaton a single place to start. More important, it gives the parser a way to know it is finished. E occurs inside a body, in `E → E + T`, so "I have just reduced something to E" does not mean "done": in `id + id` the first `id` becomes an E at step 4 with half the input still to come. E' occurs in no body, so the complete item `E' → E·` can only mean "the whole input was one E", and the parser accepts there, and only when the next token is `$`. Then number the productions, because table entries will refer to them by number:

```text
(0) E' → E
(1) E → E + T     (2) E → T
(3) T → T * F     (4) T → F
(5) F → ( E )     (6) F → id
```

Do both steps on paper every time, before drawing a single state. A table full of `r3` entries is useless if nobody can say which production 3 was.

### CLOSURE: being at the start of something

<!-- teaches: closure-goto = CLOSURE, GOTO, canonical LR(0) collection -->
Suppose the parser is at `E' → ·E`: it expects an E. But an E does not arrive as a token. It arrives as whatever an E's body starts with: maybe an E (for `E → E + T`), maybe a T (for `E → T`). And a T arrives as whatever T's body starts with, and so on down. So "expecting an E" really means being at the start of several productions at once. **CLOSURE(I)** writes all of them down: whenever an item in I has the dot just before a nonterminal B, add `B → ·γ` for every production of B, and repeat for the items just added.

Walk it for the start, CLOSURE({E' → ·E}), as a to-do list:

| Item taken from the list | Dot is before | Items it adds |
|---|---|---|
| E' → ·E | E | E → ·E + T, E → ·T |
| E → ·E + T | E | nothing new: E's items are already in |
| E → ·T | T | T → ·T * F, T → ·F |
| T → ·T * F | T | nothing new |
| T → ·F | F | F → ·( E ), F → ·id |
| F → ·( E ) | `(`, a terminal | nothing: terminals arrive as themselves |
| F → ·id | `id`, a terminal | nothing |

The list is empty, so the state is finished: 7 items.

```text
I0:  E' → ·E      E → ·E + T    E → ·T     T → ·T * F
     T → ·F       F → ·( E )    F → ·id
```

Read it as the parser's state of mind before it has read anything: "I may be starting any of these seven things; the next token decides which". If the next token is `id`, only `F → ·id` can use it.

The first item, the one we started from, is called a **kernel item**. The six that CLOSURE added (dot at the far left) are **nonkernel items**. In general the kernel items are the starting item `E' → ·E` and every item whose dot is not at the far left, so in every later state they are the items whose dot has moved. A state is completely decided by its kernel, because the rest is just its closure. For this grammar the difference is large: the 12 states built below hold 34 items in all, but only 16 of them are kernel items. That is why generators store kernels only, and why §4.5's fast LALR method works on kernels.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u1.py: E/T/F 12 LR(0) states, 16 kernel items, 34 items" h=3893c46b -->

### GOTO: where am I after seeing an X?

**GOTO(I, X)** answers: if the parser is in state I and an X goes on the stack (a token by a shift, or a nonterminal after a reduction), what is its new state of mind? Take every item in I with the dot just before X, move the dot past X, and take the CLOSURE of the result.

Two worked GOTOs from I0:

- **GOTO(I0, T).** Items in I0 with the dot before T: `E → ·T` and `T → ·T * F`. Move the dots: `E → T·` and `T → T· * F`. Closure adds nothing, because one dot is at the end and the other is before the terminal `*`. This state has 2 items and is new: call it I2.
- **GOTO(I0, `(`).** Only `F → ·( E )` has the dot before `(`. Moving it gives `F → (·E )`, and now the dot is before E, so CLOSURE pulls in E's items, then T's, then F's: the same six nonkernel items as I0. This state has 7 items: call it I4. Inside brackets you may start a whole new expression, so it makes sense that I4 looks like I0.

Starting from I0 and applying GOTO on every symbol after a dot, in every state, until no new state appears, gives the **canonical collection of LR(0) items**. Its sets are the states of a DFA, the **LR(0) automaton**, and GOTO is its transition function.

### Build it for the expression grammar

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

Eleven more GOTOs lead back to states already in the list; the picture shows them all.

<!-- fsm: id=lr0-etf
title: LR(0) automaton of E/T/F (kernel items)
dir: TB
shape: box
start: I0
accept: I1
node I0: I0\nE' → ·E
node I5: I5\nF → id·
node I4: I4\nF → (·E )
node I3: I3\nT → F·
node I2: I2\nE → T·\nT → T· * F
node I1: I1\nE' → E·\nE → E· + T
node I6: I6\nE → E + ·T
node I7: I7\nT → T * ·F
node I8: I8\nF → ( E·)\nE → E· + T
node I9: I9\nE → E + T·\nT → T· * F
node I10: I10\nT → T * F·
node I11: I11\nF → ( E )·
I0 -> I1: E
I0 -> I2: T
I0 -> I3: F
I0 -> I4: (
I0 -> I5: id
I1 -> I6: +
I2 -> I7: *
I4 -> I8: E
I4 -> I2: T
I4 -> I3: F
I4 -> I4: (
I4 -> I5: id
I6 -> I9: T
I6 -> I3: F
I6 -> I4: (
I6 -> I5: id
I7 -> I10: F
I7 -> I4: (
I7 -> I5: id
I8 -> I6: +
I8 -> I11: )
I9 -> I7: *
hot: I2 I9
-->

![State diagram, top to bottom. Start state I0; E' → ·E. Accepting: I1; E' → E·; E → E· + T. I0 holds I0; E' → ·E. I1 holds I1; E' → E·; E → E· + T. I5 holds I5; F → id·. I4 holds I4; F → (·E ). I3 holds I3; T → F·. I2 holds I2; E → T·; T → T· * F. I6 holds I6; E → E + ·T. I7 holds I7; T → T * ·F. I8 holds I8; F → ( E·); E → E· + T. I9 holds I9; E → E + T·; T → T· * F. I10 holds I10; T → T * F·. I11 holds I11; F → ( E )·. I0 goes to I1 on E. I0 goes to I2 on T. I0 goes to I3 on F. I0 goes to I4 on (. I0 goes to I5 on id. I1 goes to I6 on +. I2 goes to I7 on *. I4 goes to I8 on E. I4 goes to I2 on T. I4 goes to I3 on F. I4 goes to itself on (. I4 goes to I5 on id. I6 goes to I9 on T. I6 goes to I3 on F. I6 goes to I4 on (. I6 goes to I5 on id. I7 goes to I10 on F. I7 goes to I4 on (. I7 goes to I5 on id. I8 goes to I6 on +. I8 goes to I11 on ). I9 goes to I7 on *. I2 I9 are highlighted.](fig/04-bottom-up-parsing/lr0-etf.svg)

*Figure 4.2a: The 12 states and 22 arrows of Dragon Book Fig. 4.31, each state shown by its kernel (its closure adds the rest). The two highlighted states hold a complete item next to a shift on `*`: the two places §4.3 will find a conflict. Follow E, +, T from I0 to reach I9, the state at step 9 of §4.1.*

**12 states, I0 to I11**. The whole automaton also fits in one grid. A row is a state, a column is the symbol just pushed, and a cell is the next state (blank: no move):

| State | E | T | F | ( | id | + | * | ) |
|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 2 | 3 | 4 | 5 | | | |
| 1 | | | | | | 6 | | |
| 2 | | | | | | | 7 | |
| 3 | | | | | | | | |
| 4 | 8 | 2 | 3 | 4 | 5 | | | |
| 5 | | | | | | | | |
| 6 | | 9 | 3 | 4 | 5 | | | |
| 7 | | | 10 | 4 | 5 | | | |
| 8 | | | | | | 6 | | 11 |
| 9 | | | | | | | 7 | |
| 10 | | | | | | | | |
| 11 | | | | | | | | |

There are 22 arrows in all: 13 on terminals and 9 on nonterminals. Keep this grid; §4.3 turns it into the parsing table almost unchanged.

<!-- checked: how=run date=2026-11-29 ref="throwaway script grammar.py -v on E/T/F: 12 LR(0) states, same items and 22 GOTO arrows; slr_trace on id + id * id, id + * id, id ), id * id + id, ( id + id ) * id, ( id )" h=ea58a443 -->

### Run the automaton over the stack

Now go back to step 9 of §4.1. The stack held `E + T`. Start in state 0 and follow the symbols on the stack, bottom to top:

```text
I0 --E--> I1 --+--> I6 --T--> I9
```

I9 holds two items: `E → E + T·` and `T → T· * F`. Read them as the parser's state of mind. The first says "a whole `E + T` may be on top: I could reduce it". The second says "or I am inside `T * F`, with the T seen, and a `*` would continue it". The automaton found, mechanically, exactly the two choices you weighed by hand. Which one wins depends on the next token, and that is the job of §4.3.

Try another stack, `T * id`, as it stood after the `60` was shifted in `rate * 60` alone:

```text
I0 --T--> I2 --*--> I7 --id--> I5
```

I5 holds only `F → id·`: one complete item and nothing else. There is no choice to make. Reduce by F → id.

And try the illegal stack `E *` from the mistake in §4.1: I0 goes to I1 on E, and the grid has no arrow from I1 on `*`. The automaton falls off. That is what "not a viable prefix" looks like: the automaton accepts exactly the viable prefixes and nothing else. That it can do so at all is a theorem, called in the Dragon Book a central theorem of LR parsing (Dragon Book 4.6.5): the set of items valid for a viable prefix is exactly the state the LR(0) automaton reaches on it. A finite machine is enough, however deep the stack grows.
<!-- checked: how=source date=2026-11-29 ref="Dragon Book 4.6.5 (Viable Prefixes): the set of valid items for viable prefix γ is the set of items reached from the initial state along the path labeled γ in the LR(0) automaton; 'a central theorem of LR-parsing theory'" h=a88623b6 -->

### Why a finite machine is enough

The stack can grow without limit, so it is surprising that a machine with a fixed number of states can tell whether it holds a viable prefix. Chapter 2 gives the reason, once the items are seen as states of an NFA. Take the small grammar `S → C C`, `C → c C | d` (§4.4 uses it again). Its augmented form has 10 items. Make each item a state, and draw two kinds of arrow:

- **Moving the dot** over a symbol X is an X-arrow: `S → ·C C` goes to `S → C·C` on C.
- **A dot before a nonterminal** B gets an ε-arrow to every `B → ·γ`: "I expect a C, so I may be starting `C → ·c C` or `C → ·d`". That ε-step is exactly one step of CLOSURE.

Every state is accepting. A path from `S' → ·S` spells a string of grammar symbols, and the paths are exactly the ways a parser can be partway through productions nested inside each other. So the strings this NFA accepts are exactly the viable prefixes.

<!-- fsm: id=item-nfa
title: Items of S → C C, C → c C | d as an NFA
dir: TB
shape: box
start: a0
node a0: S' → ·S
node a1: S' → S·
node s0: S → ·C C
node s1: S → C·C
node s2: S → C C·
node c0: C → ·c C
node c1: C → c·C
node c2: C → c C·
node d0: C → ·d
node d1: C → d·
a0 -> a1: S
a0 ..> s0: ε
s0 -> s1: C
s1 -> s2: C
s0 ..> c0: ε
s0 ..> d0: ε
s1 ..> c0: ε
s1 ..> d0: ε
c0 -> c1: c
c1 -> c2: C
c1 ..> c0: ε
c1 ..> d0: ε
d0 -> d1: d
-->

![State diagram, top to bottom. Start state S' → ·S. a0 holds S' → ·S. a1 holds S' → S·. s0 holds S → ·C C. s1 holds S → C·C. s2 holds S → C C·. c0 holds C → ·c C. c1 holds C → c·C. c2 holds C → c C·. d0 holds C → ·d. d1 holds C → d·. a0 goes to a1 on S. a0 goes to s0 on ε. s0 goes to s1 on C. s1 goes to s2 on C. s0 goes to c0 on ε. s0 goes to d0 on ε. s1 goes to c0 on ε. s1 goes to d0 on ε. c0 goes to c1 on c. c1 goes to c2 on C. c1 goes to c0 on ε. c1 goes to d0 on ε. d0 goes to d1 on d.](fig/04-bottom-up-parsing/item-nfa.svg)

*Figure 4.2b: Every item is a state; a solid arrow moves the dot over one symbol, and a dashed ε-arrow is one CLOSURE step ("dot before C, so start a C"). Every state accepts, so the NFA accepts exactly the viable prefixes. The subset construction of §2.5 turns these 10 states into the 7 LR(0) states of this grammar: the ε-closure of `S → C·C` is I2 = {S → C·C, C → ·c C, C → ·d}.*

Now apply the subset construction of §2.5 to this NFA. The ε-closure of the start state is {S' → ·S, S → ·C C, C → ·c C, C → ·d}: that is CLOSURE({S' → ·S}), the LR(0) state I0. A DFA move on X from a set, followed by its ε-closure, is GOTO(I, X). So the DFA that the subset construction builds *is* the LR(0) automaton, state for state. A program ran it on this grammar: 10 NFA states, 7 DFA states, and the 7 sets equal the 7 LR(0) states. Viable prefixes form a regular language, because an NFA accepts them; CLOSURE and GOTO are the subset construction in disguise. That is the "so what" of the theorem: the parser can keep the whole history of its stack in one state number.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_extra.py: CC item NFA 10 states, 6 symbol edges, 7 ε-edges; subset DFA 7 states == LR(0) sets: True" h=9007dcf1 -->

### A number under every plate

Running the automaton from the bottom of the stack after every single move would be slow: the stack can hold hundreds of plates. So the parser does something smarter. When it pushes a symbol, it also writes, under that plate, the state the automaton was in after it. To know the current state, it reads the number under the top plate. After a reduction it pops some plates, reads the number under the plate now on top, and takes one GOTO step from there on the new nonterminal.

This is where the plates picture stops being true. A plain stack of plates says nothing about the plates below the top one. An LR parser's stack is plates with a state number under each, and that number sums up everything below it. In fact the symbols themselves are not needed at all: a real LR parser keeps only the state numbers. We keep the symbols beside them for us humans.

### Make the mistakes: a missing closure and a duplicate state

**Forgetting the closure.** Suppose you compute GOTO(I1, +) by moving the dot and stop there: the state holds only `E → E + ·T`. Feed the parser `id + id`. After `E +` it is in this state, the next token is `id`, and no item in the state has the dot before `id`. The parser reports a syntax error on the second operand of a perfectly good sum. The closure is what tells the state that a T may begin with an F, and an F with `id`. The real I6 has 5 items: the kernel `E → E + ·T` and the four T and F items its closure adds.

**Making a state twice.** Compute GOTO(I4, T): the items `E → ·T` and `T → ·T * F` move their dots, giving `E → T·` and `T → T· * F`. If you call this I12, you now have 13 states, and every later count is wrong, which is exactly what a GATE question will punish. Compare the kernels before naming a state: this kernel is the same as I2's, so GOTO(I4, T) = I2. Since a state is decided by its kernel, two states with equal kernels are the same state.

**Counting in a hurry.** Before you answer "how many states", list each state with its kernel, then count the list (the book's counting habit). The expression grammar has 12, numbered 0 to 11; a count of 11 usually means I0 was forgotten.

### Why items, and what they cost

Without items, a bottom-up parser needs hand-made rules about when to reduce, like the operator-precedence relations of §4.7, and those work only for narrow kinds of grammar. Items turned "is this a handle?" into a question a finite automaton answers, built from the grammar by two mechanical operations. That is what made parser generators possible. The cost is size: the number of states grows with the grammar, and you cannot see at a glance whether a grammar will give a clean automaton. You have to build it, which is why exam grammars stay small.

> **GATE radar.** Count questions come in three forms: "how many items in CLOSURE of X", "how many items in GOTO(I0, X)", and "how many states in the LR(0) automaton". All three are answered by the to-do list method above, written out, then counted.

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

<!-- q: idea=closure-goto type=apply -->
3. GATE style. For the augmented grammar `S' → S`, `S → L = R | R`, `L → * R | id`, `R → L`, how many items are in I0 = CLOSURE({S' → ·S}), and how many in GOTO(I0, `*`)?

<details>
<summary>Answer</summary>

I0: start with `S' → ·S`. Dot before S: add `S → ·L = R`, `S → ·R`. Dot before L: add `L → ·* R`, `L → ·id`. Dot before R: add `R → ·L` (L's items are already in). **6 items.**

GOTO(I0, `*`): only `L → ·* R` has the dot before `*`. Move it: `L → *·R`. Dot before R: add `R → ·L`; dot before L: add `L → ·* R`, `L → ·id`. **4 items.** (This grammar comes back in §4.3.)

</details>

<!-- q: idea=lr0-item type=predict wrong="any string of grammar symbols can be on the stack" -->
4. Run the automaton of the grid above. Is `E + (` a viable prefix? Is `T +`?

<details>
<summary>Answer</summary>

`E + (`: I0 goes to I1 on E, I1 to I6 on `+`, I6 to I4 on `(`. The automaton stays on its arrows: **viable**. It happens in `id + ( id )`.

`T +`: I0 goes to I2 on T, and I2 has no arrow on `+`. **Not viable.** A T followed by `+` must first be reduced to E (step 4 of §4.1), so `T +` can never sit on the stack.

</details>

<!-- q: idea=closure-goto type=predict wrong="the item NFA needs as many DFA states as it has items" -->
5. The item NFA of Figure 4.2b has 10 states. How many states does the subset construction give, and which state is the ε-closure of {C → c·C}?

<details>
<summary>Answer</summary>

**7**, exactly the LR(0) collection of `S → C C`, `C → c C | d`. A DFA state is a *set* of items, and these 10 items fall into 7 sets: for instance `C → ·c C` and `C → ·d` never stand alone, they always come in with the item whose dot is before C. The ε-closure of {C → c·C} follows its two ε-arrows: {C → c·C, C → ·c C, C → ·d}. That is GOTO(I0, c), the state the parser is in after shifting a `c` (I3 in §4.4's numbering). If you expected 10, you counted items, not item sets.

</details>

## 4.3 LR(0) and SLR(1) tables

### From a picture to a lookup

The automaton of §4.2 tells the parser its state of mind, but a state of mind is not yet an instruction. I9 said "maybe reduce `E + T`, maybe shift `*`" and left the choice open. What the parser needs is a table it can look up in one step: given the state under the top plate and the next token, do *this*. This section builds that table twice. The first way, LR(0), refuses to look at the next token and fails on our grammar. The second, SLR(1), adds one look at the next token and succeeds.

<!-- teaches: lr0-table = LR(0) parsing table, ACTION, GOTO table -->
An LR parsing table has two parts. **ACTION[state, terminal]** says shift (and to which state), reduce (by which production), accept, or error. **GOTO[state, nonterminal]** says which state to enter after a reduction has put a nonterminal on the stack. The GOTO part is copied straight from the nonterminal columns of the automaton's grid. All the thinking is in ACTION.

### The LR(0) rules, filled in by hand

LR(0) fills ACTION like this, with productions numbered as in §4.2:

1. If GOTO(Iᵢ, a) = Iⱼ for a terminal a: ACTION[i, a] = shift j (written `sj`).
2. If `A → β·` is in Iᵢ (any complete item except the augmented one): ACTION[i, a] = reduce by A → β (written `rk`, k the production's number) for **every** terminal a, and for `$`.
3. If `E' → E·` is in Iᵢ: ACTION[i, $] = accept.
4. If GOTO(Iᵢ, A) = Iⱼ for a nonterminal A: GOTO[i, A] = j.

Rule 2 is the one to watch. It writes the reduce without asking what the next token is; of the four methods in this chapter, LR(0) is the only one whose reduce ignores the lookahead. The other three differ from it, and from each other, only in which columns get the reduce.

Fill three rows by hand and watch what happens.

**Row 0.** I0 has no complete item. Its terminal arrows are `(` to I4 and `id` to I5, so ACTION[0, (] = s4 and ACTION[0, id] = s5. Every other ACTION cell in row 0 stays blank: blank means error. GOTO[0, E] = 1, GOTO[0, T] = 2, GOTO[0, F] = 3.

**Row 5.** I5 is just `F → id·`, complete, production 6. Rule 2 writes r6 in every column: `id`, `+`, `*`, `(`, `)`, `$`. There is no arrow out of I5, so nothing else competes. Fine.

**Row 2.** I2 holds `E → T·` (complete, production 2) and `T → T· * F` (an arrow on `*` to I7). Rule 2 writes r2 in every column. Rule 1 writes s7 in the `*` column. That cell now holds two instructions:

| State | id | + | * | ( | ) | $ |
|---|---|---|---|---|---|---|
| 2 | r2 | r2 | s7 / r2 | r2 | r2 | r2 |
| 9 | r1 | r1 | s7 / r1 | r1 | r1 | r1 |

<!-- teaches: sr-conflict = LR(0) grammar, shift/reduce conflict in a table -->
That is a **shift/reduce conflict**, the step-9 dilemma of §4.1 turned into a table cell. Row 9 (I9: `E → E + T·` and `T → T· * F`) has the same problem. Two conflicting cells, so the expression grammar is **not LR(0)**.

A grammar is **LR(0)** when its LR(0) table has no conflicting cell. Put in terms of the states: every state that holds a complete item holds nothing else, neither a second complete item nor a dot before a terminal. (The state with `E' → E·` is the one exception: accept lives only under `$`.) That is very strict. Any grammar where one construct can be the start of a longer one, like a T that may or may not continue with `* F`, fails it.

### SLR(1): reduce only if the next token can follow

<!-- teaches: slr-table = SLR(1) parsing table -->
LR(0)'s rule 2 reduces whatever comes next, without looking. That is plainly too eager. If the parser reduces `T` to E, the very next thing on the stack after that E will be the next token. So reducing is only sensible if that token can follow an E somewhere. **SLR** (Simple LR) changes rule 2 and nothing else:

2'. If `A → β·` is in Iᵢ: ACTION[i, a] = reduce by A → β **only for a in FOLLOW(A)**.

§3.4 computed the FOLLOW set of each nonterminal for the left-recursion-free version of this grammar. The rules are the same here, and the sets differ a little, so compute them afresh (`$` into FOLLOW of the start symbol first):

- FOLLOW(E): `$` (start symbol), `+` (from `E → E + T`), `)` (from `F → ( E )`). FOLLOW(E) = { +, ), $ }.
- FOLLOW(T): `*` (from `T → T * F`); and T ends the bodies of `E → E + T` and `E → T`, so all of FOLLOW(E). FOLLOW(T) = { +, *, ), $ }.
- FOLLOW(F): F ends the bodies of `T → T * F` and `T → F`, so FOLLOW(F) = FOLLOW(T) = { +, *, ), $ }.

Fill row 2 again. `E → T·` reduces only under FOLLOW(E): `+`, `)` and `$`. The `*` column gets only s7, because `*` is not in FOLLOW(E): no E is ever followed by `*`. The cells under `id` and `(` stay blank: an `id` straight after a finished term is an error, and now the table says so at once. Row 9 works the same way: r1 under `+`, `)`, `$`, and s7 alone under `*`. **No conflict anywhere**, so the grammar is **SLR(1)**. The full SLR table (Dragon Book Fig. 4.37):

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script grammar.py: SLR table of E/T/F entry by entry, no conflict; 13 shifts, 22 reduces, 1 accept; LR(0) conflicts only in states 2 and 9 on *; pointer grammar 10 LR(0) states, SLR conflict (2, =)" h=0cf48301 -->

### Running the table on `initial + rate * 60`

<!-- teaches: lr-driver = configuration -->
The program that uses the table is the same for every LR method; only the table changes. It has four parts: the input with the end marker, a stack of states, the two tables, and the driver loop that reads them.

<!-- fig: id=lr-model
title: The LR parser (Dragon Book Fig. 4.35)
box inp: input still unread\n`* id $`
box stk: stack, top right\n`0 1 6 9`
box drv: LR parsing program
store act: ACTION[s, a]
store got: GOTO[s, A]
box out: output: reductions
inp -> drv: next token a
stk -> drv: top state s
drv ..> stk: push, pop
drv -> act: shift? reduce? accept?
drv -> got: after a reduce
drv -> out
hot: drv
-->
![Flow chart, top to bottom. input still unread * id $ leads to LR parsing program (next token a). LR parsing program leads to stack, top right 0 1 6 9 by a dashed arrow (push, pop). LR parsing program leads to ACTION\[s, a\] (shift? reduce? accept?). LR parsing program leads to GOTO\[s, A\] (after a reduce). LR parsing program leads to output: reductions. stack, top right 0 1 6 9 leads back to LR parsing program (top state s). LR parsing program is highlighted.](fig/04-bottom-up-parsing/lr-model.svg)

*Figure 4.3a: The same driver for every LR method; only the two tables change. Shown at row 9 of the trace below: top state 9, next token `*`, and ACTION[9, *] = s7. GOTO is consulted only right after a reduce.*

Everything the parser knows at one moment is its **configuration**: the stack and the rest of the input, written as a pair (s₀ s₁ … sₘ, aᵢ aᵢ₊₁ … aₙ $), with sₘ on top. Each state sⱼ above s₀ was entered on one grammar symbol Xⱼ (the symbol on its plate), and X₁ … Xₘ aᵢ … aₙ is a right-sentential form: the stack holds a viable prefix, and the input holds the rest. The driver's whole loop (Dragon Book Algorithm 4.44), as you would write it in an exam:

<!-- code: id=lr-driver mode=fragment -->
```text
push s0; a = first token
loop:
    s = state on top of the stack
    if ACTION[s, a] = shift t:       push t; a = next token
    else if ACTION[s, a] = reduce A → β:
        pop |β| states; t = state now on top
        push GOTO[t, A]; output A → β
    else if ACTION[s, a] = accept:   stop: the input is a sentence
    else:                            call the error routine
```

<!-- fig: id=lr-move
title: One move of the LR driver
dir: right
diamond look: ACTION[s, a]
box sh: shift j:\npush j, advance
box rd: reduce A → β:\npop |β|, push GOTO[t, A]
round ok: accept
round err: error
look -> sh: sj
look -> rd: rk
look -> ok: acc
look -> err: blank
-->
![Flow chart, left to right. ACTION\[s, a\] sj: shift j: push j, advance. ACTION\[s, a\] rk: reduce A → β: pop |β|, push GOTO\[t, A\]. ACTION\[s, a\] acc: accept. ACTION\[s, a\] blank: error.](fig/04-bottom-up-parsing/lr-move.svg)

*Figure 4.3b: Each move asks one cell. A shift reads a token; a reduce reads none, and t is the state the pop uncovers. A blank cell is where error recovery (§4.7) takes over.*

The tables have a fixed shape. ACTION has one row per state and one column per terminal plus `$`; GOTO has one row per state and one column per nonterminal (E' is left out, since nothing ever reduces to it). For the expression grammar that is 12 × 6 for ACTION and 12 × 3 for GOTO. Here is the running line, `id + id * id`, the same parse as §4.1, now with the states that make each choice:

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | id + id * id $ | s5 |
| 0 5 | id | + id * id $ | r6: F → id |
| 0 3 | F | + id * id $ | r4: T → F |
| 0 2 | T | + id * id $ | r2: E → T |
| 0 1 | E | + id * id $ | s6 |
| 0 1 6 | E + | id * id $ | s5 |
| 0 1 6 5 | E + id | * id $ | r6: F → id |
| 0 1 6 3 | E + F | * id $ | r4: T → F |
| 0 1 6 9 | E + T | * id $ | s7 |
| 0 1 6 9 7 | E + T * | id $ | s5 |
| 0 1 6 9 7 5 | E + T * id | $ | r6: F → id |
| 0 1 6 9 7 10 | E + T * F | $ | r3: T → T * F |
| 0 1 6 9 | E + T | $ | r1: E → E + T |
| 0 1 | E | $ | accept |

Row 4 is the first decision that matters. State 2 with `+` next: ACTION[2, +] = r2, reduce T to E, because `+` is in FOLLOW(E). Row 9 is the famous one. The stack is `E + T`, the top state is 9, the next token is `*`, and ACTION[9, *] = s7: shift. That is step 9 of §4.1 decided by a table lookup instead of by your knowledge of arithmetic.

Now slow down on one reduction, row 12, because this is where students lose marks. Before it, the stack is `0 1 6 9 7 10` and the action is r3, `T → T * F`. The body has 3 symbols, so pop 3 states: 10, 7 and 9 go, and the stack is `0 1 6`. The state now on top is 6. Look up GOTO[6, T] = 9 and push it: `0 1 6 9`. In symbols, `E + T * F` became `E + T`. Row 13 does the same with r1, `E → E + T`: pop 3 states (9, 6, 1), state 0 is on top, GOTO[0, E] = 1, push: `0 1`. In both cases the state that decides where to go is the one *uncovered by the pop*, not the one you were in before.

<!-- fig: id=reduce-step
title: One reduce, r3 = T → T * F, in three pictures
kind: memory
frame before: 1. before: ACTION[10, $] = r3
row stack: 0 1:E 6:+ 9:T 7:* 10:F | hot=3-5
frame popped: 2. pop |T * F| = 3 states
row popped: 0 1:E 6:+ | hot=2
frame after: 3. push T and GOTO[6, T] = 9
row pushed: 0 1:E 6:+ 9:T | hot=3
-->
![Memory. 1. before: ACTION\[10, $\] = r3. It holds stack. stack holds 0, 1:E, 6:+, 9:T, 7:* and 10:F. stack\[3\] is highlighted. stack\[4\] is highlighted. stack\[5\] is highlighted. 2. pop |T * F| = 3 states. It holds popped. popped holds 0, 1:E and 6:+. popped\[2\] is highlighted. 3. push T and GOTO\[6, T\] = 9. It holds pushed. pushed holds 0, 1:E, 6:+ and 9:T. pushed\[3\] is highlighted.](fig/04-bottom-up-parsing/reduce-step.svg)

*Figure 4.3c: The stack of plates with a number under each plate, shown as state:symbol. A reduce pops one plate per body symbol, then the state uncovered (6) and the new nonterminal (T) choose the plate pushed (9). The state before the pop, 10, plays no part.*
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_etf.py SLR trace id + id * id: 14 rows as shown; r3 pops 10 7 9, GOTO[6,T]=9; r1 pops 9 6 1, GOTO[0,E]=1" h=b20b1e80 -->

### Change one thing: a typo, `initial + * 60`

Suppose the programmer typed `initial + * 60`. The tokens are `id + * id`:

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | id + * id $ | s5 |
| 0 5 | id | + * id $ | r6: F → id |
| 0 3 | F | + * id $ | r4: T → F |
| 0 2 | T | + * id $ | r2: E → T |
| 0 1 | E | + * id $ | s6 |
| 0 1 6 | E + | * id $ | error: ACTION[6, *] is blank |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_etf.py trace id + * id: error at ACTION[6, *] after 1 shift of +" h=ccc706ca -->

State 6 means "I have seen `E +` and expect a term". A term begins with `id` or `(`, and row 6 has entries only in those two columns. The `*` is never shifted; the parser stops with the bad token still in the input, which is exactly where a compiler would say "syntax error before `*`". An LR parser never shifts a token that cannot continue a valid prefix.

### Make the mistake: GOTO from the wrong state

Two slips at the reduce step cause most wrong traces. Both can be watched in row 12 above.

**Popping symbols instead of states, or the wrong number.** Pop only one state for `T → T * F` (perhaps because "a reduce pops the top"): the stack becomes `0 1 6 9 7`, the top state is 7, and you look up GOTO[7, T]. Row 7 of the GOTO part has an entry only under F. The cell is blank: your trace reports a syntax error on a valid input. Pop |β| states: 3 for E → E + T and T → T * F, 1 for F → id, and 0 for an ε-production, which pushes without popping anything (Check yourself 5 below runs one).

**Taking GOTO from the state before the pop.** Pop correctly to `0 1 6`, but look up GOTO[10, T] because 10 was "the current state": blank again. The new state always comes from the state that the pop uncovers.

When a hand trace hits a blank GOTO cell, the input is not wrong: your trace is. An LR parser finds errors only in the ACTION part; it never meets a blank GOTO cell after a correct reduction (Dragon Book 4.8.3).

### Counting the table

GATE likes questions about the table itself, and they are pure counting, so count from a list, never in your head:

- Shift entries: one per arrow on a terminal in the automaton: **13**.
- Reduce entries: for each complete item, one per terminal in FOLLOW of its head. Rows 2 and 9 have 3 each (FOLLOW(E)); rows 3, 5, 10 and 11 have 4 each (FOLLOW(T) or FOLLOW(F)). 3 + 3 + 4 + 4 + 4 + 4 = **22**.
- Accept: **1**, in row 1 under `$`.
- The ACTION part has 12 rows × 6 columns = 72 cells, so 72 − 13 − 22 − 1 = **36** are blank (error entries). The GOTO part has **9** filled cells, one per arrow on a nonterminal.

In the LR(0) table every complete item fills all 6 columns instead, which is how its rows 2 and 9 got their double entries.

### When SLR is not enough

Here is a grammar for assignments through pointers, as in C's `*p = x` (Dragon Book Example 4.48). L is a location you can assign to, R is a value:

```text
(0) S' → S
(1) S → L = R     (2) S → R
(3) L → * R       (4) L → id
(5) R → L
```

It is not ambiguous: every sentence has one tree. Its LR(0) automaton has 10 states, numbered as in the Dragon Book's Fig. 4.39:

<!-- fsm: id=ptr-lr0
title: LR(0) automaton of S → L = R | R, L → * R | id, R → L
dir: TB
shape: box
start: I0
accept: I1
node I0: I0\nS' → ·S\nS → ·L = R\nS → ·R\nL → ·* R\nL → ·id\nR → ·L
node I1: I1\nS' → S·
node I2: I2\nS → L· = R\nR → L·
node I3: I3\nS → R·
node I4: I4\nL → *·R\nR → ·L\nL → ·* R\nL → ·id
node I5: I5\nL → id·
node I6: I6\nS → L = ·R\nR → ·L\nL → ·* R\nL → ·id
node I7: I7\nL → * R·
node I8: I8\nR → L·
node I9: I9\nS → L = R·
I0 -> I1: S
I0 -> I2: L
I0 -> I3: R
I0 -> I4: *
I0 -> I5: id
I2 -> I6: =
I4 -> I7: R
I4 -> I8: L
I4 -> I4: *
I4 -> I5: id
I6 -> I9: R
I6 -> I8: L
I6 -> I4: *
I6 -> I5: id
hot: I2
-->

![State diagram, top to bottom. Start state I0; S' → ·S; S → ·L = R; S → ·R; L → ·* R; L → ·id; R → ·L. Accepting: I1; S' → S·. I0 holds I0; S' → ·S; S → ·L = R; S → ·R; L → ·* R; L → ·id; R → ·L. I1 holds I1; S' → S·. I2 holds I2; S → L· = R; R → L·. I3 holds I3; S → R·. I4 holds I4; L → *·R; R → ·L; L → ·* R; L → ·id. I5 holds I5; L → id·. I6 holds I6; S → L = ·R; R → ·L; L → ·* R; L → ·id. I7 holds I7; L → * R·. I8 holds I8; R → L·. I9 holds I9; S → L = R·. I0 goes to I1 on S. I0 goes to I2 on L. I0 goes to I3 on R. I0 goes to I4 on *. I0 goes to I5 on id. I2 goes to I6 on =. I4 goes to I7 on R. I4 goes to I8 on L. I4 goes to itself on *. I4 goes to I5 on id. I6 goes to I9 on R. I6 goes to I8 on L. I6 goes to I4 on *. I6 goes to I5 on id. I2 is highlighted.](fig/04-bottom-up-parsing/ptr-lr0.svg)

*Figure 4.3d: The 10 states of Dragon Book Fig. 4.39, every item shown. Only I2 holds a complete item beside a shift: the shift on = and the reduce by R → L. I2 is reached only from I0, at the start of a statement, which is why the next section can do better than FOLLOW(R).*

Every state but one is harmless. The trouble is in I2: a shift on `=` (for `S → L = R`) and a complete item (for `R → L`). SLR reduces `R → L` on FOLLOW(R), so compute it, `$` first:

- FOLLOW(S) = { $ }.
- `S → L = R`: `=` follows L, so `=` ∈ FOLLOW(L). R ends the body, so FOLLOW(S) ⊆ FOLLOW(R).
- `S → R`: FOLLOW(S) ⊆ FOLLOW(R) again.
- `L → * R`: R ends the body, so FOLLOW(L) ⊆ FOLLOW(R), and that brings `=` into FOLLOW(R).
- `R → L`: FOLLOW(R) ⊆ FOLLOW(L).

FOLLOW(L) = FOLLOW(R) = { =, $ }. So ACTION[2, =] gets s6 and r5: an **SLR shift/reduce conflict**, in a grammar that is not ambiguous.

Is an R ever followed by `=`? Yes: in `* id = id`, the R inside `* R` (the location `*id`) stands just before the `=`. FOLLOW is right to include it. But look at how the parser got into I2: it read an L at the very start of the statement. If it reduced that L to R now, that R could only be the body of `S → R`, the whole statement, and nothing follows a whole statement but `$`. FOLLOW says what can follow R *anywhere in any sentence*; the parser needs to know what can follow R *here*. That difference is the whole reason for the next section.

> **GATE trap.** "The grammar is unambiguous, so it is SLR(1)" is false, and this grammar is the standard counterexample. Unambiguous is necessary for every LR class, never sufficient.

### Why SLR is built like this, and what it costs

SLR is the cheapest possible fix: the same automaton as LR(0), plus FOLLOW sets you already know how to compute from chapter 3. The tables are small, because the number of states is the LR(0) count. The price is that FOLLOW is one set per nonterminal, for the whole grammar. Any state that could reduce A gets all of FOLLOW(A), even the tokens that can only follow A in some other context. When one of those tokens is also shifted in that state, SLR reports a conflict that a more careful method would not have.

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

<!-- q: idea=slr-table type=apply -->
3. Trace `id * id + id` with the SLR table. In which state is the parser when it first sees `+`, and what does it do there? How many moves before accept?

<details>
<summary>Answer</summary>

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

The first `+` meets state 5, which reduces F → id; then state 10 reduces the whole product, and state 2 reduces T to E, all with `+` still waiting. Only state 1 shifts it. 13 moves (5 shifts, 8 reductions), then accept. Compare state 2 here, which shifts `*` (row 4) and reduces on `+` (row 8): one state, two tokens, two moves.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_etf.py trace id * id + id: 14 rows, 5 shifts, 8 reductions" h=a5046c0d -->

</details>

<!-- q: idea=slr-table type=apply wrong="SLR reduces under every terminal" -->
4. GATE style. A grammar's LR(0) automaton has a state I₇ = { A → a·, B → a· b }, with FOLLOW(A) = { b, $ } and FOLLOW(B) = { c }. Write row 7 of the LR(0) table and of the SLR table (columns a, b, c, $; the shift on b goes to state 9). Which tables have a conflict?

<details>
<summary>Answer</summary>

LR(0): reduce `A → a` in every column, plus s9 under b. Row 7: a: r, b: **s9 / r**, c: r, $: r. A shift/reduce conflict in column b.

SLR: reduce only under FOLLOW(A) = { b, $ }. Row 7: b: **s9 / r**, $: r, the others blank. Still a conflict, because b is in FOLLOW(A). FOLLOW(B) is irrelevant: `B → a· b` is not complete, so it only shifts. Both tables have the conflict; the grammar is neither LR(0) nor SLR(1).

</details>

<!-- q: idea=slr-table type=decide unseen="S → a S b | ε" wrong="a complete item S → · always conflicts" -->
5. Take `S → a S b | ε`, numbered (0) S' → S, (1) S → a S b, (2) S → ε. Its I0 is {S' → ·S, S → ·a S b, S → ·}. Is the grammar LR(0)? What does the SLR table write in ACTION[0, a], ACTION[0, b] and ACTION[0, $]? Then parse `a b`.

<details>
<summary>Answer</summary>

`S → ·` is complete the moment it appears (an ε-body has only this one item). I0 also shifts `a`. LR(0) writes the reduce under every column, so ACTION[0, a] gets s2 and r2: **not LR(0)**. The same clash sits in I2 = GOTO(I0, a), which again holds `S → ·`. SLR writes r2 only under FOLLOW(S) = { b, $ }: ACTION[0, a] = **s2**, ACTION[0, b] = **r2**, ACTION[0, $] = **r2** (the empty input is a sentence). No conflict: SLR(1), 5 states.

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | a b $ | s2 |
| 0 2 | a | b $ | r2: S → ε |
| 0 2 3 | a S | b $ | s4 |
| 0 2 3 4 | a S b | $ | r1: S → a S b |
| 0 1 | S | $ | accept |

Row 2 is the ε-reduce: pop |ε| = 0 states, so state 2 stays on top, and GOTO[2, S] = 3 is pushed. An S appears on the stack without any token being used. If you thought a complete `S → ·` always conflicts, look at the columns: it only clashes where its reduce shares a column with a shift.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u1.py: S -> a S b | eps: 5 LR(0) states, LR(0) s/r at (0,a) and (2,a), SLR no conflict, FOLLOW(S) = {b, $}; trace a b: 2 shifts, 2 reductions" h=a0b15287 -->

</details>

## 4.4 Canonical LR(1)

### "Anywhere" against "right here"

§4.3 ended with the parser in I2 of the pointer grammar, holding an L it had read at the very start of a statement, with `=` next. SLR asked "can `=` follow R *anywhere*?", got "yes", and wrote a reduce that clashed with the shift. The question it should have asked is "can `=` follow *this* R, the one I would make right here?". The answer is no. Canonical LR, also called CLR or LR(1), is the method that asks that question (Dragon Book 4.7). It pays for the answer with more states.

### Items that remember what must come next

<!-- teaches: lr1-item = LR(1) item, lookahead -->
Give every item a sticky note with one terminal on it. An **LR(1) item** is a pair `[A → α·β, a]`: "I am inside `A → αβ` at the dot, and when this A is finished, the next token must be a". The terminal a is the item's **lookahead**. While the dot is in the middle of the body, the lookahead just rides along. It is used at exactly one moment: when the dot reaches the end. Then the parser reduces by `A → α` only if the next token is a.

So the sticky note is a private, local FOLLOW set: not "what can follow A in some sentence", but "what can follow the A that this item is building". Several items with the same production and dot but different lookaheads are written together: `[C → ·d, c/d]` is short for two items, `[C → ·d, c]` and `[C → ·d, d]`.

### CLOSURE with lookaheads

The rules are those of §4.2 with one change, in CLOSURE. For an item `[A → α·Bβ, a]` and each production `B → γ`, add

```text
[B → ·γ, b]    for every terminal b in FIRST(βa)
```

Read it as a question: once the B is finished, what comes next? Whatever begins β, the rest of A's body after B. If β can vanish (or is empty), then whatever comes after A, which is the item's own lookahead a. FIRST(βa) says both things at once, using the FIRST set of §3.4. GOTO does not change: move the dot past X in every item that has it before X, *keep each item's lookahead*, and take the closure. A lookahead is never changed by moving the dot; it is only created when CLOSURE adds a new item.

The start state is CLOSURE({[S' → ·S, $]}): the whole input must be followed by the end marker.

### Build it: S → C C, C → c C | d

The Dragon Book's own example is small enough to do in full and big enough to show everything. The language is two groups of `c`s, each ended by a `d`: `dd`, `cdd`, `cdcd`, `ccdd`, and so on. Augment and number first:

```text
(0) S' → S     (1) S → C C     (2) C → c C     (3) C → d
```

**I0**, as a to-do list. Each row takes one item, finds β and a, and computes the lookahead of what it adds:

| Item | Dot before | β (rest after it) | a | FIRST(βa) | Adds |
|---|---|---|---|---|---|
| [S' → ·S, $] | S | nothing | $ | { $ } | [S → ·C C, $] |
| [S → ·C C, $] | C | C | $ | FIRST(C $) = { c, d } | [C → ·c C, c/d], [C → ·d, c/d] |
| [C → ·c C, c/d] | `c`, a terminal | | | | nothing |
| [C → ·d, c/d] | `d`, a terminal | | | | nothing |

The second row is the one to understand. The parser is about to read the *first* C of `S → C C`. When that C is done, the next thing is the second C, which starts with `c` or `d`. So the first C's productions get lookahead c/d. The `$` on the parent item is irrelevant here, because the second C cannot vanish.

**I2 = GOTO(I0, C).** Only `[S → ·C C, $]` has the dot before C. Moving it gives `[S → C·C, $]`. Now the dot is before the *second* C, with nothing after it: β is empty, a is `$`, FIRST($) = { $ }. So the closure adds `[C → ·c C, $]` and `[C → ·d, $]`. The same two productions as in I0, with a different sticky note: a C that ends the input can only be followed by `$`.

**I3 = GOTO(I0, c)** moves the dot in `[C → ·c C, c/d]`, keeping the lookahead: `[C → c·C, c/d]`. The dot is before C, nothing after it, a is c or d: the closure adds `[C → ·c C, c/d]` and `[C → ·d, c/d]`.

**I6 = GOTO(I2, c)** does the same from I2's `[C → ·c C, $]`, so everything in it carries `$`.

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

<!-- fsm: id=cc-lr1
title: Canonical LR(1) automaton of S → C C, C → c C | d
dir: LR
shape: box
start: I0
accept: I1
node I0: I0\n[S' → ·S, $]\n[S → ·C C, $]\n[C → ·c C, c/d]\n[C → ·d, c/d]
node I1: I1\n[S' → S·, $]
node I2: I2\n[S → C·C, $]\n[C → ·c C, $]\n[C → ·d, $]
node I3: I3\n[C → c·C, c/d]\n[C → ·c C, c/d]\n[C → ·d, c/d]
node I4: I4\n[C → d·, c/d]
node I5: I5\n[S → C C·, $]
node I6: I6\n[C → c·C, $]\n[C → ·c C, $]\n[C → ·d, $]
node I7: I7\n[C → d·, $]
node I8: I8\n[C → c C·, c/d]
node I9: I9\n[C → c C·, $]
I0 -> I1: S
I0 -> I2: C
I0 -> I3: c
I0 -> I4: d
I2 -> I5: C
I2 -> I6: c
I2 -> I7: d
I3 -> I8: C
I3 -> I3: c
I3 -> I4: d
I6 -> I9: C
I6 -> I6: c
I6 -> I7: d
hot: I3 I6
-->

![State diagram, left to right. Start state I0; (S' → ·S, $); (S → ·C C, $); (C → ·c C, c/d); (C → ·d, c/d). Accepting: I1; (S' → S·, $). I0 holds I0; (S' → ·S, $); (S → ·C C, $); (C → ·c C, c/d); (C → ·d, c/d). I1 holds I1; (S' → S·, $). I2 holds I2; (S → C·C, $); (C → ·c C, $); (C → ·d, $). I3 holds I3; (C → c·C, c/d); (C → ·c C, c/d); (C → ·d, c/d). I4 holds I4; (C → d·, c/d). I5 holds I5; (S → C C·, $). I6 holds I6; (C → c·C, $); (C → ·c C, $); (C → ·d, $). I7 holds I7; (C → d·, $). I8 holds I8; (C → c C·, c/d). I9 holds I9; (C → c C·, $). I0 goes to I1 on S. I0 goes to I2 on C. I0 goes to I3 on c. I0 goes to I4 on d. I2 goes to I5 on C. I2 goes to I6 on c. I2 goes to I7 on d. I3 goes to I8 on C. I3 goes to itself on c. I3 goes to I4 on d. I6 goes to I9 on C. I6 goes to itself on c. I6 goes to I7 on d. I3 I6 are highlighted.](fig/04-bottom-up-parsing/cc-lr1.svg)

*Figure 4.4a: The 10 states of Dragon Book Fig. 4.41. The branch through I3, I4 and I8 is "inside the first C", where c or d must follow; the branch through I6, I7 and I9 is "inside the second C", where only $ may follow. The highlighted pair has the same items and different sticky notes; so do I4/I7 and I8/I9.*

**10 states** (Dragon Book Fig. 4.41). The LR(0) automaton of the same grammar has 7 (Task 1 of §4.8 builds it, with other letters). Where do the 3 extra come from? Look at I3 and I6: the same items, different lookaheads. I3 is "inside a C that is the *first* C", so c or d must follow it; I6 is "inside the *second* C", so only `$` can follow. LR(0) has one state for both, because without sticky notes they look identical. LR(1) keeps them apart. The same happens to I4 and I7 (`C → d·`) and to I8 and I9 (`C → c C·`). Three pairs, three extra states.

<!-- teaches: clr-table = canonical LR(1) table -->
### The canonical LR(1) table

The rules, written out in full for an exam answer (Dragon Book Algorithm 4.56), with the productions numbered:

1. If `[A → α·aβ, b]` is in Iᵢ, a is a terminal and GOTO(Iᵢ, a) = Iⱼ: ACTION[i, a] = shift j. (The lookahead b plays no part in a shift.)
2. If `[A → α·, a]` is in Iᵢ and A is not S': ACTION[i, a] = reduce A → α, **only under its own lookahead a**.
3. If `[S' → S·, $]` is in Iᵢ: ACTION[i, $] = accept.
4. If GOTO(Iᵢ, A) = Iⱼ for a nonterminal A: GOTO[i, A] = j.
5. Every cell left empty is an error. If any cell gets two entries, the grammar is not LR(1).

Only rule 2 differs from SLR's. Row 4 holds `[C → d·, c/d]`, so r3 goes under `c` and `d`. Row 7 holds `[C → d·, $]`, so r3 goes under `$` only.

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch4rev/lr1show.py: CC grammar 10 LR(1) states and table entry by entry; traces c d d, c c d, d c; pointer grammar 14 LR(1) states, GOTO(I0,*) 8 items; nullable S → A B gives [A → ·a, b/$]" h=ed607431 -->

### Run it: `c d d`, then a bad input

The driver is the one from §4.3. Parse `c d d` (the first C is `c d`, the second is `d`):

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | c d d $ | s3 |
| 0 3 | c | d d $ | s4 |
| 0 3 4 | c d | d $ | r3: C → d |
| 0 3 8 | c C | d $ | r2: C → c C |
| 0 2 | C | d $ | s7 |
| 0 2 7 | C d | $ | r3: C → d |
| 0 2 5 | C C | $ | r1: S → C C |
| 0 1 | S | $ | accept |

The two `d`s land in different states. The first lands in state 4, where its sticky note says "a c or d must come next", and one does. The second lands in state 7, where it says "only the end may come next", and it does.

Now change one thing: drop the last `d`, giving `c c d`. That is only one C, so it is not a sentence.

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | c c d $ | s3 |
| 0 3 | c | c d $ | s3 |
| 0 3 3 | c c | d $ | s4 |
| 0 3 3 4 | c c d | $ | error: ACTION[4, $] is blank |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/lr.py CLR trace of c d d (8 rows, accept) and c c d (error at ACTION[4, $], 0 reductions)" h=70abf65e -->

The parser stops on the very first move where the input goes wrong, with no reduction at all. State 4 knows that this `d` ends a *first* C, which must be followed by a second C, and `$` is not one. Once the next token cannot continue the input, a canonical LR parser announces the error without making even one more reduction (Dragon Book 4.8.3). Keep this input: §4.5 runs it through a cheaper table that is not so quick.
<!-- checked: how=source date=2026-11-29 ref="Dragon Book 4.8.3: canonical LR never makes a single reduction before announcing an error; confirmed by run, scratch/ch04/lr.py c c d: 0 reductions" h=1af5b346 -->

### Change the grammar: the pointer grammar of §4.3

Now the case that broke SLR. Build I0 of `S → L = R | R`, `L → * R | id`, `R → L` with lookaheads:

| Item | Dot before | β | a | FIRST(βa) | Adds |
|---|---|---|---|---|---|
| [S' → ·S, $] | S | nothing | $ | { $ } | [S → ·L = R, $], [S → ·R, $] |
| [S → ·L = R, $] | L | `= R` | $ | { = } | [L → ·* R, =], [L → ·id, =] |
| [S → ·R, $] | R | nothing | $ | { $ } | [R → ·L, $] |
| [R → ·L, $] | L | nothing | $ | { $ } | [L → ·* R, $], [L → ·id, $] |

So I0 holds `[S' → ·S, $]`, `[S → ·L = R, $]`, `[S → ·R, $]`, `[L → ·* R, =/$]`, `[L → ·id, =/$]`, `[R → ·L, $]`. The L items got `=` from one parent and `$` from another; both notes are kept.

GOTO(I0, L) moves the dot in the two items with the dot before L:

```text
I2:  [S → L· = R, $]     [R → L·, $]
```

The reduce by `R → L` now happens only under `$`. The shift on `=` is alone in its column. **No conflict.** The sticky note on `[R → ·L, $]` came from `[S → ·R, $]`: this R is a whole statement, so only the end may follow it, exactly the argument made in words at the end of §4.3, now done by the closure rule. The full LR(1) collection for this grammar has **14 states** against LR(0)'s 10, and no conflict anywhere.

### Make the mistake: forgetting that β can vanish

Take a grammar with a nullable symbol:

```text
(0) S' → S     (1) S → A B     (2) A → a     (3) B → b     (4) B → ε
```

Build I0. From `[S → ·A B, $]`, the dot is before A and β is B. The correct lookahead is FIRST(B $). B can be `b` or can vanish, so FIRST(B $) = { b, $ }, and I0 gets `[A → ·a, b/$]`.

The usual slip is to compute FIRST(B) = { b } and stop, giving `[A → ·a, b]`. Watch the symptom on the input `a`, a perfectly good sentence (A is `a`, B is empty). The parser shifts `a` into the state `[A → a·, b]`, the next token is `$`, and the reduce is written only under `b`. Blank cell: a syntax error on a valid one-token program. The cure is the rule exactly as stated: FIRST of β *followed by a*. When β can vanish, the parent's lookahead shines through.

The opposite slip appears in the CC grammar: giving `[C → ·c C]` the lookahead `$` in I0 because "the parent item had `$`". The parent was `[S → ·C C, $]`, and what follows the first C is the second C, which cannot vanish. The lookahead is FIRST(C $) = { c, d }; the `$` never gets through.

### Why carry lookaheads, and what they cost

Canonical LR(1) is the most powerful method in this chapter: every grammar that SLR or LALR can handle, it can handle, and more. A grammar whose canonical LR(1) table has no conflict is an **LR(1) grammar**. The price is size. Splitting states by lookahead multiplies them: the CC grammar went from 7 to 10, the pointer grammar from 10 to 14, and the book's expression grammar from 12 LR(0) states to 22 LR(1) states. For a language the size of C, SLR and LALR tables typically have several hundred states, while the canonical LR table would have several thousand (Dragon Book 4.7.4). That is why real parser generators do not build canonical LR tables by default, and why the next section exists.
<!-- checked: how=source date=2026-11-29 ref="Dragon Book 4.7.4: SLR and LALR tables for C have several hundred states, canonical LR several thousand; E/T/F 22 LR(1) states by scratch/ch04/c_etf.py (Bison canonical-lr: 23 = 22 + its $end state)" h=98f53dd9 -->

> **GATE radar.** Questions on LR(1) items are mostly about one closure step: "what is the lookahead of this item in I0?" Write β and a, compute FIRST(βa), and check whether β can vanish. Questions about CLR as a whole are usually state counts compared with LALR.

**Check yourself**

<!-- q: idea=lr1-item type=apply wrong="lookahead copied from parent" -->
1. In I2, why do `C → ·c C` and `C → ·d` have lookahead `$` and not `c/d`?

<details>
<summary>Answer</summary>

They come from `[S → C·C, $]`. The dot is before the second C, and nothing follows it in the body (β is empty), so the lookahead is FIRST(ε $) = { $ }. In I0 they came from the dot before the *first* C, followed by another C, giving FIRST(C $) = { c, d }.

</details>

<!-- q: idea=lr1-item type=apply -->
2. GATE style. For the pointer grammar, compute GOTO(I0, `*`) with lookaheads. How many LR(1) items does it hold, counting `[A → α·β, x/y]` as two items?

<details>
<summary>Answer</summary>

The kernel comes from `[L → ·* R, =/$]` in I0: moving the dot keeps the lookahead, `[L → *·R, =/$]`. The dot is before R with nothing after it, so the lookahead passes straight through: `[R → ·L, =/$]`. Again nothing after L: `[L → ·* R, =/$]`, `[L → ·id, =/$]`. Four productions-with-dots, each with two lookaheads: **8 items**. (Written grouped, 4 lines.) GATE questions sometimes count each lookahead separately and sometimes not; read the question, and by the strict definition an LR(1) item has exactly one lookahead.

</details>

<!-- q: idea=lr1-item type=apply wrong="lookahead copied from parent" -->
3. For `S → a S b | ε` (§4.3, Check yourself 5), compute GOTO(I0, a) with lookaheads. I0 is {[S' → ·S, $], [S → ·a S b, $], [S → ·, $]}.

<details>
<summary>Answer</summary>

Move the dot in `[S → ·a S b, $]`, keeping its note: `[S → a·S b, $]`. The dot is now before S, and what follows S in the body is `b`, so the closure items get FIRST(b $) = { b }: `[S → ·a S b, b]` and `[S → ·, b]`. Three items. The tempting slip is to copy the parent's `$` onto the new items; but the S being started here is the *inner* one, and the inner S is always followed by its `b`. That is also why the LR(1) collection has 8 states against LR(0)'s 5: the states after `a`, after `a S` and after `a S b` each come once with `$` (outermost) and once with `b` (nested).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u1.py: S -> a S b | eps LR(1) GOTO(I0,a) = [S -> a.S b, $], [S -> .a S b, b], [S -> ., b]; 8 LR(1) states, 5 LR(0)" h=e91a1acf -->

</details>

<!-- q: idea=clr-table type=predict wrong="LR(1) splits only the states that conflict" -->
4. The expression grammar has 12 LR(0) states and 22 LR(1) states, and none of its states conflicts in the SLR table. So why are there 10 extra states? Which cores are not split?

<details>
<summary>Answer</summary>

I0 and I1 come once each; every other core comes exactly twice: 2 + 10 × 2 = 22. The two copies are "outside any brackets", where the lookaheads include `$`, and "inside brackets", where `$` never appears and `)` does. An `id` read at the top level may be followed by `$`; the same `id` inside `( … )` may be followed by `)` but never by `$`. LR(1) keeps the two contexts apart whether or not that matters to the table, which is why the count roughly doubles. Splitting follows contexts, not conflicts.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py and upd/u3.py: E/T/F LR(1) per core {0:1, 1:1, others 2}; 22 states; first copies contain $, second copies {+, *, )} only" h=c7f0d1ba -->

</details>

<!-- q: idea=clr-table type=predict -->
3. Using the CLR table of the CC grammar, trace `d c`. Where is the error found, and how many reductions happen first?

<details>
<summary>Answer</summary>

`0` s4 → `0 4`; next token `c` is in the lookahead of `[C → d·, c/d]`, so r3: `0 2`. State 2 shifts `c`: `0 2 6`. Now `$`: state 6 holds `[C → c·C, $]` and its closure, all expecting a C to start, and ACTION[6, $] is blank. **Error in state 6 on `$`**, after **1 reduction**. That reduction was correct: `d` really was a complete first C. CLR never reduces wrongly; it only reduces what the input so far proves.

</details>

## 4.5 LALR(1): merging look-alike states

### Ten states where seven would almost do

Canonical LR won the argument of §4.4 and lost the budget. The CC grammar needed 10 states where LR(0) needed 7; a language like C would need thousands where SLR needs hundreds. And look at what the extra states bought. I3 and I6 contain exactly the same items, the same productions with the same dots; only the sticky notes differ. So do I4 and I7, and I8 and I9. Most of the time the difference between such twins changes nothing in the table except *where* a reduce is written. What if we glued each pair of twins together and kept all their sticky notes? That is LALR(1), the method YACC and Bison use (Dragon Book 4.7.4).

### Merge by core

<!-- teaches: lalr = LALR(1), core -->
The **core** of an LR(1) state is its set of items with the lookaheads rubbed out: the LR(0) items underneath. **LALR(1)** (LookAhead LR) merges every group of LR(1) states that have the same core into one state, whose items carry the union of the group's lookaheads.

Walk it for the CC grammar. First list each LR(1) state with its core, then group equal cores:

| LR(1) state | Core | Group |
|---|---|---|
| I0 | S' → ·S, S → ·C C, C → ·c C, C → ·d | alone |
| I1 | S' → S· | alone |
| I2 | S → C·C, C → ·c C, C → ·d | alone |
| I3, I6 | C → c·C, C → ·c C, C → ·d | merge: I36 |
| I4, I7 | C → d· | merge: I47 |
| I5 | S → C C· | alone |
| I8, I9 | C → c C· | merge: I89 |

The merged states, with their lookaheads united:

```text
I36: [C → c·C, c/d/$]   [C → ·c C, c/d/$]   [C → ·d, c/d/$]
I47: [C → d·, c/d/$]
I89: [C → c C·, c/d/$]
```

What about the arrows? GOTO(I3, C) was I8 and GOTO(I6, C) was I9. Those two land in the same merged state, I89, so GOTO(I36, C) = I89 with no argument. This always works: GOTO depends only on the core, so twins always go to twins.

<!-- fsm: id=cc-lalr
title: The same after merging twins: LALR(1), 7 states
dir: LR
shape: box
start: I0
accept: I1
node I0: I0\n[S' → ·S, $]\n[S → ·C C, $]\n[C → ·c C, c/d]\n[C → ·d, c/d]
node I1: I1\n[S' → S·, $]
node I2: I2\n[S → C·C, $]\n[C → ·c C, $]\n[C → ·d, $]
node I36: I36\n[C → c·C, c/d/$]\n[C → ·c C, c/d/$]\n[C → ·d, c/d/$]
node I47: I47\n[C → d·, c/d/$]
node I5: I5\n[S → C C·, $]
node I89: I89\n[C → c C·, c/d/$]
I0 -> I1: S
I0 -> I2: C
I0 -> I36: c
I0 -> I47: d
I2 -> I5: C
I2 -> I36: c
I2 -> I47: d
I36 -> I89: C
I36 -> I36: c
I36 -> I47: d
hot: I36
-->

![State diagram, left to right. Start state I0; (S' → ·S, $); (S → ·C C, $); (C → ·c C, c/d); (C → ·d, c/d). Accepting: I1; (S' → S·, $). I0 holds I0; (S' → ·S, $); (S → ·C C, $); (C → ·c C, c/d); (C → ·d, c/d). I1 holds I1; (S' → S·, $). I2 holds I2; (S → C·C, $); (C → ·c C, $); (C → ·d, $). I36 holds I36; (C → c·C, c/d/$); (C → ·c C, c/d/$); (C → ·d, c/d/$). I47 holds I47; (C → d·, c/d/$). I5 holds I5; (S → C C·, $). I89 holds I89; (C → c C·, c/d/$). I0 goes to I1 on S. I0 goes to I2 on C. I0 goes to I36 on c. I0 goes to I47 on d. I2 goes to I5 on C. I2 goes to I36 on c. I2 goes to I47 on d. I36 goes to I89 on C. I36 goes to itself on c. I36 goes to I47 on d. I36 is highlighted.](fig/04-bottom-up-parsing/cc-lalr.svg)

*Figure 4.5a: Figure 4.4a with each pair of twins glued together and their notes united: 10 states become 7, the LR(0) count. Both branches now run through I36; the price is that I47 no longer knows which C it ends, which is why the bad input c c d is caught three reductions later.*

10 states become **7**, the same number as the LR(0) automaton. That is a general rule: **LALR always has exactly as many states as LR(0) and SLR**, because the cores of the LR(1) states are precisely the LR(0) states, and merging leaves one state per core. Only the lookaheads distinguish an LALR table from an SLR table.

| State | c | d | $ | S | C |
|---|---|---|---|---|---|
| 0 | s36 | s47 | | 1 | 2 |
| 1 | | | acc | | |
| 2 | s36 | s47 | | | 5 |
| 36 | s36 | s47 | | | 89 |
| 47 | r3 | r3 | r3 | | |
| 5 | | | r1 | | |
| 89 | r2 | r2 | r2 | | |

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch4rev/lalrshow.py: CC merges 3/6, 4/7, 8/9 to 7 states; LALR trace of c c d: 3 reductions, error in state 2 on $; pointer grammar merges four pairs, 10 states, no conflict" h=13a19bbe -->

Compare it with the SLR table of the same grammar. FOLLOW(C) = { c, d, $ }, so SLR writes r3 in row 47 and r2 in row 89 under all three columns too. For this grammar the LALR and SLR tables are identical. That is not always so, and the difference is the subject of the next walk but one.

### What merging cost: the error comes later

Run the bad input `c c d` from §4.4 through the LALR table:

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | c c d $ | s36 |
| 0 36 | c | c d $ | s36 |
| 0 36 36 | c c | d $ | s47 |
| 0 36 36 47 | c c d | $ | r3: C → d |
| 0 36 36 89 | c c C | $ | r2: C → c C |
| 0 36 89 | c C | $ | r2: C → c C |
| 0 2 | C | $ | error: ACTION[2, $] is blank |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/lr.py LALR trace of c c d: 3 reductions, error at ACTION[2, $]" h=cd947143 -->

CLR stopped in state 4 with no reduction. LALR's state 47 has lost the knowledge that this `d` ended a *first* C: its merged note says "c, d or $ may follow", so it reduces on `$`. Two more reductions follow before state 2, which really does need a second C, finds `$` and gives up. Three reductions wasted, but notice what did *not* happen: the parser never shifted a wrong token. The error is still reported at the same token, the `$`. **An LALR (or SLR) parser may make extra reductions before detecting an error, but it never shifts an erroneous token** (Dragon Book 4.8.3). For a compiler that is a small price: the error message points at the same place.
<!-- checked: how=source date=2026-11-29 ref="Dragon Book 4.8.3: LALR and SLR may do several reductions before announcing an error, but never shift an erroneous input symbol; runs: c c d (CLR 0, LALR 3 reductions) and G_f a d b b (CLR 1, LALR 3, same token), scratch/ch04/c_bank2.py" h=7d21bcfe -->

### Where LALR beats SLR: the pointer grammar again

Merge the 14 LR(1) states of the pointer grammar by core. Four pairs of twins appear: the two states after `*` (cores `L → *·R` and its closure), the two after `id` (`L → id·`), the two holding only `R → L·`, and the two holding `L → * R·`. 14 − 4 = **10 states**, the LR(0) count, as promised.

Now look for the state that caused SLR's conflict, the one with core `S → L· = R`, `R → L·`. It has no twin: it is reached only from I0, at the very start of a statement. So nothing is merged into it, and its item keeps the precise note `[R → L·, $]`. The reduce stays under `$`, the shift stays under `=`, and **the LALR table has no conflict**. The pointer grammar is LALR(1) but not SLR(1).

The twin states that *do* merge, the two with `R → L·`, unite their notes into `[R → L·, =/$]`. That is harmless: those states have no shift on `=`, so a wider note just means a reduce in one more column.

This is the general reason LALR is stronger than SLR. An LALR lookahead set is always a subset of FOLLOW: it contains what can follow A in the states with this core, while FOLLOW contains what can follow A anywhere. Smaller sets, fewer clashes.

### What merging can break

<!-- teaches: merge-conflict = reduce/reduce conflict from merging -->
Gluing twins together can create conflicts that the LR(1) table did not have. But only one kind:

- **Merging cannot create a shift/reduce conflict.** Suppose a merged state shifts a and also reduces on a. The shift is there because some item has the dot before a, and that item is part of the core, so *every* twin has it, including the twin whose note carried the reduce on a. That twin already had both moves on a: the conflict was in the LR(1) table before merging.
- **Merging can create a reduce/reduce conflict.** Two twins may reduce by different productions under different lookaheads. Each twin is fine alone; glued together, both lookaheads sit on both items.

The standard example (Dragon Book Example 4.58) has exactly four sentences, `acd`, `ace`, `bcd` and `bce`:

```text
S → a A d | b B d | a B e | b A e        A → c        B → c
```

The `c` is an A or a B depending on what came before it *and* what comes after it. After `a c`, the LR(1) state is `{ [A → c·, d], [B → c·, e] }`: reduce to A on d, to B on e, no conflict. After `b c` it is `{ [A → c·, e], [B → c·, d] }`: the other way round, still no conflict. The canonical LR(1) collection has 14 states and no conflict, so the grammar is LR(1).

<!-- checked: how=run date=2026-11-29 ref="throwaway script grammar.py on Example 4.58: 14 LR(1) states no conflict, 13 LALR states, r/r on d and e" h=13a1586f -->

The two states have the same core, `{ A → c·, B → c· }`. LALR merges them:

```text
[A → c·, d/e]     [B → c·, d/e]
```

On `d`, reduce to A or to B? On `e`, the same question. **Two reduce/reduce conflicts**, and 13 LALR states. The grammar is LR(1) but not LALR(1).

<!-- fsm: id=merge-rr
title: Example 4.58: two clean twins, one merged clash
dir: LR
shape: box
node J2: after a\n[S → a·A d, $]\n[S → a·B e, $]\n[A → ·c, d]\n[B → ·c, e]
node J6: after a c\n[A → c·, d]\n[B → c·, e]
node J3: after b\n[S → b·B d, $]\n[S → b·A e, $]\n[A → ·c, e]\n[B → ·c, d]
node J9: after b c\n[A → c·, e]\n[B → c·, d]
node M: merged (LALR)\n[A → c·, d/e]\n[B → c·, d/e]
J2 -> J6: c
J3 -> J9: c
J6 ..> M: merge
J9 ..> M: merge
hot: M
-->

![State diagram, left to right. J2 holds after a; (S → a·A d, $); (S → a·B e, $); (A → ·c, d); (B → ·c, e). J6 holds after a c; (A → c·, d); (B → c·, e). J3 holds after b; (S → b·B d, $); (S → b·A e, $); (A → ·c, e); (B → ·c, d). J9 holds after b c; (A → c·, e); (B → c·, d). M holds merged (LALR); (A → c·, d/e); (B → c·, d/e). J2 goes to J6 on c. J3 goes to J9 on c. J6 goes to M on merge. J9 goes to M on merge. M is highlighted.](fig/04-bottom-up-parsing/merge-rr.svg)

*Figure 4.5b: After a c, reduce to A on d and to B on e; after b c, the other way round. Each state is conflict-free. They share the core {A → c·, B → c·}, so LALR glues them, and now d and e each ask for two reductions: two reduce/reduce conflicts, created by the merge and by nothing else.*

You can watch a real LALR generator meet this. Bison builds LALR tables unless told otherwise; given this grammar it printed (Bison 3.8.2):

```text
rr.y: warning: 2 reduce/reduce conflicts [-Wconflicts-rr]
rr.y: note: rerun with option '-Wcounterexamples' to generate conflict counterexamples
rr.y:5.5-7: warning: rule useless in parser due to conflicts [-Wother]
    5 | b : 'c' ;
      |     ^~~
```

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch4rev/rr.y and rrrun.y: Bison 3.8.2 output; acd, bce accepted, ace, bcd rejected; canonical-lr: no warning, all four accepted" h=734dcbbf -->

The second warning shows what Bison did about it: it settled each conflict in favour of the rule written first (§4.7 explains that default), so `B → c` can never be reduced, and the sentences `bcd` and `ace` are rejected. Adding the line `%define lr.type canonical-lr` to the grammar file asks Bison for a canonical LR(1) table instead, and the same grammar then went through with no warning at all.

### Make the mistakes

**Merging by lookahead instead of core.** Someone notices that I4 `[C → d·, c/d]` and I8 `[C → c C·, c/d]` have the same lookaheads and merges them. The result is a state that reduces by two different productions under the same tokens: an invented reduce/reduce conflict in a grammar that has none. Merge only states whose items, *dots and all*, are the same once the notes are rubbed out.

**"LALR has fewer states than SLR."** The same number, always (above); fewer than CLR, or equal when no two LR(1) states share a core.

**"LALR can introduce shift/reduce conflicts."** It cannot (above); such a conflict was already in the CLR table.

### The fast way: lookaheads straight from the LR(0) kernels

<!-- teaches: lalr-propagation = spontaneous lookahead, propagated lookahead -->
Building every LR(1) state and then gluing twins is fine on paper, and it is what an exam expects for a small grammar. For a real language it is absurd: thousands of states built only to be merged into hundreds. Real generators go the other way round (Dragon Book 4.7.5). They build the small LR(0) automaton first, keep only its kernel items, and work out which lookaheads belong on each kernel item. The closure can be recomputed whenever it is needed.

The trick is a dummy lookahead, `#`, meaning "whatever this item's own lookahead turns out to be". For each kernel item K in state I, compute the LR(1) closure of `[K, #]` and look at every item in it whose dot is before some symbol X. Moving that dot gives a kernel item of GOTO(I, X), and the note it carries says one of two things:

- a real terminal: that lookahead is **generated spontaneously** for the kernel item in GOTO(I, X). It was made by the closure, from FIRST of what follows, and does not depend on K at all;
- `#`: whatever lookaheads K has **propagate** to that kernel item.

Then start with `$` on `S' → ·S`, add the spontaneous lookaheads, and push lookaheads along the propagation links, pass after pass, until a pass changes nothing.

Run it on the pointer grammar of §4.3, whose 10 LR(0) states hold 11 kernel items. CLOSURE({[S' → ·S, #]}) contains `[S → ·L = R, #]`, `[S → ·R, #]` and `[R → ·L, #]`, and it also contains `[L → ·* R, =]` and `[L → ·id, =]`, because in `S → ·L = R` the L is followed by `=`. Moving the dot over `*` and `id` puts a spontaneous `=` on I4's `L → *·R` and I5's `L → id·`. Every `#` item in that closure is a propagation link from `S' → ·S`: to I1, to both kernel items of I2, to I3, I4 and I5. Doing the same for the other kernel items adds the remaining links: `S → L·= R` in I2 passes to I6's kernel; I4's and I6's kernels pass to I4, I5 and I8, and on to I7 (from I4) and I9 (from I6).

<!-- fsm: id=lalr-prop
title: Pointer grammar: lookahead propagation between kernel items
dir: TB
shape: box
start: k0
node k0: I0  S' → ·S\n$
node k1: I1  S' → S·\n$
node k2a: I2  S → L·= R\n$
node k2b: I2  R → L·\n$
node k3: I3  S → R·\n$
node k4: I4  L → *·R\n= spont.  →  =/$
node k5: I5  L → id·\n= spont.  →  =/$
node k6: I6  S → L = ·R\n$
node k7: I7  L → * R·\n=/$
node k8: I8  R → L·\n=/$
node k9: I9  S → L = R·\n$
k0 -> k1
k0 -> k2a
k0 -> k2b
k0 -> k3
k0 -> k4
k0 -> k5
k2a -> k6
k4 -> k4
k4 -> k5
k4 -> k7
k4 -> k8
k6 -> k4
k6 -> k5
k6 -> k8
k6 -> k9
hot: k4 k5 k2b
-->

![State diagram, top to bottom. Start state I0  S' → ·S; $. k0 holds I0  S' → ·S; $. k1 holds I1  S' → S·; $. k2a holds I2  S → L·= R; $. k2b holds I2  R → L·; $. k3 holds I3  S → R·; $. k4 holds I4  L → *·R; = spont.  →  =/$. k5 holds I5  L → id·; = spont.  →  =/$. k6 holds I6  S → L = ·R; $. k7 holds I7  L → * R·; =/$. k8 holds I8  R → L·; =/$. k9 holds I9  S → L = R·; $. k0 goes to k1. k0 goes to k2a. k0 goes to k2b. k0 goes to k3. k0 goes to k4. k0 goes to k5. k2a goes to k6. k4 goes to itself. k4 goes to k5. k4 goes to k7. k4 goes to k8. k6 goes to k4. k6 goes to k5. k6 goes to k8. k6 goes to k9. k4 k5 k2b are highlighted.](fig/04-bottom-up-parsing/lalr-prop.svg)

*Figure 4.5c: Each box is one kernel item with its final lookaheads; each arrow is a propagation link (whatever the item at the tail has, the item at the head gets). Only two lookaheads are made on the spot, the `=` on I4 and I5; everything else flows from the `$` of S' → ·S. I2's `R → L·` lies on no path that carries `=`, so it ends with `$` alone.*

| Kernel item | INIT | Pass 1 | Pass 2 | Pass 3 |
|---|---|---|---|---|
| I0: S' → ·S | $ | $ | $ | $ |
| I1: S' → S· | | $ | $ | $ |
| I2: S → L·= R | | $ | $ | $ |
| I2: R → L· | | $ | $ | $ |
| I3: S → R· | | $ | $ | $ |
| I4: L → *·R | = | =/$ | =/$ | =/$ |
| I5: L → id· | = | =/$ | =/$ | =/$ |
| I6: S → L = ·R | | | $ | $ |
| I7: L → * R· | | = | =/$ | =/$ |
| I8: R → L· | | = | =/$ | =/$ |
| I9: S → L = R· | | | | $ |

Pass 3 changes nothing, so the table is final: this is Dragon Book Fig. 4.47, entry for entry. Read the reduce items. I2's `R → L·` has only `$`, so the shift on `=` in I2 stands alone: the same conflict-free table that merging the 14 LR(1) states gave in the walk above. The two methods always agree; propagation just never builds the states that merging would throw away.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_extra.py: pointer grammar, spontaneous = for I4 L -> *.R and I5 L -> id. from I0; propagation links as listed; INIT + 3 passes, values as in the table (Dragon Fig. 4.47)" h=762983b0 -->

### Why LALR, and what it costs

LALR keeps the small size of SLR, because it has the same states, and almost all the precision of canonical LR, because its lookaheads are computed per state, not per nonterminal. The grammars it rejects but CLR accepts, like the one above, are rare in real programming languages. That balance is why YACC and Bison build LALR tables by default. The costs are the two you have seen: a few extra reductions before an error, and the occasional reduce/reduce conflict that only merging created.

> **GATE radar.** The most repeated facts in the whole chapter: LALR and SLR have the same number of states (the LR(0) count); CLR has at least as many, usually more; merging can add reduce/reduce conflicts but never shift/reduce; a grammar can be LALR(1) but not SLR(1) (the pointer grammar) and LR(1) but not LALR(1) (Example 4.58).

**Check yourself**

<!-- q: idea=merge-conflict type=decide wrong="merging can add shift-reduce conflicts" -->
1. A grammar's CLR table has no conflicts. Which kinds of conflict can its LALR table have?

<details>
<summary>Answer</summary>

Only reduce/reduce. A shift/reduce conflict in the merged state would need a shift on a and a reduce on a; the shift came with the core, so the LR(1) state that contributed the reduce on a also had the shift on a, which means CLR would already have had the conflict.

</details>

<!-- q: idea=lalr type=apply -->
2. GATE style. A grammar has 9 states in its LR(0) automaton and 13 in its canonical LR(1) collection. How many states do its SLR(1) and LALR(1) tables have? How many LR(1) states disappear in the merge, and if every group of twins is a pair, how many pairs were there?

<details>
<summary>Answer</summary>

SLR: **9** (it uses the LR(0) automaton). LALR: **9** (one state per core, and the cores are the LR(0) states). 13 − 9 = **4** states disappear, because a group of k twins becomes one state and so removes k − 1. If every group is a pair, that is **4 pairs**: 8 LR(1) states merged into 4. Other splits are possible: one core with 5 copies also removes 4 by itself. So the 4 is certain; the number of groups is not, unless the question fixes their size.

</details>

<!-- q: idea=lalr type=decide wrong="LALR lookaheads equal FOLLOW sets" -->
3. In the LALR table of the pointer grammar, under which tokens does the state with `S → L· = R` and `R → L·` reduce by `R → L`? And in the SLR table? Why the difference?

<details>
<summary>Answer</summary>

LALR: only under `$`. That state has no LR(1) twin, so nothing was merged into it, and its item is `[R → L·, $]` as built in §4.4. SLR: under FOLLOW(R) = { =, $ }, which collides with the shift on `=`. The LALR note says what can follow this R *in this state*; FOLLOW says what can follow any R anywhere.

</details>

<!-- q: idea=lalr type=decide wrong="LALR lookaheads are always smaller than FOLLOW" -->
4. Are the LALR and SLR tables of the expression grammar E/T/F different?

<details>
<summary>Answer</summary>

No, they are identical, cell for cell. In every LR(0) state with a complete item, the united LALR lookaheads equal FOLLOW of the head: { +, ), $ } for `E → T·` and `E → E + T·`, and { +, *, ), $ } for `T → F·`, `F → id·`, `T → T * F·` and `F → ( E )·`. The reason is Check yourself 4 of §4.4: each core has an outside copy and an inside copy, and together their notes cover every token that can follow the head anywhere. An LALR lookahead set is never larger than FOLLOW, but it can be equal, and then the extra precision buys nothing. The CC grammar is the same; the pointer grammar is where they differ.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py: E/T/F LALR lookaheads per LR(0) state equal FOLLOW of the head for all 6 complete items" h=5c59a0b1 -->

</details>

<!-- q: idea=lalr-propagation type=explain wrong="every lookahead is propagated from the start" -->
5. In the propagation method on the pointer grammar, does the `=` in I4's `[L → *·R, =/$]` arise spontaneously or by propagation? And the `$`?

<details>
<summary>Answer</summary>

The `=` arises **spontaneously**. CLOSURE({[S' → ·S, #]}) contains `[L → ·* R, =]`, made from `S → ·L = R` with FIRST(= R #) = { = }; moving its dot over `*` lands in I4 with `=` already there, whatever the start item's lookahead is. The `$` arrives by **propagation**: `S' → ·S` has `$`, and the closure item `[L → ·* R, #]` (made through `S → ·R` and `R → ·L`) links it to I4's kernel, so the `$` is copied there in pass 1. A lookahead that appears out of FIRST of a body is spontaneous; one that is passed on from the item's parent is propagated.

</details>

## 4.6 The power ladder

### One picture for every "which is true?" question

<!-- teaches: parser-hierarchy = parser hierarchy, LR(1) grammar class, LL(1) versus LR -->
Exams love "which of these is true about parsers?". You now have four ways to build an LR table, and each accepts some grammars that the one below it rejects. All the answers come from one picture of those classes of **grammars**, with a real grammar from this chapter standing on every rung:

<!-- fig: id=power-ladder
title: Grammar classes: each band holds every band below it
kind: layers
layer amb: Ambiguous: no LR(k), no LL(k) @ conflicts in every table
in amb: a1 = `E → E + E | id`; a2 = if-then-else
layer lr1: LR(1), not LALR(1) @ LALR merge makes r/r
in lr1: c1 = Ex. 4.58; c2 = §4.6's LL(1) one
layer lalr: LALR(1), not SLR(1) @ FOLLOW too wide
in lalr: p1 = pointer grammar; p2 = `S → AaAb | BbBa` (LL(1))
layer slr: SLR(1), not LR(0) @ needs one lookahead
in slr: e1 = E/T/F; e2 = `E → T E'` form (LL(1))
layer lr0: LR(0) @ no lookahead needed
in lr0: z1 = CC grammar; z2 = postfix `S → S S + | ...`
-->
![Layers, top to bottom. Ambiguous: no LR(k), no LL(k) (conflicts in every table) holds E → E + E | id and if-then-else. LR(1), not LALR(1) (LALR merge makes r/r) holds Ex. 4.58 and §4.6's LL(1) one. LALR(1), not SLR(1) (FOLLOW too wide) holds pointer grammar and S → AaAb | BbBa (LL(1)). SLR(1), not LR(0) (needs one lookahead) holds E/T/F and E → T E' form (LL(1)). LR(0) (no lookahead needed) holds CC grammar and postfix S → S S + | ...](fig/04-bottom-up-parsing/power-ladder.svg)

*Figure 4.6a: Read upward: each band's grammars fail the test of the band below. The ambiguous band sits outside all of them. The three grammars marked LL(1) fall in three different bands, so LL(1) is not a rung of this ladder: every LL(1) grammar is LR(1), but some are not LALR(1) or even SLR(1).*
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py: E' form LR(0) conflicts, SLR clean; S -> AaAb | BbBa SLR r/r, LALR clean; postfix and CC LR(0) clean; E -> E+E|id and dangling else conflicts in CLR; §4.6 grammar CLR clean, LALR r/r" h=f305caee -->

Written as inclusions, LR(0) ⊂ SLR(1) ⊂ LALR(1) ⊂ LR(1), and every inclusion is proper. You never need to take that on trust, because the chapter has already shown one grammar for each step:

| Step | A grammar on the higher rung only | Where |
|---|---|---|
| LR(0) ⊂ SLR(1) | the expression grammar: LR(0) conflicts in states 2 and 9, none in SLR | §4.3 |
| SLR(1) ⊂ LALR(1) | the pointer grammar `S → L = R \| R`: SLR conflict on `=`, none in LALR | §4.3, §4.5 |
| LALR(1) ⊂ LR(1) | Example 4.58, `S → a A d \| b B d \| a B e \| b A e`: reduce/reduce only after merging | §4.5 |

The inclusions themselves follow from how the tables are filled. All four use the same shifts. A reduce goes into fewer columns as you climb: every column (LR(0)), FOLLOW(A) (SLR), the united notes of a core (LALR, always inside FOLLOW), the note of one LR(1) state (CLR, inside the LALR union). Fewer reduce entries can only remove clashes, never add them. LR(1) can also split a state in two, which only separates entries.

### Where LL(1) fits: everywhere and nowhere

Every LL(1) grammar is LR(1). An LL(1) parser must choose the production for A after seeing only the first token of what A derives; an LR(1) parser chooses it after seeing the whole body *and* one more token. It always knows at least as much at the moment of decision, and the LR(1) construction can use all of it.

But LL(1) is not inside LALR(1), and not even inside SLR(1). Here is an LL(1) grammar that fails both:

```text
S → a A | b B        A → C a | D b        B → C b | D a
C → E                D → E                E → ε
```

After `a` and after `b` the parser must reduce the empty string to E and then E to C or to D. The canonical LR(1) collection has 16 states and no conflict: after `a`, `C → E·` carries the note `a` and `D → E·` the note `b`; after `b`, the other way round. The two states share a core, so LALR merges them (15 states) and gets reduce/reduce conflicts on `a` and `b`, as in Example 4.58. SLR is worse off still: FOLLOW(C) = FOLLOW(D) = { a, b }, so the LR(0) state holding `C → E·` and `D → E·` gets the same two reduce/reduce conflicts. A smaller classic of the same kind, `S → A a A b | B b B a`, `A → ε`, `B → ε`, is LL(1) and LALR(1) but not SLR(1) (§12.3 works it).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py on that grammar: LL(1) yes, CLR 16 states no conflict, LALR 15 states r/r on a and b, SLR r/r on a and b in LR(0) state 7; AaAb: SLR r/r on a, b; LALR clean" h=e745af4a -->

### Why no ambiguous grammar is LR

An ambiguous grammar has a sentence with two parse trees, so it has two different rightmost derivations of that sentence. An LR parser retraces one rightmost derivation in reverse, from the sentence upward. Follow the two reversed derivations side by side. They start at the same sentence, and at some first right-sentential form they part: one reduces a different handle, or one reduces where the other shifts. At that point both parsers have the same stack and the same lookahead (everything so far was shared), yet need different moves. One table cell would need two entries: a conflict, whichever method built the table and however many tokens it peeks at. So an ambiguous grammar is not LR(k) for any k, and (by the same kind of argument for leftmost derivations) not LL(k) either. Tools keep ambiguous grammars only by adding outside rules that pick one entry per cell, which is §4.7's subject.

### Languages, not grammars

The ladder is about grammars. For **languages** the picture collapses. The languages with an LR(1) grammar are exactly the **deterministic context-free languages** (DCFL), the languages a deterministic pushdown automaton accepts, and every DCFL also has an SLR(1) grammar, so SLR(1), LALR(1) and LR(1) grammars describe the same languages. LR(0) grammars describe the DCFLs with the *prefix property*: no sentence is a proper prefix of another. That is why a grammar that fails SLR can usually be rewritten to pass it, while an inherently ambiguous language (§3.2) has no LR grammar at all.

<!-- checked: how=source date=2026-11-29 ref="Mickunas, Lancaster, Schneider, Transforming LR(k) grammars to LR(1), SLR(1) ..., JACM 23(3):511-533, 1976; LR(0) and prefix property: Knuth 1965 / Hopcroft-Ullman (LR(0) = DPDA by empty stack)" h=fb9433a3 -->

### The four methods side by side

| | LR(0) | SLR(1) | LALR(1) | CLR(1) |
|---|---|---|---|---|
| Items | LR(0) | LR(0) | LR(1), merged | LR(1) |
| Reduce on | every terminal | FOLLOW(A) | item lookahead | item lookahead |
| Number of states (table rows) | n | n | n | ≥ n (often much more) |
| E/T/F rows | 12 | 12 | 12 | 22 |
| Conflicts it can have that CLR does not | many | S/R and R/R | only R/R | (none) |
| Errors found | after reductions | after reductions | after reductions | before any reduction |
| Used by | theory | exercises and some small generators | YACC, Bison | rare (size) |

One trap when you check a count with a real tool: `bison -v` lists **one more state** than this table. Bison adds the rule `$accept: e $end` and a state after `$end` has been shifted, so E/T/F shows 13 states (23 with `%define lr.type canonical-lr`), the pointer grammar 11 and Example 4.58 14. Subtract one before comparing with a textbook count.
<!-- checked: how=run date=2026-11-29 ref="bison 3.8.2 -v on scratch/ch04/bison etf.y 13 states, etfc.y (canonical-lr) 23, ptr.y 11, rr.y 14; state 7 '$accept: e $end .' with '$default accept'" h=c3f4903e -->

Four facts settle most options:

1. Ambiguous ⇒ not LR(k) for any k, and not LL(k).
2. Every LL(1) grammar is LR(1), but not necessarily SLR(1) or LALR(1).
3. Every LR parser detects an error as soon as the input read so far cannot be a prefix of a valid sentence; CLR does so before any reduction, LALR and SLR may first make some reductions, but none of them ever shifts the bad token.
4. Left recursion is fine for LR, fatal for LL.

**Check yourself**

<!-- q: idea=parser-hierarchy type=decide -->
1. A grammar has an SLR(1) table with 15 states and no conflicts. How many states does its LALR(1) table have, and could it have a conflict?

<details>
<summary>Answer</summary>

15 states: LALR always has the same number of states as SLR/LR(0). No conflict: SLR(1) ⊂ LALR(1), and LALR's lookaheads are always subsets of the FOLLOW sets SLR uses, so a conflict-free SLR table guarantees a conflict-free LALR table.

</details>

<!-- q: idea=parser-hierarchy type=decide wrong="unambiguous means LR(1)" -->
2. GATE style. Which are true? (a) Every unambiguous grammar is LR(1). (b) Every LR(0) grammar is LALR(1). (c) A grammar with left recursion cannot be LR(1). (d) The number of entries filled in the SLR and LALR tables of a grammar is always the same.

<details>
<summary>Answer</summary>

Only **(b)**: LR(0) ⊂ SLR(1) ⊂ LALR(1). (a) is false: some unambiguous grammars are not LR(k) for any k, and the pointer grammar shows that "unambiguous" does not even give SLR(1). (c) is false: left recursion is fine for LR, as the expression grammar shows. (d) is false: the *states* are the same in number, but LALR writes reduces under fewer columns whenever its lookaheads are smaller than FOLLOW, as in the pointer grammar.

</details>

<!-- q: idea=parser-hierarchy type=decide wrong="every LL(1) grammar is SLR(1)" -->
3. A friend argues: "LL(1) ⊂ LR(1), and SLR(1) is a kind of LR(1), so every LL(1) grammar is SLR(1)." Give the counterexample from this section and say which cells conflict.

<details>
<summary>Answer</summary>

The grammar `S → a A | b B`, `A → C a | D b`, `B → C b | D a`, `C → E`, `D → E`, `E → ε` is LL(1). Its LR(0) state holding `C → E·` and `D → E·` is the same after `a` and after `b`. SLR reduces both under FOLLOW(C) = FOLLOW(D) = { a, b }: two reduce/reduce conflicts, in columns a and b. The argument fails at its second step: SLR(1) grammars are a *subset* of LR(1) grammars, so "LL(1) ⊂ LR(1)" says nothing about SLR. There is also a shortcut: the grammar is not LALR(1), and SLR(1) ⊂ LALR(1), so it cannot be SLR(1).

</details>

<!-- q: idea=parser-hierarchy type=explain wrong="an LR parser can pick one of two trees" -->
4. Explain in three sentences why no ambiguous grammar is LR(1).

<details>
<summary>Answer</summary>

A sentence with two trees has two rightmost derivations, and an LR parser must retrace one of them in reverse. At the first right-sentential form where the two reversals differ, the stack and the lookahead are the same, but the moves differ (a different handle, or shift against reduce). That needs two entries in one cell, which is a conflict, so the grammar is not LR(1), nor LR(k) for any k.

</details>

## 4.7 Operator precedence, YACC and error recovery

This section finishes the bottom-up toolbox with three things a compiler writer meets in practice: an older, cheaper parser that still appears in exams; the parser generator that builds LR tables for you and settles their conflicts with precedence rules; and what an LR parser does after the first syntax error, so that one typo does not end the compilation.

### Operator-precedence parsing: a parser that ignores nonterminals

<!-- teaches: operator-precedence = operator grammar, LEADING, TRAILING -->
Before LR tables were practical, expressions were parsed by a cheaper trick, still used for expressions inside hand-written compilers. It works on an **operator grammar**: no ε-production and no body with two nonterminals side by side. `E → E + T` is fine; `E → E A E` is not, and neither is `E → ε`. The expression grammar E/T/F is an operator grammar.

Why that restriction? In a sentential form of an operator grammar, two nonterminals are never adjacent, so between any two terminals there is at most one nonterminal. The terminals alone then mark where every handle starts and ends. The parser can afford to forget *which* nonterminal sits between two terminals: it writes every nonterminal as N and decides each move from the topmost **terminal** on the stack and the next token. In the plates picture, it reads only the plates that carry a terminal.

Between terminals it uses three relations:

- a ⋖ b: a **yields precedence** to b. A handle starts just after a, with b at its left end.
- a ≐ b: a and b are **in the same handle**, like `(` and `)`.
- a ⋗ b: a **takes precedence** over b. A handle ends at a, so reduce before going on to b.

`+ ⋖ *` says "in `… + id * …`, the `*` starts a handle inside the right operand of `+`": multiplication first. `+ ⋗ +` says "finish the first `+` before the second": left associativity.

### Computing the relations: LEADING and TRAILING

You can write the relations from the operators' precedence and associativity, as §13.3 Q7 does. To *compute* them from the grammar, first find, for each nonterminal A:

- **LEADING(A)**: the terminals that can be the first terminal of a string derived from A. a is in LEADING(A) if some body of A is `a …` or `B a …` (one nonterminal before it); and everything in LEADING(B) is in LEADING(A) if a body of A starts with B.
- **TRAILING(A)**: the same at the right end: a body `… a` or `… a B`, plus TRAILING(B) for a body ending in B.

For E/T/F, working up from F:

```text
LEADING(F)  = { (, id }            TRAILING(F)  = { ), id }
LEADING(T)  = { *, (, id }         TRAILING(T)  = { *, ), id }
LEADING(E)  = { +, *, (, id }      TRAILING(E)  = { +, *, ), id }
```

T → T * F puts `*` into LEADING(T) (body `T * …`, one nonterminal before it) and T → F adds LEADING(F). E's sets add `+` the same way and take in T's.

Then three rules, applied to every body, and to an imagined body `$ E $` for the ends:

1. **a ≐ b** when a and b stand in one body next to each other, or with one nonterminal between them. `F → ( E )` gives `( ≐ )`.
2. **a ⋖ c for every c in LEADING(B)** when a terminal a is followed by a nonterminal B. `E → E + T` gives `+ ⋖ *`, `+ ⋖ (`, `+ ⋖ id`.
3. **c ⋗ b for every c in TRAILING(B)** when a nonterminal B is followed by a terminal b. The same body gives `+ ⋗ +`, `* ⋗ +`, `) ⋗ +`, `id ⋗ +`.

The imagined `$ E $` gives `$ ⋖` LEADING(E) and TRAILING(E) `⋗ $`. The whole table, rows for the top terminal and columns for the next token:

| | id | + | * | ( | ) | $ |
|---|---|---|---|---|---|---|
| id | | ⋗ | ⋗ | | ⋗ | ⋗ |
| + | ⋖ | ⋗ | ⋖ | ⋖ | ⋗ | ⋗ |
| * | ⋖ | ⋗ | ⋗ | ⋖ | ⋗ | ⋗ |
| ( | ⋖ | ⋖ | ⋖ | ⋖ | ≐ | |
| ) | | ⋗ | ⋗ | | ⋗ | ⋗ |
| $ | ⋖ | ⋖ | ⋖ | ⋖ | | accept |

29 relations, no cell with two (so the grammar is an *operator-precedence grammar*), and 6 blank cells. Each blank is an error the parser catches at once: `id id`, `id (`, `) id`, `) (` (two operands with no operator between), `( $` (a bracket never closed) and `$ )` (a bracket never opened).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/opp.py: LEADING/TRAILING of E/T/F as shown; relations by the three rules: 29 plus $ $, no conflict, 6 blanks (id,id) (id,() ((,$) (),id) (),() ($,)); restricted to id + * $ equals §13.3 Q7's table" h=0360ba5d -->

### The algorithm: shift on ⋖ and ≐, reduce on ⋗

Let a be the topmost terminal on the stack (skip any N above it) and b the next token:

<!-- code: id=op-prec-driver mode=fragment -->
```text
loop:
    a = topmost terminal on the stack; b = next token
    if a = $ and b = $:          accept
    else if a ⋖ b or a ≐ b:     push b; advance
    else if a ⋗ b:              repeat pop the stack (N's go with their terminals)
                                until the terminal now on top ⋖ the terminal most recently popped;
                                push N   (the popped symbols were the handle)
    else:                        error (blank cell)
```

The pop rule is the heart of it: a handle runs from the ⋖ to the ⋗, and inside it the terminals are linked by ≐. Here is `id * ( id + id )`:

| Stack | Input | Relation | Action |
|---|---|---|---|
| $ | id * ( id + id ) $ | $ ⋖ id | shift |
| $ id | * ( id + id ) $ | id ⋗ * | reduce `id` |
| $ N | * ( id + id ) $ | $ ⋖ * | shift |
| $ N * | ( id + id ) $ | * ⋖ ( | shift |
| $ N * ( | id + id ) $ | ( ⋖ id | shift |
| $ N * ( id | + id ) $ | id ⋗ + | reduce `id` |
| $ N * ( N | + id ) $ | ( ⋖ + | shift |
| $ N * ( N + | id ) $ | + ⋖ id | shift |
| $ N * ( N + id | ) $ | id ⋗ ) | reduce `id` |
| $ N * ( N + N | ) $ | + ⋗ ) | reduce `N + N` |
| $ N * ( N | ) $ | ( ≐ ) | shift |
| $ N * ( N ) | $ | ) ⋗ $ | reduce `( N )` |
| $ N * N | $ | * ⋗ $ | reduce `N * N` |
| $ N | $ | | accept |

7 shifts and 6 reductions. Two rows show the pop rule at work. At `+ ⋗ )`, the parser pops `N`, `+`, `N`; the terminal now on top is `(`, and `( ⋖ +`, the terminal just popped, so it stops: the handle is `N + N`. At `) ⋗ $` it pops `)`; the top terminal `(` is ≐ `)`, not ⋖, so it keeps going and pops `N` and `(`; now `*` is on top and `* ⋖ (`: the handle is `( N )`. The `( ≐ )` relation is what glues the two brackets into one handle. (§13.3 Q7 traces `id + id * id` with the same table: 5 shifts, 5 reductions.)
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/opp.py: trace of id * ( id + id ) as shown, 7 shifts, 6 reductions; id + id * id 5 shifts, 5 reductions" h=439397b5 -->

Notice what the parser never finds out. Every reduction yields a plain N, so it cannot tell whether `( N )` became an F or a T, and the single-nonterminal steps `T → F` and `E → T` never happen at all: 6 reductions here, where an LR parser makes 11 on the same input. For computing a value that is fine. For checking the input it is a weakness: unless each handle is also compared with the production bodies, the parser accepts strings the grammar does not generate. `( )` is one: `$ ⋖ (`, `( ≐ )`, `) ⋗ $`, reduce `( )` to N, accept, although no production has an empty pair of brackets.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u4.py: LR (SLR) parse of id * ( id + id ): 7 shifts, 11 reductions; opp.py parser on ( ): shift, shift, reduce ( ), accept" h=597062cc -->

### Precedence functions: the table squeezed into two rows

<!-- teaches: precedence-function = precedence functions -->
A table for n terminals has n² cells. Compilers often store two numbers per terminal instead: functions f (for the terminal on the stack) and g (for the next token), chosen so that a ⋖ b exactly when f(a) < g(b), a ≐ b when f(a) = g(b), and a ⋗ b when f(a) > g(b). They are found from a graph. Make a node f_a and a node g_a for each terminal (nodes for a ≐ b are merged). For each a ⋗ b draw an arrow f_a → g_b; for each a ⋖ b an arrow g_b → f_a. If the graph has a cycle, no functions exist. Otherwise f(a) is the length of the longest path from f_a, and g(b) the longest path from g_b.

<!-- fsm: id=prec-graph
title: Precedence functions: f = left side, g = right side
dir: LR
node fid: f id\n4
node gid: g id\n5
node fp: f +\n2
node gp: g +\n1
node fs: f *\n4
node gs: g *\n3
node fd: f $\n0
node gd: g $\n0
fid -> gp
fid -> gs
fid -> gd
fp -> gp
fp -> gd
fs -> gp
fs -> gs
fs -> gd
gid -> fp
gid -> fs
gid -> fd
gs -> fp
gp -> fd
gs -> fd
-->

![State diagram, left to right. fid goes to gp. fid goes to gs. fid goes to gd. fp goes to gp. fp goes to gd. fs goes to gp. fs goes to gs. fs goes to gd. gid goes to fp. gid goes to fs. gid goes to fd. gs goes to fp. gp goes to fd. gs goes to fd.](fig/04-bottom-up-parsing/prec-graph.svg)

*Figure 4.7a: One node per terminal on each side, for id, +, * and $. a ⋗ b gives an arrow f_a → g_b, and a ⋖ b gives g_b → f_a; the table's 14 relations give 14 arrows. Each function's value is the longest path from its node, so f(id) = 4 (f id → g * → f + → g + → f $) and g(id) = 5. No cycle means the functions exist. Then a ⋖ b exactly when f(a) < g(b), and so on.*

| | id | + | * | $ |
|---|---|---|---|---|
| f | 4 | 2 | 4 | 0 |
| g | 5 | 1 | 3 | 0 |

Check a cell: `+` on the stack, `*` next: f(+) = 2 < g(*) = 3, so `+ ⋖ *`, shift. `*` on the stack, `+` next: f(*) = 4 > g(+) = 1, reduce. With the brackets included, f(() = 0, f()) = 4, g(() = 5 and g()) = 0; `(` and `)` share a node because `( ≐ )`, and indeed f(() = g()) = 0.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/opp.py: precedence functions by longest path, id + * $: f 4 2 4 0, g 5 1 3 0 (Dragon 1st ed. Fig. 4.25); full table f( = 0, f) = 4, g( = 5, g) = 0; no violations" h=785e9f91 -->

The price is error detection. Sixteen cells become eight numbers, and a blank cell has no number: every pair of terminals now compares as something. Take the input `id id`. With the table, `id id` is a blank cell, and the parser stops at the second `id`. With the functions, f(id) = 4 < g(id) = 5 reads as `id ⋖ id`: the parser shifts the second `id`, reduces it on `$`, then reduces again and finds the "handle" `id N`, which matches no production. The error is caught, but two moves later and with a vaguer message.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_fg.py: with f, g the input id id shifts twice, reduces id, then the handle id N matches no production" h=8af3d18d -->

One more limit: a token with two precedences. In `- 2 * 3` the minus is unary and binds tighter than `*`; in `5 - 2 * 3` it is binary and binds looser. One row of the table cannot hold both. The usual cure is to let the lexer tell them apart by the token before it (after an operator, a `(` or at the start, a minus is unary) and hand the parser two different tokens. YACC solves the same problem differently, below.

### YACC and Bison: the file that becomes a parser

<!-- teaches: yacc-structure = YACC specification -->
Nobody builds the LR table of a real language by hand. YACC ("yet another compiler-compiler") and its GNU successor Bison read a grammar file and write a C program whose function `yyparse()` is the table-driven driver of Figure 4.3a, with the LALR(1) table filled in.

<!-- fig: id=yacc-pipeline
title: From a grammar file to a parser (Dragon Book Fig. 4.57)
box spec: `neg.y`\ndeclarations %% rules %% C code
box yacc: `bison -d neg.y`
box tab: `neg.tab.c` (yyparse)\n+ `neg.tab.h` (token codes)
box lex: `yylex()`\nhand-written or from Lex
box cc: `gcc neg.tab.c ...`
box exe: `./neg`
box src: input `-2*3`
box res: output `= -6`
spec -> yacc
yacc -> tab
tab -> cc
lex -> cc
cc -> exe
src -> exe
exe -> res
hot: yacc
-->
![Flow chart, top to bottom. neg.y declarations %% rules %% C code leads to bison -d neg.y. yylex() hand-written or from Lex leads to gcc neg.tab.c ... input -2*3 leads to ./neg. bison -d neg.y leads to neg.tab.c (yyparse) + neg.tab.h (token codes). neg.tab.c (yyparse) + neg.tab.h (token codes) leads to gcc neg.tab.c ... gcc neg.tab.c ... leads to ./neg. ./neg leads to output = -6. bison -d neg.y is highlighted.](fig/04-bottom-up-parsing/yacc-pipeline.svg)

*Figure 4.7b: Bison reads the three-part grammar file and writes a C file whose yyparse() is the table-driven LR driver of Figure 4.3a, with the tables filled in. yyparse calls yylex() for each token. -d also writes the header of token codes that a Lex scanner includes; bison -y uses YACC's names y.tab.c and y.tab.h instead.*

A YACC file has three parts, separated by `%%` lines. Here is a whole one, a calculator for `-`, `*` and unary minus that prints each step it takes:

<!-- code: id=neg-y mode=fragment -->
```c
%{
#include <stdio.h>
#include <ctype.h>
int yylex(void);
void yyerror(const char *s) { printf("%s\n", s); }
%}
%token NUM
%left '-'
%left '*'
%right UMINUS
%%
line : e '\n'             { printf("= %d\n", $1); } ;
e    : e '-' e            { printf("%d - %d\n", $1, $3); $$ = $1 - $3; }
     | e '*' e            { printf("%d * %d\n", $1, $3); $$ = $1 * $3; }
     | '-' e %prec UMINUS { printf("neg %d\n", $2); $$ = -$2; }
     | NUM ;
%%
int yylex(void) {
  int c = getchar();
  while (c == ' ') c = getchar();
  if (isdigit(c)) {
    int v = 0;
    while (isdigit(c)) { v = v * 10 + c - '0'; c = getchar(); }
    ungetc(c, stdin);
    yylval = v;
    return NUM;
  }
  return c == EOF ? 0 : c;
}
int main(void) { return yyparse(); }
```

- **Declarations**, before the first `%%`. C code between `%{` and `%}` is copied to the output unchanged. `%token NUM` declares a token name, which becomes a numeric code. A single character in quotes, such as `'-'`, is a token too, with its own character code. The `%left` and `%right` lines give precedences, explained next.
- **Rules**, between the two `%%` lines: the grammar, with `:` for → and `;` ending each nonterminal's productions. The C in braces after a body is an **action**, run when the parser reduces by that production; `$$` and `$1` are the values on the parser's value stack, which §5.3 explains.
- **C code**, after the second `%%`, copied to the output. It must supply `yylex()`, which returns the next token's code (0 at end of input) and leaves the token's value in `yylval`; `yyerror()`, called with a message on a syntax error; and here `main`, which calls `yyparse()`.

`bison -d neg.y` wrote `neg.tab.c` and `neg.tab.h`, and `gcc -Wall -Wextra neg.tab.c -o neg` compiled it with no warnings. Typing `-2*3`, `10-4-3` and `2*3-4` gave:

```text
neg 2           10 - 4          2 * 3
-2 * 3          6 - 3           6 - 4
= -6            = 3             = 2
```

The printed steps are the reductions in order: the negation is done before the product, and `10 - 4` before `- 3`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/bison/neg.y, Bison 3.8.2 bison -d (neg.tab.c, neg.tab.h; -y gives y.tab.c, y.tab.h), gcc -Wall -Wextra no warnings; outputs for -2*3, 10-4-3, 2*3-4 as shown" h=3b7cc266 -->

### How YACC settles a conflict

<!-- teaches: yacc-resolution = %prec -->
The grammar of `e` above is ambiguous, so its LALR table has shift/reduce conflicts: in the state holding `e → e '-' e·` and `e → e· '*' e`, with `*` next, the parser could reduce the subtraction or shift the `*`. Without the three precedence lines Bison reports `6 shift/reduce conflicts`. YACC keeps the short ambiguous grammar (Dragon Book 4.8 and 4.9), because it gives smaller tables than E/T/F, and settles every conflict by these rules:

1. Each **token** named in a `%left`, `%right` or `%nonassoc` line gets that line's precedence. Later lines have **higher** precedence: here `'-'` < `'*'` < `UMINUS`. Tokens on one line share a precedence.
2. Each **rule** gets the precedence of the **last terminal in its body**: `e '-' e` has `'-'`'s, `e '*' e` has `'*'`'s. A `%prec X` at the end of a body overrides this and gives the rule X's precedence.
3. In a shift/reduce conflict, compare the rule that could be reduced with the token that could be shifted. **Token higher: shift. Rule higher: reduce.** Equal: use the associativity of that level: `%left` reduces, `%right` shifts, and `%nonassoc` makes the cell an error.
4. If the rule or the token has no precedence, the **default** applies: **shift**, and the conflict is counted in Bison's warning. A reduce/reduce conflict goes to the **rule written first** in the file, also with a warning.

Walk them on the file. `e '-' e·` with `*` next, as in `5-2*3`: the rule has `'-'`, lower than `'*'`, so shift, and the product is done first. `e '-' e·` with `-` next: equal, `%left`, reduce: `10 - 4` before `- 3`. Now the unary rule `'-' e`. Its last terminal is `'-'`, so without help it would get `'-'`'s low precedence. `%prec UMINUS` lifts it above `'*'`: in `- 2·` with `*` next, rule beats token, reduce, and the negation happens first.

Take the `%prec UMINUS` away and watch it go wrong quietly. Bison printed no warning at all, and `-2*3` gave:

```text
2 * 3
neg 6
= -6
```

The rule now has `'-'`'s precedence, lower than `'*'`, so Bison shifted: `-(2*3)`. The value is the same, −6, so a test of the final answer would pass; a printed tree of the expression, or an operator that does not commute, would show the wrong grouping. Bison 3.8.2 notices only when asked for every warning: with `-Wall` it says `useless precedence and associativity for UMINUS`, a hint that the `%prec` you meant to write is missing. (With the `%prec` in place, `-Wall` still says `useless associativity for UMINUS, use %precedence`: a token used only in `%prec` needs a precedence but no associativity, and Bison's own `%precedence UMINUS` declares exactly that.)
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/bison/neg0.y (no %prec): bison 3.8.2 default run prints nothing; -2*3 prints 2 * 3, neg 6, = -6; -Wall: useless precedence and associativity for UMINUS; neg.y -Wall: useless associativity for UMINUS, use %precedence; negnp.y (no precedence lines): 6 shift/reduce conflicts" h=1e2ff9f5 -->

`%nonassoc` is for operators that must not chain. With `%nonassoc '<'` and the rule `e : e '<' e | NUM`, the input `1<2` was accepted and `1<2<3` gave `syntax error` at the second `<`: the conflict between reducing `1<2` and shifting the second `<` has equal precedences, and `%nonassoc` turned that cell into an error entry.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/bison/na.y, Bison 3.8.2: 1<2 ok, 1<2<3 syntax error" h=f303405d -->

Here is the default biting. A Bison grammar with the rules `line : e` and `e : e '-' e | NUM`, each reduction printing what it subtracts, was given `10 - 4 - 3` (Bison 3.8.2). Bison warned `1 shift/reduce conflict`, built the parser anyway, and the parser printed:

```text
4 - 3
10 - 1
= 9
```

The default shift grouped it as `10 - (4 - 3)`. With the one line `%left '-'` added at the top, there was no warning, and the output became `10 - 4`, `6 - 3`, `= 3`. A warning you ignore is a wrong answer at run time.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/bison/sub.y and subl.y, Bison 3.8.2: 1 shift/reduce conflict, 4 - 3, 10 - 1, = 9; with %left '-': 10 - 4, 6 - 3, = 3; calc.y without declarations 20 s/r, with them 20 resolved (--report=solved)" h=47b7027b -->

The default shift has one famous success: the dangling else. For `S → i E t S | i E t S e S | a`, `E → b`, the LR(0) automaton has 10 states, and the state holding `S → i E t S·` and `S → i E t S· e S` has a shift/reduce conflict on `e` that SLR, LALR and canonical LR all keep, because the grammar is ambiguous. Shifting the `e` attaches the else to the nearest `if`, which is what C and Pascal want. §3.2 shows Bison's counterexample for exactly this conflict, `IF E THEN IF E THEN s . ELSE s`. Since the conflict is expected, a C grammar declares `%expect 1` (Task 5) so that only a new conflict gets reported.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py dangling: 10 LR(0) states, s/r on e in LR(0), SLR, LALR and CLR (17 LR(1) states); bison else.y: 1 s/r, resolved as shift" h=53dab34a -->

### When the input is wrong: LR error recovery

<!-- teaches: lr-error-recovery = error token -->
An LR parser detects an error at a blank ACTION cell, never in GOTO (§4.3), and never after shifting the bad token (§4.5). Stopping there is fine for an exam trace and useless for a compiler: a programmer with five typos wants five messages, not one. So on a blank cell the driver calls an error routine (Figure 4.3b), and the routine must leave the parser in a configuration from which it can go on. There are three standard ways. The first two are the LR versions of the panic mode and phrase-level recovery that §3.6 gave the LL(1) parser; what changes is that an LR parser has states, not grammar symbols, on its stack.

**Panic mode** (Dragon Book 4.8.3). Choose a few nonterminals A that stand for major pieces of program, such as an expression, a statement or a block. On an error:

1. pop states until the state s on top has a GOTO on one of those A;
2. discard input tokens until one that can follow A, a token in FOLLOW(A);
3. push GOTO[s, A] and carry on.

The parser pretends that a whole A was read, one that contained the error, and skips its remains. Run it on the typo of §4.3, `id + * id`, with the SLR table. The error is at ACTION[6, *], with stack `0 1 6`. If the chosen nonterminals include T, state 6 already has a GOTO on T, so nothing is popped; `*` is in FOLLOW(T), so nothing is skipped; push GOTO[6, T] = 9:

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 1 6 | E + | * id $ | error: ACTION[6, *] blank; push GOTO[6, T] = 9 |
| 0 1 6 9 | E + T | * id $ | s7 |
| 0 1 6 9 7 | E + T * | id $ | s5 |
| 0 1 6 9 7 5 | E + T * id | $ | r6: F → id |
| 0 1 6 9 7 10 | E + T * F | $ | r3: T → T * F |
| 0 1 6 9 | E + T | $ | r1: E → E + T |
| 0 1 | E | $ | accept, after 1 error |

The parser acted as if the missing operand had been there: a good recovery. Now allow only A = E. State 6 has no GOTO on E, nor has state 1, so both are popped; state 0 has GOTO[0, E] = 1. Then `*` and `id` are not in FOLLOW(E) = { +, ), $ }, so both are skipped. Push 1, and on `$` the parser accepts. The same error, a coarser recovery: everything after the `+` was thrown away.

<!-- fig: id=panic-mode
title: Panic mode on id + * id with A = E
kind: memory
index: off
frame f1: 1. error: ACTION[6, *] is blank
row stack: 0 1:E 6:+ | hot=1-2
row input: * id $ | hot=0
frame f2: 2. pop to state 0 (GOTO on E)
row kept: 0
row skip: * id $ | shade=0-1
frame f3: 3. push GOTO[0, E] = 1 and go on
row pushed: 0 1:E | hot=1
row left: $
-->
![Memory. 1. error: ACTION\[6, *\] is blank. It holds stack and input. stack holds 0, 1:E and 6:+. stack\[1\] is highlighted. stack\[2\] is highlighted. input holds *, id and $. input\[0\] is highlighted. 2. pop to state 0 (GOTO on E). It holds kept and skip. kept holds 0. skip holds *, id and $. skip\[0\] is greyed out. skip\[1\] is greyed out. 3. push GOTO\[0, E\] = 1 and go on. It holds pushed and left. pushed holds 0 and 1:E. pushed\[1\] is highlighted. left holds $.](fig/04-bottom-up-parsing/panic-mode.svg)

*Figure 4.7c: Panic mode in three pictures, with the stack above and the unread input below. The highlighted plates are popped because their states have no GOTO on E; the grey tokens are skipped because they are not in FOLLOW(E). The parser then behaves as if one whole E, containing the error, had been read.*
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_panic.py on the E/T/F SLR table: id + * id with T preferred (no pop, no skip, push 9, accept after 1 error) and with E only (pop E +, skip * id, push 1, accept); ( id id ) * id with E: pop 5, skip id, push 8, accept" h=38f9aa6f -->

Panic mode is simple and needs nothing but the table and FOLLOW sets. Its weakness is how much it may throw away, and the two runs show that the choice of A decides it.

**Phrase-level recovery** fills each blank ACTION cell with a call to a small error routine written for that cell, which repairs the input locally. For the E/T/F table a reasonable set is:

- **e1** "missing operand", in the blank cells of states 0, 4, 6 and 7 (the states that expect an operand): push state 5, as if an `id` had been read.
- **e2** "missing operator", where an `id` or `(` arrives just after an operand: insert a `+`.
- **e3** "unbalanced right parenthesis", on `)` in state 1: delete the `)`.
- **e4** "missing right parenthesis", on `$` in state 8: insert a `)`.

With them, `id + * id` takes e1 in state 6 and parses on as `id + id * id`; `id id` takes e2 in state 5 and parses as `id + id`; `id )` takes e3 in state 1 and accepts `id`; `( id` reaches state 8 with `$` next, takes e4, and finishes as `( id )`. Each routine prints its message and makes the smallest repair the cell suggests. The danger is a routine that inserts something the parser then cannot use either, so that the same cell is reached again forever; each repair must move the parser on.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_phrase.py on the E/T/F SLR table: id + * id e1 in state 6 then accept; id id e2 in state 5 then accept (upd/u4.py); id ) e3 in state 1 then accept; ( id e4 in state 8 then s11 ... accept" h=914ed640 -->

**YACC's `error` token** puts recovery in the grammar. You write productions that use the reserved token `error` where a piece may be broken, for example one per statement:

<!-- code: id=error-rules mode=fragment -->
```c
lines : %empty
      | lines line ;
line  : e ';'       { printf("= %d\n", $1); }
      | error ';'   { printf("  skipped to ';'\n"); yyerrok; } ;
```

On a syntax error, Bison's parser calls `yyerror`, then pops states until it reaches one that can shift `error`, shifts it, and discards input tokens until one that can follow it, here `;`. That is panic mode with A chosen by you. `yyerrok` tells the parser that recovery is complete; without it, Bison prints no new error message until three more tokens have been shifted, so that one mistake does not cause a cascade of messages. With `%left '+'` and `%left '*'` and the usual rules for `e`, the input `1+2*3; 4+*5; (6+7)*2;` printed:

```text
= 7
  syntax error
  skipped to ';'
= 26
```

The broken middle statement was reported and skipped, and the third was still computed. Remove the `error` production and the same input printed `= 7` and `syntax error`, and the program stopped with exit status 1: the third statement was never looked at.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/bison/err.y and upd noerr.y, Bison 3.8.2: with error rule = 7, syntax error, skipped to ';', = 26 (exit 0); without: = 7, syntax error, exit 1; Bison manual 'Error Recovery': no new messages until three tokens shifted unless yyerrok" h=5e837b12 -->

All three kinds keep the guarantee of §4.5: the error is noticed before the bad token is shifted, so the message points at the right token.

### Why keep these, and what they cost

Operator precedence was the practical choice when memory was small: a few relations, or two short functions, and a stack of terminals. Its costs are the ones you saw: only operator grammars, no clear idea of which nonterminal it built, errors that slip past the functions, and trouble with unary minus. YACC moved the same idea, "decide by the precedence of two operators", inside an LR parser, where it only breaks ties: the LR table still guarantees that every reduction is a real handle. Error recovery is where hand work remains. Panic mode is automatic but coarse, phrase-level recovery is precise but written cell by cell, and the `error` token lets you say where the safe resynchronising points of your language are.

**Check yourself**

<!-- q: idea=yacc-resolution type=predict -->
1. With no precedence declarations, YACC parses `a - b - c` using `E → E - E | id`. Which grouping results, and is it right?

<details>
<summary>Answer</summary>

In the state with `E → E - E·` and `E → E· - E`, next token `-`: shift/reduce conflict, resolved by default as **shift**. Shifting builds `a - (b - c)`, which is right associative: **wrong** for subtraction. Declaring `%left '-'` makes YACC reduce, giving `(a - b) - c`.

</details>

<!-- q: idea=precedence-function type=predict wrong="precedence functions behave exactly like the table" -->
2. With the table above, `id id` is an error at once. With f(id) = 4 and g(id) = 5, what does the parser do?

<details>
<summary>Answer</summary>

f(id) < g(id) reads as `id ⋖ id`, so it **shifts** the second `id`. On `$` it reduces that `id` to N (f(id) = 4 > g($) = 0). Then the top terminal is the first `id`, again ⋗ `$`, and the pop rule takes `id N` as the handle, which matches no production: error, two moves later than with the table. Functions give every pair of terminals a relation, so every blank cell of the table is lost.

</details>

<!-- q: idea=operator-precedence type=apply wrong="( and ) are reduced separately" -->
3. In the trace of `id * ( id + id )`, which row pops more than one terminal, and why does the pop at `) ⋗ $` not stop at `(`?

<details>
<summary>Answer</summary>

Only one: `reduce ( N )`, which pops `)` and `(`. Every other reduction pops a single terminal (an `id`, the `+` or the `*`) together with the N's beside it. At `) ⋗ $` the parser pops `)`; the terminal now on top is `(`, and the relation from `(` to `)` is ≐, not ⋖. The pop rule stops only at ⋖, so it pops `N` and `(` too, and stops when `*` ⋖ `(`. If you stopped at `(`, you would push N on top of `( N` and the brackets would never be reduced.

</details>

<!-- q: idea=lr-error-recovery type=predict -->
4. The calculator with the `error` production above is given `1+2; 3 4; 5;`. What does it print?

<details>
<summary>Answer</summary>

`= 3`, then `  syntax error` (after `3` the parser expected an operator or `;` and saw `4`), then `  skipped to ';'` from the error production, then `= 5`. The `4` and the `;` after it are consumed by `error ';'`. Without the `error` production it prints `= 3` and `  syntax error` and stops with exit status 1.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/bison/err.y with INPUT 1+2; 3 4; 5; : = 3, syntax error, skipped to ';', = 5; upd noerr.y: = 3, syntax error, exit 1" h=bb1dff2b -->

</details>

<!-- q: idea=lr-error-recovery type=apply unseen="panic mode with A = E on ( id id ) * id" -->
5. Run panic mode on the SLR table with A = E only, on the input `( id id ) * id`. Where is the error, what is popped and skipped, and does the parse finish?

<details>
<summary>Answer</summary>

`0` s4, `0 4` s5; now state 5 with `id` next: ACTION[5, id] is blank. State 5 has no GOTO on E, so pop it; state 4 has GOTO[4, E] = 8. Skip the second `id`, which is not in FOLLOW(E) = { +, ), $ }, and stop at `)`. Push 8: the stack reads `( E`. Then s11, r5 (F → ( E )), r4, s7, s5, r6, r3 (T → T * F), r2, and accept after 1 error. The parser treated `( id id )` as `( E )`, so the `* id` after it was parsed normally.

</details>

## 4.8 Practice: the full LR workout

You can now run a shift-reduce parse, build the LR(0) collection, fill LR(0) and SLR tables, build LR(1) items and the CLR table, merge to LALR (or propagate its lookaheads), place each parser on the power ladder, run an operator-precedence parser, explain YACC's conflict rules and recover from a syntax error.

**Revise this**

- Shift-reduce parse a string, list the handles, and read the reductions as a reversed rightmost derivation (§4.1).
- Build the canonical LR(0) collection with CLOSURE and GOTO; count states and kernel items; say why viable prefixes are regular (§4.2).
- Run the LR driver from its configuration; fill the SLR table using FOLLOW; spot LR(0) and SLR conflicts (§4.3).
- Build LR(1) items with lookahead FIRST(βa) and the CLR table (§4.4).
- Merge same-core states into LALR, or propagate lookaheads between kernels; explain why only reduce/reduce conflicts can appear (§4.5).
- Recite the hierarchy and the state-count facts, with one grammar for each step of the ladder; place LL(1) on it (§4.6).
- Compute LEADING, TRAILING, the relations and the precedence functions, and run the operator-precedence parser; settle conflicts with `%left`, `%right`, `%nonassoc` and `%prec`; recover from errors by panic mode, phrase level and `error` (§4.7).

The tasks climb: two guided ones on grammars you have seen, three on your own, two where you look something up in a real tool, and a project that runs every method of the chapter on a grammar you have not seen. §4.9 then gives exam-format questions.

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
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_etf.py SLR trace of ( id ): 10 rows, 6 reductions, GOTO[4, E] = 8" h=14c82c01 -->

</details>

<!-- q: idea=lr0-table type=decide unseen="postfix S S + grammar" wrong="a complete item beside any other item is always a conflict" -->
**Task 3 (on your own).** The grammar `S → S S + | S S * | a` writes expressions in postfix: `a a +` is "a plus a". Build its LR(0) collection. How many states? Is the grammar LR(0)? Then trace `a a + a *` with the LR(0) table.

<details>
<summary>Answer</summary>

Productions: (0) S' → S, (1) S → S S +, (2) S → S S *, (3) S → a.

```text
I0: S' → ·S   S → ·S S +   S → ·S S *   S → ·a
I1 = GOTO(I0, S): S' → S·   S → S·S +   S → S·S *   + closure: S → ·S S +, S → ·S S *, S → ·a
I2 = GOTO(I0, a): S → a·
I3 = GOTO(I1, S): S → S S·+   S → S S·*   S → S·S +   S → S·S *   + closure: S → ·S S +, S → ·S S *, S → ·a
I4 = GOTO(I3, +): S → S S +·
I5 = GOTO(I3, *): S → S S *·
```

GOTO(I1, a) = GOTO(I3, a) = I2, GOTO(I3, S) = I3. **6 states.**

**LR(0): yes.** I2, I4 and I5 each hold one complete item and nothing else. I1 holds `S' → S·` beside shift items, but that item means accept, which goes only under `$`, and I1 shifts only `a`: no cell gets two entries. (This is the exception noted in §4.3; forgetting it gives the wrong answer "not LR(0)".)

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | a a + a * $ | s2 |
| 0 2 | a | a + a * $ | r3: S → a |
| 0 1 | S | a + a * $ | s2 |
| 0 1 2 | S a | + a * $ | r3: S → a |
| 0 1 3 | S S | + a * $ | s4 |
| 0 1 3 4 | S S + | a * $ | r1: S → S S + |
| 0 1 | S | a * $ | s2 |
| 0 1 2 | S a | * $ | r3: S → a |
| 0 1 3 | S S | * $ | s5 |
| 0 1 3 5 | S S * | $ | r2: S → S S * |
| 0 1 | S | $ | accept |

<!-- checked: how=run date=2026-11-29 ref="throwaway script grammar.py: S → A A 7 LR(0)/10 LR(1)/7 LALR; postfix grammar 6 states, LR(0), trace a a + a *; E → E+E|E*E|id 7 states, 4 s/r conflicts in 2 states, also in CLR" h=5dedfdf7 -->

</details>

<!-- q: idea=sr-conflict type=decide -->
**Task 4 (on your own).** For `E → E + E | E * E | id`, how many LR(0) states are there, and in how many states are there conflicts? How does YACC with `%left '+'` then `%left '*'` settle each conflict?

<details>
<summary>Answer</summary>

7 LR(0) states. Two states have conflicts: the one with `E → E + E·` and the one with `E → E * E·`, each also containing `E → E· + E` and `E → E· * E`. That is 4 shift/reduce conflicts (on `+` and `*` in each), and no grammar-only method (SLR, LALR, CLR) removes them, because the grammar is ambiguous.

YACC: in the `E + E·` state, on `+`: same precedence, `%left` → reduce; on `*`: `*` is higher → shift. In the `E * E·` state, on `+`: `*` is higher than `+` → reduce; on `*`: same, left → reduce.

</details>

<!-- q: idea=yacc-resolution type=recall look="the Bison manual, chapter 'The Bison Parser Algorithm' (shift/reduce and reduce/reduce conflicts) and the %expect declaration" -->
**Task 5 (find it yourself).** This book told you YACC's defaults; now check them in the tool's own documentation. In the Bison manual (it ships with Bison and is online at gnu.org), find: (a) which production wins a reduce/reduce conflict that precedence cannot settle; (b) the declaration that tells Bison how many shift/reduce conflicts your grammar is *meant* to have, so that it stops warning about them; (c) what Bison does when the number you declared is wrong.

<details>
<summary>Answer</summary>

(a) The production that appears first in the grammar file, as §4.5's Bison run showed with its "rule useless in parser due to conflicts" warning. (b) `%expect N`, for example `%expect 1` for the one dangling-else conflict of a C-like grammar. (c) It is an error, not a warning: with `%expect 0` on the subtraction grammar of §4.7, Bison 3.8.2 printed `error: shift/reduce conflicts: 1 found, 0 expected` and produced no parser. The manual also describes `%expect-rr` for reduce/reduce conflicts; in Bison 3.8.2 it applies only to GLR parsers (generalized LR, which follow several parses at once where the table has a conflict), and on an ordinary LALR grammar Bison warns `%expect-rr applies only to GLR parsers` and still reports the conflicts. The point of `%expect` is that a *new* conflict, added by a later grammar change, still gets reported.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch4rev/sub0.y (%expect 0: error, exit 1, no .c) and rrx.y (%expect-rr 2 on LALR: warning, 2 r/r still reported), Bison 3.8.2" h=030c077e -->

</details>

<!-- q: idea=operator-precedence type=apply unseen="E → E - E | E ^ E | ( E ) | id with right-associative ^" wrong="every operator is left associative" -->
**Task 6 (on your own).** Take `E → E - E | E ^ E | ( E ) | id`, where `^` (power) binds tighter than `-`, `-` is left associative and `^` is right associative. Write the operator-precedence relations for `id`, `-`, `^`, `(`, `)` and `$` from these rules, then parse `id - id ^ id ^ id`. Which `^` is reduced first?

<details>
<summary>Answer</summary>

From precedence and associativity (the way §13.3 Q7 builds its table): a higher operator on the stack ⋗ a lower next one, and a lower ⋖ a higher; for equal operators, left associative gives ⋗ (reduce first) and right associative gives ⋖ (shift first). Operands and brackets follow the usual rules: `$` and every operator ⋖ `id` and `(`; `id` and `)` ⋗ every operator, `)` and `$`; `(` ⋖ everything but `)` and `$`, and `( ≐ )`.

| | id | - | ^ | ( | ) | $ |
|---|---|---|---|---|---|---|
| id | | ⋗ | ⋗ | | ⋗ | ⋗ |
| - | ⋖ | ⋗ | ⋖ | ⋖ | ⋗ | ⋗ |
| ^ | ⋖ | ⋗ | ⋖ | ⋖ | ⋗ | ⋗ |
| ( | ⋖ | ⋖ | ⋖ | ⋖ | ≐ | |
| ) | | ⋗ | ⋗ | | ⋗ | ⋗ |
| $ | ⋖ | ⋖ | ⋖ | ⋖ | | accept |

The one cell to notice is `^ ⋖ ^`: right associativity means "shift the second `^` before reducing the first". (The same table comes out of LEADING and TRAILING for the layered grammar `E → E - T | T`, `T → F ^ T | F`, `F → ( E ) | id`.)

| Stack | Input | Relation | Action |
|---|---|---|---|
| $ | id - id ^ id ^ id $ | $ ⋖ id | shift |
| $ id | - id ^ id ^ id $ | id ⋗ - | reduce `id` |
| $ N | - id ^ id ^ id $ | $ ⋖ - | shift |
| $ N - | id ^ id ^ id $ | - ⋖ id | shift |
| $ N - id | ^ id ^ id $ | id ⋗ ^ | reduce `id` |
| $ N - N | ^ id ^ id $ | - ⋖ ^ | shift |
| $ N - N ^ | id ^ id $ | ^ ⋖ id | shift |
| $ N - N ^ id | ^ id $ | id ⋗ ^ | reduce `id` |
| $ N - N ^ N | ^ id $ | ^ ⋖ ^ | shift |
| $ N - N ^ N ^ | id $ | ^ ⋖ id | shift |
| $ N - N ^ N ^ id | $ | id ⋗ $ | reduce `id` |
| $ N - N ^ N ^ N | $ | ^ ⋗ $ | reduce `N ^ N` |
| $ N - N ^ N | $ | ^ ⋗ $ | reduce `N ^ N` |
| $ N - N | $ | - ⋗ $ | reduce `N - N` |
| $ N | $ | | accept |

7 shifts, 7 reductions. The **second** `^` (the right one) is reduced first, so the grouping is `id - (id ^ (id ^ id))`. If you wrote `^ ⋗ ^`, the parser would reduce `N ^ N` at the second `^` and build `(id ^ id) ^ id`, which is wrong for powers.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u2.py: relations from precedence and associativity (29 + accept), equal to LEADING/TRAILING of E -> E - T | T, T -> F ^ T | F, F -> ( E ) | id; trace id - id ^ id ^ id 7 shifts, 7 reductions, right ^ first" h=8a2d4c34 -->

</details>

<!-- q: idea=parser-hierarchy type=recall look="bison -v --report=itemset, the .output file" unseen="Bison's extra $end state" -->
**Task 7 (find it yourself).** Write the expression grammar as a Bison file (`%token ID`, then `e : e '+' t | t ;` and so on) and run `bison -v --report=itemset` on it. Find in the `.output` file: (a) how many states Bison lists, and why one more than Figure 4.2a; (b) what the line `$default  reduce using rule 4 (t)` in a state means, and what it implies about when Bison's parser notices an error.

<details>
<summary>Answer</summary>

(a) **13** states, numbered 0 to 12. Bison's rule 0 is `$accept: e $end`: its augmented production also shifts the end marker, so there is one state after `$end` has been shifted, which holds `$accept: e $end .` with the action `$default  accept`. Subtract it and you have the textbook's 12 (§4.6). Bison also numbers its states in its own order, so its state 5 is not the book's I5.

(b) `$default` means "whatever the next token is". In a state whose only action is one reduce, Bison does not store a column per token; it reduces without looking. This is a **default reduction**, and it is why Bison, like the LALR table of §4.5, may make a few reductions before reaching a state where the bad token meets a real error entry. The error is still found before that token is shifted. Where to look next time: the `.output` file is the table you would have built by hand, item sets and all, so it is the place to check a hand-built automaton.
<!-- checked: how=run date=2026-11-29 ref="bison 3.8.2 -v --report=itemset on scratch/ch04/bison/etf.y: 13 states; rule 0 $accept: e $end; state 7 '$accept: e $end .' $default accept; state 5 't: f .' $default reduce using rule 4 (t)" h=77dec61f -->

</details>

<!-- q: idea=lalr type=build unseen="S → A a | b A c | d c | b d a grammar" -->
**Task 8 (chapter project).** Take the grammar

```text
S → A a | b A c | d c | b d a        A → d
```

Do the full workout: augment and number it, build the LR(0) collection, decide whether it is LR(0) and SLR(1), then build the LR(1) states that matter, count the LR(1) and LALR states, write the LALR table, and trace `b d c`. You are done when the checklist is all yes.

<!-- checklist: id=lr-workout -->
- [ ] The grammar is augmented and its 6 productions, (0) to (5), are numbered.
- [ ] The LR(0) collection has 11 states, listed with their kernels.
- [ ] FOLLOW(A) is written out, with the production each member comes from.
- [ ] You found exactly two states with an SLR shift/reduce conflict, and named the token of each.
- [ ] In the LR(1) versions of those two states, `A → d·` carries a single lookahead that is not the shifted token.
- [ ] You compared LR(1) and LALR state counts and said why they are equal here.
- [ ] The LALR trace of `b d c` ends in accept after 2 reductions.

<details>
<summary>Answer</summary>

Productions: (0) S' → S, (1) S → A a, (2) S → b A c, (3) S → d c, (4) S → b d a, (5) A → d.

LR(0) states:

```text
I0: S' → ·S   S → ·A a   S → ·b A c   S → ·d c   S → ·b d a   A → ·d
I1 = GOTO(I0, S):  S' → S·
I2 = GOTO(I0, A):  S → A·a
I3 = GOTO(I0, b):  S → b·A c   S → b·d a   + closure: A → ·d
I4 = GOTO(I0, d):  S → d·c     A → d·
I5 = GOTO(I2, a):  S → A a·
I6 = GOTO(I3, A):  S → b A·c
I7 = GOTO(I3, d):  S → b d·a   A → d·
I8 = GOTO(I4, c):  S → d c·
I9 = GOTO(I6, c):  S → b A c·
I10 = GOTO(I7, a): S → b d a·
```

**11 states.** Not LR(0): I4 has a complete item and a shift on `c`; I7 has a complete item and a shift on `a`.

FOLLOW(A): `a` from `S → A a`, `c` from `S → b A c`. FOLLOW(A) = { a, c }. SLR writes r5 under `a` and `c` in both I4 and I7. In I4, `c` is also shifted (to I8): **conflict on `c`**. In I7, `a` is also shifted (to I10): **conflict on `a`**. Not SLR(1).

LR(1): in I0, `[S → ·A a, $]` gives A's item the lookahead FIRST(a $) = { a }, so `[A → ·d, a]`. GOTO(I0, d) = I4 = `{ [S → d·c, $], [A → d·, a] }`: reduce on `a`, shift on `c`. No conflict. In I3, `[S → b·A c, $]` gives `[A → ·d, c]`, so I7 = `{ [S → b d·a, $], [A → d·, c] }`: reduce on `c`, shift on `a`. No conflict. Every other LR(1) item carries the lookahead `$`. The canonical collection has **11 states**: no two share a core, so nothing is split and nothing merges. LALR also has **11 states** and no conflict. The grammar is **LALR(1) and LR(1), but not SLR(1)**: FOLLOW(A) mixes the `a` that follows A at the start of a statement with the `c` that follows it after `b`.

LALR (= CLR) table:

| State | a | b | c | d | $ | S | A |
|---|---|---|---|---|---|---|---|
| 0 | | s3 | | s4 | | 1 | 2 |
| 1 | | | | | acc | | |
| 2 | s5 | | | | | | |
| 3 | | | | s7 | | | 6 |
| 4 | r5 | | s8 | | | | |
| 5 | | | | | r1 | | |
| 6 | | | s9 | | | | |
| 7 | s10 | | r5 | | | | |
| 8 | | | | | r3 | | |
| 9 | | | | | r2 | | |
| 10 | | | | | r4 | | |

<!-- checked: how=run date=2026-11-29 ref="throwaway script grammar.py and lr1show.py on Task 8 (formerly Task 6): 11 LR(0) states, SLR conflicts (4,c) and (7,a), 11 LR(1) = 11 LALR states, no conflict, table entry by entry; b d c accepts after 2 reductions" h=746565f0 -->

Trace of `b d c`:

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | b d c $ | s3 |
| 0 3 | b | d c $ | s7 |
| 0 3 7 | b d | c $ | r5: A → d |
| 0 3 6 | b A | c $ | s9 |
| 0 3 6 9 | b A c | $ | r2: S → b A c |
| 0 1 | S | $ | accept |

In state 7 the next token `c` is the lookahead of `[A → d·, c]`, so the `d` becomes an A. Had the input been `b d a`, state 7 would have shifted the `a` instead and reduced by production 4.

</details>

## 4.9 Question bank

This bank is for the week before the exam. Its grammars and inputs are new: none of them appears earlier in the chapter, so you cannot answer from memory of a worked example. A few deliberately build on the chapter's own tables (the E/T/F SLR table, the operator-precedence relations of §4.7) and ask something the text did not. The essay items ask for the standard definitions, constructions and tables, as real papers do. The GATE items follow the three GATE formats (MCQ, MSQ, NAT); §12.1 explains how each is marked, so read that first if you have not. The semester items come in two sizes: short answers worth 2 to 5 marks, and long answers worth 10 to 16, each with the skeleton to write first and a full model answer.

Each question shows its format, marks, difficulty (★ quick, ★★ standard, ★★★ the kind that separates the top of the class) and the section it tests. Every answer gives the result, the method and the trap: the wrong answer an examiner hopes you will choose, and why it is tempting. Every number here was computed by a program or a real Bison run, not by hand. Write your answer before you open one.

Seven small grammars recur, with these names:

```text
Ga:  E → E + n | E * n | n
Gb:  S → ( S ) | a
Gc:  S → A a | B b          A → c        B → c
Gd:  S → A a | b A c | B c | b B a        A → d        B → d
Ge:  S → ( S ) S | ε
Gf:  S → a S B | d          B → b
Gg:  S → S * E | E          E → F + E | F          F → id
```

### GATE-style: MCQ (one correct option)

<!-- q: idea=handle type=apply unseen="Ga: E → E + n | E * n | n" wrong="the operators keep their usual precedence" -->
**Q1** (MCQ, 1 mark, ★, §4.1) A bottom-up parser for Ga reduces `n + n * n`. The handles, in the order they are reduced, are

- (A) `n`, `E + n`, `E * n`
- (B) `n`, `n`, `n`
- (C) `n`, `E + n`, `n`, `E * n`
- (D) `n + n`, `E * n`

<details>
<summary>Answer</summary>

**(A).** The rightmost derivation is E ⇒ E * n ⇒ E + n * n ⇒ n + n * n; undo it from the right: `n` by E → n, then `E + n`, then `E * n`. An SLR run takes 5 shifts and 3 reductions. Trap (C): the second and third `n` are never handles on their own, because they are shifted onto an `E +` or `E *` and reduced together with it. Note what the grammar does to meaning: both operators sit on one level and recurse on the left, so `+` is done first, `(n + n) * n`. The usual precedence of `*` comes from the layering of E/T/F, not from the symbol.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py: Ga SLR trace of n + n * n: 5 shifts, reductions E → n, E → E + n, E → E * n" h=628434fb -->

</details>

<!-- q: idea=handle type=recall wrong="any matching body is a handle" -->
**Q2** (MCQ, 1 mark, ★, §4.1) A handle of a right-sentential form γ is

- (A) any substring of γ that matches the body of a production
- (B) the leftmost substring of γ that matches the body of a production
- (C) a production A → β together with the position in γ where β is replaced by A to give the previous form of a rightmost derivation
- (D) the rightmost nonterminal of γ

<details>
<summary>Answer</summary>

**(C)** (Dragon Book 4.5.2). A handle is defined by the derivation, not by matching. (A) is §4.1's "reduce because it matches" mistake: in `E + T * F`, the lone `F` matches T → F but is not the handle. (B) fails on the same form: the leftmost match is `E + T` (E → E + T), and reducing it gives `E * F`, which no rightmost derivation produces. (D) confuses the handle with what a *leftmost*-style parser expands.

</details>

<!-- q: idea=handle type=decide wrong="the stack may hold any string of grammar symbols" -->
**Q3** (MCQ, 1 mark, ★, §4.1, §4.2) At every step of a correct shift-reduce parse, the contents of the stack form

- (A) a viable prefix
- (B) a handle
- (C) a right-sentential form
- (D) a string of terminals

<details>
<summary>Answer</summary>

**(A).** The stack is always a prefix of a right-sentential form that does not go past the right end of its handle: a viable prefix, which is why a finite automaton can track it (§4.2). (B): a handle is on top only just before a reduce, and it is the top part, not the whole stack. (C): the stack *followed by the rest of the input* is a right-sentential form; the stack alone usually is not. (D): reductions put nonterminals on the stack.

</details>

<!-- q: idea=closure-goto type=apply unseen="Gg: S → S * E | E, E → F + E | F, F → id" -->
**Q4** (MCQ, 2 marks, ★★, §4.2) In the canonical LR(0) collection of Gg (augmented with S' → S), consider the items (i) `S → S * ·E`, (ii) `E → F ·+ E`, (iii) `E → F + ·E`. Which of them occur together in one state?

- (A) (i) and (ii)
- (B) (ii) and (iii)
- (C) (i) and (iii)
- (D) no two of them

<details>
<summary>Answer</summary>

**(D).** The collection has 9 states. (i) is the kernel of GOTO(I1, `*`) = {S → S * ·E, E → ·F + E, E → ·F, F → ·id}. (ii) is in GOTO(I0, F) = {E → F·+ E, E → F·}. (iii) is the kernel of GOTO(I3, `+`) = {E → F + ·E, E → ·F + E, E → ·F, F → ·id}. Three different states. Trap (C): both (i) and (iii) have the dot before E and the same closure, so they look like one state; but the kernels differ (one came over `*`, the other over `+`), and a state is decided by its kernel.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py Gg: 9 LR(0) states; I5 = S → S * .E + closure, I3 = E → F .+ E, E → F ., I6 = E → F + .E + closure" h=38b758c8 -->

</details>

<!-- q: idea=sr-conflict type=decide unseen="Gc: S → A a | B b, A → c, B → c" wrong="two complete items always mean a conflict" -->
**Q5** (MCQ, 2 marks, ★★, §4.3) Gc is

- (A) LR(0) and SLR(1)
- (B) SLR(1) but not LR(0)
- (C) LR(0) but not SLR(1)
- (D) neither LR(0) nor SLR(1)

<details>
<summary>Answer</summary>

**(B).** GOTO(I0, c) = {A → c·, B → c·}: two complete items, so the LR(0) table writes both reduces in every column, a reduce/reduce conflict in all four. SLR reduces A → c only under FOLLOW(A) = {a} and B → c only under FOLLOW(B) = {b}: disjoint, no conflict. (C) is impossible, since every LR(0) grammar is SLR(1). Trap (D): "two complete items in one state" is a conflict only if their reduce columns overlap.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py Gc: 7 LR(0) states; LR(0) r/r in state 4 on a, b, c, $; SLR clean; FOLLOW(A) = {a}, FOLLOW(B) = {b}" h=4a8e2b43 -->

</details>

<!-- q: idea=lr1-item type=apply unseen="Gd: S → A a | b A c | B c | b B a, A → d, B → d" wrong="the LR(1) lookahead equals FOLLOW" -->
**Q6** (MCQ, 2 marks, ★★, §4.4) In I0 of the canonical LR(1) collection of Gd, the item with core `A → ·d` carries the lookahead set

- (A) {a, c}
- (B) {a}
- (C) {$}
- (D) {a, c, $}

<details>
<summary>Answer</summary>

**(B).** In I0 the only item with the dot before A is `[S → ·A a, $]`; the closure gives A's item FIRST(a $) = {a}. The occurrence of A in `b A c` is not in I0, because its dot is still before `b`. Trap (A): {a, c} is FOLLOW(A), which is what SLR would use, and exactly why Gd's SLR table has conflicts (Q15).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py: Gd I0 = [S'→.S,$] [S→.A a,$] [S→.b A c,$] [S→.B c,$] [S→.b B a,$] [A→.d,a] [B→.d,c]" h=59c0d147 -->

</details>

<!-- q: idea=lalr type=decide wrong="states with different lookaheads cannot be merged" -->
**Q7** (MCQ, 2 marks, ★★, §4.5) Two LR(1) states of some grammar are P = {[X → p·X, p/q], [X → ·p X, p/q], [X → ·q, p/q]} and Q = {[X → p·X, $], [X → ·p X, $], [X → ·q, $]}. Which is true?

- (A) They cannot be merged, because their lookaheads differ.
- (B) They can be merged, but the merged state has a shift/reduce conflict.
- (C) They can be merged, but the merged state has a reduce/reduce conflict.
- (D) They can be merged, and the merged state has no conflict.

<details>
<summary>Answer</summary>

**(D).** The cores are equal, so LALR merges them, uniting the notes into p/q/$. No item in either state is complete, so there is nothing to reduce and nothing to clash. Trap (A): merging goes by core, with the lookaheads rubbed out; differing lookaheads are the whole reason twins exist. (These are the CC grammar's I3 and I6 with other letters.)

</details>

<!-- q: idea=merge-conflict type=decide wrong="LALR merging can create shift/reduce conflicts" -->
**Q8** (MCQ, 1 mark, ★, §4.5) The LALR(1) parser of a grammar G has a shift/reduce conflict if and only if

- (A) the SLR(1) parser for G has one
- (B) the canonical LR(1) parser for G has one
- (C) the LR(0) parser for G has one
- (D) G is ambiguous

<details>
<summary>Answer</summary>

**(B).** Merging cannot create a shift/reduce conflict (§4.5: the shift comes with the core, so the twin that brought the reduce already had both moves), and it cannot remove one either, since every LR(1) item survives into the merged state. (A) and (C) go only one way: SLR and LR(0) can have shift/reduce conflicts that LALR does not (the pointer grammar, E/T/F). (D): an ambiguous grammar has *some* conflict, not necessarily a shift/reduce one, and an unambiguous grammar can have one too.

</details>

<!-- q: idea=parser-hierarchy type=apply unseen="Gb: S → ( S ) | a" wrong="no conflicts means no splitting" -->
**Q9** (MCQ, 2 marks, ★★, §4.4 to §4.6) For Gb, let n₁, n₂ and n₃ be the numbers of states of its SLR(1), canonical LR(1) and LALR(1) parsers. Then

- (A) n₁ < n₂ < n₃
- (B) n₁ = n₃ < n₂
- (C) n₁ = n₂ = n₃
- (D) n₁ > n₃ > n₂

<details>
<summary>Answer</summary>

**(B)**: 6, 10 and 6. The LR(0) states are I0, after S, after `(`, after `a`, after `( S` and after `( S )`. In LR(1), the states after `(`, `a`, `( S` and `( S )` come twice: at the top level (a finished S is followed by `$`) and inside brackets (followed by `)`). 2 + 4 × 2 = 10. LALR merges the pairs back: 6, the SLR count. Trap (C): the grammar has no conflict at all, so it is tempting to think LR(1) needs no extra states; but splitting follows contexts, not conflicts.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py Gb: LR0 6, LR1 10, LALR 6, no conflicts" h=4e153868 -->

</details>

<!-- q: idea=yacc-resolution type=predict unseen="%nonassoc '<'" wrong="%nonassoc groups like %left" -->
**Q10** (MCQ, 1 mark, ★, §4.7) A Bison grammar has `%nonassoc '<'` and `e : e '<' e | NUM ;`. On the input `1<2<3`, the parser

- (A) groups it as `(1<2)<3`
- (B) groups it as `1<(2<3)`
- (C) reports a syntax error at the second `<`
- (D) cannot be built: Bison reports a conflict

<details>
<summary>Answer</summary>

**(C).** In the state with `e '<' e·` and the next token `'<'`, rule and token have the same precedence, and `%nonassoc` turns that cell into an error entry. Bison 3.8.2 accepted `1<2` and printed `syntax error` for `1<2<3`. (D): there is no warning at all; the declaration settles the conflict. (A) is what `%left` would do, (B) what `%right` would do.

</details>

<!-- q: idea=operator-precedence type=recall wrong="a grammar of operators is an operator grammar" -->
**Q11** (MCQ, 1 mark, ★, §4.7) Which grammar is an operator grammar?

- (A) E → E A E | id, A → + | *
- (B) S → S S | a
- (C) E → E + E | ε
- (D) E → E + T | T, T → id

<details>
<summary>Answer</summary>

**(D).** No ε-body and no two adjacent nonterminals. (A) has `E A E`, (B) has `S S`, (C) has an ε-body. Trap (A): it *describes* operators, and it becomes an operator grammar if you substitute A's bodies (E → E + E | E * E | id); as written it is not one.

</details>

<!-- q: idea=yacc-resolution type=predict wrong="the unary rule takes UMINUS's precedence automatically" -->
**Q12** (MCQ, 2 marks, ★★★, §4.7) A Bison file declares `%left '-'`, then `%left '*'`, then `%right UMINUS`, and has `e : e '-' e | e '*' e | '-' e | NUM`, with **no** `%prec` on the rule `'-' e`. Each action prints what it computes (`neg x` for the unary rule). For the input `-2*3`, the program

- (A) prints `neg 2`, then `-2 * 3`, then `= -6`
- (B) prints `2 * 3`, then `neg 6`, then `= -6`
- (C) reports a syntax error
- (D) is never built: Bison warns of a conflict and stops

<details>
<summary>Answer</summary>

**(B).** A rule's precedence is that of its last terminal, so `'-' e` gets `'-'`'s precedence, lower than `'*'`. In `- 2·` with `*` next the token wins: shift, and the product is formed first, `-(2*3)`. Bison 3.8.2 printed no warning in a default run (only `-Wall` says `useless precedence and associativity for UMINUS`). With `%prec UMINUS` on the rule the output is (A). Trap: both give −6, so a test of the value alone would pass; the grouping is still wrong.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/bison/neg0.y and neg.y, Bison 3.8.2: no %prec -> 2 * 3, neg 6, = -6, no warning by default; %prec -> neg 2, -2 * 3, = -6" h=656cf74b -->

</details>

<!-- q: idea=lr-error-recovery type=recall wrong="panic mode skips to FIRST(A)" -->
**Q13** (MCQ, 1 mark, ★, §4.7) In panic-mode recovery for an LR parser, after popping the stack down to a state s that has a GOTO on a chosen nonterminal A, the parser discards input tokens until it finds

- (A) a token in FIRST(A)
- (B) a token in FOLLOW(A)
- (C) the end marker `$`
- (D) a token with a shift entry in state s

<details>
<summary>Answer</summary>

**(B)**, then pushes GOTO[s, A] (Dragon Book 4.8.3). The parser pretends that a whole A, containing the error, has just been read, so the next token must be one that can follow an A. Trap (A): FIRST(A) is what a parser would look for to *start* an A, but the A is assumed finished. (C) would throw away the rest of the program. (D) mixes up the state below the A with the state after it.

</details>

### GATE-style: MSQ (one or more correct options)

<!-- q: idea=parser-hierarchy type=decide wrong="every LL(1) grammar is SLR(1)" -->
**Q14** (MSQ, 2 marks, ★★, §4.6) Which of these are TRUE?

- (A) Every LR(0) grammar is SLR(1).
- (B) Every LL(1) grammar is SLR(1).
- (C) A grammar can have a conflict-free canonical LR(1) table and an LALR(1) table with reduce/reduce conflicts.
- (D) Every unambiguous grammar is LR(1).

<details>
<summary>Answer</summary>

**(A) and (C).** (A): SLR writes a subset of LR(0)'s reduce entries on the same automaton. (C): Example 4.58 and Gd (Q15). (B) is false: §4.6's grammar and `S → A a A b | B b B a`, `A → ε`, `B → ε` are LL(1) and not SLR(1). (D) is false: the even-length palindromes `S → a S a | b S b | ε` are unambiguous, but the language is not deterministic context-free (the parser cannot know where the middle is), so no grammar for it is LR(k) for any k. Trap (D): "unambiguous" is necessary for LR, never sufficient.
<!-- checked: how=known date=2026-11-29 ref="even-length palindromes {w wᴿ} are context-free but not deterministic context-free (standard result, Hopcroft-Ullman); hence no LR(k) grammar" h=2c431c31 -->

</details>

<!-- q: idea=merge-conflict type=decide unseen="Gd: S → A a | b A c | B c | b B a, A → d, B → d" -->
**Q15** (MSQ, 2 marks, ★★, §4.3 to §4.5) Gd is

- (A) LR(0)
- (B) SLR(1)
- (C) LALR(1)
- (D) canonical LR(1)

<details>
<summary>Answer</summary>

**(D) only.** LR(0): GOTO(I0, d) = {A → d·, B → d·}, reduce/reduce in every column. SLR: FOLLOW(A) = FOLLOW(B) = {a, c}, so both reduces land under a and c. Canonical LR(1): 13 states and no conflict; after `d` the state is {[A → d·, a], [B → d·, c]}, after `b d` it is {[A → d·, c], [B → d·, a]}. LALR: those two share a core, merge into {[A → d·, a/c], [B → d·, a/c]}, and get reduce/reduce on a and c (12 states). Trap (C): the grammar looks like the pointer grammar's kind of case, "LR(1) cures SLR", but here the cure is undone by merging, as in Example 4.58.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py Gd: LR0 12 states, LR0 r/r in state 5 everywhere, SLR r/r on a, c; LR1 13 no conflict; LALR 12, r/r on a and c" h=2ad05d77 -->

</details>

<!-- q: idea=slr-table type=apply unseen="Ge: S → ( S ) S | ε" wrong="an ε-production makes SLR fail" -->
**Q16** (MSQ, 2 marks, ★★, §4.3) For Ge, augmented with S' → S and numbered (1) S → ( S ) S, (2) S → ε, which are TRUE?

- (A) The LR(0) table has a shift/reduce conflict under `(` in state I0.
- (B) The SLR(1) table has a conflict.
- (C) In the SLR(1) table, ACTION[0, )] is "reduce by S → ε".
- (D) The LR(0) automaton has 6 states.

<details>
<summary>Answer</summary>

**(A), (C) and (D).** I0 = {S' → ·S, S → ·( S ) S, S → ·} holds a complete item next to a shift on `(`, and LR(0) writes the reduce under `(` too; the same happens in I2 and I4. FOLLOW(S) = { ), $ }, so SLR writes r2 only under `)` and `$`: no clash, so (B) is false, and (C) holds. The states are I0, I1 (S' → S·), I2 (after `(`), I3 (`( S·) S`), I4 (`( S )·S`) and I5 (`( S ) S·`): 6. Trap: counting a separate state for `S → ·`; it lives inside I0, I2 and I4.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py Ge: 6 LR(0) states, LR(0) s/r under ( in states 0, 2, 4; SLR clean; FOLLOW(S) = {), $}" h=a6822000 -->

</details>

<!-- q: idea=yacc-resolution type=recall wrong="Bison refuses grammars with conflicts" -->
**Q17** (MSQ, 2 marks, ★★, §4.7, §4.8) Bison 3.8.2, given a grammar with conflicts and **no** precedence declarations. Which are TRUE?

- (A) A shift/reduce conflict is resolved as shift.
- (B) A reduce/reduce conflict is resolved in favour of the rule that comes first in the file.
- (C) Bison refuses to write a parser while conflicts remain.
- (D) With `%expect N` and the wrong N, Bison reports an error and writes no parser.

<details>
<summary>Answer</summary>

**(A), (B) and (D).** The subtraction grammar of §4.7 got a warning, `1 shift/reduce conflict`, and a working parser that shifted. Example 4.58 got `2 reduce/reduce conflicts` and `rule useless in parser due to conflicts` for the later rule. With `%expect 0` on the subtraction grammar Bison printed `error: shift/reduce conflicts: 1 found, 0 expected` and stopped with exit status 1. (C) is false: conflicts are warnings, which is exactly why they are dangerous.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/bison sub.y (1 s/r, builds), rr.y (2 r/r, rule useless), sub0.y (%expect 0: error, exit 1), Bison 3.8.2" h=fa7a119b -->

</details>

<!-- q: idea=lalr type=decide unseen="Gf: S → a S B | d, B → b, input a d b b" wrong="LALR may shift an erroneous token" -->
**Q18** (MSQ, 2 marks, ★★★, §4.5) Compared with the canonical LR(1) parser of the same grammar, an LALR(1) parser

- (A) may have fewer states
- (B) may have a shift/reduce conflict that the canonical parser lacks
- (C) may have a reduce/reduce conflict that the canonical parser lacks
- (D) may make some reductions on an erroneous input before reporting the error, but never shifts the erroneous token

<details>
<summary>Answer</summary>

**(A), (C) and (D).** For Gf the canonical parser has 12 states and LALR 7 (A). Example 4.58 shows (C). On `a d b b`, the canonical parser stops after 1 reduction, at ACTION[9, b]; the LALR parser makes 3 reductions and stops at ACTION[1, b]: both on the second `b`, neither having shifted it (D). (B) is impossible (Q8).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py Gf: CLR 12 states, LALR 7; a d b b: CLR error at ACTION[9, b] after 1 reduction, LALR error at ACTION[1, b] after 3 reductions" h=4a4752d2 -->

</details>

### GATE-style: NAT (type the number)

<!-- q: idea=shift-reduce type=apply unseen="Gf, input a a d b b" wrong="count shifts too" -->
**Q19** (NAT, 1 mark, ★, §4.1) For Gf, how many reductions does a bottom-up parser make while accepting `a a d b b`?

<details>
<summary>Answer</summary>

**5.** One per interior node of the parse tree: S → d, B → b, S → a S B (inner), B → b, S → a S B (outer). Trap: adding the 5 shifts (10 moves), or forgetting that each `b` is first reduced to B on its own.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py: Gf a a d b b accepted with 5 reductions" h=5d99385d -->

</details>

<!-- q: idea=closure-goto type=apply wrong="closure adds items for every nonterminal in the grammar" -->
**Q20** (NAT, 1 mark, ★, §4.2) In the augmented expression grammar, I = {E → E + T·, T → T·* F}. How many items does GOTO(CLOSURE(I), `*`) contain?

<details>
<summary>Answer</summary>

**3**: T → T * ·F, F → ·( E ), F → ·id. CLOSURE(I) adds nothing (one dot is at the end, the other before a terminal). Moving the dot over `*` gives one kernel item with the dot before F, whose closure adds F's two items. Trap: also adding E- or T-items; nothing has the dot before E or T.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py N2: closure 2 items, goto on * 3 items" h=21b49df4 -->

</details>

<!-- q: idea=lr0-item type=apply unseen="Ge LR(0) state count" -->
**Q21** (NAT, 1 mark, ★★, §4.2) How many states does the LR(0) automaton of Ge have, counting I0?

<details>
<summary>Answer</summary>

**6** (listed in Q16). GOTO(I2, `(`) and GOTO(I4, `(`) both lead back to I2, which holds the same kernel `S → (·S ) S`. Trap: 7 or more, by making a state for `S → ·` or a new state for each `(`.

</details>

<!-- q: idea=lr1-item type=apply unseen="Gf LR(1) state count" -->
**Q22** (NAT, 2 marks, ★★, §4.4) How many states does the canonical LR(1) collection of Gf have?

<details>
<summary>Answer</summary>

**12.** The LR(0) automaton has 7. Every state except I0 and the accept state comes twice: once for the outermost S (lookahead `$`) and once for a nested S, which is always followed by its B, so lookahead `b`. 2 + 5 × 2 = 12. LALR merges them back to 7. Trap: 7, from assuming that a conflict-free grammar needs no splitting.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank.py Gf: LR0 7, LR1 12, LALR 7" h=fb1dfa8d -->

</details>

<!-- q: idea=slr-table type=apply unseen="Ga SLR reduce entries" wrong="accept counts as a reduce" -->
**Q23** (NAT, 2 marks, ★★, §4.3) How many reduce entries does the SLR(1) table of Ga contain?

<details>
<summary>Answer</summary>

**9.** FOLLOW(E) = { +, *, $ }. The complete items `E → n·`, `E → E + n·` and `E → E * n·` each sit alone in their own state, and each writes its reduce under the 3 tokens of FOLLOW(E): 3 × 3 = 9. Trap: counting the accept entry (it is not a reduce), or using all 4 columns as LR(0) would (12).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py: Ga SLR reduce entries 9; FOLLOW(E) = {+, *, $}" h=1e2ee373 -->

</details>

<!-- q: idea=lr1-item type=apply unseen="Gd I0 LR(1) items" -->
**Q24** (NAT, 2 marks, ★★, §4.4) How many LR(1) items does I0 of Gd contain, counting an item with two lookaheads as two items?

<details>
<summary>Answer</summary>

**7**: `[S' → ·S, $]`, the four S-items with `$`, `[A → ·d, a]` and `[B → ·d, c]`. Each of A and B gets one lookahead only (Q6). Trap: 9, by giving A and B the lookaheads {a, c} of FOLLOW.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py: Gd I0 7 items" h=19b3a6be -->

</details>

<!-- q: idea=operator-precedence type=apply unseen="id + ( id * id ) * id" wrong="the brackets are reduced one at a time" -->
**Q25** (NAT, 2 marks, ★★, §4.7) The operator-precedence parser of §4.7, with the full E/T/F relations (brackets included), parses `id + ( id * id ) * id`. How many reductions does it make?

<details>
<summary>Answer</summary>

**8** (and 9 shifts): `id` four times, `N * N` inside the brackets, `( N )`, the outer `N * N`, then `N + N`. The brackets cost one reduction, because `( ≐ )` keeps popping through `)` to `(`. Trap: 10 or 11, counting LR-style single-nonterminal steps (T → F, E → T) that the operator-precedence parser never makes.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u5.py: opp parser on id + ( id * id ) * id: 9 shifts, 8 reductions" h=97534be9 -->

</details>

<!-- q: idea=merge-conflict type=apply unseen="Gd LALR conflict entries" -->
**Q26** (NAT, 2 marks, ★★★, §4.5) How many entries of Gd's LALR(1) ACTION table hold a reduce/reduce conflict?

<details>
<summary>Answer</summary>

**2**: the merged state {[A → d·, a/c], [B → d·, a/c]}, under `a` and under `c`. The canonical table has 13 states and 0 conflicts; LALR has 12 states and these 2. Trap: 4, by counting each conflict once per merged twin; after the merge there is only one state.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py: Gd LALR R/R entries [(5,a), (5,c)]" h=ee703080 -->

</details>

### Semester: short answers

<!-- q: idea=lr0-item type=explain -->
**Q27** (4 marks, ★★, §4.1, §4.2) Define a viable prefix. Why does the stack of a shift-reduce parser always hold one, and why can a finite automaton recognise the viable prefixes of a grammar?

<details>
<summary>Answer</summary>

A **viable prefix** is a prefix of a right-sentential form that does not extend past the right end of that form's handle. The parser's stack, followed by the unread input, is always a right-sentential form, and the parser reduces as soon as a handle's right end reaches the top; so the stack never runs past a handle's end, and its contents are a viable prefix. Example: in E/T/F, `E + T *` is viable (it is on the stack before `60` is shifted), while `E *` is not.

Recognising them: make each LR(0) item a state of an NFA. Moving the dot over X is an X-transition; an item with the dot before a nonterminal B has ε-transitions to every `B → ·γ`; every state accepts. The paths from `S' → ·S` spell exactly the viable prefixes, so they form a **regular** language. The subset construction turns this NFA into a DFA whose states are ε-closures, which are exactly CLOSURE sets, and whose moves are GOTO: the LR(0) automaton (Figure 4.2b: 10 items of the CC grammar become 7 states). This is why an LR parser needs only a state number under each stack symbol.

</details>

<!-- q: idea=lr0-item type=explain wrong="non-kernel items must be stored" -->
**Q28** (3 marks, ★, §4.2) What are kernel and non-kernel items? Give an example, and say why parser generators store only kernels.

<details>
<summary>Answer</summary>

**Kernel items**: the start item `S' → ·S` and every item whose dot is not at the left end. **Non-kernel items**: the items with the dot at the left end other than `S' → ·S`; they are the ones CLOSURE adds. Example: I6 of E/T/F has the kernel `E → E + ·T` and the non-kernel items `T → ·T * F`, `T → ·F`, `F → ·( E )`, `F → ·id`. A state is fully determined by its kernel, because the rest is its closure and can be recomputed at any time; and two states are equal exactly when their kernels are equal. So storing kernels saves space: E/T/F's 12 states hold 34 items, only 16 of them kernel items. The efficient LALR construction (§4.5) also works on kernels alone.

</details>

<!-- q: idea=lr0-item type=explain wrong="augmenting only gives a start state" -->
**Q29** (2 marks, ★, §4.2) Why is the grammar augmented with a new start production S' → S before the LR automaton is built?

<details>
<summary>Answer</summary>

Two reasons. It gives the automaton one start item, `S' → ·S`, whose closure is I0. And it tells the parser when to stop: if S appears in a body (E/T/F has `E → E + T`), then "just reduced to S" does not mean the input is finished, since the S may be the left operand of a `+`. S' appears in no body, so the complete item `S' → S·` can only mean "the whole input is one S"; the table puts accept in that state, under `$` only.

</details>

<!-- q: idea=slr-table type=apply unseen="Gg LR(0) versus SLR row" -->
**Q30** (4 marks, ★★, §4.3) Explain how the reduce entries of an LR(0) table and an SLR(1) table differ. Illustrate with the state I3 = {E → F·+ E, E → F·} of Gg, productions numbered (1) S → S * E, (2) S → E, (3) E → F + E, (4) E → F, (5) F → id.

<details>
<summary>Answer</summary>

Both tables are built on the same LR(0) automaton and have the same shift and GOTO entries. They differ only in where a complete item `A → β·` in state i writes its reduce. **LR(0)** writes it under every terminal and `$`, without looking at the next token. **SLR(1)** writes it only under the terminals in FOLLOW(A), the tokens that can follow A somewhere in a sentence.

In I3, `E → F·+ E` shifts `+` (to I6) and `E → F·` is complete (production 4). LR(0) row 3: r4 under `id`, `*` and `$`, and **s6/r4** under `+`: a shift/reduce conflict, so Gg is not LR(0). For SLR, FOLLOW(E) = { *, $ } (E ends the bodies of S → S * E and S → E, and FOLLOW(S) = { *, $ }). Row 3: s6 under `+`, r4 under `*` and `$`, blank under `id`. No conflict: Gg is SLR(1). The `+` can never follow a finished E, and SLR's one look at the next token is enough to see it.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u5.py: Gg LR(0) conflict (3, +) s6/r4; FOLLOW(E) = {*, $}; SLR row 3: * r4, + s6, $ r4, id blank" h=ee5d0b9f -->

</details>

<!-- q: idea=merge-conflict type=explain wrong="LALR merging can create shift/reduce conflicts" -->
**Q31** (4 marks, ★★, §4.5) Prove that merging LR(1) states with a common core cannot introduce a shift/reduce conflict, and show by example that it can introduce a reduce/reduce conflict.

<details>
<summary>Answer</summary>

*No new shift/reduce.* Suppose the merged state has a conflict on a: some item `[A → α·, a]` asks to reduce on a, and some item `[B → β·aγ, b]` asks to shift a. The reduce item came from one of the merged LR(1) states, say J. The shift item's core `B → β·aγ` is in the common core, so J also contains `[B → β·aγ, c]` for some c. Then J itself shifts a and reduces on a: the conflict was already in the canonical LR(1) table. Merging adds lookaheads to reduce items only; shifts come from the core, which is unchanged.

*New reduce/reduce is possible.* Example 4.58, `S → a A d | b B d | a B e | b A e`, `A → c`, `B → c`. After `a c` the state is {[A → c·, d], [B → c·, e]}; after `b c` it is {[A → c·, e], [B → c·, d]}. Each is conflict-free. Their cores are equal, so LALR merges them into {[A → c·, d/e], [B → c·, d/e]}: reduce/reduce on d and on e (Figure 4.5b). The grammar is LR(1) but not LALR(1).

</details>

<!-- q: idea=precedence-function type=apply wrong="precedence functions detect every error the table does" -->
**Q32** (5 marks, ★★, §4.7) Construct precedence functions for the operator-precedence relations of `id`, `+`, `*` and `$` (`*` above `+`, both left associative). State one disadvantage of precedence functions.

<details>
<summary>Answer</summary>

*Relations* (§4.7): id ⋗ +, *, $; + ⋖ id, *; + ⋗ +, $; * ⋖ id; * ⋗ +, *, $; $ ⋖ id, +, *.

*Graph.* Nodes f_id, f_+, f_*, f_$, g_id, g_+, g_*, g_$ (no ≐, so nothing is merged). For a ⋗ b draw f_a → g_b; for a ⋖ b draw g_b → f_a: 14 arrows (Figure 4.7a). There is no cycle, so the functions exist. f(a) and g(a) are the lengths of the longest paths from f_a and g_a:

| | id | + | * | $ |
|---|---|---|---|---|
| f | 4 | 2 | 4 | 0 |
| g | 5 | 1 | 3 | 0 |

For example f(id) = 4 along f_id → g_* → f_+ → g_+ → f_$. Check: + ⋖ * since f(+) = 2 < g(*) = 3; * ⋗ + since 4 > 1.

*Disadvantage.* The table's blank (error) entries disappear: every pair of terminals compares as something. `id id` is a blank cell in the table, but f(id) = 4 < g(id) = 5 makes the parser shift the second `id`; the error is found only two moves later, when the handle `id N` matches no production. (Also: the functions may not exist at all, when the graph has a cycle.)

</details>

<!-- q: idea=lr-error-recovery type=explain -->
**Q33** (5 marks, ★★, §4.7) Explain error recovery in LR parsers: panic mode, phrase level and YACC's `error` token.

<details>
<summary>Answer</summary>

An LR parser detects an error when ACTION[s, a] is blank; it never shifts the erroneous token, so the error is reported at the right place (CLR before any reduction, SLR and LALR possibly after a few).

*Panic mode.* Choose some nonterminals A for major constructs (expression, statement, block). On an error, pop states until one, s, has a GOTO on some A; discard input until a token in FOLLOW(A); push GOTO[s, A] and continue. The parser pretends a whole A was read. Example with the E/T/F SLR table and `id + * id`: the error is at ACTION[6, *]. With A = T, nothing is popped or skipped, GOTO[6, T] = 9 is pushed and the parse finishes as if an operand had been there. With A = E only, `E +` is popped, `* id` is skipped, GOTO[0, E] = 1 is pushed, and the parser accepts.

*Phrase level.* Each blank cell gets its own error routine that repairs the input locally: e1 "missing operand" pushes an `id` state in states expecting an operand; e2 "missing operator" inserts `+`; e3 "unbalanced )" deletes it; e4 "missing )" inserts it. Precise, but written by hand, and each routine must make progress so the parser cannot loop.

*YACC's `error` token.* The grammar writer adds productions such as `stmt : error ';'`. On an error the parser pops to a state that can shift `error`, shifts it, discards tokens until one that can follow (`;`), and runs the action; `yyerrok` ends recovery mode at once (otherwise no new message is given until three tokens have been shifted). Example: `1+2*3; 4+*5; (6+7)*2;` prints `= 7`, `syntax error`, the error rule's message and `= 26`.

</details>

<!-- q: idea=yacc-structure type=explain -->
**Q34** (5 marks, ★★, §4.7) Describe the structure of a YACC specification, and the role of `%left`, `%right`, `%nonassoc` and `%prec` in resolving conflicts.

<details>
<summary>Answer</summary>

*Structure*: three parts separated by `%%`. (1) **Declarations**: C code in `%{ … %}` copied to the output; `%token` names; precedence lines. (2) **Rules**: productions written `head : body1 | body2 ;`, each body optionally followed by a C action run on reduction (`$$`, `$1` name values). (3) **Supporting C code**: `yylex()` returning token codes (0 at end) and setting `yylval`, `yyerror()`, and usually `main()` calling `yyparse()`. `bison -d file.y` writes `file.tab.c` (containing `yyparse`, the LALR driver and tables) and `file.tab.h` (token codes); `-y` uses the names `y.tab.c`, `y.tab.h` (Figure 4.7b).

*Precedence*: each `%left`, `%right` or `%nonassoc` line gives its tokens one precedence level, later lines higher. A rule gets the precedence of its last terminal, or of X if it ends with `%prec X`. In a shift/reduce conflict YACC compares the rule with the lookahead token: token higher → shift; rule higher → reduce; equal → `%left` reduces, `%right` shifts, `%nonassoc` makes it an error (so `1<2<3` is rejected). Without precedence the conflict defaults to shift; a reduce/reduce conflict goes to the earlier rule; both are reported. `%prec` exists for tokens with two roles: `'-' e %prec UMINUS` gives unary minus a higher precedence than `*`, so `-2*3` is `(-2)*3`.

</details>

### Semester: long answers

<!-- q: idea=slr-table type=apply unseen="Ge full SLR construction and trace of ( ) ( )" -->
**Q35** (12 marks, ★★, §4.2, §4.3) For the grammar S → ( S ) S | ε: construct the canonical collection of LR(0) items, show that the grammar is not LR(0), construct the SLR(1) parsing table, and show the moves of the parser on `( ) ( )`.

<details>
<summary>Answer</summary>

**Skeleton.** Augment and number → CLOSURE of the start item → GOTO on every symbol until no new state → LR(0) test → FOLLOW → SLR rules → table → trace → one line on ε-reductions.

**Model answer.**

*Augment and number.* (0) S' → S, (1) S → ( S ) S, (2) S → ε. The ε-production has one item, `S → ·`, which is complete.

*Canonical collection.*

```text
I0:              S' → ·S        S → ·( S ) S     S → ·
I1 = GOTO(I0,S): S' → S·
I2 = GOTO(I0,(): S → (·S ) S    S → ·( S ) S     S → ·
I3 = GOTO(I2,S): S → ( S·) S
I4 = GOTO(I3,)): S → ( S )·S    S → ·( S ) S     S → ·
I5 = GOTO(I4,S): S → ( S ) S·
GOTO(I2,() = GOTO(I4,() = I2
```

6 states. Whenever the dot stands before S, the closure brings in both S-items, including the complete `S → ·`.

*Not LR(0).* I0, I2 and I4 each hold the complete item `S → ·` and a shift on `(`. LR(0) writes r2 in every column, so ACTION[0, (], ACTION[2, (] and ACTION[4, (] each hold s2 and r2: three shift/reduce conflicts.

*FOLLOW.* `$` ∈ FOLLOW(S) (start symbol, through S' → S). In `S → ( S ) S`, the first S is followed by `)`, and the last S ends the body, so FOLLOW(S) ⊇ FOLLOW(S). FOLLOW(S) = { ), $ }.

*SLR table.* Shifts from the GOTO arrows on terminals; r2 only under FOLLOW(S); r1 in I5 under FOLLOW(S); accept in I1 under `$`.

| State | ( | ) | $ | S |
|---|---|---|---|---|
| 0 | s2 | r2 | r2 | 1 |
| 1 | | | acc | |
| 2 | s2 | r2 | r2 | 3 |
| 3 | | s4 | | |
| 4 | s2 | r2 | r2 | 5 |
| 5 | | r1 | r1 | |

No cell has two entries: the grammar is **SLR(1)**.

*Moves on `( ) ( )`.*

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | ( ) ( ) $ | s2 |
| 0 2 | ( | ) ( ) $ | r2: S → ε |
| 0 2 3 | ( S | ) ( ) $ | s4 |
| 0 2 3 4 | ( S ) | ( ) $ | s2 |
| 0 2 3 4 2 | ( S ) ( | ) $ | r2: S → ε |
| 0 2 3 4 2 3 | ( S ) ( S | ) $ | s4 |
| 0 2 3 4 2 3 4 | ( S ) ( S ) | $ | r2: S → ε |
| 0 2 3 4 2 3 4 5 | ( S ) ( S ) S | $ | r1: S → ( S ) S |
| 0 2 3 4 5 | ( S ) S | $ | r1: S → ( S ) S |
| 0 1 | S | $ | accept |

4 shifts and 5 reductions, three of them by S → ε. An ε-reduction pops |ε| = 0 states and pushes GOTO[top, S]: it makes an S out of nothing, which is how the empty insides and the empty tails of the brackets enter the tree.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py Ge: 6 LR(0) states, SLR table as shown, trace of ( ) ( ): accept, 4 shifts, 5 reductions (3 by S -> eps)" h=11f302df -->

</details>

<!-- q: idea=lalr type=apply unseen="Gf canonical LR(1) and LALR(1) tables, input a d b b" -->
**Q36** (16 marks, ★★★, §4.4, §4.5) For the grammar S → a S B | d, B → b: construct the canonical LR(1) collection and parsing table, then the LALR(1) table. Compare the behaviour of the two parsers on the input `a d b b`.

<details>
<summary>Answer</summary>

**Skeleton.** Augment and number → LR(1) item and CLOSURE rule → states with GOTOs → CLR table → cores and merge groups → LALR table → both traces → conclusion.

**Model answer.**

*Augment and number.* (0) S' → S, (1) S → a S B, (2) S → d, (3) B → b. FIRST(B) = { b }.

*Closure rule.* For `[A → α·Bβ, x]` add `[B → ·γ, y]` for every y in FIRST(βx). The important case: in `S → a·S B`, the inner S is followed by B, so its items get FIRST(B x) = { b }, whatever x is.

*Canonical LR(1) collection* (12 states):

```text
J0:              [S' → ·S, $]    [S → ·a S B, $]   [S → ·d, $]
J1 = GOTO(J0,S): [S' → S·, $]
J2 = GOTO(J0,a): [S → a·S B, $]  [S → ·a S B, b]   [S → ·d, b]
J3 = GOTO(J0,d): [S → d·, $]
J4 = GOTO(J2,a): [S → a·S B, b]  [S → ·a S B, b]   [S → ·d, b]
J5 = GOTO(J2,S): [S → a S·B, $]  [B → ·b, $]
J6 = GOTO(J2,d): [S → d·, b]
J7 = GOTO(J4,S): [S → a S·B, b]  [B → ·b, b]
J8 = GOTO(J5,B): [S → a S B·, $]
J9 = GOTO(J5,b): [B → b·, $]
J10 = GOTO(J7,B): [S → a S B·, b]
J11 = GOTO(J7,b): [B → b·, b]
GOTO(J4,a) = J4, GOTO(J4,d) = J6
```

*CLR table* (reduce only under the item's own lookahead):

| State | a | d | b | $ | S | B |
|---|---|---|---|---|---|---|
| 0 | s2 | s3 | | | 1 | |
| 1 | | | | acc | | |
| 2 | s4 | s6 | | | 5 | |
| 3 | | | | r2 | | |
| 4 | s4 | s6 | | | 7 | |
| 5 | | | s9 | | | 8 |
| 6 | | | r2 | | | |
| 7 | | | s11 | | | 10 |
| 8 | | | | r1 | | |
| 9 | | | | r3 | | |
| 10 | | | r1 | | | |
| 11 | | | r3 | | | |

No conflict: the grammar is LR(1).

*Merging.* Equal cores: J2/J4, J3/J6, J5/J7, J8/J10, J9/J11. Five pairs, so 12 − 5 = 7 LALR states, the LR(0) count. Name each merged state by its members:

| State | a | d | b | $ | S | B |
|---|---|---|---|---|---|---|
| 0 | s24 | s36 | | | 1 | |
| 1 | | | | acc | | |
| 24 | s24 | s36 | | | 57 | |
| 36 | | | r2 | r2 | | |
| 57 | | | s911 | | | 810 |
| 810 | | | r1 | r1 | | |
| 911 | | | r3 | r3 | | |

No conflict: the grammar is also LALR(1) (in fact LR(0): every complete item stands alone). Every split in the canonical collection came from context (outermost S followed by `$`, nested S followed by `b`), not from a conflict.

*Traces on `a d b b`* (one `b` too many):

Canonical LR(1):

| Stack | Input | Action |
|---|---|---|
| 0 | a d b b $ | s2 |
| 0 2 | d b b $ | s6 |
| 0 2 6 | b b $ | r2: S → d |
| 0 2 5 | b b $ | s9 |
| 0 2 5 9 | b $ | error: ACTION[9, b] blank |

LALR(1):

| Stack | Input | Action |
|---|---|---|
| 0 | a d b b $ | s24 |
| 0 24 | d b b $ | s36 |
| 0 24 36 | b b $ | r2: S → d |
| 0 24 57 | b b $ | s911 |
| 0 24 57 911 | b $ | r3: B → b |
| 0 24 57 810 | b $ | r1: S → a S B |
| 0 1 | b $ | error: ACTION[1, b] blank |

*Conclusion.* The canonical parser stops after 1 reduction: state 9 knows this `b` ends the *outermost* S, which only `$` may follow. The LALR state 911 has lost that knowledge (its note is b/$), so it reduces twice more before state 1 meets the `b`. Both stop at the same token, the second `b`, and neither shifts it. LALR uses 7 states instead of 12 and pays with later, but never wrong, error detection.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/c_bank2.py Gf: 12 LR(1) states and CLR table as shown; LALR groups 2/4, 3/6, 5/7, 8/10, 9/11, 7 states; a d b b: CLR error at ACTION[9, b] after 1 reduction, LALR error at ACTION[1, b] after 3" h=eada2f4e -->

</details>

<!-- q: idea=operator-precedence type=apply unseen="boolean grammar with or, and, not" -->
**Q37** (12 marks, ★★, §4.7) For the grammar B → B or C | C, C → C and D | D, D → not D | ( B ) | id: compute LEADING and TRAILING, construct the operator-precedence relations, parse `not id and ( id or id )`, and construct the precedence functions.

<details>
<summary>Answer</summary>

**Skeleton.** Operator grammar check → LEADING/TRAILING by the rules → relations by the three rules plus `$ B $` → table → algorithm → trace → functions by the graph → one line on what the table says about precedence.

**Model answer.**

*Operator grammar.* No ε-body, and no body has two adjacent nonterminals (`not D` is a terminal then a nonterminal). So operator-precedence parsing applies.

*LEADING and TRAILING.* From `D → not D | ( B ) | id`: LEADING(D) = { not, (, id }; TRAILING(D) = { not, ), id } (`not D` ends in D with `not` just before it, so `not` is in TRAILING(D)). From `C → C and D | D`: add `and` and take in D's sets. From `B → B or C | C`: add `or` and take in C's.

```text
LEADING(D) = { not, (, id }              TRAILING(D) = { not, ), id }
LEADING(C) = { and, not, (, id }         TRAILING(C) = { and, not, ), id }
LEADING(B) = { or, and, not, (, id }     TRAILING(B) = { or, and, not, ), id }
```

*Relations.* ≐: `( ≐ )` from `( B )`. ⋖: `or` ⋖ LEADING(C), `and` ⋖ LEADING(D), `not` ⋖ LEADING(D), `(` ⋖ LEADING(B), `$` ⋖ LEADING(B). ⋗: TRAILING(B) ⋗ `or`, TRAILING(C) ⋗ `and`, TRAILING(B) ⋗ `)`, TRAILING(B) ⋗ `$`.

| | id | or | and | not | ( | ) | $ |
|---|---|---|---|---|---|---|---|
| id | | ⋗ | ⋗ | | | ⋗ | ⋗ |
| or | ⋖ | ⋗ | ⋖ | ⋖ | ⋖ | ⋗ | ⋗ |
| and | ⋖ | ⋗ | ⋗ | ⋖ | ⋖ | ⋗ | ⋗ |
| not | ⋖ | ⋗ | ⋗ | ⋖ | ⋖ | ⋗ | ⋗ |
| ( | ⋖ | ⋖ | ⋖ | ⋖ | ⋖ | ≐ | |
| ) | | ⋗ | ⋗ | | | ⋗ | ⋗ |
| $ | ⋖ | ⋖ | ⋖ | ⋖ | ⋖ | | accept |

No cell holds two relations, so the grammar is an operator-precedence grammar; 8 cells are blank (errors). The table encodes `not` above `and` above `or`: `not ⋗ and` (finish the `not` first), `and ⋖ not` (a `not` after `and` starts a new handle), `not ⋖ not` (right associative: `not not x`).

*Algorithm.* a = topmost terminal on the stack, b = next token. a = b = `$`: accept. a ⋖ b or a ≐ b: shift. a ⋗ b: pop until the top terminal ⋖ the terminal last popped, and push N. Blank: error.

*Trace.*

| Stack | Input | Relation | Action |
|---|---|---|---|
| $ | not id and ( id or id ) $ | $ ⋖ not | shift |
| $ not | id and ( id or id ) $ | not ⋖ id | shift |
| $ not id | and ( id or id ) $ | id ⋗ and | reduce `id` |
| $ not N | and ( id or id ) $ | not ⋗ and | reduce `not N` |
| $ N | and ( id or id ) $ | $ ⋖ and | shift |
| $ N and | ( id or id ) $ | and ⋖ ( | shift |
| $ N and ( | id or id ) $ | ( ⋖ id | shift |
| $ N and ( id | or id ) $ | id ⋗ or | reduce `id` |
| $ N and ( N | or id ) $ | ( ⋖ or | shift |
| $ N and ( N or | id ) $ | or ⋖ id | shift |
| $ N and ( N or id | ) $ | id ⋗ ) | reduce `id` |
| $ N and ( N or N | ) $ | or ⋗ ) | reduce `N or N` |
| $ N and ( N | ) $ | ( ≐ ) | shift |
| $ N and ( N ) | $ | ) ⋗ $ | reduce `( N )` |
| $ N and N | $ | and ⋗ $ | reduce `N and N` |
| $ N | $ | | accept |

8 shifts, 7 reductions. The `not` applies to the first `id` only, and the bracketed `or` is done before the `and`.

*Precedence functions.* Nodes f_a, g_a for each terminal, with f_( and g_) merged (`( ≐ )`); f_a → g_b for a ⋗ b, g_b → f_a for a ⋖ b. The graph has no cycle, and the longest paths give:

| | id | or | and | not | ( | ) | $ |
|---|---|---|---|---|---|---|---|
| f | 4 | 2 | 4 | 4 | 0 | 4 | 0 |
| g | 5 | 1 | 3 | 5 | 5 | 0 | 0 |

Check: `and ⋖ not` since f(and) = 4 < g(not) = 5; `not ⋗ and` since 4 > 3; `( ≐ )` since f(() = g()) = 0. Every relation of the table holds; the 8 blank cells are lost, as always with functions.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/upd/u5.py: LEADING/TRAILING as shown; 40 relations + accept, no conflict, 8 blanks; trace of not id and ( id or id ): 8 shifts, 7 reductions; f id 4 or 2 and 4 not 4 ( 0 ) 4 $ 0, g id 5 or 1 and 3 not 5 ( 5 ) 0 $ 0, no violations" h=9e785d62 -->

</details>

<!-- q: idea=yacc-structure type=build unseen="Bison calculator with + - * /, unary minus, brackets and error recovery" -->
**Q38** (10 marks, ★★, §4.7) Write a YACC (Bison) specification for a calculator that reads one expression per line, with `+`, `-`, `*`, `/`, unary minus and brackets, prints each value, and recovers from a syntax error by skipping to the end of the line. Explain how each parsing conflict of your grammar is resolved. You are done when every checklist line is yes.

<!-- checklist: id=calc-y -->
- [ ] The file has three parts separated by `%%`, and the C part defines `yylex`, `yyerror` and `main`.
- [ ] `NUM` is declared with `%token`, and `yylex` returns 0 at the end of input and sets `yylval`.
- [ ] The precedence lines come in increasing order: `+ -`, then `* /`, then the unary minus.
- [ ] The unary rule ends with `%prec` and the name used on the last precedence line.
- [ ] A line rule uses the `error` token and calls `yyerrok`.
- [ ] `bison` prints no conflict warning for your file.
- [ ] The inputs `10-4-3`, `2+3*4`, `-2*3`, `8/2/2`, `7 - - 2`, `4 + * 5` and `(1+2)*3` give 3, 14, −6, 2, 9, a syntax error, and 9 (the line after the error still runs).

<details>
<summary>Answer</summary>

**Skeleton.** The three parts → the ambiguous expression grammar → precedence declarations → `%prec` for unary minus → the `error` rule → how each conflict is settled → the test lines.

**Model answer.**

<!-- code: id=calc-y mode=fragment -->
```c
%{
#include <stdio.h>
#include <ctype.h>
int yylex(void);
void yyerror(const char *s) { printf("  %s\n", s); }
%}
%token NUM
%left '+' '-'
%left '*' '/'
%right UMINUS
%%
lines : %empty
      | lines line ;
line  : e '\n'        { printf("= %d\n", $1); }
      | error '\n'    { yyerrok; } ;
e : e '+' e           { $$ = $1 + $3; }
  | e '-' e           { $$ = $1 - $3; }
  | e '*' e           { $$ = $1 * $3; }
  | e '/' e           { $$ = $1 / $3; }
  | '-' e %prec UMINUS { $$ = -$2; }
  | '(' e ')'         { $$ = $2; }
  | NUM ;
%%
int yylex(void) {
  int c = getchar();
  while (c == ' ') c = getchar();
  if (isdigit(c)) { int v = 0; while (isdigit(c)) { v = v * 10 + c - '0'; c = getchar(); } ungetc(c, stdin); yylval = v; return NUM; }
  return c == EOF ? 0 : c;
}
int main(void) { return yyparse(); }
```

`bison calc.y` produced `calc.tab.c` with no warning, and `gcc -Wall -Wextra` compiled it cleanly. The seven test lines printed `= 3`, `= 14`, `= -6`, `= 2`, `= 9`, `  syntax error` and `= 9`.

*Conflicts.* The rules for `e` are ambiguous. Without the three precedence lines and the `%prec`, Bison reports `20 shift/reduce conflicts`: in each of the 5 states that can reduce a binary or unary rule (`e '+' e·`, `e '-' e·`, `e '*' e·`, `e '/' e·`, `'-' e·`), against each of the 4 operator tokens. With them, every one is resolved by comparing the rule's precedence with the token's (`bison --report=solved` lists all 20):

- Binary rule against a higher token (`e '+' e·` with `*` next): shift, so `2+3*4` = 14.
- Binary rule against a lower token (`e '*' e·` with `+` next): reduce.
- Equal precedence (`e '-' e·` with `-` next): `%left`, reduce, so `10-4-3` = 3 and `8/2/2` = 2.
- The unary rule has UMINUS's precedence through `%prec`, higher than every operator, so it always reduces first: `-2*3` = (−2) × 3, and `7 - - 2` = 7 − (−2) = 9.

*Error recovery.* On `4 + * 5` the parser calls `yyerror` ("syntax error"), pops to the state where `lines` can be followed by `error`, shifts `error`, discards tokens up to the newline, reduces `line : error '\n'`, and `yyerrok` ends recovery, so `(1+2)*3` on the next line is evaluated normally. (`bison -Wall` adds only the note that a token used just in `%prec` could be declared with `%precedence UMINUS`.)
<!-- checked: how=run date=2026-11-29 ref="scratch/ch04/bison/calc.y and calcnp.y, Bison 3.8.2, gcc 13 -Wall -Wextra: no warnings; outputs = 3, = 14, = -6, = 2, = 9, syntax error, = 9; without declarations 20 shift/reduce conflicts; --report=solved lists 20 resolutions (rules 5-9 against + - * /); -Wall: useless associativity for UMINUS, use %precedence" h=77cb4b43 -->

</details>
