# Chapter 9: Code optimization and data-flow analysis

<!-- contents -->
- [9.1 The optimizer's toolbox](#91-the-optimizers-toolbox)
- [9.2 Loop optimizations](#92-loop-optimizations)
- [9.3 Data-flow analysis: one recipe for many questions](#93-data-flow-analysis-one-recipe-for-many-questions)
- [9.4 Reaching definitions](#94-reaching-definitions)
- [9.5 Live variables](#95-live-variables)
- [9.6 Available expressions and constant propagation](#96-available-expressions-and-constant-propagation)
- [9.7 Dominators and natural loops](#97-dominators-and-natural-loops)
- [9.8 Practice: the data-flow workout](#98-practice-the-data-flow-workout)
<!-- /contents -->

## 9.1 The optimizer's toolbox

In chapter 1, desk 5 turned four instructions into two. "Optimization" is a misleading name: the result is rarely optimal, only *better* (faster, smaller), and the one rule that can never be broken is that the program must still mean exactly the same thing. This section is the toolbox of transformations; the rest of the chapter is about the analysis that tells the compiler when each one is **safe** (Dragon Book 9.1).

Optimizations are **local** (inside one basic block, as with the block DAG of §8.2) or **global** (across blocks of a whole function, using the flow graph of §8.1). The same four tools appear at both levels.

<!-- teaches: cse = common subexpression elimination -->
### Common subexpression elimination

An expression `E` is a **common subexpression** if it was computed before and none of its operands has changed since. Then reuse the old result:

```text
t1 = 4 * i              t1 = 4 * i
x = a[t1]        →      x = a[t1]
t2 = 4 * i              y = b[t1]
y = b[t2]
```

Globally, "computed before" must hold on **every** path that reaches the use, which is exactly what available-expressions analysis (§9.6) computes.

<!-- teaches: copy-propagation = copy propagation -->
### Copy propagation

After a copy `x = y`, use y instead of x wherever possible. It rarely saves anything by itself, but it often turns the copy into dead code:

```text
x = t3                  x = t3
a[t2] = t5       →      a[t2] = t5
a[t4] = x               a[t4] = t3          (x may now be unused)
```

<!-- teaches: dead-code = dead code elimination -->
### Dead code elimination

A variable is **dead** at a point if its value will never be used again. An instruction that computes a dead value, with no side effect, is **dead code**: delete it. After the copy propagation above, if x is dead, `x = t3` goes. Code that can never run (after an unconditional jump, or under `if (debug)` when debug is the constant false) is deleted too.

<!-- teaches: constant-folding = constant folding -->
### Constant folding

Compute at compile time anything whose operands are known constants: `t = 2 * 3.14` becomes `t = 6.28`; `if (1 < 0) goto L` disappears. Combined with **constant propagation** (replace a variable by its known constant value, §9.6), whole conditions can vanish.

### The tools feed each other

The classic chain: constant propagation exposes folding; folding makes a branch constant; the dead branch is removed; copy propagation makes copies dead; dead code removes them. Optimizers run the toolbox repeatedly until nothing changes.

**When it goes wrong**: an "optimization" that changes behaviour. Removing `x = 1 / y` as dead also removes a possible division-by-zero trap; reordering floating-point additions changes rounding. Real compilers are careful about both.

**Check yourself**

<!-- q: idea=copy-propagation type=apply -->
1. Apply copy propagation, then dead code elimination, assuming only `z` is live at the end: `a = b; c = a + 1; d = a; z = c * d`.

<details>
<summary>Answer</summary>

Copy propagation replaces uses of a and d: `a = b; c = b + 1; d = b; z = c * b`. Now a and d are never used: delete `a = b` and `d = b`. Result: **`c = b + 1; z = c * b`**.

</details>

<!-- q: idea=cse type=decide wrong="same text is always reusable" -->
2. `t1 = a + b; a = a + 1; t2 = a + b`. Can `t2 = a + b` become `t2 = t1`?

<details>
<summary>Answer</summary>

No: a changed between the two computations, so `a + b` is not a common subexpression. The text is the same; the value is not. This is the same lesson as the block DAG in §8.2.

</details>

## 9.2 Loop optimizations

Programs spend most of their time in loops, so a cycle saved inside a loop is saved a thousand times. Three transformations matter (Dragon Book 9.1.6 to 9.1.8).

<!-- teaches: code-motion = loop-invariant code motion -->
### Code motion: take it out of the loop

A computation is **loop invariant** if it gives the same value on every iteration (its operands are constants or are defined only outside the loop). Move it to just before the loop, into a **preheader**:

```text
while (i <= limit - 2) { ... }           t = limit - 2
                                   →     while (i <= t) { ... }
```

`limit - 2` used to be computed on every test; now once. Safe only if the loop does not change `limit`, and if moving it cannot cause something the original would not have done (such as an exception in a loop that runs zero times).

<!-- teaches: induction-variable = induction variable -->
### Induction variables

A variable that changes by a fixed amount each iteration is an **induction variable**: the loop counter i (i = i + 1), and anything computed as a linear function of it, such as `t = 4 * i` (goes up by 4). When several move in lockstep, often only one is needed.

<!-- teaches: strength-reduction = strength reduction -->
### Strength reduction

Replace an expensive operation with a cheaper one. In loops, the big win is replacing a multiplication of an induction variable with an addition:

```text
i = 0                          i = 0
L: t1 = 4 * i                  t1 = 0
   x = a[t1]          →     L: x = a[t1]
   ...                         ...
   i = i + 1                   i = i + 1
   if i < n goto L             t1 = t1 + 4
                               if i < n goto L
```

`t1` is updated by adding 4 instead of multiplying. Going further, if i is used only in the test, replace the test with `if t1 < 4*n goto L` (computing `4*n` once before the loop, by code motion) and delete i entirely: **induction variable elimination**.

**Check yourself**

<!-- q: idea=code-motion type=apply -->
1. Which computations in this loop can move out, and why?

```text
L: t1 = b * c
   t2 = t1 + i
   a[i] = t2
   i = i + 1
   if i < n goto L
```

<details>
<summary>Answer</summary>

Only `t1 = b * c`: b and c do not change in the loop, so it is invariant: move it before L. `t2 = t1 + i` depends on i, which changes every iteration; `a[i] = t2` is a store that must happen each time.

</details>

<!-- q: idea=strength-reduction type=apply wrong="strength reduction is only x*2 to x+x" -->
2. In `for (i = 0; i < n; i++) s = s + i * 8;`, show the strength-reduced loop.

<details>
<summary>Answer</summary>

Introduce `t = i * 8` maintained by addition:

```text
s = s (unchanged), i = 0, t = 0
L: if i >= n goto E
   s = s + t
   i = i + 1
   t = t + 8
   goto L
E:
```

The multiplication inside the loop is gone; t increases by 8 per iteration, in step with i.

</details>

## 9.3 Data-flow analysis: one recipe for many questions

Every global optimization needs a fact about **all paths** through the flow graph: "is this the only definition that can reach here?", "will this variable be used again?", "was this expression computed on every path to here?". **Data-flow analysis** answers such questions with one recipe (Dragon Book 9.2 and 9.3).

<!-- teaches: dataflow-framework = data-flow framework, transfer function, meet operator -->
### The recipe

For each block B, two sets: **IN[B]** (the facts at its start) and **OUT[B]** (at its end). Then decide four things:

1. **Domain**: what is a fact? (a definition, a variable, an expression)
2. **Direction**: **forward** (facts flow with execution: OUT from IN) or **backward** (facts flow against it: IN from OUT).
3. **Transfer function** of a block: how the block changes the facts.
4. **Meet operator**: how facts from several paths combine at a join: **union** (∪, "on some path") or **intersection** (∩, "on every path").

<!-- teaches: gen-kill = gen set, kill set -->
### Gen and kill

Most classic problems have the same transfer function shape:

```text
forward:   OUT[B] = gen[B] ∪ (IN[B] − kill[B])
backward:  IN[B]  = use[B] ∪ (OUT[B] − def[B])
```

**gen[B]**: facts the block creates. **kill[B]**: facts the block destroys. Read it as: "what comes out is what the block makes, plus what came in and survived".

### The iterative algorithm

1. Initialise every IN and OUT (to the empty set for ∪ problems; to "everything" for ∩ problems, except at the boundary).
2. Visit every block, recomputing its sets from its neighbours.
3. Repeat until a full pass changes nothing.

It always stops, because sets only grow (∪) or only shrink (∩), and there are finitely many facts.

### The three you must know

| Problem | Domain | Direction | Meet | Equation | Use |
|---|---|---|---|---|---|
| Reaching definitions (§9.4) | definitions | forward | ∪ | OUT = gen ∪ (IN − kill) | constant propagation (§9.6), use-def chains |
| Live variables (§9.5) | variables | backward | ∪ | IN = use ∪ (OUT − def) | register allocation, dead code |
| Available expressions (§9.6) | expressions | forward | ∩ | OUT = e_gen ∪ (IN − e_kill) | global common subexpressions |

Why ∪ or ∩? Reaching and live ask "**may** it happen on **some** path?" (∪). Available asks "has it **definitely** happened on **every** path?" (∩).

**Check yourself**

<!-- q: idea=dataflow-framework type=decide wrong="all analyses are forward" -->
1. You want to know at each point whether a variable "might be read before it is next written". Direction and meet?

<details>
<summary>Answer</summary>

That is liveness: the answer depends on what happens **later**, so information flows **backward**; and "might" means on **some** path, so the meet is **union**.

</details>

## 9.4 Reaching definitions

<!-- teaches: reaching-definitions = reaching definitions -->
A **definition** of x is an instruction that assigns x. Definition d **reaches** point p if there is a path from d to p along which x is not redefined (Dragon Book 9.2.4). If only one definition of x reaches a use, and it is `x = 4`, the use can become 4: that is constant propagation (§9.6). If two reach it, the compiler cannot know which.

For each block: **gen[B]** = definitions in B that reach its end (the last definition of each variable in B). **kill[B]** = all *other* definitions, anywhere in the program, of the variables B defines.

### Worked (Dragon Book Example 9.12)

```text
B1:  d1: i = m - 1          B3:  d6: a = u2
     d2: j = n
     d3: a = u1             B4:  d7: i = u3

B2:  d4: i = i + 1
     d5: j = j - 1

Edges: ENTRY → B1, B1 → B2, B2 → B3, B2 → B4, B3 → B4, B4 → B2, B4 → EXIT
```

Definitions of each variable: i: d1, d4, d7. j: d2, d5. a: d3, d6.

| Block | gen | kill |
|---|---|---|
| B1 | {d1, d2, d3} | {d4, d5, d6, d7} |
| B2 | {d4, d5} | {d1, d2, d7} |
| B3 | {d6} | {d3} |
| B4 | {d7} | {d1, d4} |

Write sets as 7-bit vectors d1...d7. Start with every OUT = 0000000, then visit B1, B2, B3, B4 in order, using `IN[B] = ∪ OUT[predecessors]` and `OUT[B] = gen ∪ (IN − kill)`.

**Pass 1.**
- B1: IN = 0000000 (only ENTRY before it). OUT = **1110000**.
- B2: preds B1, B4: IN = 1110000 ∪ 0000000 = 1110000. Minus kill {d1, d2, d7}: 0010000. Plus gen: OUT = **0011100**.
- B3: IN = OUT[B2] = 0011100. Minus d3: 0001100; plus d6: OUT = **0001110**.
- B4: preds B2, B3: IN = 0011100 ∪ 0001110 = 0011110. Minus {d1, d4}: 0010110; plus d7: OUT = **0010111**.

**Pass 2.**
- B1: unchanged, 1110000.
- B2: IN = 1110000 ∪ 0010111 = **1110111**. Minus kill: 0010100; plus gen: OUT = **0011110** (changed: d6 now reaches through).
- B3: IN = 0011110; OUT = 0001110 (same).
- B4: IN = 0011110 ∪ 0001110 = 0011110; OUT = 0010111 (same).

**Pass 3** changes nothing. Final:

| Block | IN | OUT |
|---|---|---|
| B1 | 0000000 | 1110000 |
| B2 | 1110111 | 0011110 |
| B3 | 0011110 | 0001110 |
| B4 | 0011110 | 0010111 |

<!-- risk: reaching-definitions table; confirmed with a throwaway iterative solver and matches Dragon Book Fig. 9.15 -->

Read one fact: IN[B2] contains d1, d4 and d7: three definitions of i reach the `i = i + 1` in B2, so its value is not a single known constant.

**Check yourself**

<!-- q: idea=reaching-definitions type=apply -->
1. Which definitions of `a` reach the start of B4, and what does that mean?

<details>
<summary>Answer</summary>

IN[B4] = 0011110: d3, d4, d5, d6. Of these, d3 (`a = u1`) and d6 (`a = u2`) define a. Both reach B4: through B3, d6 replaces d3; but the edge B2 → B4 skips B3, so d3 survives that path. A use of a in B4 could see either value.

</details>

## 9.5 Live variables

<!-- teaches: live-variables = live variable analysis, use set, def set -->
A variable x is **live** at point p if its value at p may be **used** along some path starting at p, before x is redefined. Otherwise it is **dead** at p (Dragon Book 9.2.5). Liveness drives register allocation (a dead value does not need a register, §8.5) and dead code elimination (assigning a variable that is dead right after is useless).

It is a **backward** problem: whether x is live now depends on what happens later. For each block:

- **use[B]**: variables **used in B before any definition** in B.
- **def[B]**: variables **defined in B before any use** in B.

```text
IN[B]  = use[B] ∪ (OUT[B] − def[B])
OUT[B] = ∪ IN[S] over successors S
```

### Worked: the same flow graph

From §9.4's blocks:

| Block | Code | use | def |
|---|---|---|---|
| B1 | i = m − 1; j = n; a = u1 | {m, n, u1} | {i, j, a} |
| B2 | i = i + 1; j = j − 1 | {i, j} | ∅ |
| B3 | a = u2 | {u2} | {a} |
| B4 | i = u3 | {u3} | {i} |

B2 uses i and j *before* redefining them, so they are in use[B2] and not in def[B2]. Assume nothing is live at EXIT. Visit in reverse order B4, B3, B2, B1, starting from all sets empty:

**Pass 1.**
- B4: OUT = IN[B2] ∪ (EXIT: ∅) = ∅. IN = {u3}.
- B3: OUT = IN[B4] = {u3}. IN = {u2} ∪ ({u3} − {a}) = {u2, u3}.
- B2: OUT = IN[B3] ∪ IN[B4] = {u2, u3}. IN = {i, j, u2, u3}.
- B1: OUT = IN[B2] = {i, j, u2, u3}. IN = {m, n, u1} ∪ ({i, j, u2, u3} − {i, j, a}) = {m, n, u1, u2, u3}.

**Pass 2.**
- B4: OUT = IN[B2] = {i, j, u2, u3}. IN = {u3} ∪ ({i, j, u2, u3} − {i}) = {j, u2, u3}.
- B3: OUT = {j, u2, u3}. IN = {j, u2, u3}.
- B2: OUT = IN[B3] ∪ IN[B4] = {j, u2, u3}. IN = {i, j, u2, u3}.
- B1: unchanged.

Pass 3 changes nothing. Final:

| Block | IN | OUT |
|---|---|---|
| B1 | {m, n, u1, u2, u3} | {i, j, u2, u3} |
| B2 | {i, j, u2, u3} | {j, u2, u3} |
| B3 | {j, u2, u3} | {j, u2, u3} |
| B4 | {j, u2, u3} | {i, j, u2, u3} |

<!-- risk: live-variable table worked by hand; confirmed with a throwaway iterative solver -->

Two discoveries. First, **`a` is never live anywhere**: both `a = u1` and `a = u2` are dead code and can be deleted. Second, i is not in OUT[B2]: from B2, every path reaches `i = u3` in B4 before any use of i, so the value computed by `i = i + 1` in B2 is never used, and that instruction is dead as well.

**Where it goes wrong**: putting a variable in def[B] when it is used first (`i = i + 1` uses i first, so i ∈ use, not def). And running it forward.

**Check yourself**

<!-- q: idea=live-variables type=apply wrong="defined variables are live" -->
1. A block is `x = y + z; y = x * 2; z = y + w`. Give use and def.

<details>
<summary>Answer</summary>

Line 1 uses y, z (not yet defined in the block): use ⊇ {y, z}; defines x. Line 2 uses x (already defined here: not in use), defines y (already used: not in def). Line 3 uses y (defined here), w (new): use ⊇ {w}; defines z (already used). **use = {y, z, w}, def = {x}.**

</details>

## 9.6 Available expressions and constant propagation

<!-- teaches: available-expressions = available expressions -->
### Available expressions

An expression `x + y` is **available** at point p if **every** path from the entry to p computes `x + y`, and after the last such computation, neither x nor y is reassigned (Dragon Book 9.2.6). If `x + y` is available where it is computed again, the new computation is redundant: global common subexpression elimination.

- **e_gen[B]**: expressions computed in B and not killed afterwards in B.
- **e_kill[B]**: all expressions using a variable that B assigns.

```text
OUT[B] = e_gen[B] ∪ (IN[B] − e_kill[B])
IN[B]  = ∩ OUT[P] over predecessors P        (IN[entry block] = ∅)
```

It is forward with **intersection**, so initialise every OUT (except the entry) to the set of **all** expressions; starting from ∅ would make everything look unavailable forever around loops.

Small example:

```text
B1: x = a + b          → B2 and B3
B2: c = 7              → B4
B3: y = a + b          → B4
B4: z = a + b
```

OUT[B1] = {a+b}. B2 assigns c, which `a + b` does not use: OUT[B2] = {a+b}. OUT[B3] = {a+b}. IN[B4] = {a+b} ∩ {a+b} = {a+b}: **available**, so `z = a + b` can reuse the earlier value (store it in a temporary t in B1 and B3, and write `z = t`). If B2 had been `a = 7`, OUT[B2] = ∅, IN[B4] = ∅, and the recomputation must stay.

<!-- teaches: constant-propagation = constant propagation, NAC -->
### Constant propagation

**Constant propagation** replaces a variable with a constant when every path gives it that same constant (Dragon Book 9.4). Each variable's value at a point is one of three things, ordered in a small lattice:

```text
          UNDEF          (no definition seen yet)
       /  /  |  \  \
 ... -1   0  1  2 ...    (one known constant)
       \  \  |  /  /
           NAC           (not a constant: different values on different paths)
```

At a join, meet the values from the incoming paths: UNDEF meet c = c; c meet c = c; c₁ meet c₂ = NAC when c₁ ≠ c₂; anything meet NAC = NAC.

```text
if (p) { x = 2; y = 3; } else { x = 3; y = 2; }
z = x + y;
```

At the join, x = 2 meet 3 = **NAC**, y = **NAC**, so z = NAC + NAC = **NAC**. Yet z is 5 on both paths! The framework misses it because it combines each variable separately before adding. Constant propagation is **not distributive**: applying the transfer function to each path and then meeting (z = 5) can give a more precise answer than meeting first. The iterative algorithm still gives a safe answer (it never claims a wrong constant), only not always the best one.

<!-- risk: non-distributivity example for constant propagation (Dragon Book Example 9.26 style) -->

**Check yourself**

<!-- q: idea=available-expressions type=predict wrong="available means computed on some path" -->
1. Change the example so that B3 is `y = a - b` instead of `y = a + b`. Is `a + b` available at B4?

<details>
<summary>Answer</summary>

OUT[B1] = {a+b}. B3 computes `a - b` and assigns y; `a + b` is not killed (no a or b assigned), so OUT[B3] = {a+b, a−b}. OUT[B2] = {a+b}. IN[B4] = {a+b} ∩ {a+b, a−b} = {a+b}: **still available**, because B1 computed it on the way to both branches. Availability needs it on every path, not in every block.

</details>

<!-- q: idea=constant-propagation type=predict -->
2. `x = 4; if (p) y = x + 1; else y = 5; z = y * 2;` What does constant propagation give for y and z at the end?

<details>
<summary>Answer</summary>

On the first path, x = 4 so y = 5; on the second, y = 5. At the join: 5 meet 5 = **5**. Then z = **10**, folded at compile time.

</details>

## 9.7 Dominators and natural loops

<!-- teaches: dominator = dominator, back edge -->
How does a compiler *find* the loops it wants to optimize, from nothing but a flow graph? With dominators (Dragon Book 9.6).

Node d **dominates** node n (d dom n) if **every** path from ENTRY to n goes through d. Every node dominates itself. The entry dominates everything.

In the matrix flow graph of §8.1, work it out by asking "which blocks must I pass to get here?". B1 is on every path. Every path to B3 comes through B2. B4 is entered only from B3 (B3's fall-through), so every path to B4 passes B3 as well; B5 is entered only from B4, and B6 only from B5 or from itself.

| Block | Dominators |
|---|---|
| B1 | B1 |
| B2 | B1, B2 |
| B3 | B1, B2, B3 |
| B4 | B1, B2, B3, B4 |
| B5 | B1 to B5 |
| B6 | B1 to B6 |

An edge a → b is a **back edge** if **b dominates a**: the edge jumps back to a node you must have passed through to get to a. In the matrix graph: B3 → B3, B4 → B2 (B2 dom B4) and B6 → B6.

<!-- teaches: natural-loop = natural loop -->
The **natural loop** of a back edge n → h is h (the **header**) plus every node that can reach n **without going through h**. For B4 → B2: start at B4, walk backward: B3 (pred of B4), then B2 is the header, stop. Loop = **{B2, B3, B4}**. For B3 → B3: {B3}. For B6 → B6: {B6}. Exactly the three loops spotted by eye in §8.1, now found by an algorithm. The header is the single entry, which is why code motion (§9.2) can put a preheader in front of it.

A flow graph is **reducible** if every retreating edge is a back edge; all `while`/`for`/`if` programs without `goto` are reducible.

**Check yourself**

<!-- q: idea=natural-loop type=apply -->
1. Flow graph: 1 → 2, 2 → 3, 3 → 4, 4 → 2, 4 → 5, 3 → 5. Find the dominators of 5, the back edges, and the natural loop.

<details>
<summary>Answer</summary>

Paths to 5: 1-2-3-5 and 1-2-3-4-5. Both pass 1, 2, 3: dom(5) = {1, 2, 3, 5}. dom(4) = {1, 2, 3, 4}, so 4 → 2 is a back edge (2 dom 4). Its natural loop: header 2, plus nodes reaching 4 without passing 2: 4, 3. Loop = **{2, 3, 4}**.

</details>

## 9.8 Practice: the data-flow workout

You can now apply the optimizer's basic tools, find loop invariants and induction variables, set up any gen/kill data-flow problem, and solve reaching definitions, live variables and available expressions by iteration, plus find dominators and natural loops.

**Revise this**

- Apply CSE, copy propagation, dead code elimination and constant folding in sequence (§9.1).
- Move a loop invariant out; strength-reduce `4 * i` into `t = t + 4` (§9.2).
- State direction and meet for reaching definitions, liveness, available expressions (§9.3).
- Fill gen/kill and iterate reaching definitions to a fixed point (§9.4).
- Fill use/def and iterate liveness backward (§9.5).
- Find dominators, back edges and natural loops (§9.7).

<!-- q: idea=gen-kill type=apply -->
**Task 1 (guided).** A program has definitions d1: `x = 1` (B1), d2: `y = 2` (B1), d3: `x = 3` (B2), d4: `y = x` (B3). Give gen and kill for B1, B2, B3.

<details>
<summary>Answer</summary>

B1: gen {d1, d2}, kill {d3, d4} (other definitions of x and y). B2: gen {d3}, kill {d1}. B3: gen {d4}, kill {d2}.

</details>

<!-- q: idea=live-variables type=apply unseen="straight-line liveness for registers" -->
**Task 2 (guided).** Straight-line code, only `r` live at the end: `p = a + b; q = p * c; a = q - p; r = a + q`. Which variables are live just before each line, and what is the most live at once?

<details>
<summary>Answer</summary>

Backward from {r}:
- before `r = a + q`: {a, q}
- before `a = q - p`: {q, p}
- before `q = p * c`: {p, c}
- before `p = a + b`: {a, b, c}

At most **3** live at once (before line 1: a, b, c), so 3 registers suffice without spilling.

</details>

<!-- q: idea=available-expressions type=apply unseen="loop available expressions" -->
**Task 3 (on your own).** B1: `t = x * y` → B2. B2: `u = x * y; x = x + 1` → B2 (loop) and → B3. Is `x * y` available at the start of B2? Can `u = x * y` reuse t?

<details>
<summary>Answer</summary>

IN[B2] = OUT[B1] ∩ OUT[B2]. OUT[B1] = {x*y}. In B2, `u = x * y` computes x*y, but then `x = x + 1` assigns x, which kills every expression using x (both x*y and x+1). So e_gen[B2] = ∅ and OUT[B2] = ∅ once the iteration settles. IN[B2] = {x*y} ∩ ∅ = **∅**. Not available: on the second trip round the loop x has changed, so `u = x * y` must be recomputed.

</details>

<!-- q: idea=dominator type=apply unseen="diamond with loop" -->
**Task 4 (on your own).** Flow graph: 1 → 2, 1 → 3, 2 → 4, 3 → 4, 4 → 1, 4 → 5. Dominators of each node, back edges, natural loops.

<details>
<summary>Answer</summary>

dom(1) = {1}; dom(2) = {1, 2}; dom(3) = {1, 3}; dom(4) = {1, 4} (paths via 2 or 3, so neither dominates 4); dom(5) = {1, 4, 5}. Edge 4 → 1: 1 dom 4, so it is a **back edge**. Natural loop: header 1 plus nodes reaching 4 without passing 1: 4, 2, 3. Loop = **{1, 2, 3, 4}**.

</details>

<!-- q: idea=reaching-definitions type=build unseen="if-else reaching definitions" -->
**Task 5 (chapter project).** Blocks: B1: d1 `a = 1`, d2 `b = 2` → B2, B3. B2: d3 `a = b + 1` → B4. B3: d4 `b = a + 2` → B4. B4: d5 `c = a + b` → EXIT. Compute reaching definitions to a fixed point, and say whether constant propagation can fold `c` in B4. You are done when the checklist is yes.

<!-- checklist: id=rd-project -->
- [ ] gen and kill are listed for all four blocks.
- [ ] IN[B1] is empty and OUT[B1] = {d1, d2}.
- [ ] IN[B4] is the union of OUT[B2] and OUT[B3].
- [ ] You found which definitions of a and b reach B4.
- [ ] Your constant-propagation verdict follows from those definitions.

<details>
<summary>Answer</summary>

| Block | gen | kill |
|---|---|---|
| B1 | {d1, d2} | {d3, d4} |
| B2 | {d3} | {d1} |
| B3 | {d4} | {d2} |
| B4 | {d5} | ∅ |

OUT[B1] = {d1, d2}. OUT[B2] = {d3} ∪ ({d1, d2} − {d1}) = {d2, d3}. OUT[B3] = {d4} ∪ ({d1, d2} − {d2}) = {d1, d4}. IN[B4] = {d1, d2, d3, d4}. OUT[B4] = {d1, d2, d3, d4, d5}. One pass is enough (no loops); a second confirms it.

Definitions reaching B4: a from d1 (= 1) and d3 (= b + 1 = 3); b from d2 (= 2) and d4 (= a + 2 = 3). Via B2: a = 3, b = 2, so c = 5. Via B3: a = 1, b = 3, so c = 4. Constant propagation meets a = 1 meet 3 = NAC: **c cannot be folded**, and rightly so: c really differs by path.

</details>
