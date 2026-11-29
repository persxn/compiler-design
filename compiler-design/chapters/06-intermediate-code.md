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

### Why write the program down yet again?

By the end of chapter 5 the front end has finished with our line `position = initial + rate * 60`. The lexer cut it into seven tokens, the parser checked its shape, and the type checker noticed that `60` is an integer standing next to a float and asked for a conversion. The back end now has to produce machine code. Why not hand the tree straight to it?

Because then every source language would need its own translator for every machine. Five languages and four machines make twenty translators, each a large program. If instead every front end writes the same in-between language and every back end reads it, five front ends and four back ends make nine pieces, and supporting a new machine costs one new back end, not five.

### What an intermediate representation is

<!-- teaches: intermediate-representation = intermediate representation, IR -->
An **intermediate representation** (IR) is the whole program written out again in a third language, one that sits between the source and the machine. No programmer writes it and no processor runs it; the compiler's own authors design it, and it exists only inside the compiler, as the sheet that desk 4 of the translation office writes and desks 5 and 6 read (§1.1). You have already seen one. For our running line it is the four instructions of §1.3:

```text
t1 = inttofloat(60)
t2 = id3 * t1
t3 = id2 + t2
id1 = t3
```

Compare it with both neighbours. Unlike the C line, it has no `float` declarations, no precedence for anyone to remember and no syntax to get wrong: every step is spelled out and the order is fixed. Unlike x86 code, it names no registers and no instructions of any real processor. It says what must be computed and in what order, and nothing about which language asked or which machine will answer. That is exactly what lets one front end and one back end meet at it.

A good IR has two properties: it is **easy to produce** from the checked tree, and **easy to translate** into the target machine's instructions (Dragon Book 1.2.4). It is also where most optimization happens, because an improvement made on the IR helps every language and every machine at once (Dragon Book 6.1). "Intermediate code" means the same thing; books use it mostly for the instruction-like kinds such as the four lines above.

A compiler usually uses more than one IR, one after the other. First a tree, which still looks like the source and suits checking and reshaping (this section). Then a flat list of simple instructions, which looks like a machine but belongs to no machine in particular (§6.2).

### Syntax tree: the parse tree on a diet

<!-- teaches: syntax-tree = syntax tree, abstract syntax tree -->
The parse tree of chapter 3 records every step of the derivation. For `a + b * c` with the book's expression grammar it has 13 nodes: E, E, T, F, a, +, T, T, F, b, *, F, c. Most of them only say "this E was really a T, which was really an F". That story mattered to the parser while it was deciding what to do; nobody after the parser needs it.

A **syntax tree** (abstract syntax tree, AST) keeps only what matters for meaning: each interior node is an **operator** and its children are its **operands**. Chain steps like E → T → F vanish, and so do the brackets, because the shape of the tree already says what groups with what.

```text
       +            The parse tree for the same line has 13 nodes:
     /   \          E, E, T, F, a, +, T, T, F, b, *, F, c.
    a     *         The syntax tree keeps the 5 that carry meaning.
        /   \
       b     c
```

Think of the parse tree as a recipe that lists every bowl and spoon you touched, and the syntax tree as the same recipe with only the ingredients and what to do with them. The cook needs nothing else.

Our running line, after the type checker's conversion, becomes this syntax tree:

```text
              =
            /   \
    position     +
               /   \
        initial     *
                  /   \
              rate     inttofloat
                           |
                           60
```

Eight nodes: `=`, `position`, `+`, `initial`, `*`, `rate`, `inttofloat`, `60`. The node `inttofloat` is an operator with one child, a unary operator. The assignment is an operator too: its left child is where to store, its right child is what to store.

### Building it with one synthesized attribute

The tree is built while the parser runs, by a small S-attributed definition (§5.3). Each grammar symbol carries one synthesized attribute (§5.1) called `node`: a pointer to the tree node for the part of the input below it. There are two constructors, `Leaf(op, val)` for an operand and `Node(op, left, right)` for an operator (Dragon Book 5.3.1):

| Production | Semantic rule |
|---|---|
| E → E₁ + T | E.node = new Node('+', E₁.node, T.node) |
| E → T | E.node = T.node |
| T → T₁ * F | T.node = new Node('*', T₁.node, F.node) |
| T → F | T.node = F.node |
| F → ( E ) | F.node = E.node |
| F → **id** | F.node = new Leaf(**id**, **id**.entry) |
| F → **num** | F.node = new Leaf(**num**, **num**.val) |

Walk it for `a + b * c` in the order an LR parser reduces (chapter 4). Each step says what the reduction holds before and what it leaves behind:

1. Reduce F → **id** for `a`: a new leaf p1 for `a`. Then T → F and E → T each copy the pointer p1 upward; no new node.
2. Reduce F → **id** for `b`: leaf p2. T → F copies it.
3. Reduce F → **id** for `c`: leaf p3.
4. Reduce T → T₁ * F: T₁.node is p2, F.node is p3, so p4 = Node('*', p2, p3).
5. Reduce E → E₁ + T: E₁.node is p1, T.node is p4, so p5 = Node('+', p1, p4). The E at the root holds p5: the whole tree.

The parser built 13 nodes' worth of derivation; the attribute rules called `new` five times. The diet happens in the copying rules: E → T, T → F and F → ( E ) pass a pointer along and create nothing.

### DAG: a syntax tree that shares

<!-- teaches: expression-dag = directed acyclic graph, value number -->
Now look at this expression (Dragon Book Example 6.1):

```text
a + a * (b - c) + (b - c) * d
```

The syntax tree has two separate copies of `b - c` and two leaves for `a`. That is honest but wasteful: code made from it would compute `b - c` twice. A **directed acyclic graph** (DAG) for an expression builds each distinct subexpression **once** and lets every user point to it. Directed: every edge goes from an operator down to an operand. Acyclic: following edges you never come back to where you started. The only difference from a tree is that a node may have more than one parent.

Think of a school register. Riya plays in the chess club and the football club. Each club's photo shows her, so two photos, two Riyas: that is the syntax tree. The register lists her once, with two clubs against her name: that is the DAG. The picture stops being true where it matters most. Two Riyas are the same person because they are one human being; two copies of `b - c` are the same node only if they are the same operator applied to the **same nodes**, and the values of `b` and `c` have not changed in between. Matching text is not enough.

### How the sharing is found: value numbers, step by step

The trick is one lookup before every `new`. Keep a table of the nodes made so far. Describe each node by its **signature**: `(leaf, a)` for a leaf, or `(op, l, r)` for an operator, where l and r are the row numbers of its children. Before making a node, look its signature up. If it is there, return the old row's number; if not, add a row. A node's row number is its **value number** (Dragon Book 6.1.2). The rules of the definition above do not change at all; only `new` changes, to "find or make".

Here is the whole walk, in the order the parser asks for nodes:

| Step | The parser wants | Signature looked up | Table says | Node |
|---|---|---|---|---|
| 1 | leaf `a` | (leaf, a) | not there: new row | n1 |
| 2 | leaf `a` (second one) | (leaf, a) | found | n1 |
| 3 | leaf `b` | (leaf, b) | new row | n2 |
| 4 | leaf `c` | (leaf, c) | new row | n3 |
| 5 | `b - c` | (−, n2, n3) | new row | n4 |
| 6 | `a * (b - c)` | (*, n1, n4) | new row | n5 |
| 7 | `a + a * (b - c)` | (+, n1, n5) | new row | n6 |
| 8 | leaf `b` | (leaf, b) | found | n2 |
| 9 | leaf `c` | (leaf, c) | found | n3 |
| 10 | `b - c` (second one) | (−, n2, n3) | found | n4 |
| 11 | leaf `d` | (leaf, d) | new row | n7 |
| 12 | `(b - c) * d` | (*, n4, n7) | new row | n8 |
| 13 | the whole expression | (+, n6, n8) | new row | n9 |

Thirteen requests, nine nodes. Look at step 10. The second `b - c` asks for `(−, n2, n3)`, and the signature is identical to row n4 only *because* steps 8 and 9 had already returned the old leaves. Sharing climbs upward: equal leaves give equal signatures one level up, and those give equal signatures the next level up, however deep the common part goes.

```text
value-number table (one row per DAG node)

 n1: leaf a          n6: +  (n1, n5)     a + a*(b-c)
 n2: leaf b          n7: leaf d
 n3: leaf c          n8: *  (n4, n7)     (b-c) * d
 n4: -  (n2, n3)     n9: +  (n6, n8)     the whole expression
 n5: *  (n1, n4)     a * (b-c)

n1 (a) is used by n5 and n6; n4 (b-c) is used by n5 and n8.
```

Drawn as a graph:

```text
                 n9 (+)
                /      \
           n6 (+)       n8 (*)
           /    \       /     \
          |    n5 (*)  |      n7 d
          |    /   \   |
          |   /     \  |
          n1 a      n4 (-)
                    /    \
                 n2 b    n3 c
```

*Figure 6.1a: The DAG of `a + a * (b - c) + (b - c) * d`. n1 and n4 each have two parents.*

Count both, writing the items down before counting (habit 2 of this book). Syntax tree: leaves a, a, b, c, b, c, d (7) plus operators +, +, *, −, *, − (6) = **13**. DAG: leaves a, b, c, d (4) plus operators n4, n5, n6, n8, n9 (5) = **9 nodes**. Each of the 5 operators has two edges going down, so the DAG has **10 edges**.

### Change one thing

Write `(c - b) * d` instead of `(b - c) * d` and walk again. Everything up to step 9 is the same. Step 10 now asks for `(−, n3, n2)`: the children are the other way round, the signature is different, and a new node is made. The DAG has 10 nodes. That is right: c − b is a different value from b − c.

Now try `a + b + (b + a)`. The two sums have signatures `(+, n1, n2)` and `(+, n2, n1)`, so plain value numbering makes two nodes, although the values are equal. A compiler may also try the swapped order for an operator the language declares commutative (Dragon Book 8.5.4 discusses this), but the plain algorithm, and the usual exam answer, does not. If a question wants `a + b` and `b + a` merged, it will say so.

> **GATE radar.** "Find the number of nodes and edges in the DAG" is a standard numerical. Example: `((x + y) − ((x + y) * (x − y))) + ((x + y) * (x − y))`. Leaves x, y (2). Operators: x + y, x − y, (x + y) * (x − y), the − above it, the + at the top (5). **7 nodes.** Five binary operators, two edges each: **10 edges**. The syntax tree of the same expression has 19 nodes.

### Where it goes wrong

- **Sharing across an assignment.** In `p = b - c; b = 7; q = b - c;` the two `b - c` look the same and are not: the second uses the new b. Inside one expression nothing changes value, so the plain algorithm is safe; across statements the compiler must notice the assignment to b and stop matching old nodes that read b. §8.2 does exactly this for basic blocks. The symptom of getting it wrong is the worst kind: code that is faster and gives the wrong answer.
- **Counting distinct operators.** `a * b + c * d` has two `*` nodes. Same operator, different children: different nodes.
- **Forgetting that leaves are nodes.** The exam counts leaves; in the radar example they are 2 of the 7.
- **Merging `b - c` with `c - b`.** Order of children is part of the signature.

**Check yourself**

<!-- q: idea=expression-dag type=apply wrong="identical operators merge" -->
1. How many nodes in the DAG for `(a + b) * (a + b) + c`?

<details>
<summary>Answer</summary>

Leaves a, b, c (3); `a + b` once (1); `*` of that node with itself (1); `+` with c (1). **6 nodes.** The `*` node has both its edges pointing to the same `+` node. The syntax tree would have 9.

</details>

<!-- q: idea=expression-dag type=apply wrong="edges equal nodes minus one" -->
2. For `a + a * (b - c) + (c - b) * d`, give the number of nodes and edges in the DAG, and say which node of the original example is no longer shared.

<details>
<summary>Answer</summary>

Leaves a, b, c, d (4). Operators: b − c, a * (b − c), the inner +, c − b, (c − b) * d, the top + (6). **10 nodes**, and 6 × 2 = **12 edges**. The node for `b - c` (n4) now has one parent instead of two, because `c - b` has a different signature. A DAG is not a tree, so "edges = nodes − 1" does not hold: 10 nodes, 12 edges.

</details>

<!-- q: idea=syntax-tree type=apply -->
3. Using the attribute rules above, how many times is `new` called while building the syntax tree of `(a + b) * c`, and what happens at the reduction F → ( E )?

<details>
<summary>Answer</summary>

Leaves a, b, c (3 calls), the `+` node (1), the `*` node (1): **5 calls**. At F → ( E ) nothing is created: F.node = E.node copies the pointer to the `+` node. The brackets leave no trace in the tree; the `+` node sitting below the `*` node is what remembers them.

</details>

## 6.2 Three-address code

### From a picture to a to-do list

A tree is a fine thing to analyse, but a processor does not read trees. It runs one simple instruction, then the next, each taking a couple of values from somewhere and putting one result somewhere. Before code generation, the compiler therefore flattens the tree into a list that already looks like that, while still belonging to no particular machine.

<!-- teaches: three-address-code = three-address code, temporary -->
**Three-address code** (TAC) is such a list. Each instruction has **at most one operator on the right side**, so it names at most three addresses: two operands and one result. Every inner node of the tree becomes one instruction, and the value it computes gets a made-up name, a **temporary** t1, t2, ... (Dragon Book 6.2). An "address" here is one of three things: a name from the source (`rate`), a constant (`60`), or a temporary.

Picture a recipe card written for a very literal kitchen helper. "Make the sauce from the reduced stock and the roasted onions" is one line for a chef, but the helper needs: step 1, reduce the stock into bowl 1; step 2, roast the onions into bowl 2; step 3, mix bowl 1 and bowl 2 into bowl 3. Each step does one thing and says exactly which bowls it uses. The picture breaks in one useful place: in three-address code there is no limit on bowls. The intermediate code generator asks for a new temporary whenever it likes; the real machine has a handful of registers (R0, R1, R2, ... in this book), and fitting the temporaries into them is chapter 8's problem.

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

Nine shapes cover everything the source can say. Expressions use the first three. Loops and `if` use the jumps, and arrays use the indexed copies; both get their own sections later in this chapter.

### The translation rules, and our line walked through them

The translation is again a syntax-directed definition with synthesized attributes (§5.1), now two per expression (Dragon Book Fig. 6.19):

- `E.addr`: the address that will hold E's value: a name, a constant, or a temporary.
- `E.code`: the list of instructions that compute it.

| Production | Semantic rules |
|---|---|
| S → **id** = E | S.code = E.code ‖ gen(**id** '=' E.addr) |
| E → E₁ + E₂ | E.addr = new Temp(); E.code = E₁.code ‖ E₂.code ‖ gen(E.addr '=' E₁.addr '+' E₂.addr) |
| E → E₁ * E₂ | the same with '*' |
| E → **id** | E.addr = **id**; E.code = (empty) |
| E → **num** | E.addr = **num**; E.code = (empty) |

`‖` means "join the lists", `gen` makes one instruction, and `new Temp()` hands out the next unused temporary name. A leaf creates no code at all: its address is simply its own name. Only an operator creates an instruction, and it does so after both children are finished, so the order of the instructions is a **post-order** walk of the tree: children first, then the parent.

Walk it on `position = initial + rate * 60`, using the tree of §6.1 with the conversion node. Each row is one node, in the order its rule runs:

| Node visited | Its addr | Instruction it adds | Code so far (number of lines) |
|---|---|---|---|
| leaf `initial` | initial | none | 0 |
| leaf `rate` | rate | none | 0 |
| leaf `60` | 60 | none | 0 |
| `inttofloat` | t1 | `t1 = inttofloat(60)` | 1 |
| `*` | t2 | `t2 = rate * t1` | 2 |
| `+` | t3 | `t3 = initial + t2` | 3 |
| `=` | | `position = t3` | 4 |

```text
t1 = inttofloat(60)
t2 = rate * t1
t3 = initial + t2
position = t3
```

That is the code desk 4 produced in chapter 1, where `id1`, `id2` and `id3` were symbol-table names for `position`, `initial` and `rate`. Notice the last line. The `=` rule did not make a temporary; it copied E.addr into `position`. The copy `position = t3` is wasted work that the optimizer of chapter 9 removes, and you saw the result of that in chapter 1: two instructions instead of four.

A real compiler does not keep long `code` strings in attributes and glue them together; that would copy the same instructions again and again. It writes each instruction to the output the moment it is made (Dragon Book 6.4.2 calls this incremental translation). The order is the same post-order, so the result is the same list.

### Change one thing: from a tree, or from a DAG

Take `a + a * (b - c) + (b - c) * d` again. Walk the syntax tree in post-order and every operator node gives one line:

```text
t1 = b - c
t2 = a * t1
t3 = a + t2
t4 = b - c
t5 = t4 * d
t6 = t3 + t5
```

Walk the DAG instead, where `b - c` is one node with two parents. The first parent to be walked generates its instruction; the second finds the node already has an address (t1) and uses it:

```text
t1 = b - c
t2 = a * t1
t3 = a + t2
t4 = t1 * d
t5 = t3 + t4
```

One instruction fewer: the common subexpression is computed once. That is why the DAG of §6.1 was worth building.

### A loop

`do i = i + 1; while (a[i] < v);` where `a` is an array of 8-byte elements (Dragon Book Example 6.5):

```text
L:  t1 = i + 1
    i = t1
    t2 = i * 8
    t3 = a[t2]
    if t3 < v goto L
```

The index is turned into a byte offset (`i * 8`) before the indexed copy, because `a[t2]` in three-address code means "the address of a plus t2 bytes". Control flow becomes a label and a conditional jump back to it.

### Counting temporaries (a GATE favourite)

"What is the minimum number of temporaries needed?" does not mean "how many t's appear". It means: reuse a temporary's name as soon as the value in it will never be read again. So the answer is the largest number of temporaries whose values are waiting to be used at the same moment.

Walk the DAG code above, writing after each line which temporaries still hold a value some later line will read:

| Line | Waiting after this line | Count |
|---|---|---|
| `t1 = b - c` | t1 | 1 |
| `t2 = a * t1` | t1 (needed again by line 4), t2 | 2 |
| `t3 = a + t2` | t1, t3 (t2 is now dead) | 2 |
| `t4 = t1 * d` | t3, t4 (t1 is now dead) | 2 |
| `t5 = t3 + t4` | none | 0 |

The largest count is 2, so two names are enough:

```text
t1 = b - c
t2 = a * t1
t2 = a + t2       (t2 reused: its old value is read on this line, then replaced)
t1 = t1 * d       (t1 reused)
t1 = t2 + t1
```

**2 temporaries.** Fewer is impossible: just after line 2, two values are both waiting. Names of source variables (a, b, c, d) are not temporaries and are never counted.

Now walk our running line the same way. After `t1 = inttofloat(60)`, only t1 waits. The next line reads t1 and makes t2; t1 is dead at once. Every line kills the temporary it reads and makes one new one, so the count never goes above **1**: the whole line can be done with a single temporary. A chain like this needs one; a tree with two big branches needs more, because one branch's result has to wait while the other branch is computed.

That waiting is why the **order** matters. Take `a * b + (c * d + e * f)`:

```text
left branch first            right branch first
t1 = a * b                   t1 = c * d
t2 = c * d                   t2 = e * f
t3 = e * f                   t3 = t1 + t2
t4 = t2 + t3                 t4 = a * b
t5 = t1 + t4                 t5 = t4 + t3
```

On the left, `a * b` is made first and then sits waiting while the whole right branch runs: after line 3, t1, t2 and t3 all wait, so **3** temporaries. On the right, the bigger branch goes first and is reduced to one value before `a * b` is made: at most **2** wait. Same expression, same answer, one register saved. §8.4 turns this into a rule (do the branch that needs more first) and a number for each node.

> **GATE trap.** A question that gives you the code and asks for the minimum temporaries usually means "keep this order, reuse names". A question that gives you only the expression lets you choose the order. Read which one it is.

### Why this design, and what it costs

One operator per instruction is the point: almost every machine instruction does one operation, so each TAC line maps to one or two machine instructions, whatever the machine. And because every in-between value has a name, the optimizer can talk about it: "t1 is computed twice", "t3 is never used", "this line can move out of the loop". In a tree, those values have no names, only positions.

The cost is size. TAC uses more instructions and more names than the final code needs: the copy into `position`, the extra temporaries, an instruction for every operator even when the machine could do two at once. That is accepted on purpose, because the later desks (chapters 8 and 9) are built to remove exactly that waste.

### Where it goes wrong

- **Two operators in one instruction.** `t1 = a + b * c` is not TAC. Split it: `t1 = b * c`, `t2 = a + t1`.
- **Forgetting the byte offset.** `a[i]` with 4-byte ints is `t = i * 4; x = a[t]`, not `x = a[i]`.
- **Counting temporaries by counting t's.** The DAG code above uses five names and needs two.
- **Losing the conversion.** Writing `t1 = rate * 60` for our line drops the `inttofloat` that the type checker asked for; the multiplication would then mix an integer and a float.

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
t4 = t2 - t3
x = t4
```
5 instructions: sharing saves exactly one, the second `a + b`. (Folding the final copy into the subtraction, `x = t2 - t3`, would save one more, but that is the optimizer's job, not the translation rules'.)

</details>

<!-- q: idea=three-address-code type=apply wrong="number of temporaries equals number of instructions" -->
2. For `x = a * b + c * d - e * f`, written in the order the post-order walk gives, how many temporaries does the plain translation use, and what is the minimum if you keep that order?

<details>
<summary>Answer</summary>

The walk gives `t1 = a * b`, `t2 = c * d`, `t3 = t1 + t2`, `t4 = e * f`, `t5 = t3 - t4`, `x = t5`: **5** temporaries named. Waiting after each line: {t1}, {t1, t2}, {t3}, {t3, t4}, {t5}, {}. The largest set has 2, so the minimum is **2**.

</details>

<!-- q: idea=three-address-code type=fix -->
3. Find the fault: a student translates `y = a[i] * 2` with 4-byte ints as `t1 = a[i]`, `y = t1 * 2`.

<details>
<summary>Answer</summary>

`a[i]` in TAC means "i bytes after a", so this reads the wrong element (for i = 3 it reads from byte 3, in the middle of element 0). The index must be scaled first: `t1 = i * 4`, `t2 = a[t1]`, `y = t2 * 2`.

</details>

## 6.3 Quadruples, triples and indirect triples

Three-address code is an idea; it must be stored in a data structure. Three standard layouts exist, and the exam asks you to draw them (Dragon Book 6.2.2 and 6.2.3). Use `a = b * -c + b * -c` (written `minus` for unary minus):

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

An optimizer **moves** instructions (out of loops, §9.2). Try a small move: compute the second product `b * -c` before the first, so the order of work becomes rows 2, 3, 0, 1, 4, 5.

- **Quadruples:** cut rows 2 and 3 and paste them on top. Row 4 still says `+ t2 t4`; the names did not move with the rows, so nothing else changes.
- **Triples:** the moved rows get new numbers. Old (2) is now (0), old (3) is now (1), old (0) is now (2), old (1) is now (3). Every reference must be rewritten: the new (1) is `* b (0)`, the new (3) is `* b (2)`, and row 4 becomes `+ (3) (1)`. Miss one and the code silently uses the wrong value.
- **Indirect triples:** leave the triples alone and rewrite only the list: 35 → (2), 36 → (3), 37 → (0), 38 → (1), 39 → (4), 40 → (5). Every `(n)` still names the same computation, because a triple never moves.

That is the whole reason for the third layout: triples are compact, and the extra list buys back the freedom to reorder. Triples and indirect triples also save space (no result field, and temporaries need no symbol-table entries).

| | Space | Reordering instructions | Temporaries in symbol table |
|---|---|---|---|
| Quadruples | most | easy | yes |
| Triples | least | hard (references change) | no |
| Indirect triples | between | easy (reorder the list) | no |

**Check yourself**

<!-- q: idea=triple type=apply wrong="triples have a result field" -->
1. Write triples for `x = a[i] + b` where `i` is already a byte offset (so the TAC is `t1 = a[i]; t2 = t1 + b; x = t2`).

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

In ordinary three-address code a name like `p` can be assigned many times, so when a line reads `p`, the optimizer must first work out *which* assignment it is reading. Static single assignment removes the question.

<!-- teaches: ssa = static single-assignment form, phi function -->
In **static single-assignment form** (SSA), every variable is assigned **exactly once** in the program text. Each assignment to p creates a new version p1, p2, ...; each use refers to the version that reaches it (Dragon Book 6.2.4). "Which definition is this use?" now has one answer, written in the name itself.

### Renaming, one line at a time

Keep a counter per variable, all starting at 0. Go down the code. On each line, first rename the uses on the right side to the current version of each variable (a variable never assigned so far keeps its plain name: it is an input). Then bump the counter of the variable on the left and give it the new version.

```text
ordinary TAC          SSA
p = a + b             p1 = a + b
q = p - c             q1 = p1 - c
p = q * d             p2 = q1 * d
p = e - p             p3 = e - p2
q = p + q             q2 = p3 + q1
```

Look at line 4: the right side is renamed first, so `p` there is p2, and only then does the left side become p3. Do it the other way round and you get `p3 = e - p3`, a value defined in terms of itself. In line 5, `q` on the right is q1, from line 2: two lines later and still the current q.

### When two paths meet

When two paths join, a use may get different versions depending on the path taken. SSA adds a **φ-function** (phi) at the join that picks the version from the path actually taken:

```text
if (flag) x = -1; else x = 1;      if (flag) x1 = -1; else x2 = 1;
y = x * a;                         x3 = φ(x1, x2)
                                   y = x3 * a
```

φ is not a real instruction; the back end turns it into copies on each incoming path.

> **GATE radar.** "How many variables (versions) does the SSA form have?" Count every left side (each is a new version) plus the variables that are only read and never assigned. In the 5-line example: p1, q1, p2, p3, q2 (5 versions) plus a, b, c, d, e (5 inputs) = **10**. If the question asks only for the versions created, the answer is 5: read which is wanted.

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

<!-- q: idea=ssa type=apply wrong="an assigned variable stops being an input" -->
2. Convert to SSA and count all variables (versions and inputs): `a = b + c; b = a - d; c = b + c; d = a - d`.

<details>
<summary>Answer</summary>

```text
a1 = b + c
b1 = a1 - d
c1 = b1 + c
d1 = a1 - d
```

Versions a1, b1, c1, d1 (4). Inputs b, c, d (3): each is read before it is first assigned, so its value on entry is a name of its own. Line 3 reads the input c and line 4 the input d, even though c1 and d1 come later. Total **7**.

</details>

## 6.5 Translating array references

Memory is one long row of bytes; it has no rows and columns. So `a[i][j]` must become a single byte offset from the start of the array, and the intermediate code has to compute it with ordinary multiplications and additions.

<!-- teaches: array-addressing = row-major order, column-major order, array address formula -->
Take `int a[2][3]`, 4 bytes per element. Stored **row-major** (row after row, as C does), memory holds a[0][0], a[0][1], a[0][2], then a[1][0], a[1][1], a[1][2]. To reach a[1][2], skip all of row 0 (3 elements), then 2 more elements of row 1: 5 elements, 20 bytes. In general, with n₂ columns, element width w, and indexes starting at 0:

```text
address(a[i][j]) = base + (i × n₂ + j) × w
```

Read it as: skip i whole rows of n₂ elements, then j more elements, each w bytes. If the lower bounds are low₁ and low₂ instead of 0, use (i − low₁) and (j − low₂). In **column-major** order (Fortran), memory holds column after column, so swap the roles: `base + (j × n₁ + i) × w`, where n₁ is the number of rows.

TAC for `x = a[i][j]` with `int a[2][3]` and w = 4: a row is 3 × 4 = 12 bytes (in the style of Dragon Book 6.4.3):

```text
t1 = i * 12
t2 = j * 4
t3 = t1 + t2
t4 = a[t3]
x = t4
```

The compiler knows 12 and 4 at compile time, from the declaration in the symbol table, so they appear as constants. Only i and j are run-time values.

> **GATE radar.** `float A[10][20]`, 4 bytes each, row-major, base 1000, indexes from 0. Address of A[5][7] = 1000 + (5 × 20 + 7) × 4 = 1000 + 107 × 4 = **1428**. Column-major: 1000 + (7 × 10 + 5) × 4 = 1000 + 75 × 4 = **1300**. In row-major you multiply the row index by the number of **columns**; in column-major you multiply the column index by the number of **rows**.

The usual slip is to multiply by the wrong dimension. Do it on purpose with the question below: `B[1..5][1..8]` row-major, but skipping "rows" of 5 elements gives 500 + (2 × 5 + 3) × 2 = 526 instead of 538. The symptom in a real compiler would be two different elements sharing addresses and others never reached; in an exam it is simply one of the four options, placed there for you.

**Check yourself**

<!-- q: idea=array-addressing type=apply wrong="multiply by the number of rows" -->
1. `int B[1..5][1..8]` (lower bounds 1), 2 bytes per element, row-major, base 500. Address of B[3][4]?

<details>
<summary>Answer</summary>

Rows have 8 elements. Offset = ((3 − 1) × 8 + (4 − 1)) × 2 = (16 + 3) × 2 = 38. Address = **538**. Multiplying by 5 (the number of rows) is the usual mistake: in row-major you skip whole *rows*, each as long as the number of *columns*.

</details>

<!-- q: idea=array-addressing type=apply -->
2. The same `B[1..5][1..8]`, but stored column-major. Address of B[3][4]?

<details>
<summary>Answer</summary>

Columns have 5 elements. Offset = ((4 − 1) × 5 + (3 − 1)) × 2 = (15 + 2) × 2 = 34. Address = **534**.

</details>

## 6.6 Boolean expressions, jumps and backpatching

### Why `&&` cannot be computed like `+`

<!-- teaches: short-circuit = short-circuit evaluation, jumping code -->
In C, `p != NULL && p->val > 0` must not touch `p->val` when p is NULL: reading through a null pointer crashes the program. So `&&` and `||` are not computed like `+`, where both sides are always evaluated. They become **jumps**. This is **short-circuit evaluation** (jumping code): `B₁ || B₂` jumps to "true" as soon as B₁ is true, without evaluating B₂; `B₁ && B₂` jumps to "false" as soon as B₁ is false (Dragon Book 6.6.2). The value true or false is never stored anywhere; it is *where you are* in the code.

`if (x < 100 || x > 200 && x != y) x = 0;` (`&&` binds tighter than `||`):

```text
    if x < 100 goto L2
    ifFalse x > 200 goto L1
    ifFalse x != y goto L1
L2: x = 0
L1:
```

If `x < 100`, jump straight to the assignment. Otherwise both `x > 200` and `x != y` must hold; if either fails, skip to L1. When x is 50, only the first test ever runs.

### The blank-jump problem

A person writing this by hand invents the labels L1 and L2 and fills them in at the end. A compiler working in one pass, emitting each instruction as the parser reduces, has a harder time. When it reaches `x < 100` it must write the jump for "true" *now*, but the code for `x = 0` has not been generated yet, so it does not know that instruction's number. The target lies in the future.

Think of the translation office again. The clerk at desk 4 writes "if x < 100, turn to page ___" and cannot know the page number, because those pages have not been typed. So the clerk leaves the blank and writes the line's number on a sticky note marked "true exits". Later, when the right page exists, the clerk takes the sticky note and fills every blank on it at once. The picture breaks in one detail: the clerk keeps not one sticky note but two for every condition (true exits and false exits), and constantly sticks notes together as small conditions combine into bigger ones.

### Backpatching: lists of blanks

<!-- teaches: backpatching = backpatching, truelist, falselist -->
**Backpatching** is exactly that (Dragon Book 6.7). A jump is emitted with its target left blank (written `_`), its instruction number is put on a list, and later every blank on a list is filled with the same target at once.

Each boolean expression B gets two synthesized attributes:

- **B.truelist**: instructions whose blank must become "where to go if B is true".
- **B.falselist**: likewise for false.

Three helper functions: `makelist(i)` creates a list holding instruction i; `merge(p, q)` joins two lists; `backpatch(p, i)` fills target i into every instruction on list p. The counter `nextinstr` is the number the next emitted instruction will get.

There is one more thing to remember. For `B₁ || B₂`, the false exits of B₁ must go to "the first instruction of B₂". That number is known at exactly one moment: after B₁'s code is out and before B₂'s begins, in the *middle* of the production. That is an action in the middle of a body, and as you saw in §5.4, a bottom-up parser runs such an action through a marker nonterminal `M → ε { M.instr = nextinstr }`. When the parser reduces M, it notes where B₂ will start. Here is the syntax-directed translation scheme (SDT, §5.4), every other action at the end of its body (Dragon Book Fig. 6.43):

```text
B → B₁ || M B₂   { backpatch(B₁.falselist, M.instr);
                   B.truelist = merge(B₁.truelist, B₂.truelist);
                   B.falselist = B₂.falselist; }
B → B₁ && M B₂   { backpatch(B₁.truelist, M.instr);
                   B.truelist = B₂.truelist;
                   B.falselist = merge(B₁.falselist, B₂.falselist); }
B → ! B₁         { B.truelist = B₁.falselist; B.falselist = B₁.truelist; }
B → ( B₁ )       { B.truelist = B₁.truelist; B.falselist = B₁.falselist; }
B → E₁ relop E₂  { B.truelist = makelist(nextinstr);
                   B.falselist = makelist(nextinstr + 1);
                   emit('if' E₁ relop E₂ 'goto _'); emit('goto _'); }
M → ε            { M.instr = nextinstr; }
```

Read the `||` rule in plain words: if B₁ is false, go and try B₂ (so B₁'s false exits are patched to where B₂ starts); B is true if either is true; B is false only if B₂ is false. The `&&` rule is its mirror: if B₁ is true, go and try B₂; B is false if either is false. And `!` emits nothing at all: it just swaps the two sticky notes.

### Watch it run: `x < 100 || x > 200 && x != y`, starting at 100

The parser reduces the three comparisons first, left to right, each emitting two instructions:

```text
100: if x < 100 goto _       x<100:  truelist {100}  falselist {101}
101: goto _
102: if x > 200 goto _       x>200:  truelist {102}  falselist {103}
103: goto _
104: if x != y goto _        x!=y:   truelist {104}  falselist {105}
105: goto _
```

Two markers were reduced along the way: one just before `x > 200` was emitted (so its M.instr is 102) and one just before `x != y` (M.instr = 104). Then the two combining reductions run, inner one first because `&&` binds tighter:

| Reduction | Before: lists of the parts | Action | After: lists of the result |
|---|---|---|---|
| B → B₁ && M B₂, M.instr = 104 | B₁ (x>200): T {102}, F {103}; B₂ (x!=y): T {104}, F {105} | backpatch({102}, 104) | T {104}, F {103, 105} |
| B → B₁ \|\| M B₂, M.instr = 102 | B₁ (x<100): T {100}, F {101}; B₂ (the &&): T {104}, F {103, 105} | backpatch({101}, 102) | T {100, 104}, F {103, 105} |

```text
100: if x < 100 goto _
101: goto 102
102: if x > 200 goto 104
103: goto _
104: if x != y goto _
105: goto _
```

Read the lists in words. The whole condition is true if we leave through 100 (x < 100 held) or 104 (x != y held, which is only reached after x > 200 held). It is false if we leave through 103 (x > 200 failed) or 105 (x != y failed). The four blanks left are not a mistake: the condition alone cannot know where "true" and "false" lead. The enclosing statement fills them (Dragon Book Example 6.24 and Fig. 6.44 annotate the same tree).

### Finishing the job: the `if` statement

The statement `if ( B ) S₁` has its own marker before S₁ (Dragon Book 6.7.3):

```text
S → if ( B ) M S₁   { backpatch(B.truelist, M.instr);
                      S.nextlist = merge(B.falselist, S₁.nextlist); }
```

M records where S₁'s code begins, so the true exits go there. The false exits go to whatever follows the whole statement, which is not known yet either, so they move onto the statement's own list of blanks, `S.nextlist`, to be patched by the statement after it. Say the next statement starts at 107. With `x = 0` as S₁ at instruction 106:

```text
100: if x < 100 goto 106
101: goto 102
102: if x > 200 goto 104
103: goto 107
104: if x != y goto 106
105: goto 107
106: x = 0
107:
```

Now run it on four inputs, following the jumps (y = 7 except in the last row):

| x, y | Instructions visited | x afterwards | Right? |
|---|---|---|---|
| 50, 7 | 100, 106 | 0 | yes: x < 100 |
| 150, 7 | 100, 101, 102, 103 | 150 | yes: neither part holds |
| 250, 7 | 100, 101, 102, 104, 106 | 0 | yes: x > 200 and x != y |
| 250, 250 | 100, 101, 102, 104, 105 | 250 | yes: x == y |

For x = 50 two instructions run, and `x > 200` is never evaluated: that is short-circuiting, delivered by jumps.

### Change one thing: swap the operators

Make it `x < 100 && x > 200 || x != y`, starting at 100. Now `&&` groups the *first* two comparisons, so the reductions come in a different order and patch different blanks:

| Reduction | Action | After |
|---|---|---|
| B → B₁ && M B₂ (x<100, x>200), M.instr = 102 | backpatch({100}, 102) | T {102}, F {101, 103} |
| B → B₁ \|\| M B₂ (that, x!=y), M.instr = 104 | backpatch({101, 103}, 104) | T {102, 104}, F {105} |

```text
100: if x < 100 goto 102
101: goto 104
102: if x > 200 goto _
103: goto 104
104: if x != y goto _
105: goto _
```

Both false exits of the `&&` part (101 and 103) now lead to `x != y`, because when `x < 100 && x > 200` fails, the `||` still gives `x != y` a chance. Only one false exit is left for the whole condition: 105.

### Make the mistake happen

The usual slip is to patch B₁'s **true**list in an `||` (copying the `&&` rule). Do it in the `||` action of the first example, and merge B₁'s falselist into the result's truelist to match. The code that comes out:

```text
100: if x < 100 goto 102
101: goto 106
102: if x > 200 goto 104
103: goto 107
104: if x != y goto 106
105: goto 107
106: x = 0
107:
```

It looks just as tidy, and every blank is filled. Run it:

| x, y | Instructions visited | x afterwards | Should be |
|---|---|---|---|
| 50, 7 | 100, 102, 103 | 50 | 0 |
| 150, 7 | 100, 101, 106 | 0 | 150 |
| 250, 250 | 100, 101, 106 | 0 | 250 |

The meaning of `x < 100` has been turned inside out: when it is true the code goes on to test `x > 200`, and when it is false the code declares the whole condition true. That is the symptom to look for when you check your own answer: trace one input where the first comparison is true and one where it is false, and see whether each reaches the place it should.

### Why build it this way, and what it costs

There is another way to produce jumping code: give each condition two *inherited* attributes, `B.true` and `B.false`, holding labels decided by the parent before the child's code is made (Dragon Book 6.6.4). That works well in a top-down translator, but it needs inherited attributes (an L-attributed definition, §5.3) and symbolic labels that a later pass turns into instruction numbers. Backpatching needs only synthesized attributes, so it fits a bottom-up parser, and it produces real instruction numbers in the same single pass.

The cost: every instruction with a blank must stay in memory, where it can still be changed, until its list is patched. And the code is not the shortest possible: `101: goto 102` jumps to the very next instruction. A later clean-up (§8.6) deletes such jumps.

> **GATE radar.** Questions give a boolean expression and a starting number and ask for the truelist, the falselist, or the target of a particular instruction after backpatching. Number every comparison's two instructions first, then do the reductions innermost first, writing each list down before you merge it.

### Where it goes wrong

- **Patching B₁'s truelist in an `||`.** For `||`, B₁ false is what sends you to B₂. The code still looks complete; only a trace shows the error.
- **Doing the reductions left to right regardless of precedence.** In `x < 100 || x > 200 && x != y` the `&&` is reduced first. The order of reductions is the order of patches.
- **Evaluating both sides of `&&` "to be safe".** That breaks C's meaning (`p && p->val`).
- **Expecting no blanks at the end of a condition.** A condition's own lists are always left open; only the enclosing statement can fill them.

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

<!-- q: idea=backpatching type=apply wrong="not emits an instruction" -->
2. Translate `if (p < q && !(r > s)) z = 1;` starting at 50, with the statement after it starting at 55. Give the final code.

<details>
<summary>Answer</summary>

`p < q` gives 50 and 51 (T {50}, F {51}); `r > s` gives 52 and 53 (T {52}, F {53}). The `!` swaps: T {53}, F {52}. The `&&` backpatches {50} to 52 and gives T {53}, F {51, 52}. The `if` patches the truelist to 54 (the start of `z = 1`) and the falselist to 55:

```text
50: if p < q goto 52
51: goto 55
52: if r > s goto 55
53: goto 54
54: z = 1
55:
```

The `!` emitted nothing: `r > s` being true now leads to the false exit, 55.

</details>

<!-- q: idea=backpatching type=fix wrong="any complete-looking code is correct" -->
3. A classmate's code for `if (a < b || c < d) k = 0;` from 10 is: `10: if a < b goto 12`, `11: goto 14`, `12: if c < d goto 14`, `13: goto 15`, `14: k = 0`, `15:`. Find the fault by tracing a = 1, b = 2, and say which list was patched wrongly.

<details>
<summary>Answer</summary>

With a = 1, b = 2, `a < b` is true, so the whole condition is true and k should become 0. The code jumps from 10 to 12 and tests `c < d`; if c ≥ d it goes to 13 and then 15, skipping `k = 0`. The `||` rule patched B₁'s truelist {10} to 12 instead of its falselist {11}. Correct code: `10: if a < b goto 14`, `11: goto 12`, `12: if c < d goto 14`, `13: goto 15`, `14: k = 0`, `15:`.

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

<!-- q: idea=three-address-code type=apply look="the GCC manual, Developer Options (man gcc)" -->
**Task 4 (find it yourself).** GCC turns C into its own three-address form, called GIMPLE, before it optimizes. Find in GCC's manual (`man gcc`, the section on developer options) the option that writes the GIMPLE of each function to a file. Use it on `float f(float initial, float rate) { float position; position = initial + rate * 60; return position; }` and compare the result with the four lines of §6.2. What is different, and why?

<details>
<summary>Answer</summary>

The option is `-fdump-tree-gimple`: `gcc -c -fdump-tree-gimple p.c`. It writes a file next to the source; with GCC 13.3 it was called `p.c.006t.gimple` (the number differs between versions). Its body:

```text
  _1 = rate * 6.0e+1;
  position = initial + _1;
  D.2744 = position;
  return D.2744;
```

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch06: gcc 13.3.0 -c -fdump-tree-gimple p.c gives p.c.006t.gimple with these four lines; -fdump-tree-original shows 6.0e+1 already in the front end's tree. Temporary names and file number differ between GCC versions" h=ffe57f6a -->

The shape is the same three-address code: one operator per line, a temporary (`_1`, GCC's name for t1) for the inner product. Two differences: there is no `inttofloat(60)` line, because GCC's C front end had already converted the constant to `6.0e+1` before building GIMPLE (the job desk 5 did in chapter 1), and the `return` adds a copy into a temporary of its own.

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
