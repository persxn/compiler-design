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

### The parser that guesses, and the one that waits

The predictive parser of chapter 3 had one awkward habit. Standing at E with the token `id` in front of it, it had to pick a production for E *before* it had read any of the tokens that E would cover. It made that choice with one token of lookahead and nothing else. That is why the grammar had to be bent to suit it: the left recursion in `E → E + T` had to go (§3.3), the trees came out leaning the wrong way, and any grammar where two productions start alike had to be factored first.

Bottom-up parsing turns the job around. It reads tokens first, keeps them on a stack, and only decides which production was used once the whole body of that production is sitting on top of the stack. By then it has seen everything the production covers, plus one more token of lookahead. It waits until it knows. That patience is why bottom-up parsers accept far more grammars, left recursion included, and why the parser generators you will meet in practice (YACC, Bison) build bottom-up parsers (Dragon Book 4.5).

Back to the running line. The lexer of chapter 2 turned `position = initial + rate * 60` into seven tokens. This chapter zooms into the right-hand side, `initial + rate * 60`, and parses it with the book's expression grammar:

```text
E → E + T | T        T → T * F | F        F → ( E ) | id
```

The grammar has no production for numbers, so for now treat `60` as one more operand and write it `id`, as the Dragon Book does. The parser receives `id + id * id`, followed by the end marker `$`. (The `position =` part needs a production for assignment; §6.2 adds it.)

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

Here is the same idea on a smaller input, `id * id`, drawn as the tree that grows. The label says when each node was made:

<!-- fig: id=idid-tree
title: id * id, built from the leaves up
kind: tree
box e: E (5th reduction)
box t2: T (4th)
box t1: T (2nd)
box star: *
box f2: F (3rd)
box f1: F (1st)
box id1: `id`
box id2: `id`
e -> t2
t2 -> t1
t2 -> star
t2 -> f2
t1 -> f1
f1 -> id1
f2 -> id2
-->
![Tree, top to bottom. E (5th reduction) leads to T (4th). T (4th) leads to T (2nd). T (4th) leads to *. T (4th) leads to F (3rd). T (2nd) leads to F (1st). F (3rd) leads to id. F (1st) leads to id.](fig/04-bottom-up-parsing/idid-tree.svg)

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
The group of plates the parser should reduce has a name. A **handle** is a substring of the stack top that matches the body of a production *and* whose reduction is one step back along the rightmost derivation. Formally: if `S ⇒* αAw ⇒ αβw` by a rightmost derivation, then the body β at the position just after α, with its production `A → β`, is a handle of the sentential form `αβw`. In the derivation above, the handle of `E + T * id` is the `id` (reduced by F → id); the handle of `E + T * F` is `T * F` (by T → T * F), not the lone `F`.

Here is the fact that makes the whole method work: **the handle is always the top group of plates, never buried**. Why? In a rightmost derivation, the nonterminal expanded at each step is the rightmost one, so everything to the right of the newly made body is terminals. Those terminals have not been read yet: they are still in the input. So the handle's right end is always the top plate, and touching only the top is enough. Parsing by finding and reducing handles one after another is called **handle pruning**.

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

The stack `$ E * T` matches nothing useful. `E → T` would give `$ E * E`, which matches nothing either. There is no production with `*` after an E, so the parser reports a syntax error on a perfectly good input. The symptom of a premature reduction is always this one: a valid program rejected a few tokens later, far from where the real mistake happened. The parser cannot back up and try again; an LR parser never backtracks. Matching a body is necessary, not sufficient. The `T` at the fourth row was not a handle, because `$ E *` is not a viable prefix.

### The two conflicts

The whole difficulty of bottom-up parsing is choosing, at each step, between shifting and reducing, and choosing which production to reduce by. When the method you use to build the parser cannot make that choice from the stack and the next token, the table cell gets two entries, a **conflict**:

- **Shift/reduce conflict**: shifting and some reduction both look possible. Step 9 above was one, until we used the next token to decide.
- **Reduce/reduce conflict**: two different productions could be reduced. If a grammar had both `A → c` and `B → c`, a `c` on top could become either; a grammar later in this chapter does exactly this.

A grammar with a conflict in its table is "not LR(0)", "not SLR(1)" and so on, depending on which method built the table. The rest of the chapter builds four methods, each with more precise information for that decision: LR(0), SLR(1), canonical LR(1) and LALR(1) (§4.3 to §4.5).

### Why build parsers this way

The gain is generality. An LR parser can handle left recursion, needs no left factoring, and covers almost every construct of real programming languages. It also finds a syntax error as early as any left-to-right parser can: at the first token that cannot continue a valid prefix (Dragon Book 4.6.1). The cost is that its tables are far too big and fiddly to build by hand for a real language. Nobody writes an LR parser for C by hand; a generator builds the tables from the grammar. Exam questions use small grammars precisely so you can do it on paper.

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

Before anything else, **augment** the grammar: add a new start symbol E' and one production `E' → E`. It gives the automaton a single place to start, and reducing by it means "the whole input was one E": accept. Then number the productions, because table entries will refer to them by number:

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

The first item, the one we started from, is called a **kernel item**. The six that CLOSURE added (dot at the far left) are **nonkernel items**. In general the kernel items are the starting item `E' → ·E` and every item whose dot is not at the far left, so in every later state they are the items whose dot has moved. A state is completely decided by its kernel, because the rest is just its closure.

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

Several GOTOs lead to old states: GOTO(I4, T) = I2, GOTO(I4, F) = I3, GOTO(I4, ( ) = I4, GOTO(I4, id) = I5, GOTO(I6, F) = I3, GOTO(I6, ( ) = I4, GOTO(I6, id) = I5, GOTO(I7, ( ) = I4, GOTO(I7, id) = I5, GOTO(I8, +) = I6, GOTO(I9, *) = I7.

**12 states, I0 to I11** (Dragon Book Fig. 4.31). The whole automaton fits in one grid. A row is a state, a column is the symbol just pushed, and a cell is the next state (blank: no move):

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

The driver that uses the table is the same for every LR method; only the table changes. The stack holds state numbers (the numbers under the plates), with the symbols written beside them for us humans. Repeat: look up ACTION[top state, next token], and

- `sj`: push the token and state j; move to the next token.
- `rk`, production k being `A → β`: pop |β| states (one per body symbol), look at the state t now on top, push A and the state GOTO[t, A]. The input does not move.
- `acc`: stop, the input is a sentence. Blank: stop, syntax error.

Here is the running line, `id + id * id`, the same parse as §4.1, now with the states that make each choice:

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

You can now see the plates picture's limit from §4.2 at work. The parser never looked at a symbol on the stack. Every decision came from the number under the top plate and the next token.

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

State 6 means "I have seen `E +` and expect a term". A term begins with `id` or `(`, and row 6 has entries only in those two columns. The `*` is never shifted; the parser stops with the bad token still in the input, which is exactly where a compiler would say "syntax error before `*`". An LR parser never shifts a token that cannot continue a valid prefix.

### Make the mistake: GOTO from the wrong state

Two slips at the reduce step cause most wrong traces. Both can be watched in row 12 above.

**Popping symbols instead of states, or the wrong number.** Pop only one state for `T → T * F` (perhaps because "a reduce pops the top"): the stack becomes `0 1 6 9 7`, the top state is 7, and you look up GOTO[7, T]. Row 7 of the GOTO part has an entry only under F. The cell is blank: your trace reports a syntax error on a valid input. Pop |β| states: 3 for E → E + T and T → T * F, 1 for F → id, and 0 for an ε-production, which pushes without popping anything.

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

It is not ambiguous: every sentence has one tree. Its LR(0) automaton has 10 states (numbered as in the Dragon Book's Fig. 4.39):

```text
I0: S' → ·S   S → ·L = R   S → ·R   L → ·* R   L → ·id   R → ·L
I1 = GOTO(I0, S):  S' → S·
I2 = GOTO(I0, L):  S → L· = R      R → L·
I3 = GOTO(I0, R):  S → R·
I4 = GOTO(I0, *):  L → *·R         + closure: R → ·L, L → ·* R, L → ·id
I5 = GOTO(I0, id): L → id·
I6 = GOTO(I2, =):  S → L = ·R      + closure: R → ·L, L → ·* R, L → ·id
I7 = GOTO(I4, R):  L → * R·
I8 = GOTO(I4, L):  R → L·
I9 = GOTO(I6, R):  S → L = R·
```

(GOTO(I4, `*`) = GOTO(I6, `*`) = I4, GOTO(I4, id) = GOTO(I6, id) = I5, GOTO(I6, L) = I8.) Every state but one is harmless. The trouble is in I2: a shift on `=` (for `S → L = R`) and a complete item (for `R → L`). SLR reduces `R → L` on FOLLOW(R), so compute it, `$` first:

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

</details>

<!-- q: idea=slr-table type=apply wrong="SLR reduces under every terminal" -->
4. GATE style. A grammar's LR(0) automaton has a state I₇ = { A → a·, B → a· b }, with FOLLOW(A) = { b, $ } and FOLLOW(B) = { c }. Write row 7 of the LR(0) table and of the SLR table (columns a, b, c, $; the shift on b goes to state 9). Which tables have a conflict?

<details>
<summary>Answer</summary>

LR(0): reduce `A → a` in every column, plus s9 under b. Row 7: a: r, b: **s9 / r**, c: r, $: r. A shift/reduce conflict in column b.

SLR: reduce only under FOLLOW(A) = { b, $ }. Row 7: b: **s9 / r**, $: r, the others blank. Still a conflict, because b is in FOLLOW(A). FOLLOW(B) is irrelevant: `B → a· b` is not complete, so it only shifts. Both tables have the conflict; the grammar is neither LR(0) nor SLR(1).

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

**10 states** (Dragon Book Fig. 4.41). The LR(0) automaton of the same grammar has 7 (Task 1 of §4.8 builds it, with other letters). Where do the 3 extra come from? Look at I3 and I6: the same items, different lookaheads. I3 is "inside a C that is the *first* C", so c or d must follow it; I6 is "inside the *second* C", so only `$` can follow. LR(0) has one state for both, because without sticky notes they look identical. LR(1) keeps them apart. The same happens to I4 and I7 (`C → d·`) and to I8 and I9 (`C → c C·`). Three pairs, three extra states.

<!-- teaches: clr-table = canonical LR(1) table -->
### The canonical LR(1) table

The table is filled exactly as SLR fills it, with one change in the reduce rule: for `[A → α·, a]` in Iᵢ, ACTION[i, a] = reduce A → α, **only under its own lookahead a**. Shifts, accept and GOTO are as before. Row 4 holds `[C → d·, c/d]`, so r3 goes under `c` and `d`. Row 7 holds `[C → d·, $]`, so r3 goes under `$` only.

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

The parser stops on the very first move where the input goes wrong, with no reduction at all. State 4 knows that this `d` ends a *first* C, which must be followed by a second C, and `$` is not one. Once the next token cannot continue the input, a canonical LR parser announces the error without making even one more reduction (Dragon Book 4.8.3). Keep this input: §4.5 runs it through a cheaper table that is not so quick.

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

CLR stopped in state 4 with no reduction. LALR's state 47 has lost the knowledge that this `d` ended a *first* C: its merged note says "c, d or $ may follow", so it reduces on `$`. Two more reductions follow before state 2, which really does need a second C, finds `$` and gives up. Three reductions wasted, but notice what did *not* happen: the parser never shifted a wrong token. The error is still reported at the same token, the `$`. **An LALR (or SLR) parser may make extra reductions before detecting an error, but it never shifts an erroneous token** (Dragon Book 4.8.3). For a compiler that is a small price: the error message points at the same place.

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

**"LALR has fewer states than SLR."** It has the same number, always. "LALR has fewer states than CLR" is true, or equal when no two LR(1) states share a core.

**"LALR can introduce shift/reduce conflicts."** It cannot, by the argument above. If an exam option says LALR merging produced a shift/reduce conflict, that conflict was already in the CLR table.

### Why LALR, and what it costs

LALR keeps the small size of SLR, because it has the same states, and almost all the precision of canonical LR, because its lookaheads are computed per state, not per nonterminal. The grammars it rejects but CLR accepts, like the one above, are rare in real programming languages. That balance is why YACC and Bison build LALR tables by default. The costs are the two you have seen: a few extra reductions before an error, and the occasional reduce/reduce conflict that only merging created. (Real generators do not build all the LR(1) states and then merge; they compute the LALR lookaheads directly from the LR(0) states, which is much faster. The result is the same table, Dragon Book 4.7.5.)

> **GATE radar.** The most repeated facts in the whole chapter: LALR and SLR have the same number of states (the LR(0) count); CLR has at least as many, usually more; merging can add reduce/reduce conflicts but never shift/reduce; a grammar can be LALR(1) but not SLR(1) (the pointer grammar) and LR(1) but not LALR(1) (Example 4.58).

**Check yourself**

<!-- q: idea=merge-conflict type=decide wrong="merging can add shift-reduce conflicts" -->
1. A grammar's CLR table has no conflicts. Which kinds of conflict can its LALR table have?

<details>
<summary>Answer</summary>

Only reduce/reduce. A shift/reduce conflict in the merged state would need a shift on a and a reduce on a; the shift came with the core, so the LR(1) state that contributed the reduce on a also had the shift on a, which means CLR would already have had the conflict.

</details>

<!-- q: idea=lalr type=apply -->
2. GATE style. A grammar has 9 states in its LR(0) automaton and 13 in its canonical LR(1) collection. How many states do its SLR(1) and LALR(1) tables have? What is the smallest number of LR(1) states that must have been merged?

<details>
<summary>Answer</summary>

SLR: **9** (it uses the LR(0) automaton). LALR: **9** (one state per core, and the cores are the LR(0) states). Going from 13 to 9 removes 4 states. Each merge of two twins removes one, so at least 4 groups of twins; if some group had three members it removes two at once. Either way, 13 − 9 = 4 states disappeared in the merging.

</details>

<!-- q: idea=lalr type=decide wrong="LALR lookaheads equal FOLLOW sets" -->
3. In the LALR table of the pointer grammar, under which tokens does the state with `S → L· = R` and `R → L·` reduce by `R → L`? And in the SLR table? Why the difference?

<details>
<summary>Answer</summary>

LALR: only under `$`. That state has no LR(1) twin, so nothing was merged into it, and its item is `[R → L·, $]` as built in §4.4. SLR: under FOLLOW(R) = { =, $ }, which collides with the shift on `=`. The LALR note says what can follow this R *in this state*; FOLLOW says what can follow any R anywhere.

</details>

## 4.6 The power ladder

<!-- teaches: parser-hierarchy = parser hierarchy -->
Exams love "which of these is true about parsers?". All the answers come from one picture. For **grammars**:

```text
LR(0)  ⊂  SLR(1)  ⊂  LALR(1)  ⊂  LR(1)  (canonical LR)
                         LL(1)  ⊂  LR(1)
```

All inclusions are proper, and this chapter has already shown you one grammar for each step of the ladder, so you never need to take them on trust:

| Step | A grammar on the higher rung only | Where |
|---|---|---|
| LR(0) ⊂ SLR(1) | the expression grammar: LR(0) conflicts in states 2 and 9, none in SLR | §4.3 |
| SLR(1) ⊂ LALR(1) | the pointer grammar `S → L = R \| R`: SLR conflict on `=`, none in LALR | §4.3, §4.5 |
| LALR(1) ⊂ LR(1) | Example 4.58, `S → a A d \| b B d \| a B e \| b A e`: reduce/reduce only after merging | §4.5 |

LL(1) is not inside LALR(1): there are LL(1) grammars that are not LALR(1) (rare, but they exist). One is `S → a A | b B`, `A → C a | D b`, `B → C b | D a`, `C → E`, `D → E`, `E → ε`: after `a` and after `b` the states holding `C → E·` and `D → E·` share a core, and merging them gives reduce/reduce conflicts on `a` and `b`.

<!-- checked: how=run date=2026-11-29 ref="throwaway script grammar.py on that grammar: LL(1) yes, CLR 16 states no conflict, LALR 15 states, r/r on a and b" h=5114ac87 -->

| | LR(0) | SLR(1) | LALR(1) | CLR(1) |
|---|---|---|---|---|
| Items | LR(0) | LR(0) | LR(1), merged | LR(1) |
| Reduce on | every terminal | FOLLOW(A) | item lookahead | item lookahead |
| Number of states | n | n | n | ≥ n (often much more) |
| Conflicts it can have that CLR does not | many | S/R and R/R | only R/R | (none) |
| Used by | (theory) | simple hand tools | YACC, Bison | rare (size) |

For **languages**: LR(1) grammars generate exactly the deterministic context-free languages, and so do SLR(1) and LALR(1) grammars (every DCFL has an SLR(1) grammar). LR(0) grammars generate the DCFLs with the prefix property (no string is a proper prefix of another).

<!-- checked: how=source date=2026-11-29 ref="Mickunas, Lancaster, Schneider, Transforming LR(k) grammars to LR(1), SLR(1) ..., JACM 23(3):511-533, 1976; LR(0) and prefix property: Knuth 1965 / Hopcroft-Ullman (LR(0) = DPDA by empty stack)" h=879976fe -->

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

<!-- q: idea=parser-hierarchy type=decide wrong="unambiguous means LR(1)" -->
2. GATE style. Which are true? (a) Every unambiguous grammar is LR(1). (b) Every LR(0) grammar is LALR(1). (c) A grammar with left recursion cannot be LR(1). (d) The number of entries filled in the SLR and LALR tables of a grammar is always the same.

<details>
<summary>Answer</summary>

Only **(b)**: LR(0) ⊂ SLR(1) ⊂ LALR(1). (a) is false: some unambiguous grammars are not LR(k) for any k, and the pointer grammar shows that "unambiguous" does not even give SLR(1). (c) is false: left recursion is fine for LR, as the expression grammar shows. (d) is false: the *states* are the same in number, but LALR writes reduces under fewer columns whenever its lookaheads are smaller than FOLLOW, as in the pointer grammar.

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

The parser shifts while the top terminal ⋖ or ≐ the next token, and reduces when it is ⋗. Read row `+`, column `*`: ⋖, so on `a + b * c` the parser shifts `*` (multiplication first); row `+`, column `+`: ⋗, so `a + b + c` reduces the first `+` first (left associative). On `id + id * id` (the running line) it shifts `$ ⋖ id`, reduces the first `id` because `id ⋗ +`, shifts `+` and the second `id`, reduces that `id` because `id ⋗ *`, shifts `*` (since `+ ⋖ *`) and the third `id`, then on `$` reduces `id`, then `N * N`, then `N + N`, where N stands for "some nonterminal": 5 shifts, 5 reductions. It is small and fast, but works for only a small class of grammars and cannot always tell which nonterminal to reduce to. Precedence functions f and g can replace the table (Dragon first edition), saving space but losing some error detection.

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

Here is the default biting. A Bison calculator with the single rule `e : e '-' e | NUM`, each reduction printing what it subtracts, was given `10 - 4 - 3` (Bison 3.8.2). Bison warned `1 shift/reduce conflict`, built the parser anyway, and the parser printed:

```text
4 - 3
10 - 1
= 9
```

The default shift grouped it as `10 - (4 - 3)`. With the one line `%left '-'` added at the top, there was no warning, and the output became `10 - 4`, `6 - 3`, `= 3`. A warning you ignore is a wrong answer at run time.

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
- Recite the hierarchy and the state-count facts, with one grammar for each step of the ladder (§4.6).
- Settle an ambiguous grammar's conflicts with precedence declarations, and predict YACC's defaults (§4.7).

The tasks climb: two guided ones on grammars you have seen, two on your own, one where you look something up in a real tool's manual, and a project that runs every method of the chapter on a grammar you have not seen.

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

(a) The production that appears first in the grammar file, as §4.5's Bison run showed with its "rule useless in parser due to conflicts" warning. (b) `%expect N`, for example `%expect 1` for the one dangling-else conflict of a C-like grammar. (c) It is an error, not a warning: with `%expect 0` on the subtraction grammar of §4.7, Bison 3.8.2 printed `error: shift/reduce conflicts: 1 found, 0 expected` and produced no parser. The manual also describes `%expect-rr` for reduce/reduce conflicts; in Bison 3.8.2 it applies only to GLR parsers, and on an ordinary LALR grammar Bison warns `%expect-rr applies only to GLR parsers` and still reports the conflicts. The point of `%expect` is that a *new* conflict, added by a later grammar change, still gets reported.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch4rev/sub0.y (%expect 0: error, exit 1, no .c) and rrx.y (%expect-rr 2 on LALR: warning, 2 r/r still reported), Bison 3.8.2" h=f1e35a91 -->

</details>

<!-- q: idea=lalr type=build unseen="S → A a | b A c | d c | b d a grammar" -->
**Task 6 (chapter project).** Take the grammar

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script grammar.py and lr1show.py on Task 6: 11 LR(0) states, SLR conflicts (4,c) and (7,a), 11 LR(1) = 11 LALR states, no conflict, table entry by entry; b d c accepts after 2 reductions" h=746565f0 -->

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
