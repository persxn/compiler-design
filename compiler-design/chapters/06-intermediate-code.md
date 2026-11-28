# Chapter 6: Intermediate code

<!-- contents -->
- [6.1 Syntax trees and DAGs](#61-syntax-trees-and-dags)
- [6.2 Three-address code](#62-three-address-code)
- [6.3 Quadruples, triples and indirect triples](#63-quadruples-triples-and-indirect-triples)
- [6.4 Static single assignment](#64-static-single-assignment)
- [6.5 Translating array references](#65-translating-array-references)
- [6.6 Boolean expressions, jumps and backpatching](#66-boolean-expressions-jumps-and-backpatching)
- [6.7 Practice: from source to three-address code](#67-practice-from-source-to-three-address-code)
<!-- /contents -->

## 6.1 Syntax trees and DAGs

The front end now understands the program: it is parsed, typed and checked. Before the back end makes machine code, the compiler writes the program down once more in a form that is easy to optimize and easy to translate to any machine. This is the intermediate representation (IR), the meeting point of front end and back end from §1.3 (Dragon Book 6.1).

<!-- teaches: syntax-tree = syntax tree, abstract syntax tree -->
### Syntax tree: the parse tree on a diet

A parse tree records every grammar step: E → T → F → id is three nodes just to say "id". A **syntax tree** (abstract syntax tree, AST) keeps only what matters for meaning: each interior node is an **operator** and its children are its **operands**. For `a + b * c`:

```text
       +            The parse tree for the same line has 13 nodes:
     /   \          E, E, T, F, a, +, T, T, F, b, *, F, c.
    a     *         The syntax tree keeps the 5 that carry meaning.
        /   \
       b     c
```

Building it is a small S-attributed SDD (§5.3): `E → E₁ + T { E.node = new Node('+', E₁.node, T.node) }`, `F → id { F.node = new Leaf(id, id.entry) }`, and chain productions like `E → T` just pass the pointer up.

<!-- teaches: expression-dag = directed acyclic graph, value number -->
### DAG: a syntax tree that shares

Look at:

```text
a + a * (b - c) + (b - c) * d
```

The syntax tree has two separate copies of `b - c` and two leaves for `a`. A **directed acyclic graph** (DAG) builds each distinct subexpression **once** and lets every user point to it. The compiler learns, for free, that `b - c` is a common subexpression it can compute once.

```text
value-number table (one row per DAG node)

 n1: leaf a          n6: +  (n1, n5)     a + a*(b-c)
 n2: leaf b          n7: leaf d
 n3: leaf c          n8: *  (n4, n7)     (b-c) * d
 n4: -  (n2, n3)     n9: +  (n6, n8)     the whole expression
 n5: *  (n1, n4)     a * (b-c)

n1 (a) is used by n5 and n6; n4 (b-c) is used by n5 and n8.
```

Count the nodes. Syntax tree: leaves a, a, b, c, b, c, d (7) + interior +, +, *, -, *, - (6) = **13**. DAG: leaves a, b, c, d (4) + interior -, * (a times), + (inner), * (times d), + (top) (5) = **9** (Dragon Book Example 6.1).

<!-- risk: node counts 13 for the syntax tree and 9 for the DAG of a + a*(b-c) + (b-c)*d; hand count -->

**How the sharing is found: value numbers.** Keep a hash table of nodes as triples (op, left, right). Before creating a node, look it up: if `(−, b, c)` already exists, return its number instead of a new node. Each node's number is its **value number**. Same operator and same children ⇒ same node.

### Where it goes wrong

- Sharing two nodes that only *look* alike but whose operands changed in between (`b - c`, then `b = 7`, then `b - c` again). Within a single expression nothing changes; across statements you must watch assignments (§8.2 does this for basic blocks).
- Counting DAG nodes by counting distinct *operators*. Two `*` nodes with different children are different nodes.

**Check yourself**

<!-- q: idea=expression-dag type=apply wrong="identical operators merge" -->
1. How many nodes in the DAG for `(a + b) * (a + b) + c`?

<details>
<summary>Answer</summary>

Leaves a, b, c (3); `a + b` once (1); `*` of that node with itself (1); `+` with c (1). **6 nodes.** The `*` node has both its arrows pointing to the same `+` node. The syntax tree would have 9.

</details>

## 6.2 Three-address code

<!-- teaches: three-address-code = three-address code, temporary -->
A tree is good for analysis but awkward to turn into a list of machine instructions. **Three-address code** (TAC) is a list of instructions, each with **at most one operator on the right side** and at most three addresses (two operands, one result). It is the flattened tree, with **temporaries** (t1, t2, ...) naming the inner nodes (Dragon Book 6.2).

### The instruction forms

| Form | Meaning |
|---|---|
| `x = y op z` | binary operation |
| `x = op y` | unary (minus, not, conversion) |
| `x = y` | copy |
| `goto L` | unconditional jump |
| `if x goto L`, `ifFalse x goto L` | conditional jump on a value |
| `if x relop y goto L` | conditional jump on a comparison |
| `param x` ... `call p, n` ... `y = call p, n` | procedure call with n parameters |
| `x = y[i]`, `x[i] = y` | indexed copy (i is a byte offset) |
| `x = &y`, `x = *y`, `*x = y` | address and pointer operations |

### Flattening: a post-order walk

Walk the syntax tree children first; each interior node becomes one instruction with a new temporary. `a + a * (b - c) + (b - c) * d`, from the tree:

```text
t1 = b - c
t2 = a * t1
t3 = a + t2
t4 = b - c
t5 = t4 * d
t6 = t3 + t5
```

From the DAG, `b - c` is computed once:

```text
t1 = b - c
t2 = a * t1
t3 = a + t2
t4 = t1 * d
t5 = t3 + t4
```

### A loop

`do i = i + 1; while (a[i] < v);` where a is an array of 8-byte elements (Dragon Book Example 6.4):

```text
L:  t1 = i + 1
    i = t1
    t2 = i * 8
    t3 = a[t2]
    if t3 < v goto L
```

The index is turned into a byte offset (`i * 8`) before the indexed copy. Control flow becomes labels and conditional jumps.

### Counting temporaries (a GATE favourite)

"What is the minimum number of temporaries needed?" means: reuse a temporary as soon as its value is dead. For `t1 = b - c; t2 = a * t1; t3 = a + t2; t4 = t1 * d; t5 = t3 + t4` from the DAG, after `t2` is used in t3 it is dead; t1 is still needed for t4. Rewrite:

```text
t1 = b - c
t2 = a * t1
t2 = a + t2       (t2 reused)
t1 = t1 * d       (t1 reused)
t1 = t2 + t1
```

**2 temporaries.** Two values are alive at once at most (t1 and t2), so fewer is impossible. The count is the maximum number of values that are alive at the same time, which §8.4 makes precise.

### Where it goes wrong

- Two operators in one instruction (`t1 = a + b * c`). That is not TAC.
- Forgetting the byte offset: `a[i]` with 4-byte ints is `t = i * 4; x = a[t]`, not `x = a[i]`.

**Check yourself**

<!-- q: idea=three-address-code type=apply -->
1. Write TAC for `x = (a + b) * (a + b) - c / d` without sharing, then with sharing. How many instructions in each?

<details>
<summary>Answer</summary>

Without sharing:
```text
t1 = a + b
t2 = a + b
t3 = t1 * t2
t4 = c / d
t5 = t3 - t4
x = t5
```
6 instructions. With sharing (from the DAG):
```text
t1 = a + b
t2 = t1 * t1
t3 = c / d
x = t2 - t3
```
4 instructions (the final copy is folded into the subtraction).

</details>

## 6.3 Quadruples, triples and indirect triples

Three-address code is an idea; it must be stored in a data structure. Three standard layouts exist, and the exam asks you to draw them (Dragon Book 6.2.2 to 6.2.4). Use `a = b * -c + b * -c` (written `minus` for unary minus):

```text
t1 = minus c
t2 = b * t1
t3 = minus c
t4 = b * t3
t5 = t2 + t4
a = t5
```

<!-- teaches: quadruple = quadruple -->
**Quadruples**: four fields, `op, arg1, arg2, result`. Temporaries are explicit names.

| | op | arg1 | arg2 | result |
|---|---|---|---|---|
| 0 | minus | c | | t1 |
| 1 | * | b | t1 | t2 |
| 2 | minus | c | | t3 |
| 3 | * | b | t3 | t4 |
| 4 | + | t2 | t4 | t5 |
| 5 | = | t5 | | a |

<!-- teaches: triple = triple -->
**Triples**: three fields, `op, arg1, arg2`. No result field: an instruction's result is referred to by its **position** in parentheses.

| | op | arg1 | arg2 |
|---|---|---|---|
| 0 | minus | c | |
| 1 | * | b | (0) |
| 2 | minus | c | |
| 3 | * | b | (2) |
| 4 | + | (1) | (3) |
| 5 | = | a | (4) |

Note the assignment: `=` with a and (4). And `x[i] = y` needs two triples (one to compute `x[i]`, one to assign).

<!-- teaches: indirect-triple = indirect triple -->
**Indirect triples**: the triples as above, plus a separate list of **pointers** giving the execution order:

| instruction | points to |
|---|---|
| 35 | (0) |
| 36 | (1) |
| 37 | (2) |
| 38 | (3) |
| 39 | (4) |
| 40 | (5) |

### Why three layouts?

An optimizer **moves** instructions (out of loops, §9.2). With quadruples, moving is easy: results are names, so nothing else changes. With triples, moving instruction (2) changes its number, and every `(2)` elsewhere is now wrong. Indirect triples fix that: reorder the pointer list, leave the triples where they are. Triples and indirect triples save space (no result field, and temporaries need no symbol-table entries).

| | Space | Reordering instructions | Temporaries in symbol table |
|---|---|---|---|
| Quadruples | most | easy | yes |
| Triples | least | hard (references change) | no |
| Indirect triples | between | easy (reorder the list) | no |

**Check yourself**

<!-- q: idea=triple type=apply wrong="triples have a result field" -->
1. Write triples for `x = a[i] + b` where `a[i]` is already a byte offset (so the TAC is `t1 = a[i]; t2 = t1 + b; x = t2`).

<details>
<summary>Answer</summary>

| | op | arg1 | arg2 |
|---|---|---|---|
| 0 | =[] | a | i |
| 1 | + | (0) | b |
| 2 | = | x | (1) |

Three triples, no temporaries. Writing `t1` in a triple is the usual slip: triples refer to positions, never to temporary names.

</details>

## 6.4 Static single assignment

<!-- teaches: ssa = static single-assignment form, phi function -->
In **static single-assignment form** (SSA), every variable is assigned **exactly once** in the program text. Each assignment to p creates a new version p1, p2, ...; each use refers to the version that reaches it (Dragon Book 6.2.4). Many optimizations become simpler, because "which definition is this use?" has exactly one answer.

```text
ordinary TAC          SSA
p = a + b             p1 = a + b
q = p - c             q1 = p1 - c
p = q * d             p2 = q1 * d
p = e - p             p3 = e - p2
q = p + q             q2 = p3 + q1
```

When two paths join, a use may get different versions depending on the path taken. SSA adds a **φ-function** (phi) at the join that picks the version from the path actually taken:

```text
if (flag) x = -1; else x = 1;      if (flag) x1 = -1; else x2 = 1;
y = x * a;                         x3 = φ(x1, x2)
                                   y = x3 * a
```

φ is not a real instruction; the back end turns it into copies on each incoming path.

**GATE pattern**: "How many variables (versions) does the SSA form have?" Count every left side (each is a new version) plus the variables that are only read and never assigned. In the 5-line example: p1, q1, p2, p3, q2 (5 versions) plus a, b, c, d, e (5 inputs) = **10**.

**Check yourself**

<!-- q: idea=ssa type=apply -->
1. Convert to SSA: `x = u - t; y = x * v; x = y + w; y = t - z; y = x * y`. How many distinct names (versions plus inputs) appear?

<details>
<summary>Answer</summary>

```text
x1 = u - t
y1 = x1 * v
x2 = y1 + w
y2 = t - z
y3 = x2 * y2
```
Versions: x1, y1, x2, y2, y3 (5). Inputs: u, t, v, w, z (5). Total **10**. The last line uses x2 and y2, the latest versions at that point.

</details>

## 6.5 Translating array references

<!-- teaches: array-addressing = row-major order, column-major order, array address formula -->
`a[i][j]` must become a byte offset from the start of the array. For a 2-D array stored **row-major** (row after row, as in C), with n₂ columns, element width w, and indexes starting at 0:

```text
address(a[i][j]) = base + (i × n₂ + j) × w
```

Read it as: skip i whole rows of n₂ elements, then j more elements, each w bytes. If the lower bounds are low₁ and low₂ instead of 0, use (i − low₁) and (j − low₂). In **column-major** order (Fortran), swap the roles: `base + (j × n₁ + i) × w`.

TAC for `x = a[i][j]` with `int a[2][3]` and w = 4: a row is 3 × 4 = 12 bytes (Dragon Book Example 6.12 style):

```text
t1 = i * 12
t2 = j * 4
t3 = t1 + t2
t4 = a[t3]
x = t4
```

GATE-style numeric: `float A[10][20]`, 4 bytes each, row-major, base 1000, indexes from 0. Address of A[5][7] = 1000 + (5 × 20 + 7) × 4 = 1000 + 107 × 4 = **1428**. Column-major: 1000 + (7 × 10 + 5) × 4 = **1300**.

**Check yourself**

<!-- q: idea=array-addressing type=apply wrong="multiply by the number of rows" -->
1. `int B[1..5][1..8]` (lower bounds 1), 2 bytes per element, row-major, base 500. Address of B[3][4]?

<details>
<summary>Answer</summary>

Rows have 8 elements. Offset = ((3 − 1) × 8 + (4 − 1)) × 2 = (16 + 3) × 2 = 38. Address = **538**. Multiplying by 5 (the number of rows) is the usual mistake: in row-major you skip whole *rows*, each as long as the number of *columns*.

</details>

## 6.6 Boolean expressions, jumps and backpatching

### Short-circuit code

<!-- teaches: short-circuit = short-circuit evaluation, jumping code -->
In C, `p != NULL && p->val > 0` must not touch `p->val` when p is NULL. So `&&` and `||` are not computed like `+`; they become **jumps**. This is **short-circuit evaluation** (jumping code): `B₁ || B₂` jumps to "true" as soon as B₁ is true, without evaluating B₂; `B₁ && B₂` jumps to "false" as soon as B₁ is false (Dragon Book 6.6).

`if (x < 100 || x > 200 && x != y) x = 0;` (`&&` binds tighter than `||`):

```text
    if x < 100 goto L2
    ifFalse x > 200 goto L1
    ifFalse x != y goto L1
L2: x = 0
L1:
```

If `x < 100`, jump straight to the assignment. Otherwise both `x > 200` and `x != y` must hold; if either fails, skip to L1.

### Backpatching: jumps to places not yet written

<!-- teaches: backpatching = backpatching, truelist, falselist -->
When generating `if x < 100 goto ___` in one pass, the target address is not known yet: the code for the `then` part has not been generated. **Backpatching** leaves the target blank, remembers the instruction in a list, and fills in all the blanks of a list at once when the target becomes known.

Each boolean expression B gets two synthesized attributes:

- **B.truelist**: instructions whose blank must become "where to go if B is true".
- **B.falselist**: likewise for false.

Three helper functions: `makelist(i)` creates a list holding instruction i; `merge(p, q)` joins two lists; `backpatch(p, i)` fills target i into every instruction on list p. A marker `M → ε { M.instr = nextinstr }` records the number of the next instruction.

```text
B → B₁ || M B₂   { backpatch(B₁.falselist, M.instr);
                   B.truelist = merge(B₁.truelist, B₂.truelist);
                   B.falselist = B₂.falselist; }
B → B₁ && M B₂   { backpatch(B₁.truelist, M.instr);
                   B.truelist = B₂.truelist;
                   B.falselist = merge(B₁.falselist, B₂.falselist); }
B → E₁ relop E₂  { B.truelist = makelist(nextinstr);
                   B.falselist = makelist(nextinstr + 1);
                   emit('if' E₁ relop E₂ 'goto _'); emit('goto _'); }
```

Read the `||` rule in plain words: if B₁ is false, go and try B₂ (so B₁'s false exits are patched to where B₂ starts); B is true if either is true; B is false only if B₂ is false.

### Watch it run: `x < 100 || x > 200 && x != y`, starting at 100

```text
100: if x < 100 goto _       x<100:  truelist {100}  falselist {101}
101: goto _
102: if x > 200 goto _       x>200:  truelist {102}  falselist {103}
103: goto _
104: if x != y goto _        x!=y:   truelist {104}  falselist {105}
105: goto _
```

1. Reducing `x > 200 && M x != y` (M.instr = 104): backpatch {102} to 104. So 102 becomes `if x > 200 goto 104`. Result: truelist {104}, falselist {103, 105}.
2. Reducing `x < 100 || M (that)` (M.instr = 102): backpatch {101} to 102. So 101 becomes `goto 102`. Result: truelist {100, 104}, falselist {103, 105}.

```text
100: if x < 100 goto _
101: goto 102
102: if x > 200 goto 104
103: goto _
104: if x != y goto _
105: goto _
```

The four blanks left (100 and 104 true; 103 and 105 false) are patched by the enclosing `if` statement once it knows where the `then` part and the end are (Dragon Book Fig. 6.44).

<!-- risk: backpatching walkthrough reproduces Dragon Book Example 6.24 / Fig. 6.44; hand trace -->

### Where it goes wrong

- Patching B₁'s **true**list in an `||`. For `||`, B₁ false is what sends you to B₂.
- Evaluating both sides of `&&` "to be safe". That breaks C's semantics (`p && p->val`).

**Check yourself**

<!-- q: idea=backpatching type=apply -->
1. Generate code with backpatching for `a < b && c < d`, starting at instruction 200. Give the final truelist and falselist.

<details>
<summary>Answer</summary>

```text
200: if a < b goto 202     (patched: a<b's truelist → start of c<d)
201: goto _
202: if c < d goto _
203: goto _
```
truelist = {202}; falselist = {201, 203}. The whole thing is true only if `c < d` is reached and true; it is false if either test fails.

</details>

## 6.7 Practice: from source to three-address code

You can now build syntax trees and DAGs, write three-address code, store it as quadruples, triples or indirect triples, convert to SSA, compute array addresses, and translate boolean conditions into jumping code with backpatching.

**Revise this**

- Draw the DAG and count its nodes; spot common subexpressions (§6.1).
- Write TAC from a tree in post-order; find the minimum number of temporaries (§6.2).
- Fill quadruple, triple and indirect-triple tables; say which allows easy reordering (§6.3).
- Convert straight-line code to SSA and count versions (§6.4).
- Compute a row-major or column-major address, with lower bounds (§6.5).
- Backpatch `&&` and `||` with truelists and falselists (§6.6).

<!-- q: idea=quadruple type=apply -->
**Task 1 (guided).** Give quadruples and triples for `x = a * b + a * b`, first without sharing, then using the DAG.

<details>
<summary>Answer</summary>

Without sharing, quadruples: (0) `* a b t1`, (1) `* a b t2`, (2) `+ t1 t2 t3`, (3) `= t3 _ x`. Triples: (0) `* a b`, (1) `* a b`, (2) `+ (0) (1)`, (3) `= x (2)`.

With the DAG: quadruples (0) `* a b t1`, (1) `+ t1 t1 t2`, (2) `= t2 _ x`; triples (0) `* a b`, (1) `+ (0) (0)`, (2) `= x (1)`.

</details>

<!-- q: idea=array-addressing type=apply -->
**Task 2 (guided).** `char M[4][6]` (1 byte each, from 0), base 2000. Address of M[2][5] in row-major and in column-major.

<details>
<summary>Answer</summary>

Row-major: 2000 + (2 × 6 + 5) × 1 = **2017**. Column-major: 2000 + (5 × 4 + 2) × 1 = **2022**.

</details>

<!-- q: idea=three-address-code type=apply unseen="while loop sum" -->
**Task 3 (on your own).** Translate to TAC (ints are 4 bytes): `sum = 0; i = 0; while (i < n) { sum = sum + a[i]; i = i + 1; }`

<details>
<summary>Answer</summary>

```text
    sum = 0
    i = 0
L1: if i >= n goto L2       (or: ifFalse i < n goto L2)
    t1 = i * 4
    t2 = a[t1]
    sum = sum + t2
    i = i + 1
    goto L1
L2:
```

The loop test is at the top, with the exit jump on the *false* condition. A common slip is `t2 = a[i]` without scaling by 4.

</details>

<!-- q: idea=ssa type=apply unseen="five-line block for SSA" -->
**Task 4 (on your own).** Convert to SSA and count all variables (versions and inputs): `a = b + c; b = a - d; c = b + c; d = a - d`.

<details>
<summary>Answer</summary>

```text
a1 = b + c
b1 = a1 - d
c1 = b1 + c
d1 = a1 - d
```

Versions a1, b1, c1, d1 (4). Inputs b, c, d (the original values read before being assigned): 3. Total **7**. Each input is the value on entry; the first line reads b and c, the second reads d.

</details>

<!-- q: idea=backpatching type=build unseen="if-else with or" -->
**Task 5 (chapter project).** Generate the complete jumping code for `if (a < b || c > d) x = 1; else x = 2;`, numbering from 100, showing the lists before and after each backpatch and the final code with no blanks. You are done when the checklist is yes.

<!-- checklist: id=backpatch-if -->
- [ ] Each comparison emits exactly two instructions (a conditional jump and a goto).
- [ ] For `||`, the first comparison's falselist is patched to the start of the second.
- [ ] The condition's truelist is patched to the first instruction of `x = 1`.
- [ ] The falselist is patched to the first instruction of `x = 2`.
- [ ] A `goto` after the then-part skips the else-part.
- [ ] No instruction is left with a blank target.

<details>
<summary>Answer</summary>

```text
100: if a < b goto _        truelist {100}  falselist {101}
101: goto _
102: if c > d goto _        truelist {102}  falselist {103}
103: goto _
```

`||` with M.instr = 102: backpatch {101} → 102. B.truelist = {100, 102}, B.falselist = {103}.

The `if-else` emits the then-part at 104, a jump over the else-part, then the else-part:

```text
104: x = 1
105: goto 107
106: x = 2
107:
```

Backpatch truelist {100, 102} → 104 and falselist {103} → 106. Final:

```text
100: if a < b goto 104
101: goto 102
102: if c > d goto 104
103: goto 106
104: x = 1
105: goto 107
106: x = 2
107:
```

Instruction 101 jumps to the very next instruction; an optimizer would delete it (§8.6).

</details>
