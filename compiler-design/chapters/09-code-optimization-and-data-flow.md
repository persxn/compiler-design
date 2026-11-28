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

In chapter 1, desk 5 turned four instructions into two. This chapter is about how, and when it is allowed. "Optimization" is a misleading name: the result is rarely optimal, only *better* (faster, smaller), and the one rule that can never be broken is that the program must still mean exactly the same thing. This section is the toolbox of transformations; the rest of the chapter is about the analysis that tells the compiler when each one is **safe** (Dragon Book 9.1).

Optimizations are **local** (inside one basic block, as with the block DAG of §8.2) or **global** (across blocks of a whole function, using the flow graph of §8.1). The same four tools appear at both levels. Think of them as four people at desk 5, each with one narrow job, passing the sheet round the table until none of them can find anything more to do.

<!-- teaches: cse = common subexpression elimination -->
### Common subexpression elimination

An expression `E` is a **common subexpression** if it was computed before and none of its operands has changed since. Then reuse the old result:

```text
t1 = 4 * i              t1 = 4 * i
x = a[t1]        →      x = a[t1]
t2 = 4 * i              y = b[t1]
y = b[t2]
```

Inside a block, this is exactly what the DAG of a basic block does (§8.2): the second `4 * i` finds the existing node, and t2 becomes a second tag on it. Globally, "computed before" must hold on **every** path that reaches the use, which is exactly what available-expressions analysis (§9.6) computes.

<!-- teaches: copy-propagation = copy propagation -->
### Copy propagation

After a copy `x = y`, use y instead of x wherever possible, as long as neither x nor y is assigned in between. It rarely saves anything by itself, but it often turns the copy into dead code:

```text
x = t3                  x = t3
a[t2] = t5       →      a[t2] = t5
a[t4] = x               a[t4] = t3          (x may now be unused)
```

<!-- teaches: dead-code = dead code elimination -->
### Dead code elimination

A variable is **dead** at a point if its value will never be used again. An instruction that computes a dead value, with no side effect, is **dead code**: delete it. After the copy propagation above, if x is dead, `x = t3` goes. Code that can never run (after an unconditional jump, or under `if (debug)` when debug is the constant false) is deleted too; that kind is called unreachable code.

<!-- teaches: constant-folding = constant folding -->
### Constant folding

Compute at compile time anything whose operands are known constants: `t = 2 * 3.14` becomes `t = 6.28`; `if (1 < 0) goto L` disappears, because the test is false every time. Its partner is replacing a variable by a constant when the compiler knows the variable holds that constant at that point, as after `k = 3` with no other assignment to k in between. That partner is called **constant propagation**; finding out when it is safe across blocks is the work of §9.6.

### Desk 5, replayed

Now replay what happened to the running line in chapter 1. Desk 4 wrote:

```text
t1 = inttofloat(60)
t2 = id3 * t1
t3 = id2 + t2
id1 = t3
```

1. **Constant folding.** `inttofloat(60)` has a constant operand, so the compiler converts now: `t1 = 60.0`. One less conversion every time the program runs.
2. **Propagation.** t1 now holds a known constant and is not assigned again, so its use is replaced: `t2 = id3 * 60.0`.
3. **Dead code.** Nothing reads t1 any more, and it is a temporary (dead at the end of the block), so `t1 = 60.0` goes.
4. **Copy.** `id1 = t3` copies a temporary that is used nowhere else. Turn it around: compute the sum straight into id1 and drop t3. This is the block DAG's trick of tagging id1 on the `+` node, and the same as copy propagation followed by dead code, applied to the copy's other side.

What is left is `t2 = id3 * 60.0; id1 = id2 + t2`: desk 5's two lines, up to the temporary's name. Four instructions became two, and each step was one tool, applied where its condition held.

### Watch the tools feed each other

The tools are strongest in a chain, each one creating work for the next. Take this code, where only z is needed afterwards:

```text
1) k = 3
2) t1 = k * 4
3) t2 = t1 + 2
4) x = t2
5) if k > 5 goto 8
6) y = x + 1
7) goto 9
8) y = x - 1
9) z = y
```

| Round | Tool | What changes |
|---|---|---|
| 1 | propagation | k is 3 on lines 2 and 5: `t1 = 3 * 4`, `if 3 > 5 goto 8` |
| 2 | folding | `t1 = 12`; the test `3 > 5` is false every time, so the jump never happens: delete line 5 |
| 3 | unreachable code | line 8 was reached only by that jump: delete it; now `goto 9` jumps to the very next line: delete it too |
| 4 | propagation and folding | `t2 = 12 + 2 = 14`; the copy `x = t2` gives x = 14; `y = 14 + 1 = 15`; `z = 15` |
| 5 | dead code | k, t1, t2, x and y are never read again: delete their assignments |

The nine lines become one: **`z = 15`**. Run the original in your head (k = 3, t1 = 12, t2 = 14, x = 14, the test fails, y = 15, z = 15) and the answer agrees. No single tool could have done this: folding could not fold the test until propagation put a 3 in it, and dead code had nothing to delete until propagation removed every use. Optimizers therefore run the toolbox repeatedly until a whole round changes nothing.

### When an "optimization" changes the meaning

The mistakes are all the same mistake: applying a tool where its condition does not hold, so the program means something else.

- **Reusing a value whose operand changed.** `t1 = a + b; a = a + 1; t2 = a + b`, and the optimizer writes `t2 = t1`. With a = 1, b = 2: the original gives t2 = 4, the "optimized" one gives 3. Same text, different value; Check yourself question 2 below.
- **Deleting dead code that had a side effect.** `x = 1 / y` with x never used looks dead, but if y can be 0 the original program stops with a division error and the optimized one carries on. Calls to functions that print or write files are never dead, whatever their result.
- **Treating floating-point arithmetic like school algebra.** `(a + b) + c` and `a + (b + c)` can round differently in floating point, so reordering them may change the last digits of a result. GCC and Clang do not do it unless you allow it with a flag such as `-ffast-math` (which `-Ofast` switches on); some other compilers allow it by default, so check yours.

<!-- checked: how=reworded date=2026-11-29 ref="named GCC/Clang default (no reassociation without -ffast-math/-Ofast); Intel's compilers default to a fast floating-point model, so the general claim was narrowed" h=ff60b3d7 -->

In each case the symptom is the same in practice: a program that works without optimization and misbehaves with it. Usually the bug is in the program (it relied on something the language does not promise), occasionally in the optimizer; either way the cure is to know each tool's condition.

### Why a toolbox of small tools

Why not one big "make it better" pass? Because each small tool has one simple safety condition that can be checked, and simple conditions are what make an optimizer trustworthy. The cost is that small tools need each other, so the optimizer loops over them, spending compile time to save run time. The other cost is that the conditions ("not changed since", "never used again", "the same constant on every path") are questions about all paths through the flow graph. Answering those is what the rest of this chapter builds.

> **GATE radar.** A classic one-mark question shows code before and after and asks which optimization was applied. Name the tool by its condition: reused a value (common subexpression elimination), replaced a variable by another variable (copy propagation), replaced a variable by a constant (constant propagation, §9.6), computed at compile time (constant folding), deleted something unused or unreachable (dead code elimination).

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

<!-- q: idea=constant-folding type=apply wrong="folding alone finishes the job" -->
3. Optimize as far as the four tools allow, with only `w` live at the end, and name the tool at each step: `n = 8; m = n / 2; p = m; w = p * 3`.

<details>
<summary>Answer</summary>

Propagation: `m = 8 / 2`. Folding: `m = 4`. Propagation again (p is a copy of m, which is now 4): p = 4, so `w = 4 * 3`. Folding: `w = 12`. Dead code: n, m and p are never read again, so their assignments go. Result: **`w = 12`**. Folding alone could do nothing at the start, because no operator had two constant operands until propagation supplied them.

</details>

## 9.2 Loop optimizations

Programs spend most of their time in loops, so a cycle saved inside a loop is saved a thousand times, and a cycle saved outside one is saved once. The matrix code of §8.1 makes the point: its inner loop body (B3) runs 100 times, while `i = 1` in B1 runs once. Three transformations do most of the work on loops (Dragon Book 9.1.6 to 9.1.8).

Picture the translation office filling in 100 copies of the same form. A sensible clerk does not look up today's date afresh for every copy; they look it up once and write it on each. And when the forms are numbered 88, 176, 264, ..., they do not multiply for each one; they add 88 to the last number. Those two habits are code motion and strength reduction. Where the picture breaks: the clerk knows there are 100 forms. The compiler often does not know whether the loop will run even once, and that matters for what it may move.

<!-- teaches: code-motion = loop-invariant code motion -->
### Code motion: take it out of the loop

A computation is **loop invariant** if it gives the same value on every iteration: its operands are constants, or are assigned only outside the loop, or are themselves invariant. Move it to just before the loop, into a **preheader**, a new block placed so that every entry into the loop passes through it once:

```text
while (i <= limit - 2) { ... }           t = limit - 2
                                   →     while (i <= t) { ... }
```

`limit - 2` used to be computed on every test; now once. Safe only if the loop does not change `limit`.

Now do it on real code. The inner loop of the matrix code is block B3, lines 3 to 9:

```text
 3) t1 = 10 * i
 4) t2 = t1 + j
 5) t3 = 8 * t2
 6) t4 = t3 - 88
 7) a[t4] = 0.0
 8) j = j + 1
 9) if j <= 10 goto (3)
```

Check each operand of line 3. 10 is a constant. i: is it assigned anywhere inside B3? Lines 3 to 9 assign t1, t2, t3, t4, a cell of a, and j, never i. So `10 * i` has the same value on all ten trips round the inner loop: it is invariant. Lines 4 and 5 are not, because they depend on j, which line 8 changes every trip. Move line 3 into a preheader in front of B3 (in this program, the end of B2, right after `j = 1`, does the job, because B2 is the only way into B3 from outside). Count what that saves: line 3 used to run 10 × 10 = **100** times; in the preheader it runs **10** times, once per trip of the outer loop.

Change one thing: ask the same question about the **outer** loop, {B2, B3, B4}. Now B4 is inside the loop, and B4 contains `i = i + 1`. So i *is* assigned inside this loop, `10 * i` changes from one outer trip to the next, and it cannot move further out. The same instruction is invariant in one loop and not in the loop around it; "invariant" is always "invariant with respect to a particular loop".

Being invariant is not enough. The move must also not make the program do something the original would not. The usual way this fails:

```text
for (k = 0; k < n; k++)
    if (y != 0)
        s = s + 100 / y;
```

`100 / y` is invariant (y never changes in the loop), so a careless optimizer hoists `t = 100 / y` to the preheader. Run it with y = 0: the original never divides, because the test protects the division, and finishes normally. The "optimized" program divides by zero before the loop starts and crashes. The same happens with n = 0, where the original body never runs at all. The rule that prevents it: hoist an instruction only if it would have run anyway (its block is on every path through the loop to the exit) or if running it early can do no harm. Finding "on every path" is a job for the dominators of §9.7.

<!-- teaches: induction-variable = induction variable -->
### Induction variables

A variable that changes by a fixed amount each iteration is an **induction variable**: the loop counter i (i = i + 1), and anything computed as a linear function of it, such as `t = 4 * i` (goes up by 4). When several move in lockstep, often only one is needed.

Look at the diagonal loop of the matrix code, B6:

```text
13) t5 = i - 1
14) t6 = 88 * t5
15) a[t6] = 1.0
16) i = i + 1
17) if i <= 10 goto (13)
```

Tabulate the first trips:

| Trip | i | t5 = i − 1 | t6 = 88 × t5 |
|---|---|---|---|
| 1 | 1 | 0 | 0 |
| 2 | 2 | 1 | 88 |
| 3 | 3 | 2 | 176 |
| ... | ... | ... | ... |
| 10 | 10 | 9 | 792 |

i goes up by 1, t5 by 1, t6 by 88, every trip. All three are induction variables in one family: t5 and t6 are linear functions of i. The loop works hard (a subtraction and a multiplication per trip) only to produce a number that grows by 88 each time.

<!-- teaches: strength-reduction = strength reduction -->
### Strength reduction

Replace an expensive operation with a cheaper one. In loops, the big win is replacing a multiplication of an induction variable with an addition. For B6: give t6 its first value before the loop (on trip 1, t6 = 0), and at the end of each trip add 88 instead of multiplying:

```text
12) i = 1                      12) i = 1
13) t5 = i - 1                     t6 = 0
14) t6 = 88 * t5         →     13) a[t6] = 1.0
15) a[t6] = 1.0                    i = i + 1
16) i = i + 1                      t6 = t6 + 88
17) if i <= 10 goto (13)           if i <= 10 goto (13)
```

t5 had only one user, line 14, which is gone, so t5 is dead and deleted. Now go one step further. i is used only to count trips. When i ≤ 10 is tested, t6 has just become 88 × (i − 1), so "i ≤ 10" is the same test as "t6 ≤ 792". Rewrite the test in terms of t6 and i is no longer used for anything inside the loop. If i is also not used after the loop, delete it: **induction variable elimination**.

```text
12) t6 = 0
13) a[t6] = 1.0
14) t6 = t6 + 88
15) if t6 <= 792 goto (13)
```

Run both versions: they store 1.0 at offsets 0, 88, 176, ..., 792, the same ten cells. The original did 10 multiplications in this loop; the new one does none, and the loop body is 3 instructions instead of 5. Together with the code motion above, the matrix program goes from 210 multiplications to 110.

The usual mistake here is forgetting the initialization, or putting it in the wrong place: `t6 = 0` must run once before the first trip, in the preheader, not inside the loop. Inside the loop it would reset t6 every trip and every store would go to cell 0. The other is deleting i when the code after the loop still reads it: the original loop leaves i = 11, and a later `print(i)` would need that.

### Why compilers bother, and what it costs

Multiplication has traditionally cost more than addition, and array indexing produces a multiplication by the element size in nearly every loop that walks an array, so strength reduction pays off in exactly the code where time is spent. Code motion saves whole instructions per trip. The price is paid in registers. After code motion, t1 must stay alive across the whole inner loop instead of for two lines; after strength reduction, t6 is a new value that lives across the loop. Each one is a longer life that may need a register for the whole loop, and §8.5 showed what happens when there are more values alive at once than registers: spills, inside the very loop you were trying to speed up.

> **GATE radar.** The GATE 2027 syllabus lists local optimization and data-flow analyses but not loop optimizations by name; semester exams ask for them often, usually as "identify the loop-invariant computations" or "apply strength reduction to this loop".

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
i = 0
t = 0
L: if i >= n goto E
   s = s + t
   i = i + 1
   t = t + 8
   goto L
E:
```

The multiplication inside the loop is gone; t increases by 8 per iteration, in step with i, and its starting value 0 is set once, before the loop.

</details>

<!-- q: idea=induction-variable type=apply -->
3. After `t1 = 10 * i` has been moved out of the inner loop B3, which variables in lines 4 to 9 are induction variables of that loop, by how much does each grow per trip, and how would you strength-reduce `t3 = 8 * t2`?

<details>
<summary>Answer</summary>

j grows by 1 (line 8). t2 = t1 + j grows by 1, since t1 is now fixed for the whole inner loop. t3 = 8 × t2 grows by 8, and t4 = t3 − 88 by 8. To strength-reduce t3: in the preheader, after `t1 = 10 * i`, set `t3 = 8 * (t1 + 1)` (its value on the first trip, where j = 1); in the loop, delete lines 4 and 5 and add `t3 = t3 + 8` after `j = j + 1`. The inner loop then has no multiplication at all; the preheader does 2 per outer trip (for t1 and for t3's first value), 20 in all, where lines 3 and 5 used to do 200.

</details>

## 9.3 Data-flow analysis: one recipe for many questions

Every tool of §9.1 had a condition, and across blocks every condition is a question about **all paths** through the flow graph: "is this the only definition that can reach here?", "will this variable be used again?", "was this expression computed on every path to here?". A loop means infinitely many paths, so the compiler cannot walk them one by one. **Data-flow analysis** answers all such questions with one recipe, run on the blocks instead of the paths (Dragon Book 9.2 and 9.3).

### A question you have already met: "might not have been initialized"

Before the recipe, a question every Java programmer has seen the compiler answer. This Java fragment does not compile:

```text
int x;
if (p) { x = 1; }
System.out.println(x + 1);
```

`javac` stops with `error: variable x might not have been initialized`. It did not run your program. It looked at the flow graph and asked, for the point where x is read: "on **every** path from the start to here, has x been assigned?" Here is that graph in three-address style, with each block's assignments:

```text
B1: p = ...          → B2 (p true), B3 (p false)
B2: x = 1            → B4
B3: y = 2            → B4
B4: z = x + 1
```

(B3 assigns y only so that it does something; the Java fragment's else-branch is empty.)

Track one set of facts per block: "variables surely assigned". Coming out of B1: {p}. Out of B2: {p, x}. Out of B3: {p, y}. Into B4, the two paths meet, and a variable is *surely* assigned only if it is assigned on both: {p, x} ∩ {p, y} = **{p}**. x is not in the set, so `x + 1` might read an unassigned x: that is javac's error, worked out on four blocks.

Change one word in the question: "on **some** path, has x been assigned?" Same graph, same blocks, but at the join take the union: {p, x} ∪ {p, y} = {p, x, y}. Now x is in. Same facts, same blocks, one different operation at the join, and the opposite answer. That operation is the heart of the recipe.

<!-- teaches: dataflow-framework = data-flow framework, transfer function, meet operator -->
### The recipe

For each block B, two sets: **IN[B]** (the facts at its start) and **OUT[B]** (at its end). Then decide four things:

1. **Domain**: what is a fact? (a definition, a variable, an expression)
2. **Direction**: **forward** (facts flow with execution: OUT from IN) or **backward** (facts flow against it: IN from OUT).
3. **Transfer function** of a block: how the block changes the facts.
4. **Meet operator**: how facts from several paths combine at a join: **union** (∪, "on some path") or **intersection** (∩, "on every path").

For "surely assigned": domain, variables; direction, forward (what is true at a point depends on what ran before it); transfer function, "add the variables this block assigns"; meet, ∩. For "maybe assigned", the same except meet ∪.

Picture gossip passing between the houses of a village. Each house (a block) hears news from its neighbours, adds what it knows, crosses out what it knows to be stale, and passes the result on. Where two streets meet, a ∪ village believes anything that arrived along *either* street; a ∩ village believes only what arrived along *both*. You keep letting the news travel until a whole round brings nobody anything new. Where the picture breaks: real gossip never stops changing. Here the facts are a fixed, finite list, and each house's set only ever moves in one direction, which is why the process always stops.

<!-- teaches: gen-kill = gen set, kill set -->
### Gen and kill

Most classic problems have the same transfer function shape:

```text
forward:   OUT[B] = gen[B] ∪ (IN[B] − kill[B])
backward:  IN[B]  = use[B] ∪ (OUT[B] − def[B])
```

**gen[B]**: facts the block creates. **kill[B]**: facts the block destroys. Read it as: "what comes out is what the block makes, plus what came in and survived". For "surely assigned", gen[B] is the set of variables B assigns and kill[B] is empty, since assigning never un-assigns anything. In the problems of the next three sections kill is not empty: assigning x destroys "the old definition of x reaches here" and "the expression x + y is still valid". The backward line has its own names, use and def, because in that direction the facts are uses of variables; it is the same shape turned round.

### The iterative algorithm

1. Initialise every IN and OUT (to the empty set for ∪ problems; to "everything" for ∩ problems), except at the boundary: the entry block's IN for a forward problem, the exit's OUT for a backward one, which get whatever is true there (for "surely assigned": nothing has been assigned at the start, so ∅).
2. Visit every block, recomputing its sets from its neighbours.
3. Repeat until a full pass changes nothing.

### Watch it run on a loop, and watch the start value matter

The diamond needed only one pass because it has no loop. Loops are where iteration earns its keep. Take:

```text
B1: x = 0            → B2
B2: y = x + 1        → B2 (loop), B3
B3: z = y
```

Is x surely assigned at the start of B2? Obviously yes: the only way in from outside passes `x = 0`, and nothing un-assigns it. Let the recipe find that. IN[B2] = OUT[B1] ∩ OUT[B2], because B2 has two predecessors, B1 and itself. Initialize as the rule says, OUT[B2] = everything = {x, y, z}:

| Pass | IN[B2] | OUT[B2] |
|---|---|---|
| 1 | {x} ∩ {x, y, z} = {x} | {y} ∪ {x} = {x, y} |
| 2 | {x} ∩ {x, y} = {x} | {x, y} |

Pass 2 changes nothing: x is surely assigned in B2. Now make the usual mistake and initialize OUT[B2] to ∅, as you would for a ∪ problem:

| Pass | IN[B2] | OUT[B2] |
|---|---|---|
| 1 | {x} ∩ ∅ = ∅ | {y} ∪ ∅ = {y} |
| 2 | {x} ∩ {y} = ∅ | {y} |

Stuck at ∅. The analysis now claims x might be unassigned at `y = x + 1`, and a Java-style compiler would reject a correct program. What went wrong: the loop edge B2 → B2 fed B2 its own starting guess, and with ∩, a starting guess of "nothing" wipes out every fact that arrives from B1. Starting from "everything" says "assume the best about paths you have not looked at yet", and the iteration then removes only what some real path contradicts. For ∪ problems the reasoning flips: start from ∅ and let real paths add facts.

### Why it always stops, and gives the right answer

In a ∪ problem started at ∅, a set can only gain facts from one pass to the next; in a ∩ problem started at "everything", it can only lose them. There are finitely many facts, so each set can change only a limited number of times, and after the last change one more pass confirms nothing moves. With 4 blocks and 7 possible facts, for example, each block's OUT can gain (or lose) each fact at most once, so there are at most 4 × 7 = 28 changes to OUT sets in all, however the passes are arranged. Visiting the blocks in the direction the facts flow (top to bottom for a forward problem, bottom to top for backward) usually settles in two or three passes.

Why not just enumerate paths? Because a loop makes their number infinite, and even without loops it doubles with every if-statement. The recipe never looks at a path; it looks at each block a few times. The price is precision: at a join it remembers only the combined set, not which path each fact came from, so it can be more cautious than the truth. §9.6 meets a case where that caution loses a real optimization.

### The three you must know

| Problem | Domain | Direction | Meet | Equation | Use |
|---|---|---|---|---|---|
| Reaching definitions (§9.4) | definitions | forward | ∪ | OUT = gen ∪ (IN − kill) | constant propagation (§9.6), use-def chains |
| Live variables (§9.5) | variables | backward | ∪ | IN = use ∪ (OUT − def) | register allocation, dead code |
| Available expressions (§9.6) | expressions | forward | ∩ | OUT = e_gen ∪ (IN − e_kill) | global common subexpressions |

Why ∪ or ∩? Reaching and live ask "**may** it happen on **some** path?" (∪). Available asks "has it **definitely** happened on **every** path?" (∩), just like "surely assigned".

> **GATE radar.** Before writing any equation, write the direction and the meet. Most wrong answers to data-flow questions come from running liveness forward or using ∪ for "computed on every path" problems, not from arithmetic.

**Check yourself**

<!-- q: idea=dataflow-framework type=decide wrong="all analyses are forward" -->
1. You want to know at each point whether a variable "might be read before it is next written". Direction and meet?

<details>
<summary>Answer</summary>

That is liveness: the answer depends on what happens **later**, so information flows **backward**; and "might" means on **some** path, so the meet is **union**.

</details>

<!-- q: idea=gen-kill type=predict wrong="the start value never matters" -->
2. In the "surely assigned" diamond, add a loop edge B4 → B2 (B2 then has predecessors B1 and B4). With the correct start ("everything"), what is IN[B4] once the iteration settles? And what would a start of ∅ give for IN[B2]?

<details>
<summary>Answer</summary>

Correct start, visiting B1 to B4: IN[B2] = OUT[B1] ∩ OUT[B4] = {p} ∩ {p, x, y, z} = {p}, so OUT[B2] = {p, x}; OUT[B3] = {p, y}; IN[B4] = {p, x} ∩ {p, y} = {p}, so OUT[B4] = {p, z}. The next pass gives IN[B2] = {p} ∩ {p, z} = {p} again, and nothing changes. **IN[B4] = {p}**: x is still not surely assigned, loop or no loop.

With a start of ∅: IN[B2] = {p} ∩ ∅ = **∅**, so OUT[B2] = {x}; IN[B4] = {x} ∩ {p, y} = ∅, so OUT[B4] = {z}; on the next pass IN[B2] = {p} ∩ {z} = ∅ again, and it stays there. The analysis would claim that even p might be unassigned in B2, though B1 assigns p on the only way in. A wrong start value does not just lose precision on one variable; it spreads round the loop.

</details>

## 9.4 Reaching definitions

<!-- teaches: reaching-definitions = reaching definitions -->
You are the optimizer, looking at `i = i + 1` somewhere in a loop, and you want to know: where could the i on the right-hand side have been set? If the answer is "only by `i = 4`", the use can become 4 and the addition can be folded. If it is "by `i = 4` or by `i = m - 1`", it cannot. That question has a name.

A **definition** of x is an instruction that assigns x. Definition d **reaches** point p if there is a path from d to p along which x is not redefined (Dragon Book 9.2.4). If only one definition of x reaches a use, and it is `x = 4`, the use can become 4: that is constant propagation (§9.6). If two reach it, the compiler cannot know which.

Think of each definition as a signed note, "x was set here, by d3", that travels forward along every edge. A note is torn up the moment the path passes another assignment to the same variable, because from then on that newer definition is the one in force. At a join, notes from both incoming paths are kept (∪): a use *may* see either. The picture breaks in one place: the analysis does not know which branch a run will take, so it keeps the notes of every path, including paths no real input ever takes.

Say the set-up first, as every data-flow answer should: domain, definitions; direction, **forward**; meet, **union**; equations OUT[B] = gen[B] ∪ (IN[B] − kill[B]) and IN[B] = ∪ OUT[P] over predecessors P.

### Gen and kill, worked out with reasons

For each block: **gen[B]** = definitions in B that reach its end (the last definition of each variable in B). **kill[B]** = all *other* definitions, anywhere in the program, of the variables B defines.

Two details catch people. First, if a block assigns the same variable twice, only the **last** assignment is in gen, because the first is torn up inside the block itself. In a block `d1: x = 1; d2: y = x; d3: x = 2`, gen = {d2, d3}, not {d1, d2, d3}; and d1 is in kill (it is a definition of x other than the surviving one). Second, kill looks at the **whole program**, not just the block: every definition elsewhere of a variable this block assigns is torn up when control passes through the block.

### Worked (Dragon Book Example 9.12)

```text
B1:  d1: i = m - 1          B3:  d6: a = u2
     d2: j = n
     d3: a = u1             B4:  d7: i = u3

B2:  d4: i = i + 1
     d5: j = j - 1

Edges: ENTRY → B1, B1 → B2, B2 → B3, B2 → B4, B3 → B4, B4 → B2, B4 → EXIT
```

Definitions of each variable: i: d1, d4, d7. j: d2, d5. a: d3, d6. Now each row, with its reason:

| Block | gen | kill | Why |
|---|---|---|---|
| B1 | {d1, d2, d3} | {d4, d5, d6, d7} | B1 assigns i, j, a: kill the other definitions of i (d4, d7), j (d5), a (d6) |
| B2 | {d4, d5} | {d1, d2, d7} | assigns i and j: other i's are d1, d7; other j is d2 |
| B3 | {d6} | {d3} | assigns a: the other a is d3 |
| B4 | {d7} | {d1, d4} | assigns i: the other i's are d1, d4 |

Write sets as 7-bit vectors d1...d7, the way exam answers usually do. Start with every OUT = 0000000, then visit B1, B2, B3, B4 in order, using `IN[B] = ∪ OUT[predecessors]` and `OUT[B] = gen ∪ (IN − kill)`.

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch9/check9.py (df.py solver): table, 3 passes in order, 4 in reverse, edge-deleted and empty-kill variants all match; agrees with Dragon Book Fig. 9.15" h=86f28f91 -->

Read one fact the way an optimizer would. IN[B2] = 1110111 = {d1, d2, d3, d5, d6, d7}. The definitions of i in it are **d1 and d7**: the i in B2's `i = i + 1` was set either by `i = m - 1` (first time into the loop) or by `i = u3` (coming round from B4). d4, B2's own `i = i + 1`, is *not* there: every path from d4 back to B2 goes through B4, which reassigns i. Two definitions reach, so the value is not a single known constant.

### Change one thing: delete the edge B2 → B4

Suppose B2 could only continue into B3, so the edges are B2 → B3 → B4 → B2. Rerun the iteration. B4 now has a single predecessor, B3, so IN[B4] = OUT[B3] = 0001110 = {d4, d5, d6}, and OUT[B4] = 0000111. IN[B2], B3 and the rest come out as before. The difference is in a: with the edge, d3 (`a = u1`) and d6 (`a = u2`) both reached B4, because the edge B2 → B4 skipped B3. Without it, every path to B4 passes `a = u2`, which tears up the d3 note: only **d6** reaches. One edge decides whether a use of a in B4 has one possible source or two.

### When kill is wrong

The usual slip is building kill from the block alone, for example leaving kill[B4] empty because "B4 has only one instruction and nothing in it is killed". Run the iteration with that mistake: IN[B2] becomes 1111111, so the analysis now says **three** definitions of i, d1, d4 and d7, reach B2. That is false (d4 never survives B4), but nothing crashes: the answer is just less precise. With a wider IN set, the optimizer misses constants it could have folded. Notice the shape of the symptom: in reaching definitions, an error in kill makes sets too big, and too big is safe but wasteful. That is why such slips survive unnoticed in an exam answer until you check one fact by hand ("can d4 really get back to B2 without passing B4?").

### How many passes?

Visiting in the order B1, B2, B3, B4 settled in 3 passes, counting the last pass that changes nothing. Visit B4, B3, B2, B1 instead and you get the same final table after 4: every block waits a pass for news from the block before it. The answer never depends on the order, only the amount of work does. For a forward problem, visit in flow order.

### Why the compiler wants this

Reaching definitions turn into **use-def chains**: for each use of a variable, the list of definitions that might have supplied its value. Constant propagation (§9.6) reads them: if exactly one definition reaches a use and it assigns a constant, substitute the constant. Loop-invariant code motion reads them too: an operand is invariant in a loop if all its reaching definitions are outside the loop. The analysis costs a few passes of bit-vector operations, each block's sets fitting in a handful of machine words, which is why compilers could afford it even on slow machines.

**Check yourself**

<!-- q: idea=reaching-definitions type=apply -->
1. Which definitions of `a` reach the start of B4 in Example 9.12, and what does that mean?

<details>
<summary>Answer</summary>

IN[B4] = 0011110: d3, d4, d5, d6. Of these, d3 (`a = u1`) and d6 (`a = u2`) define a. Both reach B4: through B3, d6 replaces d3; but the edge B2 → B4 skips B3, so d3 survives that path. A use of a in B4 could see either value.

</details>

<!-- q: idea=reaching-definitions type=apply wrong="a loop's own definitions never reach its header" -->
2. An exam-style question. Give gen, kill, and IN and OUT of every block once the iteration settles:

```text
B1: d1: x = 5
    d2: y = 1          → B2
B2: d3: y = y * x
    d4: x = x - 1      → B2, B3
B3: d5: z = y
```

<details>
<summary>Answer</summary>

gen: B1 {d1, d2}, B2 {d3, d4}, B3 {d5}. kill: B1 {d3, d4}, B2 {d1, d2}, B3 ∅. IN[B2] = OUT[B1] ∪ OUT[B2] (B2 is its own predecessor). Pass 1: OUT[B1] = {d1, d2}; IN[B2] = {d1, d2}; OUT[B2] = {d3, d4}; IN[B3] = {d3, d4}; OUT[B3] = {d3, d4, d5}. Pass 2: IN[B2] = {d1, d2} ∪ {d3, d4} = **{d1, d2, d3, d4}**; OUT[B2] = {d3, d4} ∪ ({d1, d2, d3, d4} − {d1, d2}) = {d3, d4}, unchanged. Pass 3 changes nothing. So IN[B1] = ∅, OUT[B1] = {d1, d2}; IN[B2] = {d1, d2, d3, d4}, OUT[B2] = {d3, d4}; IN[B3] = {d3, d4}, OUT[B3] = {d3, d4, d5}. At the top of the loop, x might come from d1 or d4: not a constant, as you would expect of a loop counter.

</details>

## 9.5 Live variables

The code generator of §8.3 needed to know, at the end of each block, which variables would be used again, and it simply *assumed* an answer: user variables live, temporaries dead. That assumption is safe but crude. It makes the generator store values nobody will read, and it cannot spot that an assignment in one block is wasted because every path after it overwrites the variable. Liveness analysis replaces the assumption with the truth, computed over the whole flow graph.

<!-- teaches: live-variables = live variable analysis, use set, def set -->
A variable x is **live** at point p if its value at p may be **used** along some path starting at p, before x is redefined. Otherwise it is **dead** at p (Dragon Book 9.2.5). Liveness drives register allocation (a dead value does not need a register, §8.5) and dead code elimination (assigning a variable that is dead right after is useless). It is the same idea as the next-use information of §8.3, which scanned one block backward; now the scan crosses block boundaries and loops.

It is a **backward** problem: whether x is live now depends on what happens later. Its meet is **union**, because "may be used on *some* path" is enough to keep a value. Picture the gossip of §9.3 running against the arrows: the news "someone downstream will read x" travels backward from each use, and is stopped by an assignment to x, which means "whatever x held before here is never read". For each block:

- **use[B]**: variables **used in B before any definition** in B.
- **def[B]**: variables **defined in B before any use** in B.

```text
IN[B]  = use[B] ∪ (OUT[B] − def[B])
OUT[B] = ∪ IN[S] over successors S
```

Read the first line backward through the block: what is live at the top is what the block reads itself, plus what is live at the bottom and survives the block (not overwritten before being read).

### Worked: the same flow graph

From §9.4's blocks:

| Block | Code | use | def |
|---|---|---|---|
| B1 | i = m − 1; j = n; a = u1 | {m, n, u1} | {i, j, a} |
| B2 | i = i + 1; j = j − 1 | {i, j} | ∅ |
| B3 | a = u2 | {u2} | {a} |
| B4 | i = u3 | {u3} | {i} |

B2 uses i and j *before* redefining them, so they are in use[B2] and not in def[B2]. Assume nothing is live at EXIT. Visit in reverse order B4, B3, B2, B1 (backward problem: visit against the flow), starting from all sets empty:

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch9/check9.py (df.py solver): table, the a-live-at-EXIT variant and the wrong use/def variant (OUT[B1] = {u2, u3}) all match" h=95e27edb -->

Watch where the loop did its work. In pass 1, B4 saw nothing live after it, because IN[B2] was still empty. Only in pass 2 did the news "B2 reads i and j" come back round the loop edge B4 → B2, making j live through B4 and B3. That is the backward version of what happened to d6 in §9.4.

Two discoveries. First, **`a` is never live anywhere**: both `a = u1` and `a = u2` are dead code and can be deleted. Second, i is not in OUT[B2]: from B2, every path reaches `i = u3` in B4 before any use of i, so the value computed by `i = i + 1` in B2 is never used, and that instruction is dead as well. (That is the same fact §9.4 found from the other side: d4 never reaches a use.)

### Change one thing: a is needed after the loop

Suppose the function returns a, so a is live at EXIT. Rerun with the boundary {a}:

| Block | IN | OUT |
|---|---|---|
| B1 | {m, n, u1, u2, u3} | {a, i, j, u2, u3} |
| B2 | {a, i, j, u2, u3} | {a, j, u2, u3} |
| B3 | {j, u2, u3} | {a, j, u2, u3} |
| B4 | {a, j, u2, u3} | {a, i, j, u2, u3} |

Now a is live out of B1, so `a = u1` is no longer dead: on the path B1 → B2 → B4 → EXIT, its value is the one returned. And a is live out of B3, so `a = u2` stays too. But look at IN[B3]: a is **not** in it, because B3 overwrites a before anything reads it. Liveness is per point, not per variable: the same a is live at the bottom of B3 and dead at its top. That gap is exactly where a register allocator can give a's register to something else.

### When use and def are wrong

The classic slip is putting a variable in def[B] when the block uses it first. `i = i + 1` *mentions* i on the left, so it is tempting to write def[B2] = {i, j} and use[B2] = ∅. Run the analysis with that mistake: i and j disappear from OUT[B1] (it comes out as {u2, u3}). An optimizer that trusts it concludes that `i = m - 1` and `j = n` in B1 are dead, deletes them, and B2's `i = i + 1` then adds 1 to whatever garbage was in i. The program is now wrong.

Compare §9.4, where a wrong kill set only made the answer *bigger* and cost an optimization. Here the wrong set is *smaller* than the truth, and a liveness answer that is too small is unsafe: it licenses deleting code that matters. So check use/def instruction by instruction, top to bottom: a variable read before any write in the block goes to use, a variable written before any read goes to def, and a variable already placed stays where it is. The other slip is running liveness forward. The equations then look plausible and give nonsense, which is why the direction goes first in every answer.

### Why backward, and what it buys

The question is about the future ("will this value be read?"), and the only way to know the future at a point is to have already looked at what comes after it. Walking against the arrows does exactly that, with the same iterative recipe as everything else in this chapter. What it buys is the input to the two jobs in the back end that care most: a value that is dead needs no register and no store, and an assignment to a dead variable can be deleted. In §8.3 the generator stored a and d at the end of the block because it assumed user variables were live. With liveness, it stores only what OUT of that block says, and the "only d is live" variant of §8.3 becomes the normal case, not a lucky one.

> **GATE radar.** Liveness is named in the GATE 2027 syllabus. Typical questions give a flow graph and ask which variables are live at the exit of a block, or how many registers a block needs without spilling. Write use and def for each block first, then iterate backward; never guess a live set by eye on a graph with a loop.

**Check yourself**

<!-- q: idea=live-variables type=apply wrong="defined variables are live" -->
1. A block is `x = y + z; y = x * 2; z = y + w`. Give use and def.

<details>
<summary>Answer</summary>

Line 1 uses y, z (not yet defined in the block): use ⊇ {y, z}; defines x. Line 2 uses x (already defined here: not in use), defines y (already used: not in def). Line 3 uses y (defined here), w (new): use ⊇ {w}; defines z (already used). **use = {y, z, w}, def = {x}.**

</details>

<!-- q: idea=live-variables type=apply -->
2. An exam-style question. Nothing is live at EXIT. Is x live at the exit of B1? Is y? Give IN and OUT of every block.

```text
B1: a = x + y
    b = 0                 → B2
B2: if a > b goto B4      → B3, B4
B3: b = b + x
    a = a - 1             → B2
B4: return b
```

<details>
<summary>Answer</summary>

use/def: B1 use {x, y}, def {a, b}. B2 use {a, b}, def ∅. B3 use {a, b, x} (each is read before it is written), def ∅. B4 use {b}, def ∅. Backward, B4 first: IN[B4] = {b}. Round the loop: IN[B3] = {a, b, x} ∪ OUT[B3], OUT[B3] = IN[B2], IN[B2] = {a, b} ∪ OUT[B2], OUT[B2] = IN[B3] ∪ IN[B4]. Settled: IN[B2] = OUT[B2] = IN[B3] = OUT[B3] = **{a, b, x}**, OUT[B4] = ∅, OUT[B1] = {a, b, x}, IN[B1] = **{x, y}**. So **x is live** at the exit of B1 (the loop reads it in B3, on every trip), and **y is dead** there: its only use is in B1's first line.

</details>

## 9.6 Available expressions and constant propagation

Two of §9.1's tools still lack their safety check across blocks. Common subexpression elimination needs "this value was already computed, on every path, and nothing has changed it since". Constant propagation needs "this variable holds the same constant on every path". Both are "every path" questions, so both meet their paths with something that behaves like intersection.

<!-- teaches: available-expressions = available expressions -->
### Available expressions

An expression `x + y` is **available** at point p if **every** path from the entry to p computes `x + y`, and after the last such computation, neither x nor y is reassigned (Dragon Book 9.2.6). If `x + y` is available where it is computed again, the new computation is redundant: global common subexpression elimination.

Set-up first: domain, expressions; direction, **forward**; meet, **intersection**.

- **e_gen[B]**: expressions computed in B and not killed afterwards in B.
- **e_kill[B]**: all expressions using a variable that B assigns.

```text
OUT[B] = e_gen[B] ∪ (IN[B] − e_kill[B])
IN[B]  = ∩ OUT[P] over predecessors P        (IN[entry block] = ∅)
```

It is forward with **intersection**, so initialise every OUT (except the entry) to the set of **all** expressions in the program, for the reason §9.3 showed with "surely assigned".

Small example first, with no loop:

```text
B1: x = a + b          → B2 and B3
B2: c = 7              → B4
B3: y = a + b          → B4
B4: z = a + b
```

OUT[B1] = {a+b}. B2 assigns c, which `a + b` does not use: OUT[B2] = {a+b}. OUT[B3] = {a+b}. IN[B4] = {a+b} ∩ {a+b} = {a+b}: **available**, so `z = a + b` can reuse the earlier value (store it in a temporary t in B1 and B3, and write `z = t`). If B2 had been `a = 7`, OUT[B2] = ∅, IN[B4] = ∅, and the recomputation must stay.

### Worked: a loop, iterated

Now a case where iteration matters. The program's expressions are a+b, c*d and c+1.

```text
B1: x = a + b
    y = c * d          → B2
B2: c = c + 1          → B2 (loop), B3
B3: z = a + b
    w = c * d
```

Gen and kill, with reasons:

| Block | e_gen | e_kill | Why |
|---|---|---|---|
| B1 | {a+b, c*d} | ∅ | computes both; assigns x and y, which no expression uses |
| B2 | ∅ | {c*d, c+1} | computes c+1, but then assigns c, which kills c+1 at once and c*d too |
| B3 | {a+b, c*d} | ∅ | computes both; assigns z and w, used by no expression |

B2 is the interesting row. `c = c + 1` computes `c + 1` and in the same breath changes c, so `c + 1` is not available after it: e_gen is empty. The order inside the instruction matters: compute first, then assign, then kill.

Start with IN[B1] = ∅ and OUT[B2] = OUT[B3] = everything = {a+b, c*d, c+1}. Visit B1, B2, B3.

**Pass 1.**
- B1: OUT = {a+b, c*d}.
- B2: preds B1 and B2: IN = {a+b, c*d} ∩ {a+b, c*d, c+1} = {a+b, c*d}. Minus kill: {a+b}. OUT = **{a+b}**.
- B3: IN = OUT[B2] = {a+b}. OUT = {a+b, c*d}.

**Pass 2.**
- B2: IN = {a+b, c*d} ∩ {a+b} = **{a+b}** (changed: c*d is gone, because the loop edge now brings real news). OUT = {a+b}.
- B3: IN = {a+b}, same as before.

**Pass 3** changes nothing. At the start of B3, `a + b` is available and `c * d` is not. So B3's `z = a + b` can reuse B1's value (with a temporary, as above), while `w = c * d` must be recomputed. Check it against the program: a and b never change, so `a + b` computed in B1 is still good in B3, however many times the loop ran. c changes on every trip, so the `c * d` from B1 is stale. The iteration found exactly that.

Now make the usual mistake: start OUT[B2] at ∅. Pass 1: IN[B2] = {a+b, c*d} ∩ ∅ = ∅; OUT[B2] = ∅; IN[B3] = ∅. Pass 2 is the same, and it stays there. The analysis now says `a + b` is not available in B3, and the optimizer keeps a redundant addition. Notice what kind of failure that is: the program is still correct, only slower. In §9.3 the same mistake made a Java-style checker reject a correct program. A wrong start in a ∩ problem always errs towards "fewer facts"; what that costs depends on what the facts are used for.

<!-- teaches: constant-propagation = constant propagation, NAC -->
### Constant propagation

**Constant propagation** replaces a variable with a constant when every path gives it that same constant (Dragon Book 9.4). The facts here are not sets but a value per variable, one of three kinds, ordered in a small lattice:

```text
          UNDEF          (no definition seen yet)
       /  /  |  \  \
 ... -1   0  1  2 ...    (one known constant)
       \  \  |  /  /
           NAC           (not a constant: different values on different paths)
```

At a join, meet the values from the incoming paths: UNDEF meet c = c; c meet c = c; c₁ meet c₂ = NAC when c₁ ≠ c₂; anything meet NAC = NAC. Transfer through `x = y op z`: if y and z are both constants, x is their folded value; if either is NAC, x is NAC; otherwise UNDEF. Values only move down the picture, from UNDEF to a constant to NAC, never back up, which is why the iteration stops. UNDEF plays the role that "everything" played for available expressions: the optimistic start for paths not yet seen.

### Worked: a loop that ruins one constant and spares another

```text
B1: a = 1
    b = 2              → B2
B2: c = a + b          → B3, B4
B3: b = b + 1          → B2 (loop)
B4: d = a * c
```

All values start UNDEF. Visit B1 to B4, showing the values at the end of each block:

| Pass | OUT[B1] | IN[B2] | OUT[B2] | OUT[B3] | OUT[B4] |
|---|---|---|---|---|---|
| 1 | a=1, b=2 | a=1, b=2 (B3 still UNDEF) | a=1, b=2, c=3 | a=1, b=3, c=3 | a=1, b=2, c=3, d=3 |
| 2 | same | a = 1 meet 1 = 1; b = 2 meet 3 = **NAC** | a=1, b=NAC, c=NAC | a=1, b=NAC, c=NAC | a=1, b=NAC, c=NAC, d=NAC |
| 3 | no change | | | | |

Walk pass 2 at the join. Into B2 come two paths: from B1, where b = 2, and round the loop from B3, where b = 3. They disagree, so b is NAC at the top of B2, and c = a + b becomes NAC too. a, though, arrives as 1 on both paths (B3 never touches it): 1 meet 1 = 1. So in B4, `d = a * c` becomes `d = 1 * c`, and the algebraic rule x × 1 = x simplifies it to `d = c`. One constant survived the loop, the other did not.

The mistake to avoid is stopping early. After pass 1 the table says c = 3 and d = 3, and an optimizer that folded then would replace `d = a * c` by `d = 3`. But c is 3 only on the first trip; after one trip round the loop b is 3 and c is 4. The pass-1 values were guesses made before the loop edge had delivered its news, so nothing may be substituted until a whole pass changes nothing.

### Where the framework is too cautious

```text
if (p) { x = 2; y = 3; } else { x = 3; y = 2; }
z = x + y;
```

At the join, x = 2 meet 3 = **NAC**, y = **NAC**, so z = NAC + NAC = **NAC**. Yet z is 5 on both paths! The framework misses it because it combines each variable separately before adding. Constant propagation is **not distributive**: applying the transfer function to each path and then meeting (z = 5) can give a more precise answer than meeting first. The iterative algorithm still gives a safe answer (it never claims a wrong constant), only not always the best one. This is the price §9.3 mentioned: at a join the recipe keeps only the combined values, not which path each came from.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch9/check9.py lattice: meet-first gives z = NAC, per-path gives 5 and 5; loop example and b = 2 variant also match" h=6ffe9c9c -->

> **GATE radar.** Constant propagation and common subexpression elimination are both named in the GATE 2027 syllabus. Questions give a small flow graph and ask which variables are constant at a point, or whether an expression is available there. For constants, tabulate each variable's value per block and meet at every join; for availability, remember that one path without the computation is enough to make it unavailable.

**Check yourself**

<!-- q: idea=available-expressions type=predict wrong="available means computed on some path" -->
1. Change the small example so that B3 is `y = a - b` instead of `y = a + b`. Is `a + b` available at B4?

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

<!-- q: idea=constant-propagation type=predict wrong="a variable assigned in a loop is never constant" -->
3. In the loop example above, replace B3's `b = b + 1` with `b = 2`. Which of a, b, c, d are constant in B4 once the iteration settles?

<details>
<summary>Answer</summary>

Now both paths into B2 bring b = 2 (from B1 and from B3), so 2 meet 2 = 2, and a = 1 as before. c = 1 + 2 = 3 on every pass, and d = 1 × 3 = **3**. All four are constant: a = 1, b = 2, c = 3, d = 3. Being assigned inside a loop does not make a variable NAC; being assigned a *different* value on some path does.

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

A flow graph is **reducible** if every edge that leads back to a node still open on the current path of a depth-first walk from ENTRY (a *retreating* edge) is a back edge in this sense; all `while`/`for`/`if` programs without `goto` are reducible.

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
- Iterate available expressions from "everything", and constant propagation with UNDEF, constants and NAC (§9.6).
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

<!-- q: idea=constant-propagation type=recall look="gcc -Q -O0 --help=optimizers and -O1, or the GCC manual's Options That Control Optimization" -->
**Task 5 (find it yourself).** GCC does constant propagation in a pass switched on by `-ftree-ccp` (the "ccp" stands for conditional constant propagation, a stronger relative of the analysis in §9.6). Find, for the GCC on your machine, the lowest optimization level at which it is enabled, and the level at which `-fmove-loop-invariants` (code motion, §9.2) is enabled. Use `gcc -Q -O0 --help=optimizers`, then `-O1` and `-O2`, which print every optimization flag as enabled or disabled; or read the GCC manual's page "Options That Control Optimization". Then say what this means for a program compiled with plain `gcc file.c` and no `-O` flag.

<details>
<summary>Answer</summary>

On GCC 13.3, both `-ftree-ccp` and `-fmove-loop-invariants` are `[disabled]` at `-O0` and `[enabled]` at `-O1`, and stay enabled at `-O2`. Plain `gcc file.c` means `-O0`, so none of the data-flow optimizations of this chapter run: the code is translated almost line by line, which is what makes it easy to step through in a debugger. Other GCC versions may list different flags at each level, so trust the command on your own machine.

<!-- checked: how=run date=2026-11-29 ref="throwaway script: gcc -Q -O0/-O1/-O2 --help=optimizers on GCC 13.3.0 (Ubuntu): both flags disabled at -O0, enabled at -O1 and -O2" h=32ce592f -->

</details>

<!-- q: idea=reaching-definitions type=build unseen="if-else reaching definitions" -->
**Task 6 (chapter project).** Blocks: B1: d1 `a = 1`, d2 `b = 2` → B2, B3. B2: d3 `a = b + 1` → B4. B3: d4 `b = a + 2` → B4. B4: d5 `c = a + b` → EXIT. Compute reaching definitions to a fixed point, and say whether constant propagation can fold `c` in B4. You are done when the checklist is yes.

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
