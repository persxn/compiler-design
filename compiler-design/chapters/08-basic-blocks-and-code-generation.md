# Chapter 8: Basic blocks and code generation

<!-- contents -->
- [8.1 Basic blocks and flow graphs](#81-basic-blocks-and-flow-graphs)
- [8.2 Optimizing a block with a DAG](#82-optimizing-a-block-with-a-dag)
- [8.3 A simple code generator](#83-a-simple-code-generator)
- [8.4 How many registers? Sethi-Ullman numbering](#84-how-many-registers-sethi-ullman-numbering)
- [8.5 Register allocation by graph coloring](#85-register-allocation-by-graph-coloring)
- [8.6 Peephole optimization](#86-peephole-optimization)
- [8.7 Practice: from blocks to machine code](#87-practice-from-blocks-to-machine-code)
<!-- /contents -->

## 8.1 Basic blocks and flow graphs

The intermediate code of chapter 6 is one long list of instructions with jumps sprinkled through it. Before improving it or turning it into machine code, the compiler cuts the list into pieces that always run start to finish, and draws arrows for the jumps between them. Almost every back-end algorithm in this chapter and the next works on those pieces (Dragon Book 8.4).

<!-- teaches: basic-block = basic block -->
### A basic block is a straight corridor

A **basic block** is a maximal sequence of consecutive instructions such that control can enter **only at the first** instruction and leave **only at the last**: no jumps into the middle, no jumps out of the middle. Like a corridor with one door at each end: once you are in, you walk to the far end. Inside a block, the compiler can reason simply: every instruction runs, in order.

<!-- teaches: leader = leader -->
### Finding blocks: the leader rules

A **leader** is the first instruction of a block. There are three rules:

1. The **first** instruction of the program is a leader.
2. Any instruction that is the **target** of a jump (conditional or not) is a leader.
3. Any instruction that **immediately follows** a jump (conditional or not) is a leader.

Each block runs from a leader up to, not including, the next leader.

### Worked: the Dragon Book's matrix code

This code sets a 10 × 10 matrix to zero and then puts 1.0 on its diagonal (Dragon Book Fig. 8.7):

```text
 1) i = 1
 2) j = 1
 3) t1 = 10 * i
 4) t2 = t1 + j
 5) t3 = 8 * t2
 6) t4 = t3 - 88
 7) a[t4] = 0.0
 8) j = j + 1
 9) if j <= 10 goto (3)
10) i = i + 1
11) if i <= 10 goto (2)
12) i = 1
13) t5 = i - 1
14) t6 = 88 * t5
15) a[t6] = 1.0
16) i = i + 1
17) if i <= 10 goto (13)
```

Leaders: **1** (rule 1); **3**, **2**, **13** (targets of the jumps at 9, 11, 17: rule 2); **10**, **12** (follow the jumps at 9 and 11: rule 3). The instruction after 17 would also be a leader, but there is none.

Sorted: 1, 2, 3, 10, 12, 13. So **6 blocks**:

| Block | Instructions |
|---|---|
| B1 | 1 |
| B2 | 2 |
| B3 | 3 – 9 |
| B4 | 10 – 11 |
| B5 | 12 |
| B6 | 13 – 17 |

<!-- teaches: flow-graph = flow graph, successor, predecessor -->
### The flow graph

A **flow graph** has the blocks as nodes and an edge B → C when C can run immediately after B: either B ends in a jump to C's leader, or C follows B in the list and B does not end in an unconditional jump. B is a **predecessor** of C, C a **successor** of B. Add an ENTRY node pointing to the first block and an EXIT node.

<!-- fig: id=flow-graph
title: Flow graph of the matrix code
kind: flow
round entry: ENTRY
box b1: B1 `i = 1`
box b2: B2 `j = 1`
box b3: B3 lines 3 to 9, also loops to itself
box b4: B4 lines 10 to 11
box b5: B5 `i = 1`
box b6: B6 lines 13 to 17, also loops to itself
round exit: EXIT
entry -> b1
b1 -> b2
b2 -> b3
b3 -> b4: j > 10
b4 -> b2: i <= 10
b4 -> b5: i > 10
b5 -> b6
b6 -> exit: i > 10
-->
![Flow chart, top to bottom. ENTRY leads to B1 i = 1. B1 i = 1 leads to B2 j = 1. B2 j = 1 leads to B3 lines 3 to 9, also loops to itself. B3 lines 3 to 9, also loops to itself leads to B4 lines 10 to 11 (j > 10). B4 lines 10 to 11 leads back to B2 j = 1 (i <= 10). B4 lines 10 to 11 leads to B5 i = 1 (i > 10). B5 i = 1 leads to B6 lines 13 to 17, also loops to itself. B6 lines 13 to 17, also loops to itself leads to EXIT (i > 10).](fig/08-basic-blocks-and-code-generation/flow-graph.svg)

Edges: ENTRY → B1, B1 → B2, B2 → B3, B3 → B3 (the jump back to 3), B3 → B4 (falls through), B4 → B2, B4 → B5, B5 → B6, B6 → B6, B6 → EXIT. The three loops are visible: {B3}, {B2, B3, B4} and {B6}. §9.7 shows how a compiler finds loops like these on its own.

### Where it goes wrong

- Forgetting rule 3 for **conditional** jumps. The instruction after `if ... goto` is a leader even though control may simply fall into it.
- Making a jump's target the *end* of a block. Targets always *start* blocks.
- Counting "number of edges" and forgetting the fall-through edge out of a block that ends in a conditional jump: it has two successors.

**Check yourself**

<!-- q: idea=leader type=apply -->
1. Find the leaders and the blocks:

```text
1) x = 0
2) if a > b goto 5
3) x = 1
4) goto 6
5) x = 2
6) y = x + 1
```

<details>
<summary>Answer</summary>

Leaders: 1 (first), 5 and 6 (targets), 3 (after the jump at 2), and 5 again (after the jump at 4). Sorted: 1, 3, 5, 6. Blocks: **{1, 2}, {3, 4}, {5}, {6}**. Edges: {1,2} → {3,4} and → {5}; {3,4} → {6}; {5} → {6}. It is an if-else diamond.

</details>

<!-- q: idea=basic-block type=explain wrong="a block ends at every assignment" -->
2. Why may instructions inside a basic block be reordered more freely than instructions across blocks?

<details>
<summary>Answer</summary>

Inside a block every instruction runs, in order, every time the block runs: there is one path. Only true data dependences (an instruction reads what an earlier one wrote, and so on) constrain the order. Across blocks, which instructions run depends on the path taken, so moving one may make it run when it should not.

</details>

## 8.2 Optimizing a block with a DAG

<!-- teaches: block-dag = DAG of a basic block -->
§6.1 built a DAG for one expression. The same idea works for a whole basic block, as long as you remember that variables change as the block runs. The **DAG of a basic block** has (Dragon Book 8.5):

- a **leaf** for the initial value of each variable used before it is assigned (written b₀, c₀ ...),
- a **node** for each distinct computation, labelled with its operator,
- attached to each node, the list of **variables** whose current value it is.

### Building it

For each instruction `x = y op z`:

1. Find the nodes currently holding y and z (create leaves if new).
2. Look for an existing node `op` with exactly those children. If found, reuse it: that is a **common subexpression**. Otherwise create it.
3. Remove x from whatever node it was attached to, and attach x to this node.

Step 3 is what keeps it honest: after `b = ...`, the old node for b no longer answers "what is b".

### Worked (Dragon Book Example 8.10)

```text
a = b + c
b = a - d
c = b + c
d = a - d
```

- `a = b + c`: leaves b₀, c₀; node n1 = `+ (b₀, c₀)`, attach a.
- `b = a - d`: leaf d₀; node n2 = `- (n1, d₀)`, attach b.
- `c = b + c`: b is now n2, c is still c₀: node n3 = `+ (n2, c₀)`, attach c. (Not n1: b changed, so `b + c` is a new value.)
- `d = a - d`: a is n1, d is d₀: `- (n1, d₀)` **already exists**: n2. Attach d to n2, which now holds b and d.

The DAG has 3 interior nodes for 4 instructions. Rebuilding code from it: if b is not needed after the block,

```text
a = b + c
d = a - d
c = d + c
```

If b *is* live on exit, add `b = d`.

<!-- risk: block DAG of Example 8.10 and the 3-instruction result; hand trace matching Dragon Book -->

### What the DAG gives for free

- **Common subexpressions**: nodes with several users.
- **Dead code** (§9.1): delete any root that has no variable attached whose value is still needed (a live variable, §8.3), and repeat.
- **Algebraic simplification** as nodes are built: `x + 0`, `x * 1` reuse x's node; `2 * 3` becomes the constant 6 (constant folding, §9.1).

### Arrays and pointers are dangerous

`x = a[i]; a[j] = y; z = a[i]`: the two `a[i]` look common, but if i = j, the store changed the value. So a store into `a[...]` **kills** every node that reads from `a`: no later instruction may reuse them. A store through a pointer `*p = w` kills *every* node (p might point anywhere), unless the compiler can prove otherwise.

**Check yourself**

<!-- q: idea=block-dag type=apply wrong="identical text means common subexpression" -->
1. Build the DAG for `x = a + b; a = 5; y = a + b`. Is `a + b` a common subexpression?

<details>
<summary>Answer</summary>

`x = a + b`: node `+ (a₀, b₀)`, attach x. `a = 5`: a moves to the constant 5's node. `y = a + b`: a is now 5, so the node is `+ (5, b₀)`: **new**. Not common: the same text means a different value. The DAG catches this because a was detached from a₀.

</details>

## 8.3 A simple code generator

The last desk. Input: three-address code, block by block. Output: machine instructions for a machine with a few registers. Registers are fast and few, memory is slow and plentiful, so the generator's whole game is keeping values in registers as long as they are useful (Dragon Book 8.6).

### The target machine

This book's machine (Dragon Book 8.2) has registers R0, R1, R2, ... and instructions:

```text
LD  R, x           load x into R
ST  x, R           store R into x
ADD R1, R2, R3     R1 = R2 + R3    (also SUB, MUL)
```

Each instruction costs 1, plus 1 for each memory address or constant it mentions. `LD R0, x` costs 2; `ADD R0, R1, R2` costs 1. So loads and stores are what make code expensive.

<!-- teaches: next-use = next-use information, live variable -->
### Next-use information

Before generating code for a block, scan it **backward** to learn, at each instruction, whether each variable is **live** (its current value will be used later) and where its **next use** is. Start at the end with the variables live on exit (for a block, user variables are usually assumed live and temporaries dead). For each instruction `x = y op z`, going backward:

1. Attach to the instruction the current info about x, y, z.
2. Mark x **not live** (this instruction overwrites it).
3. Mark y and z **live**, next use = this instruction.

The order matters: x is killed before y and z are made live, so `x = x + 1` correctly leaves x live above it.

<!-- teaches: register-descriptor = register descriptor, address descriptor, getReg -->
### Descriptors and getReg

Two tables, updated after every instruction:

- **Register descriptor**: for each register, which variables' values it currently holds.
- **Address descriptor**: for each variable, where its current value can be found (a register, memory, or both).

For `x = y op z` the generator:

1. Calls **getReg** to choose registers Ry, Rz for the operands and Rx for the result. getReg prefers a register already holding the value; else an empty register; else one whose values are all safely in memory too, or dead; only as a last resort does it spill (store a value to memory to free the register, §8.5).
2. Emits `LD Ry, y` only if y is not already in Ry (likewise z).
3. Emits `OP Rx, Ry, Rz`.
4. Updates: Rx now holds only x; x's address descriptor is only Rx (memory is out of date).

At the end of the block, every live variable whose current value is only in a register is **stored** back.

### Worked (Dragon Book Example 8.16)

```text
t = a - b
u = a - c
v = t + u
a = d
d = v + u
```

Assume a, b, c, d are live on exit and t, u, v are temporaries. Three registers.

| Instruction | Code | R1 | R2 | R3 |
|---|---|---|---|---|
| t = a - b | LD R1, a / LD R2, b / SUB R2, R1, R2 | a | t | |
| u = a - c | LD R3, c / SUB R1, R1, R3 | u | t | c |
| v = t + u | ADD R3, R2, R1 | u | t | v |
| a = d | LD R2, d | u | a, d | v |
| d = v + u | ADD R1, R3, R1 | d | a | v |
| end of block | ST a, R2 / ST d, R1 | | | |

Notes on the choices. In `u = a - c`, R1 holds a, and a is still needed (live on exit) but its value is also in memory, so overwriting R1 with u is safe. In `a = d`, the copy costs only a load: R2 now holds both d and a, and no `ST` is needed yet. At the end, a and d are stored because their memory copies are out of date. Total: **10 instructions**.

<!-- risk: register table for Dragon Book Example 8.16 reproduced by hand -->

Run the book's line through the same generator: `t1 = id3 * 60.0; id1 = id2 + t1` gives `LD R2, id3 / MUL R2, R2, #60.0 / LD R1, id2 / ADD R1, R1, R2 / ST id1, R1`: the 5 instructions of chapter 1 (there with `F` for float).

### Where it goes wrong

- Loading a value that is already in a register: check the descriptor first.
- Forgetting the stores at the end of the block for live variables held only in registers.
- Overwriting a register holding a value that is live and *not* in memory, without storing it first.

**Check yourself**

<!-- q: idea=next-use type=apply -->
1. Compute liveness backward for `a = b + c; d = a - b; b = d + a` with only b and d live on exit. Which variables are live just before the first instruction?

<details>
<summary>Answer</summary>

After line 3: {b, d}. Line 3 `b = d + a`: kill b, add d, a: {d, a}. Line 2 `d = a - b`: kill d, add a, b: {a, b}. Line 1 `a = b + c`: kill a, add b, c: **{b, c}**. Only b and c are needed on entry.

</details>

## 8.4 How many registers? Sethi-Ullman numbering

<!-- teaches: sethi-ullman = Sethi-Ullman numbering, Ershov number -->
For an expression tree with no shared subexpressions, there is a neat way to find the **minimum number of registers** needed to evaluate it without storing anything to memory, and an order that achieves it (Dragon Book 8.10).

Label each node (its **Ershov number**), for a machine where operands must be in registers:

1. A leaf gets **1**.
2. An interior node with children labelled l₁ and l₂ gets **max(l₁, l₂)** if they differ, and **l₁ + 1** if they are equal.

The root's label is the number of registers needed. To achieve it, evaluate the child with the **larger** label first (it needs more registers; do it while they are all free), keep its result in one register, then evaluate the other.

Worked: `(a - b) + e * (c + d)` (Dragon Book Fig. 8.23).

```text
                + 3
             /      \
          - 2        * 2
         /   \      /    \
       a 1   b 1  e 1    + 2
                        /   \
                      c 1   d 1
```

`a - b`: both 1, equal: 2. `c + d`: 2. `e * (c + d)`: 1 and 2 differ: 2. Root: 2 and 2, equal: **3 registers**.

Why "equal means +1": with two subtrees each needing k registers, whichever you do first, its result occupies one register while the other subtree still needs k: total k + 1. If one needs more, do it first; the smaller one fits in what is left.

**Where it goes wrong:** adding the labels (2 + 2 = 4) instead of taking the max or max + 1. Also, the method assumes a tree; with shared subexpressions (a DAG), it gives only an estimate.

**Check yourself**

<!-- q: idea=sethi-ullman type=apply -->
1. How many registers does `a * b + c * d + e * f` need (grouped as `((a*b) + (c*d)) + (e*f)`)?

<details>
<summary>Answer</summary>

Each product: leaves 1 and 1 → 2. `(a*b) + (c*d)`: 2 and 2 → 3. Root: 3 and `e*f`'s 2 → max = **3**. Evaluate the left sum first (label 3), then `e * f` with the 2 registers left.

</details>

## 8.5 Register allocation by graph coloring

<!-- teaches: interference-graph = interference graph, register allocation, spill -->
Across a whole function, the standard method turns **register allocation** into coloring a graph (Dragon Book 8.8.4):

1. Assume unlimited "symbolic" registers: one per variable or temporary.
2. Build the **interference graph**: one node per variable, and an edge between two variables that are **live at the same time** somewhere (they cannot share a register).
3. Color the graph with k colors, k being the number of real registers, so that neighbours get different colors. Each color is a register.
4. If it cannot be colored with k colors, **spill** a variable (keep it in memory, loading it before each use), and try again.

Coloring is NP-complete in general, so compilers use a heuristic: a node with fewer than k neighbours can always be colored last, so remove it, recurse on the rest, then put it back with a free color.

Worked: in the straight-line code below, liveness gives the sets on the right.

```text
                       live after
a = 1                  {a}
b = 10                 {a, b}
c = 20                 {a, b, c}
d = a + b              {c, d}
e = c + d              {c, e}
f = c + e              {c, e, f}
b = c + e              {b, f}
e = b + f              {e, f}
d = 5 + e              {d, f}
return d + f           { }
```

At most **3** values are live at once (after `c = 20`, and after `f = c + e`), so 3 registers are needed and, as it turns out, enough: this is the usual GATE question "minimum registers without spilling".

The interference edges (pairs live together somewhere) are a–b, a–c, b–c, c–d, c–e, c–f, e–f, b–f, d–f. Color them greedily, most-constrained first:

| Variable | Interferes with | Register |
|---|---|---|
| c | a, b, d, e, f | R1 |
| f | c, e, b, d | R2 |
| a | b, c | R2 (a dies before f is born) |
| b | a, c, f | R3 |
| d | c, f | R3 |
| e | c, f | R3 |

b, d and e share R3 because their lifetimes never overlap: each one is born on the very line where the previous one is last used.

<!-- risk: max-live count 3 for the straight-line example; confirmed with a throwaway liveness script -->

**Check yourself**

<!-- q: idea=interference-graph type=decide wrong="registers equal number of variables" -->
1. A block uses 8 variables, but at no point are more than 4 live at once. Lower bound and (for straight-line code) the exact number of registers needed without spilling?

<details>
<summary>Answer</summary>

**4.** At the point with 4 live values, 4 distinct registers are required; and for straight-line code, the interference graph is an interval graph, which can always be colored with exactly the maximum number of simultaneously live values. 8 is the number of variables, not of values alive together.

</details>

## 8.6 Peephole optimization

<!-- teaches: peephole = peephole optimization -->
After code generation, a cheap final polish: slide a small window (the **peephole**, a few instructions) over the target code and replace any pattern inside it with something shorter or faster. Repeat, since one improvement can expose another (Dragon Book 8.7). Classic patterns:

**Redundant loads and stores.**

```text
ST a, R0
LD R0, a      ← delete: R0 already holds a
```

(Only if the `LD` has no label, so no jump can land between them.)

**Unreachable code.** Instructions right after an unconditional jump, with no label, can never run: delete them. Also `if 0 != 1 goto L2` (always true) becomes `goto L2`.

**Flow-of-control.** A jump to a jump:

```text
goto L1    ...    L1: goto L2      becomes     goto L2    ...    L1: goto L2
```

If nothing else jumps to L1, its `goto L2` may then become unreachable too.

**Algebraic simplification.** Delete `x = x + 0` and `x = x * 1`.

**Cheaper operations** (strength reduction, §9.2). Replace expensive operations with cheaper ones: `x * 2` → `x + x` or a left shift; `x²` → `x * x`; division by a power of 2 → a right shift (for unsigned values).

**Machine idioms.** Use special instructions: `x = x + 1` → `INC x`; auto-increment addressing modes.

**Check yourself**

<!-- q: idea=peephole type=fix -->
1. Improve this with peephole rules and name each rule:

```text
    LD  R1, x
    ST  x, R1
    goto L1
    ADD R2, R2, R2
L1: goto L2
```

<details>
<summary>Answer</summary>

`ST x, R1` right after `LD R1, x` stores back the same value: redundant store, delete. `ADD R2, R2, R2` follows an unconditional jump and has no label: unreachable, delete. `goto L1` jumps to `goto L2`: flow-of-control, change it to `goto L2`. Result: `LD R1, x` / `goto L2` / `L1: goto L2` (and L1's line goes too if nothing else jumps there).

</details>

## 8.7 Practice: from blocks to machine code

You can now split code into basic blocks, draw the flow graph, optimize a block with a DAG, generate code with descriptors and next-use information, count registers with Sethi-Ullman labels and liveness, and polish with peephole rules.

**Revise this**

- Find leaders with the three rules; list blocks and flow-graph edges (§8.1).
- Build a block DAG, find common subexpressions and dead code, regenerate code (§8.2).
- Compute liveness backward through a block (§8.3).
- Generate code with register and address descriptors; count instructions (§8.3).
- Label an expression tree with Ershov numbers; give the register count (§8.4).
- Find the minimum registers as the maximum number of simultaneously live values (§8.5).

<!-- q: idea=flow-graph type=apply -->
**Task 1 (guided).** How many edges does the flow graph of §8.1 have, counting ENTRY and EXIT?

<details>
<summary>Answer</summary>

ENTRY → B1, B1 → B2, B2 → B3, B3 → B3, B3 → B4, B4 → B2, B4 → B5, B5 → B6, B6 → B6, B6 → EXIT: **10 edges**. The blocks ending in a conditional jump (B3, B4, B6) have two successors each.

</details>

<!-- q: idea=block-dag type=apply unseen="five-line block DAG" -->
**Task 2 (guided).** Build the DAG for this block and rewrite it with as few instructions as possible, if only `x` and `y` are live on exit:

```text
t1 = a + b
t2 = a + b
t3 = t1 * t2
x = t3
y = a + b
```

<details>
<summary>Answer</summary>

One `+ (a₀, b₀)` node holding t1, t2 and y; one `* (n1, n1)` node holding t3 and x. Rewrite:

```text
y = a + b
x = y * y
```

2 instructions instead of 5.

</details>

<!-- q: idea=sethi-ullman type=apply unseen="deep expression tree" -->
**Task 3 (on your own).** Minimum registers for `(a + b) * (c - (d + e))`, and the evaluation order?

<details>
<summary>Answer</summary>

`a + b`: 2. `d + e`: 2. `c - (d + e)`: c = 1, other = 2 → 2. Root: 2 and 2 → **3**. Any order works for the root's children (both 2). E.g. `d + e` into R1, R2 → R1; c into R2; `c - R1` → R1; then a, b into R2, R3; `a + b` → R2; `R2 * R1`.

</details>

<!-- q: idea=leader type=apply unseen="loop with break" -->
**Task 4 (on your own).** Blocks and edges:

```text
1) i = 0
2) if i >= n goto 8
3) t = a[i]
4) if t == k goto 8
5) i = i + 1
6) goto 2
7) x = 99
8) r = i
```

<details>
<summary>Answer</summary>

Leaders: 1; targets 2 and 8; after jumps: 3 (after 2), 5 (after 4), 7 (after 6). Sorted: 1, 2, 3, 5, 7, 8. Blocks: **{1}, {2}, {3, 4}, {5, 6}, {7}, {8}**. Edges: {1} → {2}; {2} → {8}, {2} → {3,4}; {3,4} → {8}, {3,4} → {5,6}; {5,6} → {2}; {7} → {8}. Block {7} has no predecessor: it is **unreachable** and can be deleted.

</details>

<!-- q: idea=register-descriptor type=build unseen="two-register code generation" -->
**Task 5 (chapter project).** Generate code for `t = a + b; u = t * c; a = u - t` with **two** registers R1, R2, where a is live on exit and t, u are temporaries. Keep a register/address descriptor table and count the cost (1 per instruction, plus 1 per memory operand). You are done when the checklist is yes.

<!-- checklist: id=two-reg-codegen -->
- [ ] No variable is loaded when it is already in a register.
- [ ] Every register holding a value that is live and not in memory is stored before being overwritten.
- [ ] a is stored at the end of the block.
- [ ] The descriptor table is updated after every instruction.
- [ ] Your total cost is 11 or less.

<details>
<summary>Answer</summary>

| Instruction | Code | R1 | R2 |
|---|---|---|---|
| t = a + b | LD R1, a / LD R2, b / ADD R1, R1, R2 | t | b |
| u = t * c | LD R2, c / MUL R2, R1, R2 | t | u |
| a = u - t | SUB R1, R2, R1 | a | u |
| end | ST a, R1 | | |

In `t = a + b`, R1 held a, which is also in memory, so overwriting it is safe. In `u = t * c`, b's register is reused (b is in memory). In the last line, t dies, so R1 takes a. Cost: LD (2) + LD (2) + ADD (1) + LD (2) + MUL (1) + SUB (1) + ST (2) = **11**.

</details>
