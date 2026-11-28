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

In chapter 1 the running line `position = initial + rate * 60` came out of desk 6 as five machine instructions, and nobody had to think about the order they run in: they run top to bottom, once. Real programs are not like that. The three-address code of chapter 6 is one long list of instructions with jumps sprinkled through it, and a loop sends control back up the list a hundred times. Before improving that list or turning it into machine code, the compiler cuts it into pieces that always run start to finish, and draws arrows for the jumps between them. Almost every back-end algorithm in this chapter and the next works on those pieces (Dragon Book 8.4).

<!-- teaches: basic-block = basic block -->
### A basic block is a straight corridor

A **basic block** is a maximal sequence of consecutive instructions such that control can enter **only at the first** instruction and leave **only at the last**: no jumps into the middle, no jumps out of the middle. Picture a hotel corridor with one door at each end and no side doors: once you are in, you walk to the far end. Inside a block the compiler can reason simply: every instruction runs, in order, every time the block runs. "Maximal" means you make each corridor as long as the rules allow, so you do not chop a straight run into pointless pieces.

The picture stops being true in one place. A real corridor shows you its doors. A block's doors are invisible: a jump at the bottom of the program may land in the middle of what looked like a straight run at the top, and that landing spot is a door. So you cannot find blocks by looking at a stretch of code; you have to read every jump in the whole list first.

The running line is the easy case: its two optimized instructions, `t1 = id3 * 60.0` and `id1 = id2 + t1`, have no jumps and no labels, so they form one block. Everything below is about code that has jumps.

<!-- teaches: leader = leader -->
### Finding blocks: the leader rules

A **leader** is the first instruction of a block. There are three rules:

1. The **first** instruction of the program is a leader.
2. Any instruction that is the **target** of a jump (conditional or not) is a leader.
3. Any instruction that **immediately follows** a jump (conditional or not) is a leader.

Each block runs from a leader up to, not including, the next leader.

The rules are just the corridor's two promises written backwards. "Enter only at the top": a jump target is a place control can enter, so it must be the top of a block (rule 2). "Leave only at the bottom": a jump is a place control can leave, so it must be the bottom of a block, which makes the next instruction the top of the next one (rule 3). A conditional jump counts, because it *might* leave; one possible exit is enough to end a corridor.

### Worked: the Dragon Book's matrix code

This code sets a 10 × 10 matrix to zero and then puts 1.0 on its diagonal (Dragon Book Fig. 8.7). Lines 3 to 9 are the inner loop over j, lines 2 to 11 the outer loop over i, and lines 13 to 17 the diagonal loop:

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

Work in two passes, the way the compiler does. First pass: walk down the list looking only at jumps, and write down the leaders each one creates.

| You are at | It is | Leaders found so far |
|---|---|---|
| line 1 | the first instruction (rule 1) | 1 |
| line 9 | a jump to 3 (rule 2), followed by line 10 (rule 3) | 1, 3, 10 |
| line 11 | a jump to 2 (rule 2), followed by line 12 (rule 3) | 1, 2, 3, 10, 12 |
| line 17 | a jump to 13 (rule 2); nothing follows it | 1, 2, 3, 10, 12, 13 |

Second pass: cut the list just before each leader. Sorted, the leaders are 1, 2, 3, 10, 12, 13, so there are **6 blocks**:

| Block | Instructions |
|---|---|
| B1 | 1 |
| B2 | 2 |
| B3 | 3 – 9 |
| B4 | 10 – 11 |
| B5 | 12 |
| B6 | 13 – 17 |

Notice that B1 and B2 are one instruction each. Line 1 and line 2 sit next to each other with no jump between them, yet they are separate blocks, because line 2 is a jump target: the outer loop comes back to `j = 1` without passing `i = 1`. If you merged them, the corridor would have a door in its middle.

<!-- teaches: flow-graph = flow graph, successor, predecessor -->
### The flow graph

A **flow graph** has the blocks as nodes and an edge B → C when C can run immediately after B: either B ends in a jump to C's leader, or C follows B in the list and B does not end in an unconditional jump. B is a **predecessor** of C, C a **successor** of B. Add an ENTRY node pointing to the first block and an EXIT node.

To get the edges, look only at the **last** instruction of each block and ask "where can control go next?". B3 ends in `if j <= 10 goto (3)`: if the test is true, control goes to line 3, the top of B3 itself; if false, it falls through to line 10, the top of B4. So B3 has two successors, B3 and B4. B1 ends in an ordinary assignment, so control simply falls into B2: one successor.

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

Edges: ENTRY → B1, B1 → B2, B2 → B3, B3 → B3 (the jump back to 3), B3 → B4 (falls through), B4 → B2, B4 → B5, B5 → B6, B6 → B6, B6 → EXIT. The figure writes the two self-loops, B3 → B3 and B6 → B6, inside the boxes instead of drawing them. That makes **10 edges** counting ENTRY and EXIT, 8 between blocks. The three loops are visible: {B3}, {B2, B3, B4} and {B6}. §9.7 shows how a compiler finds loops like these on its own.

### Change one thing: the outer loop jumps to line 3

Suppose a typo changes line 11 to `if i <= 10 goto (3)`. The program is now wrong (j is never reset, so after the first row the inner loop runs once per outer trip), but the compiler does not care what you meant; it cuts what you wrote. Redo the first pass: line 9 gives 3 and 10; line 11 now gives 3 again (already there) and 12; line 17 gives 13. Leaders: 1, 3, 10, 12, 13. Line 2 is no longer anybody's target, so it joins line 1 in one block: **5 blocks**, {1, 2}, {3 – 9}, {10, 11}, {12}, {13 – 17}, and the edge from the outer test now goes to the inner loop's block instead of to `j = 1`. One changed number in one jump moved a block boundary. That is why the leader rules have to see the whole program.

### When a leader is missed: what really breaks

The usual slip is forgetting rule 3, especially for conditional jumps, because "control may simply fall into the next line" feels like no boundary at all. Do it on the matrix code: without rule 3, lines 10 and 12 are not leaders, the leaders are 1, 2, 3, 13, and you get a "block" running from line 3 to line 12.

That block is a lie: the inner loop runs lines 3 to 9 ten times for every single run of line 10. But a compiler that believes it will reason as if every line in it runs once, in order. Inside a true block it may move an instruction up past lines that do not touch its variables. `i = i + 1` (line 10) does not conflict with lines 4 to 9, none of which mention i, so it looks safe to move it up to just after line 3. Run the result: i now grows inside the inner loop, the outer loop ends after one round, and only **10** of the 100 cells are ever set to zero. No error, no crash; 90 cells keep whatever garbage they held.

So a wrong block boundary is not a bookkeeping slip; it lets later phases make changes that are only legal on straight-line code. Two other slips are common in exams. Making a jump's target the *end* of a block: targets always *start* blocks. And counting edges while forgetting the fall-through edge out of a block that ends in a conditional jump: such a block always has two successors (unless both happen to be the same block).

### Why compilers bother

Before blocks, an optimizer looking at one instruction would have to ask "could control arrive here from somewhere else?" about every line. Cutting into blocks asks that question once per jump and then lets the rest of the back end assume straight-line code inside each piece: the block optimizer and the code generator in the rest of this chapter work one block at a time and never look at jumps. The flow graph then carries everything about jumps in a small picture, so questions about the whole function (chapter 9) are asked about a handful of blocks rather than hundreds of lines. The price is that anything that crosses a block boundary needs a second, global analysis; that is what chapter 9 is about.

> **GATE radar.** "How many basic blocks / how many nodes and edges in the control flow graph?" is a common short question. Before counting edges, check whether the question counts ENTRY and EXIT nodes; some do and some do not, and the options may include both answers.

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

Leaders: 1 (first), 5 and 6 (targets), 3 (after the jump at 2), and 5 again (after the jump at 4). Sorted: 1, 3, 5, 6. Blocks: **{1, 2}, {3, 4}, {5}, {6}**. Edges: {1,2} → {3,4} and → {5}; {3,4} → {6}; {5} → {6}. It is an if-else diamond. Note that {3, 4} has only one successor: `goto 6` is unconditional, so there is no fall-through into 5.

</details>

<!-- q: idea=flow-graph type=apply wrong="count ENTRY and EXIT unless told otherwise" -->
2. An exam gives this code and asks for the number of basic blocks and the number of edges in the flow graph, not counting ENTRY and EXIT:

```text
 1) i = 0
 2) s = 0
 3) if i >= n goto 11
 4) t = i % 2
 5) if t == 0 goto 8
 6) s = s - i
 7) goto 9
 8) s = s + i
 9) i = i + 1
10) goto 3
11) return s
```

<details>
<summary>Answer</summary>

Leaders: 1 (first); 11, 8, 9, 3 (targets of the jumps at 3, 5, 7, 10); 4, 6, 8, 11 (after the jumps at 3, 5, 7, 10). Sorted: 1, 3, 4, 6, 8, 9, 11, so **7 blocks**: {1, 2}, {3}, {4, 5}, {6, 7}, {8}, {9, 10}, {11}. Edges, block by block from its last line: {1,2} → {3}; {3} → {11} and → {4,5}; {4,5} → {8} and → {6,7}; {6,7} → {9,10}; {8} → {9,10}; {9,10} → {3}. That is **8 edges**. With ENTRY → {1,2} and {11} → EXIT it would be 10. Line 3 is a block on its own: it is the loop's test, the target of the `goto 3` that closes the loop.

</details>

<!-- q: idea=basic-block type=explain wrong="a block ends at every assignment" -->
3. Why may instructions inside a basic block be reordered more freely than instructions across blocks?

<details>
<summary>Answer</summary>

Inside a block every instruction runs, in order, every time the block runs: there is one path. Only true data dependences (an instruction reads what an earlier one wrote, and so on) constrain the order. Across blocks, which instructions run depends on the path taken, so moving one may make it run when it should not, which is exactly what went wrong when line 10 of the matrix code was moved into the inner loop.

</details>

## 8.2 Optimizing a block with a DAG

Inside one block the intermediate code is often clumsy. The same value gets computed twice because two source lines happened to need it; a temporary is computed only to be copied into a variable on the next line. §6.1 built a directed acyclic graph (DAG) for one expression and found its repeated pieces with value numbers. The same idea works for a whole basic block, as long as you remember one thing a single expression never had: variables **change** as the block runs.

<!-- teaches: block-dag = DAG of a basic block -->
The **DAG of a basic block** has (Dragon Book 8.5):

- a **leaf** for the initial value of each variable used before it is assigned (written b₀, c₀ ...), and a leaf for each constant,
- a **node** for each distinct computation, labelled with its operator,
- attached to each node, the list of **variables** whose current value it is.

Picture a clerk at a desk with a pile of index cards. Each card is one *value*; the clerk pins name tags on cards to say which variables currently hold that value. Computing something already on a card means pinning another tag on the old card instead of writing a new one. Assigning a variable means pulling its tag off whatever card it was on. Where the picture stops being true: a tag works only when the name says exactly which box of memory it is. `a[i]` and `*p` do not say that, and the end of this section shows what the clerk must do about them.

### Building it

For each instruction `x = y op z`:

1. Find the nodes currently holding y and z (create leaves if new).
2. Look for an existing node `op` with exactly those children. If found, reuse it: that is a **common subexpression**. Otherwise create it.
3. Remove x from whatever node it was attached to, and attach x to this node.

A copy `x = y` creates no node at all: x is simply attached to the node holding y. Step 3 is what keeps it honest: after `b = ...`, the old node for b no longer answers "what is b?". Step 2 is fast because of the value-number table of §6.1: the triple (op, left, right) is looked up in a hash table, so each instruction costs one lookup, however long the block.

### The running line, through the clerk's desk

Desk 4 of chapter 1 wrote this block:

```text
t1 = inttofloat(60)
t2 = id3 * t1
t3 = id2 + t2
id1 = t3
```

Build it line by line. `t1 = inttofloat(60)`: a leaf for the constant 60, a node `inttofloat` above it, tag t1. `t2 = id3 * t1`: a leaf id3₀, a node `*` over id3₀ and t1's node, tag t2. `t3 = id2 + t2`: a leaf id2₀, a node `+`, tag t3. `id1 = t3` is a copy: no new node, the tag id1 is pinned on the `+` node next to t3. Six nodes, three of them interior. Now regenerate code, one instruction per interior node, naming each result with a variable that is still needed: the temporaries die at the end of the block and id1 does not, so the `+` node is computed straight into id1 and the copy vanishes. If the compiler also folds `inttofloat(60)` into the constant 60.0 while building (more on this below), the `inttofloat` node becomes a leaf, and what comes out is:

```text
t2 = id3 * 60.0
id1 = id2 + t2
```

That is desk 5's output from chapter 1, up to the name of the temporary. The DAG did the optimizing.

### Worked: watching tags move (Dragon Book Example 8.10)

```text
a = b + c
b = a - d
c = b + c
d = a - d
```

Here every line assigns a variable that an earlier line used, which is exactly where block DAGs earn their keep. The table shows the nodes after each line, with the tags in brackets.

| After | Nodes (tags in brackets) |
|---|---|
| `a = b + c` | b₀, c₀, n1 = `+ (b₀, c₀)` [a] |
| `b = a - d` | ... d₀, n2 = `- (n1, d₀)` [b] |
| `c = b + c` | ... n3 = `+ (n2, c₀)` [c] |
| `d = a - d` | n2 now holds [b, d]; no new node |

Line by line:

- `a = b + c`: leaves b₀, c₀; node n1 = `+ (b₀, c₀)`, attach a.
- `b = a - d`: a is n1; leaf d₀; node n2 = `- (n1, d₀)`, attach b. The tag b leaves the leaf b₀, which keeps meaning "b as it was on entry".
- `c = b + c`: b is now n2, c is still c₀: node n3 = `+ (n2, c₀)`, attach c. Not n1: the text `b + c` is the same as on line 1, but b's tag has moved, so this is a new value.
- `d = a - d`: a is n1, d is still d₀: `- (n1, d₀)` **already exists**: n2. Attach d to n2, which now holds b and d.

The DAG has 6 nodes (3 leaves, 3 interior) and 6 edges, for 4 instructions. Rebuilding code from it needs one instruction per interior node, in an order where every node comes after its children, using as the result a variable that is needed after the block. If b is not needed after the block (dead on exit), n2's result goes into d:

```text
a = b + c
d = a - d
c = d + c
```

If b *is* live on exit, n2 holds two live variables but is computed only once, so add a copy, `b = d`. Run both versions by hand with b = 1, c = 2, d = 3 on entry: the original block leaves a = 3, b = 0, c = 2, d = 0; the three-line version leaves a = 3, c = 2, d = 0 (and b untouched, which is fine only because b is dead); with `b = d` added, b = 0 as well.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch08/check.py: DAG builder gives 6 nodes, 6 edges; interpreter runs original, 3-line and b = d versions with b=1, c=2, d=3" h=90dc6fcc -->

### When the tag is not moved

The classic mistake is skipping step 3: leaving b's tag on b₀ after `b = a - d`. Then at `c = b + c` you look for `+ (b₀, c₀)`, find n1, and conclude that c gets the same value as a. The rebuilt block says `c = a`. Run it with b = 1, c = 2, d = 3: a is 3, so c becomes 3, while the original block gives c = 2. The optimizer has changed what the program computes, which is the one thing it may never do. The symptom in an exam is a DAG with fewer nodes than the right answer, and a "common subexpression" whose operands were assigned between the two uses. The cure is mechanical: every time you attach a variable to a node, cross it off wherever it was before.

### An exam-style count: nodes and edges

Questions ask: "How many nodes and edges does the DAG of this block have?"

```text
a = b + c
c = a + d
d = b + c
e = d - b
a = e + b
```

Build it plainly. `a = b + c`: leaves b₀, c₀, node n1 [a]. `c = a + d`: leaf d₀, node n2 = `+ (n1, d₀)` [c]. `d = b + c`: c is now n2, so node n3 = `+ (b₀, n2)` [d]. `e = d - b`: node n4 = `- (n3, b₀)` [e]. `a = e + b`: node n5 = `+ (n4, b₀)` [a]; a's tag leaves n1. Count: 3 leaves + 5 interior = **8 nodes**; each interior node has 2 children, so **10 edges**.

Now change one thing: let the clerk use algebra while building. n3 is b + (new c), so `e = d - b` is (b + c) − b, which is just the new c: no new node, e is tagged on n2. Then `a = e + b` is (new c) + b, which is n3 again: a is tagged on n3, next to d. Only 3 interior nodes are created: **6 nodes and 6 edges**.

> **GATE trap.** A question that asks for the *minimum* number of nodes and edges leaves room for algebraic identities such as (x + y) − y = x, and then the plain count and the simplified count are both defensible. Work out both, say which one you give and why, and read the options: if neither count is offered, you have miscounted the tags, not the algebra.

<!-- checked: how=reworded date=2026-11-29 ref="no claim left about which count past answer keys expected; both counts recomputed by scratch/ch08/check.py (8/10 plain) and by hand (6/6 with identities)" h=6a071c6d -->

### What the DAG gives for free

- **Common subexpressions**: nodes with several users or several tags.
- **Dead code** (§9.1): delete any root that has no variable attached whose value is still needed after the block, and repeat. In the running line, the root holding only temporaries would go this way.
- **Algebraic simplification** as nodes are built: `x + 0`, `x * 1` reuse x's node; `2 * 3` becomes the constant 6, and `inttofloat(60)` becomes 60.0 (constant folding, §9.1).

### Arrays and pointers are dangerous

`x = a[i]; a[j] = y; z = a[i]`: the two `a[i]` look common, but if i = j, the store changed the value. With i = j = 2 and y = 7, x gets the old a[2], z gets 7. So a store into `a[...]` **kills** every node that reads from `a`: no later instruction may reuse them. A store through a pointer `*p = w` kills *every* node (p might point anywhere), unless the compiler can prove otherwise. Here the clerk's tags fail: a tag names a variable, and `a[i]` is not one variable but whichever cell i happens to pick at run time.

### Why a graph, and what it cannot see

Matching instructions by their text is what a beginner tries first, and the tag mistake above shows why it fails: the text `b + c` meant two different values in Example 8.10. The DAG compares *values*, built from what each operand currently holds, and it does so in one forward pass with one hash lookup per instruction. Its limit is the block wall: the clerk's cards are thrown away at the end of each block, so a value computed in one block and recomputed in the next is invisible here. Seeing across blocks needs the flow graph and the analyses of chapter 9.

**Check yourself**

<!-- q: idea=block-dag type=apply wrong="identical text means common subexpression" -->
1. Build the DAG for `x = a + b; a = 5; y = a + b`. Is `a + b` a common subexpression?

<details>
<summary>Answer</summary>

`x = a + b`: node `+ (a₀, b₀)`, attach x. `a = 5`: a moves to the constant 5's node. `y = a + b`: a is now 5, so the node is `+ (5, b₀)`: **new**. Not common: the same text means a different value. The DAG catches this because a was detached from a₀.

</details>

<!-- q: idea=block-dag type=apply -->
2. How many nodes and edges does the DAG of this block have, and what is the shortest code for it if only `a` and `t4` are live on exit?

```text
t1 = a * b
t2 = a * b
t3 = t2 + c
a = t3
t4 = a * b
```

<details>
<summary>Answer</summary>

Leaves a₀, b₀, c₀. `t1 = a * b`: n1 = `* (a₀, b₀)` [t1]. `t2 = a * b`: same children, reuse n1 [t1, t2]. `t3 = t2 + c`: n2 = `+ (n1, c₀)` [t3]. `a = t3`: a copy, a joins n2 [t3, a]. `t4 = a * b`: a is now n2, so n3 = `* (n2, b₀)` [t4]; it is **not** n1. **6 nodes, 6 edges.** Code: `t1 = a * b; a = t1 + c; t4 = a * b`: 3 instructions instead of 5. The trap is reusing t1 for t4 because the text matches.

</details>

## 8.3 A simple code generator

The last desk. Input: three-address code, block by block, already flow-graphed and tidied by the DAG. Output: machine instructions for a machine with a few registers. Registers are fast and few, memory is slow and plentiful, so the generator's whole game is keeping values in registers as long as they are useful, and touching memory only when it must (Dragon Book 8.6).

Picture desk 6 of the translation office with a tiny desktop that has room for three folders (the registers) and a filing cabinet across the room (memory). Every trip to the cabinet costs time. A good clerk keeps the folders they will need soon on the desk, puts back the ones they are finished with, and never walks to the cabinet for a folder already lying in front of them. The picture breaks in two places, both of which matter below: one folder on the desk can carry two names at once (after `a = d`, the same register *is* both a and d), and the copy in the cabinet can be out of date while the desk holds the true one, so "putting a folder back" means actually writing it.

### The target machine

This book's machine (Dragon Book 8.2) has registers R0, R1, R2, ... and instructions:

```text
LD  R, x           load x into R
ST  x, R           store R into x
ADD R1, R2, R3     R1 = R2 + R3    (also SUB, MUL)
```

Each instruction costs 1, plus 1 for each memory address or constant it mentions. `LD R0, x` costs 2; `ADD R0, R1, R2` costs 1; `MUL R2, R2, #60.0` costs 2 because of the constant. So loads and stores are what make code expensive. The five instructions chapter 1 produced for the running line, `LD`, `MUL` with a constant, `LD`, `ADD`, `ST` (written there with `F` for float: `LDF`, `MULF`, ...), cost 2 + 2 + 2 + 1 + 2 = **9**.

<!-- teaches: next-use = next-use information, live variable -->
### Next-use information

To choose well, the clerk needs to know, at each instruction, which values will be needed again. Before generating code for a block, scan it **backward** to learn, at each instruction, whether each variable is **live** (its current value will be used later) and where its **next use** is. Start at the end with the variables live on exit (for a block, user variables are usually assumed live and temporaries dead). For each instruction `x = y op z`, going backward:

1. Attach to the instruction the current info about x, y, z.
2. Mark x **not live** (this instruction overwrites it).
3. Mark y and z **live**, next use = this instruction.

The order matters: x is killed before y and z are made live, so `x = x + 1` correctly leaves x live above it.

Here is the block the rest of this section compiles (Dragon Book Example 8.16), with a, b, c, d live on exit and t, u, v temporaries. Start at the bottom with {a, b, c, d} and walk up:

| Line | Instruction | Live just after it | Live just before it |
|---|---|---|---|
| 5 | `d = v + u` | a, b, c, d | a, b, c, u, v |
| 4 | `a = d` | a, b, c, u, v | b, c, d, u, v |
| 3 | `v = t + u` | b, c, d, u, v | b, c, d, t, u |
| 2 | `u = a - c` | b, c, d, t, u | a, b, c, d, t |
| 1 | `t = a - b` | a, b, c, d, t | a, b, c, d |

Read line 4 as the rule in action: going up past `a = d`, a is crossed out (overwritten here) and d is added (read here). Now look at the column "live just after" for line 2: **a is not in it**. a is live on exit, yet after line 2 its current value is never needed, because the next thing that happens to a is `a = d`, which overwrites it. That one fact decides a register choice below. Next-use works the same way: just after line 1, a's next use is line 2; just after line 2, a has no next use in the block at all.

<!-- teaches: register-descriptor = register descriptor, address descriptor, getReg -->
### Descriptors and getReg

Two tables, updated after every instruction:

- **Register descriptor**: for each register, which variables' values it currently holds.
- **Address descriptor**: for each variable, where its current value can be found (a register, memory, or both).

For `x = y op z` the generator:

1. Calls **getReg** to choose registers Ry, Rz for the operands and Rx for the result. getReg prefers a register already holding the value; else an empty register; else one whose values are all safely in memory too, or dead (no next use and not live on exit); only as a last resort does it spill (store a value to memory to free the register, §8.5).
2. Emits `LD Ry, y` only if y is not already in Ry (likewise z).
3. Emits `OP Rx, Ry, Rz`.
4. Updates: Rx now holds only x; x's address descriptor is only Rx (memory is out of date).

A copy `x = y` is cheaper still: load y if it is not in a register, then just add x to that register's descriptor. No instruction computes anything. At the end of the block, every live variable whose current value is only in a register is **stored** back.

### Worked: Dragon Book Example 8.16 with three registers

```text
t = a - b
u = a - c
v = t + u
a = d
d = v + u
```

| Instruction | Code | R1 | R2 | R3 | Where the values are (changes only) |
|---|---|---|---|---|---|
| t = a - b | LD R1, a / LD R2, b / SUB R2, R1, R2 | a | t | | a: a, R1; t: R2 |
| u = a - c | LD R3, c / SUB R1, R1, R3 | u | t | c | a: a; c: c, R3; u: R1 |
| v = t + u | ADD R3, R2, R1 | u | t | v | c: c; v: R3 |
| a = d | LD R2, d | u | a, d | v | a: R2 only; d: d, R2 |
| d = v + u | ADD R1, R3, R1 | d | a | v | d: R1 only |
| end of block | ST a, R2 / ST d, R1 | d | a | v | a: a, R2; d: d, R1 |

Walk the choices one at a time, saying what each register holds before and after.

**`t = a - b`.** All three registers start empty. a goes into R1, b into R2. For the result, getReg may reuse R2: b has no next use in the block, and memory still holds b's correct value, so overwriting R2 loses nothing. After: R1 holds a, R2 holds t, and t lives *only* in R2.

**`u = a - c`.** a is already in R1: no load. c needs a register: R3 is empty, so `LD R3, c`. Now the result. R1 holds a, and the liveness table said a has no next use after this line; besides, memory still holds a. So R1 is safe to overwrite with u. (R2 would be a disaster: it holds t, which is needed on line 3 and exists nowhere else.) After: R1 = u, R2 = t, R3 = c.

**`v = t + u`.** Both operands are already in registers, so this is a single `ADD`. The result goes in R3: c is not used again in the block and its memory copy is correct. After: R3 = v.

**`a = d`.** A copy. d must be in a register, so load it. Which one? R2 holds t, and t's last use was the line just done: dead, so R2 is free. `LD R2, d`, and then the copy costs nothing: R2's descriptor becomes "a, d". a's address descriptor is now "R2 only", because the a in memory is the old one.

**`d = v + u`.** v in R3, u in R1, and u dies here, so R1 takes the result. After: R1 = d, and d is only in R1. R2 still holds a.

**End of block.** a and d are live on exit and their memory copies are out of date: `ST a, R2` and `ST d, R1`. b and c were never changed, so they need nothing. Total: **10 instructions**, costing 2 + 2 + 1 + 2 + 1 + 1 + 2 + 1 + 2 + 2 = **16**.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch08/check.py: machine interpreter runs the 10 instructions, a, b, c, d match the source block, cost 16; also 8 instr/12, 12 instr/20" h=ab52157b -->

### Change one thing: only d is live on exit

Keep the block, but say that only d is needed after it. Redo the backward scan from {d}: now a has no next use after line 2 *and* is not live on exit, so `a = d` assigns a variable nobody will ever read. With next-use information the generator sees this and emits **nothing** for line 4: no `LD R2, d`, and no `ST a, R2` at the end. The code becomes the first six instructions of the table, then `ADD R1, R3, R1` and `ST d, R1`: **8 instructions, cost 12**. Nothing else changed, only the information about the future. That is the whole value of next-use: the same block costs 16 or 12 depending on what happens after it.

### When a store is forgotten

Drop the final `ST d, R1` from the 10-instruction code and run it with a = 10, b = 4, c = 3, d = 7 in memory. The block computes t = 6, u = 7, v = 13 and finally d = v + u = 20, so R1 holds 20 at the end. Memory still says d = 7. Nothing inside the block notices, because every later line in it read d from the register. The next block loads d from memory and gets 7. In a real program this looks like a variable that "forgets" an assignment, only with optimization turned on, only sometimes. The rule that prevents it is the last line of the descriptor scheme: at the end of a block, store every live variable whose address descriptor does not include its memory location.

The two mirror-image slips are loading a value that is already in a register (check the descriptor first; it costs 2 for nothing) and overwriting a register holding a value that is live and *not* in memory without storing it first (the value is simply gone).

### Run the running line through it

`t1 = id3 * 60.0; id1 = id2 + t1`, with id1, id2, id3 live on exit and t1 a temporary. First line: id3 into a register, multiply by the constant, the result can replace id3 in that register (id3 has no next use and memory has it). Second line: id2 into another register, add, result into id2's register (same reasoning). End: id1 is live and only in a register: store it. With the registers numbered as in chapter 1 this is `LD R2, id3 / MUL R2, R2, #60.0 / LD R1, id2 / ADD R1, R1, R2 / ST id1, R1`: the 5 instructions of chapter 1 (there with `F` for float), cost 9.

### Why block by block, and what it costs

The generator never looks outside the block, and at every block's end it writes all live values back to memory. That makes it simple and always correct: whatever block runs next, memory is up to date, so blocks can be generated in any order and joined by any jumps. The price shows up in loops. In the matrix code of §8.1, i would be stored at the end of B4 and loaded again at the start of B2 on every trip round the outer loop, though it could have stayed in a register all along. Keeping values in registers across blocks needs knowledge of the whole function: which values are alive at the same time where. That is register allocation by graph coloring (§8.5).

> **GATE radar.** Code-generation questions give you this cost model and a sequence of instructions, and ask for the cost or the minimum number of loads and stores. Count instruction by instruction, write the costs in a list, then add: the usual lost mark is a constant operand (`#60.0`) not counted.

**Check yourself**

<!-- q: idea=next-use type=apply -->
1. Compute liveness backward for `a = b + c; d = a - b; b = d + a` with only b and d live on exit. Which variables are live just before the first instruction?

<details>
<summary>Answer</summary>

After line 3: {b, d}. Line 3 `b = d + a`: kill b, add d, a: {d, a}. Line 2 `d = a - b`: kill d, add a, b: {a, b}. Line 1 `a = b + c`: kill a, add b, c: **{b, c}**. Only b and c are needed on entry.

</details>

<!-- q: idea=register-descriptor type=fix wrong="the block is done when the last instruction is emitted" -->
2. Find the two faults in this code for `x = y + z; w = x * y`, with x and w live on exit and two registers, and give the corrected code and its cost:

```text
LD  R1, y
LD  R2, z
ADD R2, R1, R2
LD  R1, y
MUL R1, R2, R1
ST  w, R1
```

<details>
<summary>Answer</summary>

Fault 1: the fourth line reloads y, which R1 already holds (the ADD wrote R2, not R1): a wasted load. Fault 2: x is computed into R2 and never stored, but x is live on exit; memory keeps the old x. Corrected: `LD R1, y / LD R2, z / ADD R2, R1, R2 / MUL R1, R2, R1 / ST x, R2 / ST w, R1`. The MUL may overwrite R1 because y has no next use and memory holds it. Cost: 2 + 2 + 1 + 1 + 2 + 2 = **10**, the same as the faulty code, but now correct.

</details>

<!-- q: idea=register-descriptor type=predict -->
3. In the Example 8.16 table, suppose the generator had put u into R2 instead of R1 at line 2. What would it have to emit that the table does not, and what does the block cost then?

<details>
<summary>Answer</summary>

R2 held t, which is live (needed on line 3) and exists only in R2, so it must be spilled first with `ST t, R2` (cost 2), and line 3 must load t back with `LD R1, t` (cost 2; R1's a is dead and in memory). Finishing the block with the same rules gives 12 instructions costing **20**, against 10 costing 16, for no benefit. This is why getReg looks for a register whose contents are dead or safe in memory before anything else.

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

The running line agrees. `initial + rate * 60` is a `+` over the leaf id2 (1) and a `*` over id3 and 60 (1 and 1, equal: 2). Root: 1 and 2 differ, so max = **2**. And chapter 1's code used exactly R1 and R2, evaluating the `*` side (label 2) first into R2, then loading id2 into R1.

**Where it goes wrong:** adding the labels (2 + 2 = 4) instead of taking the max or max + 1. Evaluating the *smaller* side first is the other slip: in `a + (b + c)` (labels 1 and 2, root 2), loading a first leaves it sitting in a register while `b + c` still needs 2 more: 3 registers instead of 2. Also, the method assumes a tree; with shared subexpressions (a DAG), it gives only an estimate.

> **GATE trap.** "Minimum registers to evaluate this expression without storing to memory" is a tree question: use labels. "Minimum registers for this sequence of three-address code" is a liveness question: count values live at once (§8.5). The two give different answers for the same arithmetic when the code reuses values.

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script: tools/live.py gives the live-after sets and max live 3; scratch/ch08/check.py rebuilds the 9 interference edges and checks the coloring" h=d7c8b7fc -->

**Check yourself**

<!-- q: idea=interference-graph type=decide wrong="registers equal number of variables" -->
1. A block uses 8 variables, but at no point are more than 4 live at once. Lower bound and (for straight-line code) the exact number of registers needed without spilling?

<details>
<summary>Answer</summary>

**4.** At the point with 4 live values, 4 distinct registers are required; and for straight-line code, if each live range (one value, from its definition to its last use) is its own node, the interference graph is an interval graph, which can always be colored with exactly the maximum number of simultaneously live values. 8 is the number of variables, not of values alive together.

</details>

## 8.6 Peephole optimization

<!-- teaches: peephole = peephole optimization -->
After code generation, a cheap final polish: slide a small window (the **peephole**, a few instructions) over the target code and replace any pattern inside it with something shorter or faster. Repeat, since one improvement can expose another (Dragon Book 8.7). Classic patterns:

**Redundant loads and stores.**

```text
ST a, R0
LD R0, a      ← delete: R0 already holds a
```

This pattern is not rare: it is exactly what the generator of §8.3 leaves at a block boundary, where one block ends by storing its live values and the next begins by loading them.

That boundary is also where the rule bites. Delete the `LD` only if it has no label, so no jump can land between the two lines. Suppose it does:

```text
    ST  a, R0
L3: LD  R0, a
```

Control can reach L3 from the line above, where R0 does hold a, *or* by a jump from somewhere else, where R0 holds whatever that block left in it. Delete the `LD` and the first path still works while the second quietly computes with garbage: a bug that appears only when the program takes that jump. A peephole sees three or four lines, never the whole flow graph, so a label is its only warning that another path exists.

**Unreachable code.** Instructions right after an unconditional jump, with no label, can never run: delete them. Also `if 0 != 1 goto L2` (always true) becomes `goto L2`.

**Flow-of-control.** A jump to a jump:

```text
goto L1    ...    L1: goto L2      becomes     goto L2    ...    L1: goto L2
```

If nothing else jumps to L1, its `goto L2` may then become unreachable too.

**Algebraic simplification.** Delete `x = x + 0` and `x = x * 1`.

**Cheaper operations** (strength reduction, §9.2). Replace expensive operations with cheaper ones: `x * 2` → `x + x` or a left shift; `x²` → `x * x`; division by a power of 2 → a right shift (for unsigned values).

**Machine idioms.** Use special instructions: `x = x + 1` → `INC x`; auto-increment addressing modes.

Why a separate polish at all? The code generator translates one three-address instruction at a time, so it leaves seams between instructions and between blocks that no single translation step can see. Looking at a few neighbouring lines afterwards is cheap (one pass, a table of patterns) and catches most of those seams. It is not limited to the machine code either; the same rules work on three-address code.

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
- Apply and name peephole rules, and say when a label forbids one (§8.6).

<!-- q: idea=flow-graph type=apply -->
**Task 1 (guided).** §8.1 had 10 edges for the matrix code, counting ENTRY and EXIT. After the typo that makes line 11 read `if i <= 10 goto (3)`, there are 5 blocks. List the edges of the new flow graph and count them, again with ENTRY and EXIT. Start from the last line of each block.

<details>
<summary>Answer</summary>

Blocks: C1 = {1, 2}, C2 = {3 – 9}, C3 = {10, 11}, C4 = {12}, C5 = {13 – 17}. Edges: ENTRY → C1, C1 → C2, C2 → C2 (line 9 jumps to 3), C2 → C3 (fall-through), C3 → C2 (line 11 now jumps to 3), C3 → C4 (fall-through), C4 → C5, C5 → C5, C5 → EXIT: **9 edges**. One fewer than before, because `i = 1` and `j = 1` merged into one block and lost the edge between them.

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

<!-- q: idea=peephole type=recall look="gcc -Q -O1 --help=optimizers and -O2, or the GCC manual's Options That Control Optimization" -->
**Task 5 (find it yourself).** Real compilers have a peephole pass too. GCC's is switched on by the flag `-fpeephole2`. Find, for the GCC on your machine, the lowest optimization level (`-O1`, `-O2`, `-O3`) at which this flag is enabled. Two places tell you: the command `gcc -Q -O1 --help=optimizers` (and the same with `-O2`), which prints every optimization flag as enabled or disabled, and the GCC manual's page "Options That Control Optimization". This book does not give the answer in the text; look it up.

<details>
<summary>Answer</summary>

On GCC 13.3, `gcc -Q -O1 --help=optimizers` lists `-fpeephole2` as `[disabled]` and `gcc -Q -O2 --help=optimizers` lists it as `[enabled]`, so the answer is **-O2**; the manual lists it under -O2 as well. Other GCC versions may differ, which is why the command on your own machine is the source to trust.

<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0: gcc -Q -O1 --help=optimizers shows -fpeephole2 [disabled], -O2 shows [enabled]" h=1f97a575 -->

</details>

<!-- q: idea=register-descriptor type=build unseen="two-register code generation" -->
**Task 6 (chapter project).** Generate code for `t = a + b; u = t * c; a = u - t` with **two** registers R1, R2, where a is live on exit and t, u are temporaries. Keep a register/address descriptor table and count the cost (1 per instruction, plus 1 per memory operand). You are done when the checklist is yes.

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
