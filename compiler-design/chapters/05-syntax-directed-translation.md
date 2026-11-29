# Chapter 5: Syntax-directed translation

<!-- contents -->
- [5.1 Attributes: a backpack for every grammar symbol](#51-attributes-a-backpack-for-every-grammar-symbol)
- [5.2 Annotated parse trees and dependency graphs](#52-annotated-parse-trees-and-dependency-graphs)
- [5.3 S-attributed and L-attributed definitions](#53-s-attributed-and-l-attributed-definitions)
- [5.4 Translation schemes: actions inside productions](#54-translation-schemes-actions-inside-productions)
- [5.5 Type checking and type expressions](#55-type-checking-and-type-expressions)
- [5.6 Practice: run the translator by hand](#56-practice-run-the-translator-by-hand)
- [5.7 Question bank](#57-question-bank)
<!-- /contents -->

## 5.1 Attributes: a backpack for every grammar symbol

### The parser said yes. Now what?

At the end of chapter 4 the parser accepted `initial + rate * 60`. It shifted, it reduced, it said "accept". That is all it said. It did not notice that `rate` is a float and `60` an integer, so that desk 3 of chapter 1 has to insert an `inttofloat`. It did not compute anything, check anything or write any code. A yes/no answer is not a translation.

The information desk 3 needs is scattered. The fact that `rate` is a float was written many tokens earlier, in a declaration like `float position, initial, rate;`. The fact that `60` is an integer comes from the lexer. Somebody has to carry the first fact from the declaration into the symbol table, and then carry types up through the expression until the `*` can see both of them. **Syntax-directed translation** is the trick of hanging that work on the grammar itself, one small rule per production, so that it happens as the parse happens (Dragon Book 5.1). The parser already visits every production once; the rules ride along.

### Every symbol carries a backpack

<!-- teaches: sdd = syntax-directed definition, attribute, semantic rule -->
Give every grammar symbol a backpack of named values called **attributes**: `E.val` (the value of an expression), `T.type` (a type), `S.code` (some generated code). Every *node* of the parse tree gets its own backpack: two E nodes in one tree have two different `E.val`s. Then attach to each production a **semantic rule** saying how to fill the backpacks of the symbols in that production. A grammar plus these rules is a **syntax-directed definition** (SDD).

Every semantic rule has the same shape (Dragon Book 5.1.1):

```text
b = f(c₁, c₂, ..., c_k)
```

`f` is a function, and the rule fills one backpack slot `b` from the slots `c₁` to `c_k` of symbols in the *same* production. There are only two legal places for `b`. Either `b` belongs to the head and the `c`s belong to the body (and perhaps the head itself), or `b` belongs to one symbol of the body and the `c`s belong to the head or to other symbols of the body. Those two cases are the two kinds of attribute you meet below. One attribute at one tree node, such as the `val` of the second E node of one particular tree, is called an **attribute instance**. A rule is written once per production, but it runs once for every node where that production was used, each time on that node's own instances.

The backpack picture holds as long as you remember who packs it. A backpack is never filled by its owner's whim; it is filled by the rule of one particular production, using what is in the neighbouring backpacks of that same production. Where the picture breaks: some backpacks are filled from below (by the children) and some from above or beside (by the parent and siblings). Which is which is the main idea of this section.

The simplest SDD is a desk calculator (Dragon Book Fig. 5.1). It uses the book's expression grammar with numbers instead of `id`, and a line-end token **n** that means "print the answer now". `digit.lexval` is the number the lexer supplied with the token:

| Production | Semantic rule |
|---|---|
| L → E **n** | print(E.val) |
| E → E₁ + T | E.val = E₁.val + T.val |
| E → T | E.val = T.val |
| T → T₁ * F | T.val = T₁.val × F.val |
| T → F | T.val = F.val |
| F → ( E ) | F.val = E.val |
| F → **digit** | F.val = **digit**.lexval |

The subscript in E₁ only tells the two E's in one production apart; it is the same nonterminal.

Watch one rule fire. Somewhere in the tree for `3 * 5 + 4`, the production `E → E₁ + T` was used. Before its rule runs, the backpack of the left child E₁ holds `val = 15` (the value of `3 * 5`), the `+` holds nothing useful, the right child T holds `val = 4`, and the parent E's backpack is empty. The rule `E.val = E₁.val + T.val` reads 15 and 4 and writes 19 into the parent's backpack. Nothing else changes. Every semantic rule is this small: it looks only at the symbols of its own production. §5.2 runs all the rules over a whole tree.

### Two directions of flow

<!-- teaches: synthesized-attribute = synthesized attribute -->
A **synthesized attribute** of a node is computed from its **children** (and itself). Information flows **up** the tree. Every `val` above is synthesized: a node's value comes from the values below it. Terminals have only synthesized attributes, supplied by the lexer: nothing in the grammar computes `digit.lexval`; it arrives with the token.

<!-- teaches: inherited-attribute = inherited attribute -->
An **inherited attribute** of a node is computed from its **parent and siblings**. Information flows **down** or **sideways**. You need it when a node's meaning depends on its context, on something written elsewhere. The classic is a C-style declaration, where the type is written once on the left and each identifier on the right must learn it:

| Production | Semantic rules |
|---|---|
| D → T L | L.inh = T.type |
| T → **int** | T.type = integer |
| T → **float** | T.type = float |
| L → L₁ , **id** | L₁.inh = L.inh; addType(**id**.entry, L.inh) |
| L → **id** | addType(**id**.entry, L.inh) |

`T.type` is synthesized (from the keyword below). `L.inh` is inherited: L gets it from its sibling T through the parent D, then passes it down to L₁. Each `addType` writes the type into the symbol table (§1.4). Calls like `addType` and `print` that do something rather than compute a value are **side effects**; think of them as computing a dummy attribute. An SDD with no side effects at all, only rules that compute values, is called an **attribute grammar**. Side effects are allowed in an SDD on one condition: they must not tie the order down more than the attributes already do. `print(E.val)` at the root runs last anyway, because it needs the root's value; `addType` runs once its type has arrived. Neither one adds a new "must come before" of its own.

### Walk it: `float position, initial, rate`

This is the declaration the running line needs, and the SDD above already has `T → float`. The list is left-recursive, so the parse tree leans left: the last identifier, `rate`, hangs highest, and the first, `position`, lowest. Figure 5.1a shows that tree with every backpack already filled; read it after the table below, which builds it one step at a time.

<!-- fsm: id=annot-decl
title: float position, initial, rate: where float travels
kind: tree
dir: TB
shape: box
ordering: out
hot: T L La Lb
node D: D
node T: (1) T.type = float\n↑ synthesized
node fl: float
node L: (2) L.inh = float\n→ inherited, from T\n(7) addType(rate)
node La: (3) L₁.inh = float\n↓ inherited, from L\n(6) addType(initial)
node c1: ,
node r: id(rate)
node Lb: (4) L₂.inh = float\n↓ inherited, from L₁\n(5) addType(position)
node c2: ,
node i: id(initial)
node p: id(position)
D -> T
D -> L
T -> fl
L -> La
L -> c1
L -> r
La -> Lb
La -> c2
La -> i
Lb -> p
-->

![Tree, top to bottom. T holds (1) T.type = float; ↑ synthesized. L holds (2) L.inh = float; → inherited, from T; (7) addType(rate). La holds (3) L₁.inh = float; ↓ inherited, from L; (6) addType(initial). Lb holds (4) L₂.inh = float; ↓ inherited, from L₁; (5) addType(position). D holds D. fl holds float. c1 holds ,. r holds id(rate). c2 holds ,. i holds id(initial). p holds id(position). D goes to T. D goes to L. T goes to fl. L goes to La. L goes to c1. L goes to r. La goes to Lb. La goes to c2. La goes to i. Lb goes to p. T L La Lb are highlighted.](fig/05-syntax-directed-translation/annot-decl.svg)

*Figure 5.1a: The backpacks after every rule has run; the numbers are the step numbers of the table below. float climbs one level (synthesized), crosses from T to L through D, then slides down the spine of L nodes (inherited). The addTypes fire on the way back up: position first, rate last.*

Before any rule runs, the symbol table already has three entries, put there by the lexer as in chapter 1: `position`, `initial` and `rate`, each with an empty type field. The tree's backpacks are empty too, except the three `id` leaves, whose `entry` attribute points at their symbol-table row.

Now the rules, in an order that respects who needs what:

| Step | Rule (production it belongs to) | Backpack filled | Value |
|---|---|---|---|
| 1 | T.type = float (`T → float`) | T.type | float |
| 2 | L.inh = T.type (`D → T L`) | L.inh | float |
| 3 | L₁.inh = L.inh (`L → L₁ , id`) | L₁.inh | float |
| 4 | L₂.inh = L₁.inh (`L₁ → L₂ , id`) | L₂.inh | float |
| 5 | addType(position, L₂.inh) (`L₂ → id`) | symbol table | position: float |
| 6 | addType(initial, L₁.inh) (`L₁ → L₂ , id`) | symbol table | initial: float |
| 7 | addType(rate, L.inh) (`L → L₁ , id`) | symbol table | rate: float |

Follow the word `float` through the table. It enters at the bottom left of the tree, climbs one step to T (synthesized), crosses to its sibling L through the parent D (inherited), and then slides down the spine of L nodes (inherited again), dropping off a copy at each identifier. After step 7 every row of the symbol table says float. Much later, when the expression `initial + rate * 60` is checked, a lookup of `rate` will find that float, and §5.5 uses it.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/deps.py: step order 1-7 respects all 6 arrows of the float position, initial, rate graph" h=5490b78d -->

### Change one thing: put the type at the end

Pascal writes the same declaration the other way round: `position, initial, rate : real`. A grammar for it puts the type last:

| Production | Semantic rules |
|---|---|
| D → **id** L | addType(**id**.entry, L.type) |
| L → , **id** L₁ | L.type = L₁.type; addType(**id**.entry, L₁.type) |
| L → : T | L.type = T.type |
| T → **real** | T.type = real |

Now every attribute is synthesized. The type sits at the bottom right of the tree; it climbs up the right-leaning spine of L nodes, and each level, on its way up, hands it to its own identifier. Same job, same symbol table at the end, no inherited attribute anywhere.

The lesson: whether you need inherited attributes is not a property of the job. It depends on where the information sits in the tree compared with where it is needed. When the information is to the left of (or above) its user, it has to travel down or sideways: inherited. When it is below, it travels up: synthesized.

### Make the mistake: classifying by where the attribute appears

Here is the slip students make most often. In `L → L₁ , id` the rule `L₁.inh = L.inh` has `L.inh` on the right-hand side, used, and `L₁.inh` on the left, defined. Someone reads "L₁ is in the body, on the right of the arrow, so its attribute is synthesized from... something", or thinks "`L.inh` is the head's attribute, so it must be synthesized". Both are wrong, and in an exam the wrong label costs the whole question.

The rule for deciding: look at the production whose rule *computes* the attribute, and where the owner sits in it.

- The owner is the **head** of that production, and the rule uses its children: **synthesized**. (`E.val = E₁.val + T.val`: E is the head.)
- The owner is in the **body** of that production, and the rule uses the head or the owner's siblings: **inherited**. (`L₁.inh = L.inh`: L₁ is in the body.)

`L.inh` is inherited too: its rule lives in `D → T L`, where L is in the body. Being the head of some *other* production where it is merely used changes nothing.

### Why hang translation on the grammar

Because the grammar is the one thing that already describes the program's structure. Hanging a rule on each production means each rule is tiny and local, and the same grammar can carry different SDDs for different jobs: values here, types in §5.5, intermediate code in chapter 6. Chapter 6 (§6.1) even builds the syntax tree with this machinery: one synthesized attribute `node` per symbol, filled by rules like `E.node = new Node('+', E₁.node, T.node)`. The cost is a question an SDD alone does not answer: in what *order* may the rules run? Step 5 above must wait for step 4, and step 4 for step 2. §5.2 answers it.

> **GATE radar.** "Which attributes are synthesized and which inherited?" is a one-mark favourite. Find the production whose rule computes each attribute, and ask whether the owner is its head (synthesized) or in its body (inherited).

**Check yourself**

<!-- q: idea=inherited-attribute type=decide wrong="attributes on the right side are synthesized" -->
1. In `A → B C` with rules `B.x = A.y + 1` and `A.z = C.w`, classify x, y, z and w as far as these rules tell you.

<details>
<summary>Answer</summary>

`B.x` is **inherited**: B is in the body and its value comes from the parent A. `A.z` is **synthesized**: A is the head and its value comes from a child. `A.y` and `C.w` are only *used* here; their own rules are elsewhere, so this production alone does not tell you.

</details>

<!-- q: idea=synthesized-attribute type=apply -->
2. In the Pascal-style SDD above, trace `x, y : real`. List the rules in the order they can run, and say which attribute carries `real` to each `addType`.

<details>
<summary>Answer</summary>

Tree: D → id(x) L; L → , id(y) L₁; L₁ → : T; T → real. Order: T.type = real; L₁.type = T.type = real; at L: L.type = L₁.type = real and addType(y, L₁.type); at D: addType(x, L.type). `y` gets its type from L₁.type, `x` from L.type. Every attribute moved up the tree: all synthesized. The type had to reach the bottom before anything could happen, which is why the identifiers are typed right to left.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/check2.py: Pascal-style SDD on x, y : real; all rules define head attributes; order T.type, L1.type, L.type + addType(y), addType(x)" h=527bc5a2 -->

</details>

<!-- q: idea=inherited-attribute type=decide wrong="any rule that copies a type downward is fine" -->
3. Someone keeps the Pascal order `x, y : real` but writes the grammar as `D → L : T` and gives it the rule `L.inh = T.type`, so that the type can flow down the list as in the C version. What kind of attribute is `L.inh`, and what goes wrong when the tree is evaluated in the order a parser reads it?

<details>
<summary>Answer</summary>

`L.inh` is inherited: L is in the body of `D → L : T`, and the rule takes its value from L's sibling T. But T is to L's **right**. A parser reading left to right meets the whole list `x, y` before it has seen `real`, so when it is inside L the value `L.inh` needs does not exist yet. The rule is legal in an SDD (there is no cycle, so some order exists), but it cannot run in one left-to-right pass; §5.3 names this property, and §5.2 shows the slower method that can still order it. That is exactly why the Pascal SDD above makes the type climb instead: it is the version that fits where the information sits.

</details>

## 5.2 Annotated parse trees and dependency graphs

### Rules are local; trees are not

An SDD gives you one small rule per production. A real input uses dozens of productions, and the rules have to run over a whole parse tree, each at its own node, each after the rules it depends on. For the desk calculator that is easy to picture. For the declaration of §5.1 you already saw that the order mattered: `addType(position, ...)` had to wait until `float` had travelled down to L₂. This section makes the order visible, first by writing the values onto the tree, then by drawing who-needs-whom as a graph.

<!-- teaches: annotated-tree = annotated parse tree -->
An **annotated parse tree** is a parse tree with the attribute values written at each node. For `3 * 5 + 4 n` with the desk calculator:

<!-- fsm: id=annot-calc
title: Annotated parse tree for 3 * 5 + 4 n
kind: tree
dir: TB
shape: box
ordering: out
hot: L
node L: L\nprints 19  (9)
node E19: E.val = 19  (8)
node n: n
node E15: E.val = 15  (5)
node plus: +
node T4: T.val = 4  (7)
node T15: T.val = 15  (4)
node F4: F.val = 4  (6)
node d4: digit.lexval = 4
node T3: T.val = 3  (2)
node star: *
node F5: F.val = 5  (3)
node F3: F.val = 3  (1)
node d5: digit.lexval = 5
node d3: digit.lexval = 3
L -> E19
L -> n
E19 -> E15
E19 -> plus
E19 -> T4
E15 -> T15
T4 -> F4
F4 -> d4
T15 -> T3
T15 -> star
T15 -> F5
T3 -> F3
F5 -> d5
F3 -> d3
-->

![Tree, top to bottom. L holds L; prints 19  (9). E19 holds E.val = 19  (8). n holds n. E15 holds E.val = 15  (5). plus holds +. T4 holds T.val = 4  (7). T15 holds T.val = 15  (4). F4 holds F.val = 4  (6). d4 holds digit.lexval = 4. T3 holds T.val = 3  (2). star holds *. F5 holds F.val = 5  (3). F3 holds F.val = 3  (1). d5 holds digit.lexval = 5. d3 holds digit.lexval = 3. L goes to E19. L goes to n. E19 goes to E15. E19 goes to plus. E19 goes to T4. E15 goes to T15. T4 goes to F4. F4 goes to d4. T15 goes to T3. T15 goes to star. T15 goes to F5. T3 goes to F3. F5 goes to d5. F3 goes to d3. L is highlighted.](fig/05-syntax-directed-translation/annot-calc.svg)

*Figure 5.2a: Every val written in, with the order (1) to (9) of the table below: children before parents, left before right. The `*` sits lower in the tree than the `+`, so 15 exists before the addition needs it. The same order is the LR parser's order of reductions (§5.3).*

Values are filled from the leaves up. Before anything runs, only the three `digit` leaves have something in their backpacks: lexval 3, 5 and 4, from the lexer. Then, node by node:

| Order | Node (production) | Reads | Writes |
|---|---|---|---|
| 1 | F → digit, over 3 | digit.lexval = 3 | F.val = 3 |
| 2 | T → F | F.val = 3 | T.val = 3 |
| 3 | F → digit, over 5 | digit.lexval = 5 | F.val = 5 |
| 4 | T → T₁ * F | T₁.val = 3, F.val = 5 | T.val = 15 |
| 5 | E → T | T.val = 15 | E.val = 15 |
| 6 | F → digit, over 4 | digit.lexval = 4 | F.val = 4 |
| 7 | T → F | F.val = 4 | T.val = 4 |
| 8 | E → E₁ + T | E₁.val = 15, T.val = 4 | E.val = 19 |
| 9 | L → E n | E.val = 19 | prints 19 |

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/sdt_eval.py: desk calculator on 3 * 5 + 4 n, 9 reductions in this order, 19; 3 * ( 5 + 4 ) gives 27" h=e9c123d6 -->

This is a postorder walk: each node after all its children. It is also exactly the order in which the LR parser of chapter 4 makes its reductions, which is no accident, and §5.3 uses it.

### Change one thing: brackets

Annotate `3 * ( 5 + 4 ) n` instead. The tokens are almost the same; the tree is not. The brackets put `5 + 4` inside an F (by `F → ( E )`), so the addition sits *below* the multiplication:

```text
3 * ( 5 + 4 ):   F.val = 3, T.val = 3
                 inside the brackets: E.val = 5 + 4 = 9
                 F → ( E ):  F.val = 9
                 T → T₁ * F: T.val = 3 × 9 = 27
                 E.val = 27, prints 27
```

The rules are the same; only the shape of the tree changed, and with it the answer. Everything an SDD computes is decided by the tree's shape and the leaves' values. That is why every "what is the value of this SDD?" exam question starts with drawing the parse tree correctly, using the grammar's own precedence.

<!-- teaches: dependency-graph = dependency graph, topological sort, circular SDD -->
### In which order may rules run?

With only synthesized attributes the order is obvious: children first, as in the table above. With inherited attributes it is not. Draw a **dependency graph**: one node per attribute *instance* in the tree (so each L node's `inh` is its own graph node), and an arrow from b to c whenever c's rule uses b. Any **topological sort** of this graph, an order in which every arrow points forward, is a valid evaluation order.

For `int a, b`, with the parse tree D → T L, T → int, L → L₁ , id(b), L₁ → id(a), and leaving out the `entry` leaves that no rule computes:

<!-- fig: id=dep-int-ab
title: Dependency graph for int a, b
kind: flow
dir: right
box tt: T.type
box li: L.inh
box l1: L₁.inh
box aa: addType(a)
box ab: addType(b)
tt -> li
li -> l1
li -> ab
l1 -> aa
-->
![Flow chart, left to right. T.type leads to L.inh. L.inh leads to L₁.inh. L.inh leads to addType(b). L₁.inh leads to addType(a).](fig/05-syntax-directed-translation/dep-int-ab.svg)

*Figure 5.2b: The dependency graph of `int a, b`. An arrow runs from a value to the rule that uses it. T.type and L.inh must come first; after that, the 3 orders listed below differ only in where addType(b) goes.*

Four arrows. T.type must come first: everything depends on it. L.inh must come second. After that there is a choice, and listing every order gives exactly **3**:

```text
T.type, L.inh, L₁.inh, addType(a), addType(b)
T.type, L.inh, L₁.inh, addType(b), addType(a)
T.type, L.inh, addType(b), L₁.inh, addType(a)
```

Each one respects every arrow. `addType(b)` may run as early as third, because it needs only L.inh; `addType(a)` must wait for L₁.inh. The declaration of §5.1, `float position, initial, rate`, has one more level, and its graph (seven nodes, six arrows) already has **15** valid orders. A compiler does not care which one it uses; a GATE question may ask you to spot the one listed order that breaks an arrow.

Notice that the graph belongs to one *tree*, not to the SDD. The SDD is the same for every declaration; the graph grows with the list. For `int a` alone the tree is D → T L, L → id(a), and the graph is a straight line of three nodes, T.type → L.inh → addType(a), with exactly one valid order. Each extra identifier adds an L node, so one more `inh` and one more `addType`, and the number of valid orders grows quickly (1, then 3, then 15).

You can count them without listing them, because this graph is itself a tree hanging from T.type: every node has exactly one arrow coming in. For such a graph, the number of valid orders is n! divided by the product, over all nodes, of the size of the part that hangs from that node (the node and everything below it). For `float position, initial, rate`: n = 7; T.type carries all 7, L.inh 6, L₁.inh 4 (itself, L₂.inh and two addTypes), L₂.inh 2, and each addType 1. So 7! / (7 · 6 · 4 · 2) = 5040 / 336 = 15. The reason: among the nodes hanging from any node, that node must come first, which happens in exactly one ordering out of every "size" of them. The same count for `int a, b` is 5! / (5 · 4 · 2) = 3. The rules never change; only the tree they are applied to does. That is also why a compiler cannot work out the graph once, when it is built: it would have to do it again for every declaration it reads.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/deps.py: topological orders 1 (int a), 3 (int a, b; the three listed), 15 (7 nodes, 6 arrows); Q2 (c) only invalid; Q3 and A -> B graphs have 0 orders (cycle); Dragon Book 5.1.2 footnote: decidable, exponential time" h=13630b2a -->

### Make the mistakes: a backwards arrow and a cycle

**The backwards arrow.** The most common slip is to draw the arrow from the user to the thing it uses, "addType(a) uses L₁.inh, so addType(a) → L₁.inh". Then a "topological order" of your graph runs addType(a) *before* L₁.inh exists, and the symbol table gets whatever junk was in the backpack: in a real compiler, a variable with no type, and a confusing error much later. The arrow always points from the value computed **first** to the value that uses it, in the direction the information flows.

**The cycle.** Take a production `A → B` with these two rules:

| Production | Rules |
|---|---|
| A → B | A.s = B.i |
| | B.i = A.s + 1 |

A.s needs B.i, and B.i needs A.s: the graph has the arrows `B.i → A.s` and `A.s → B.i`, a **cycle**. No order works, because whichever you compute first needs the other already done. Such an SDD is **circular** and has no meaning at all for that tree. There is no clever fix at evaluation time; the SDD itself is broken and must be rewritten.

### Why not just build the graph every time?

You could: parse, build the tree, build its dependency graph, sort it, run the rules. It works for any non-circular SDD, and the Dragon Book describes it (Dragon Book 5.2.1 and 5.2.2). But it costs a whole tree and a whole graph in memory for every function compiled, and a sort before any work starts. Worse, whether an SDD can produce a cycle for *some* tree is decidable, but the test takes exponential time in the size of the SDD (Dragon Book 5.1.2). So real compilers stick to two classes of SDD that are cycle-free by construction and can be evaluated in a fixed order, often during the parse itself, with no graph at all. §5.3 is about those two classes.

> **GATE radar.** Two question shapes: "which of these orders is a valid evaluation order?" (check every arrow), and "annotate this tree and give the value at the root" (draw the tree first, by the grammar's precedence, then fill it bottom-up).

**Check yourself**

<!-- q: idea=annotated-tree type=apply -->
1. Annotate `( 2 + 3 ) * 4 n`. What is E.val at the root's E, and what is printed?

<details>
<summary>Answer</summary>

Inside the brackets: F.val = 2, T.val = 2, E.val = 2; F.val = 3, T.val = 3; E.val = 2 + 3 = 5. Then F → ( E ): F.val = 5, T.val = 5. Then `* 4`: F.val = 4, T.val = 5 × 4 = 20. The root's E.val = 20 and **20 is printed**.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/check1.py: ( 2 + 3 ) * 4 n -> E.val 5 inside, 20 printed; Bison desk.y on (2+3)*4 prints 20" h=37c9a02c -->

</details>

<!-- q: idea=dependency-graph type=decide wrong="any order that computes the head last is valid" -->
2. GATE style. For `int a, b` (the graph above), which of these is **not** a valid evaluation order? (a) T.type, L.inh, addType(b), L₁.inh, addType(a). (b) T.type, L.inh, L₁.inh, addType(b), addType(a). (c) T.type, addType(b), L.inh, L₁.inh, addType(a).

<details>
<summary>Answer</summary>

**(c)**. It runs addType(b) before L.inh, but the arrow L.inh → addType(b) says L.inh must come first: `b` would be entered with no type. (a) and (b) are two of the three valid orders listed above.

</details>

<!-- q: idea=dependency-graph type=fix -->
3. Find the fault. An SDD has the production `A → B C` with the rules `B.i = C.s` and `C.i = B.s`. B's own production computes `B.s = B.i + 1`, and C's own production computes `C.s = C.i * 2`. Draw the dependency graph for a tree that uses these three productions once each. Can it be evaluated?

<details>
<summary>Answer</summary>

Arrows: C.s → B.i, B.s → C.i, B.i → B.s, C.i → C.s. Follow them: B.i → B.s → C.i → C.s → B.i. A **cycle** through all four attribute instances: no order works, the SDD is circular. Each rule is harmless alone; together, B waits for C and C waits for B. Notice the names are honest: B.i and C.i are inherited (set in A's production, where B and C are in the body), B.s and C.s synthesized (set in their owners' own productions).

</details>

<!-- q: idea=annotated-tree type=apply unseen="binary fraction SDD" wrong="the fraction bits are read like the integer bits" -->
4. An SDD for binary numbers with a point: `N → I . F` {N.v = I.v + F.v}; `I → I₁ B` {I.v = 2 × I₁.v + B.v}; `I → B` {I.v = B.v}; `F → B F₁` {F.v = (B.v + F₁.v) / 2}; `F → B` {F.v = B.v / 2}; `B → 0` {B.v = 0}; `B → 1` {B.v = 1}. Annotate `101.011` and give N.v.

<details>
<summary>Answer</summary>

The integer part is left-recursive, so its tree leans left and is read left to right: I(1) = 1, I(10) = 2, I(101) = 5. The fraction part is **right**-recursive, so its tree leans right and the *last* bit is at the bottom: F(1) = 1/2 = 0.5, then F(11) = (1 + 0.5)/2 = 0.75, then F(011) = (0 + 0.75)/2 = 0.375. N.v = 5 + 0.375 = **5.375**. Check: `.011` is 3/8. Every attribute is synthesized; the different tree shapes alone make the integer bits count up from the left and the fraction bits count down from the right. The trap is using 2 × previous + bit on the fraction too, which gives 5 + 3 = 8.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/bank.py and knuth.py: 101.011 -> 5.375; 11.101 -> 3.625" h=3cf889fb -->

</details>

<!-- q: idea=dependency-graph type=predict -->
5. How many valid evaluation orders does the dependency graph of `int a, b, c, d` have?

<details>
<summary>Answer</summary>

The tree has 4 L nodes, so the graph has 9 instances (T.type, four `inh`, four `addType`) and 8 arrows, and it is again a tree hanging from T.type. Sizes of the parts hanging from each node: 9, 8, 6, 4, 2 along the spine and 1 for each addType. Orders = 9! / (9 · 8 · 6 · 4 · 2) = 362880 / 3456 = **105**. The sequence 1, 3, 15, 105 multiplies by 3, 5, 7. The usual wrong answer is 4! = 24, from ordering only the four addTypes and forgetting that each must wait for its own `inh`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/check2.py: int a, b, c, d graph 9 nodes, 8 arrows, 105 orders enumerated" h=875c0a3c -->

</details>

## 5.3 S-attributed and L-attributed definitions

### Evaluating with no tree at all

§5.2 ended with an expensive recipe: build the tree, build the graph, sort it, then run the rules. Most compilers skip all of it. They run the rules *while parsing*, in the order the parser visits the productions anyway, and throw each piece away as soon as it is used. That only works if the parser's order is always a valid order. Two classes of SDD guarantee it, one for each kind of parser you know, and the exam asks you to classify SDDs into them constantly (Dragon Book 5.2.3 and 5.2.4).

<!-- teaches: s-attributed = S-attributed definition -->
### S-attributed: everything flows up

An SDD is **S-attributed** if every attribute is synthesized. Each production's rule computes the head's attributes from the body's. That is exactly what an LR parser can do: when it reduces by `A → β`, the symbols of β are the top plates of its stack, so their attributes can sit right beside them; compute A's attributes, pop β, push A with its value. The desk calculator is S-attributed. Writing each rule in braces at the end of its production gives a **postfix SDT** (syntax-directed translation scheme, §5.4; here it just means "rules placed at the end, to run at the reduction"):

```text
E → E₁ + T   { E.val = E₁.val + T.val; }
```

### Walk it: the LR parser with a value column

Take the SLR table of §4.3, read `digit` wherever it says `id`, and give the stack a third column: the `val` under each plate. Parse `3 * 5 + 4`. A `_` marks a plate with no value (an operator):

| Stack | Symbols | val | Input | Action |
|---|---|---|---|---|
| 0 | | | 3 * 5 + 4 $ | s5 |
| 0 5 | digit | 3 | * 5 + 4 $ | r6: F → digit, F.val = 3 |
| 0 3 | F | 3 | * 5 + 4 $ | r4: T → F, T.val = 3 |
| 0 2 | T | 3 | * 5 + 4 $ | s7 |
| 0 2 7 | T * | 3 _ | 5 + 4 $ | s5 |
| 0 2 7 5 | T * digit | 3 _ 5 | + 4 $ | r6: F.val = 5 |
| 0 2 7 10 | T * F | 3 _ 5 | + 4 $ | r3: T → T₁ * F, T.val = 3 × 5 |
| 0 2 | T | 15 | + 4 $ | r2: E → T, E.val = 15 |
| 0 1 | E | 15 | + 4 $ | s6 |
| 0 1 6 | E + | 15 _ | 4 $ | s5 |
| 0 1 6 5 | E + digit | 15 _ 4 | $ | r6: F.val = 4 |
| 0 1 6 3 | E + F | 15 _ 4 | $ | r4: T.val = 4 |
| 0 1 6 9 | E + T | 15 _ 4 | $ | r1: E → E₁ + T, E.val = 15 + 4 |
| 0 1 | E | 19 | $ | accept: the value is 19 |

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/sdt_eval.py: SLR trace of 3 * 5 + 4 with value stack, states and actions identical to §4.3 numbering; 2 * 3 + 4: 7 reductions before E -> E1 + T, value 10" h=536b308e -->

Look at the r3 row closely. Before it, the top three plates are `T * F` with values `3 _ 5`. The rule `T.val = T₁.val × F.val` reads the values three plates down and one plate down: 3 and 5. The parser pops three plates (and their values) and pushes one T plate with value 15. After it, the value column is `15`. The rule never needed anything that was not already on the stack, because a synthesized attribute only needs the children, and the children are exactly the plates being popped.

<!-- fig: id=value-stack
title: One reduction on the value stack: T → T₁ * F  { $$ = $1 * $3 }
kind: memory
index: off
frame before: before r3 (states 0 2 7 10)
row symbols: $ T * F | hot=1-3
row values: _ 3 _ 5 | hot=1-3 top=3 $1=1 $3=3
frame after: after r3: T, $$ = 15
row stack: $ T | hot=1
row val: _ 15 | hot=1 top=1
-->
![Memory. before r3 (states 0 2 7 10). It holds symbols and values. symbols holds $, T, * and F. symbols\[1\] is highlighted. symbols\[2\] is highlighted. symbols\[3\] is highlighted. values holds _, 3, _ and 5. values\[1\] is highlighted. values\[2\] is highlighted. values\[3\] is highlighted. top marks values\[3\]. $1 marks values\[1\]. $3 marks values\[3\]. after r3: T, $$ = 15. It holds stack and val. stack holds $ and T. stack\[1\] is highlighted. val holds _ and 15. val\[1\] is highlighted. top marks val\[1\].](fig/05-syntax-directed-translation/value-stack.svg)

*Figure 5.3a: Row r3 of the trace. The value column is a second array that grows and shrinks with the state stack. `$1` is the value three plates down (val[top-2]) and `$3` the top one (val[top]); the three plates go, and one T comes back carrying 15.*

### The value stack in a real parser generator

<!-- teaches: value-stack = value stack, $$, $1, default action -->
You have already seen Bison actions: §4.7's `neg.y` had `$$ = $1 - $3`. Here is what those dollar signs are. The parser Bison writes keeps two arrays side by side: the state stack you traced in chapter 4, and a value stack with one slot per plate, exactly the `val` column above. Here is the desk calculator as a Bison file, with one digit per number and a newline playing the part of **n**:

<!-- code: id=desk-y mode=fragment -->
```c
%{
#include <stdio.h>
#include <ctype.h>
int yylex(void); void yyerror(const char *s){ printf("%s\n", s); }
%}
%token DIGIT
%%
L : E '\n'        { printf("%d\n", $1); } ;
E : E '+' T       { $$ = $1 + $3; }
  | T ;
T : T '*' F       { $$ = $1 * $3; }
  | F ;
F : '(' E ')'     { $$ = $2; }
  | DIGIT ;
%%
int yylex(void){ int c=getchar(); while(c==' ') c=getchar(); if(isdigit(c)){ yylval=c-'0'; return DIGIT; } return c==EOF?0:c; }
int main(void){ return yyparse(); }
```

`yylex` hands each digit's value over in `yylval`; the parser pushes it on the value stack together with the `DIGIT` plate, so the lexer's value is the leaf's `lexval`. Built with Bison 3.8.2 and gcc, the program printed `19` for `3*5+4` and `27` for `3*(5+4)`, the values of §5.2.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/desk.y, Bison 3.8.2 + gcc 13 -Wall: no warnings; 3*5+4 -> 19, 3*(5+4) -> 27, (2+3)*4 -> 20, 2+3*4 -> 14" h=687220aa -->

Now open the C file Bison wrote and look for the actions. Each one has been copied in, with the dollar signs replaced:

```text
{ printf("%d\n", yyvsp[-1]); }          L : E '\n'
{ yyval = yyvsp[-2] + yyvsp[0]; }       E : E '+' T
{ yyval = yyvsp[-2] * yyvsp[0]; }       T : T '*' F
{ yyval = yyvsp[-1]; }                  F : '(' E ')'
```

`yyvsp` points at the top slot of the value stack, so `yyvsp[0]` is val[top], `yyvsp[-1]` is val[top-1], and so on down. The rule is mechanical. In a body of r symbols, the last symbol is on top, so `$k` is `yyvsp[k − r]`: in `E '+' T` (r = 3), `$1` is `yyvsp[-2]` and `$3` is `yyvsp[0]`; in `L : E '\n'` (r = 2), `$1` is `yyvsp[-1]`. `$$` is `yyval`, a separate variable: after the action, the driver pops r slots and pushes `yyval` in the slot where the head's plate goes, exactly as Figure 5.3a shows.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/desk.c generated by Bison 3.8.2: the four action lines as shown; yyval = yyvsp[1-yylen] before the switch" h=b48413cf -->

Two productions, `E : T` and `T : F`, have no action at all, and yet the value climbs through them. Just before running any action, the generated parser executes `yyval = yyvsp[1-yylen];`, where `yylen` is r. That is `$$ = $1`, the **default action**: with no action of your own, the head gets the value of the first body symbol, which is exactly the copy rule `E.val = T.val`. (Bison's own comment in the generated file warns that for an empty body, r = 0, the value this line produces is garbage and must not be relied on; an ε-production that matters needs its own action.)

One more thing changes in a real calculator. Here every value is an `int`, the default type of a slot. When different symbols carry different kinds of value (an `int` for numbers, a pointer for tree nodes), Bison lets you declare the slot as a C union with `%union`, say which member each symbol uses with `%type`, and the dollar signs then pick the right member for you.

<!-- teaches: l-attributed = L-attributed definition -->
### L-attributed: flow up, and down-and-rightward

An SDD is **L-attributed** if every attribute is either:

- synthesized, or
- inherited, and for a production `A → X₁ X₂ ... Xₙ`, the inherited attribute of Xᵢ uses only: inherited attributes of the head A, and attributes (inherited or synthesized) of the symbols **to its left**, X₁ ... Xᵢ₋₁. Also Xᵢ's own attributes, as long as no cycle forms.

The "L" means information can flow from left to right, never from right to left. That is exactly what a single depth-first, left-to-right walk of the tree can provide, and so what a top-down parser can evaluate as it goes. The declaration SDD of §5.1 is L-attributed: L.inh uses its left sibling T.

Why is that the right condition? Picture the walk arriving at Xᵢ, about to descend into it. What has already happened? The walk has been through the head A on the way down, so A's inherited attributes are known. It has finished X₁ to Xᵢ₋₁ completely, so all their attributes are known. It has not yet touched Xᵢ₊₁ onwards, and it has not yet come back up to A, so A's synthesized attributes are not known. The L-attributed condition lists exactly the things that are known at that moment. (One clause is looser than the walk: Xᵢ's inherited attribute may use Xᵢ's *own* synthesized attributes when no cycle forms, and those are not ready when the walk arrives at Xᵢ. Real SDDs almost never need it; Task 5 of §5.6 meets the famous exception.)

**Every S-attributed SDD is L-attributed** (it has no inherited attributes, so the extra condition is vacuous).

### Walk it: inherited attributes as parameters

In a recursive-descent parser (§3.6) there is one function per nonterminal, and the two kinds of attribute have a natural home: an **inherited attribute is a parameter**, passed in when the function is called, and a **synthesized attribute is the return value**, handed back when it finishes. Here is the multiplication part of the left-recursion-free grammar of §3.3, with the rules of Dragon Book Fig. 5.4:

| Production | Rules |
|---|---|
| T → F T' | T'.inh = F.val; T.val = T'.syn |
| T' → * F T₁' | T₁'.inh = T'.inh × F.val; T'.syn = T₁'.syn |
| T' → ε | T'.syn = T'.inh |
| F → **digit** | F.val = **digit**.lexval |

T'.inh is the "value so far", passed down; T'.syn is the final answer, passed back up. Figure 5.3b is the annotated tree for `3 * 5` (Dragon Book Fig. 5.5):

<!-- fsm: id=annot-tprime
title: 3 * 5 with T → F T': the value so far goes down, the answer comes up
kind: tree
dir: TB
shape: box
ordering: out
hot: Tp Tp1
node T: T.val = 15
node F3: F.val = 3
node d3: digit.lexval = 3
node Tp: T'.inh = 3        ↓\nT'.syn = 15       ↑
node star: *
node F5: F.val = 5
node d5: digit.lexval = 5
node Tp1: T₁'.inh = 3 × 5 = 15  ↓\nT₁'.syn = 15           ↑
node eps: ε : T₁'.syn = T₁'.inh
T -> F3
T -> Tp
F3 -> d3
Tp -> star
Tp -> F5
Tp -> Tp1
F5 -> d5
Tp1 -> eps
-->

![Tree, top to bottom. Tp holds T'.inh = 3        ↓; T'.syn = 15       ↑. Tp1 holds T₁'.inh = 3 × 5 = 15  ↓; T₁'.syn = 15           ↑. T holds T.val = 15. F3 holds F.val = 3. d3 holds digit.lexval = 3. star holds *. F5 holds F.val = 5. d5 holds digit.lexval = 5. eps holds ε : T₁'.syn = T₁'.inh. T goes to F3. T goes to Tp. F3 goes to d3. Tp goes to star. Tp goes to F5. Tp goes to Tp1. F5 goes to d5. Tp1 goes to eps. Tp Tp1 are highlighted.](fig/05-syntax-directed-translation/annot-tprime.svg)

*Figure 5.3b: The tree leans right, yet the multiplication happens left to right. 3 enters T' as inh, meets 5 and goes down as 15; at ε the answer turns round and is handed up unchanged.*

As C functions reading single digits from a string `p`:

<!-- code: id=tprime mode=fragment -->
```c
int F(void) { return *p++ - '0'; }          /* F.val = digit.lexval */

int Tprime(int inh) {                        /* inh = T'.inh, a parameter  */
    if (*p == '*') {                         /* T' -> * F T1'              */
        p++;
        int f = F();
        return Tprime(inh * f);              /* T1'.inh = T'.inh * F.val   */
    }
    return inh;                              /* T' -> e : T'.syn = T'.inh  */
}

int T(void) { int f = F(); return Tprime(f); }   /* T'.inh = F.val; T.val = T'.syn */
```

Run it on `3*5*2`:

| Call | Reads | Parameter (inh) |
|---|---|---|
| T() | F reads 3 | |
| Tprime(3) | `*`, F reads 5 | 3 |
| Tprime(15) | `*`, F reads 2 | 15 |
| Tprime(30) | end of input: ε | 30 |

<!-- fig: id=rd-params
title: Tprime on 3*5*2: inherited goes in as a parameter, synthesized comes back
kind: sequence
actor t: T()
actor p1: Tprime(3)
actor p2: Tprime(15)
actor p3: Tprime(30)
t -> p1: inh = F.val = 3
p1 -> p2: inh = 3 × 5
p2 -> p3: inh = 15 × 2
note over p3: ε: syn = inh = 30
p3 ..> p2: return 30
p2 ..> p1: return 30
p1 ..> t: return 30
-->
![Sequence between T(), Tprime(3), Tprime(15) and Tprime(30), in time order. T() sends inh = F.val = 3 to Tprime(3). Tprime(3) sends inh = 3 × 5 to Tprime(15). Tprime(15) sends inh = 15 × 2 to Tprime(30). Note over Tprime(30): ε: syn = inh = 30. Tprime(30) replies to Tprime(15): return 30. Tprime(15) replies to Tprime(3): return 30. Tprime(3) replies to T(): return 30.](fig/05-syntax-directed-translation/rd-params.svg)

*Figure 5.3c: The call stack is the tree. Parameters carry T'.inh down (3, 15, 30); return values carry T'.syn up (30, three times).*

On the way down, the value so far grows 3, 15, 30: the multiplications happen left to right, `(3 × 5) × 2`, even though the tree of `T' → * F T'` leans right. On the way back up, 30 is handed unchanged through every level. This is how an L-attributed SDD gets left associativity back after §3.3 took the left recursion away. (Compiled and run with `3*5*2`, the program printed 30.)

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/tprime.c with gcc: 3*5*2 -> 30, 7 -> 7, 2*3*4*5 -> 120" h=943a520c -->

### The same pass on the predictive parser's stack

A table-driven LL(1) parser (§3.6) has no call stack to lend it parameters and return values; it has one explicit stack of grammar symbols. To evaluate the same L-attributed SDD it puts two more kinds of entry on that stack (Dragon Book 5.5.3; here slightly simplified):

- an **action record**, standing where an action sits in the body, holding copies of the values the action needs (for `T₁'.inh = T'.inh × F.val`, a copy of T'.inh, made when T' is expanded, and an empty slot for F.val);
- a **synthesize record**, just below each nonterminal, an empty slot that receives that nonterminal's synthesized value when the parser has finished with it, and copies it down into the record that is waiting for it.

When T' (with inh = 3) is expanded by `T' → * F T₁'`, its entry is replaced by the body with these records woven in. A simulation of this parser on `3*5` shows the stack at that moment:

<!-- fig: id=ll-records
title: The LL stack just after T' (inh = 3) is expanded on 3*5
kind: memory
index: off
row stack: * F F.s=? a3(3,?) T₁' | hot=4 shade=3 top=0
row below: T₁'.s=? a4 T'.s=? a2 T.s=?
-->
![Memory. stack holds *, F, F.s=?, a3(3,?) and T₁'. stack\[3\] is greyed out. stack\[4\] is highlighted. top marks stack\[0\]. below holds T₁'.s=?, a4, T'.s=?, a2 and T.s=?](fig/05-syntax-directed-translation/ll-records.svg)

*Figure 5.3d: Top of the stack on the left; the row `below` continues the stack downwards. `X.s` is the synthesize record that will receive X.syn. The action record a3, for `T₁'.inh = T'.inh × F.val`, already holds a copy of T'.inh = 3 and an empty slot (?) for F.val; when F has matched 5, its synthesize record (grey) copies 5 into a3's empty slot, a3 runs and turns T₁' into a T' entry with inh = 15. At ε the answer 15 is dropped into T₁'.syn and then copied down, record by record (a4, T'.syn, a2), until T.syn holds 15.*

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u2.py: predictive parser with action and synthesize records on 3*5; stack after expanding T'[inh=3] as shown; a3 gives T1'.inh = 15; T.val = 15" h=41452de1 -->

This is the same left-to-right walk as the C functions, done by hand: the action records are the parameters, and the synthesize records are the return values.

### The one rule to check

Look for an inherited attribute that uses something on its **right** (or a synthesized attribute of the head, which is only ready after the whole body). Example:

| Production | Rule |
|---|---|
| A → B C | A.s = B.b |
| | B.i = f(C.c, A.s) |

`B.i` uses `C.c`, an attribute of a symbol to B's right. **Not L-attributed.** (It also uses A.s, a synthesized attribute of the head, which is the same problem.)

### Make the mistake: write that SDD as a parser

See why the rule matters by trying to write `A → B C` with `B.i = f(C.c, ...)` the way `Tprime` was written. The function for A must call B, passing B.i as the parameter, and only then call C, because B's tokens come first in the input:

```text
int A(void) {
    int b = B( f(c_c, ...) );   /* B.i needs C.c ...           */
    int c_c = C();              /* ... but C has not run yet   */
    ...
}
```

The value B.i needs does not exist yet: C's tokens have not even been read. In C this does not compile (`c_c` is used before it is declared); in a language that lets you write it, you get garbage. Swapping the two calls does not help, because the parser must read the input left to right. That is what "not L-attributed" means in practice: no single left-to-right pass can evaluate it. You would have to build the whole tree first and use the dependency graph of §5.2.

The other half of the rule bites the same way. `B.i = g(A.s)`, where A.s is synthesized, means B needs the head's *final* answer before B has been parsed, and that answer depends on B itself and on C.

### Two classes, one picture

| | S-attributed | L-attributed |
|---|---|---|
| Synthesized attributes | yes | yes |
| Inherited attributes | none | only from the head's inherited ones and from left siblings |
| Natural evaluator | LR parser, rule run at each reduction | recursive descent or LL parser, one left-to-right pass |
| Example | desk calculator | the declaration SDD; the T' rules above |

The two classes sit inside larger ones. Every SDD whose graphs never have a cycle can be evaluated by §5.2's tree-and-graph recipe; the L-attributed ones are a part of those, and the S-attributed ones a part of the L-attributed:

<!-- fig: id=sdd-classes
title: Four classes of SDD, each inside the one above
kind: layers
layer all: All SDDs @ cycle: no order
in all: cyc = A.s = B.i, B.i = A.s + 1
layer nc: Non-circular @ tree + graph + sort
in nc: rc = B.i uses C.c, a right sibling
layer la: L-attributed @ one left-to-right pass
in la: dc = declarations, L.inh; tp = T'.inh in T → F T'
layer sa: S-attributed @ at each LR reduction
in sa: calc = desk calculator; bin = binary numbers
-->
![Layers, top to bottom. All SDDs (cycle: no order) holds A.s = B.i, B.i = A.s + 1. Non-circular (tree + graph + sort) holds B.i uses C.c, a right sibling. L-attributed (one left-to-right pass) holds declarations, L.inh and T'.inh in T → F T'. S-attributed (at each LR reduction) holds desk calculator and binary numbers.](fig/05-syntax-directed-translation/sdd-classes.svg)

*Figure 5.3e: Each band contains every band below it. The examples in a band belong there and not to the band below; the note on the right says how such an SDD is evaluated.*

### Why these two classes

Because they are the two orders a parser visits a tree in anyway. An LR parser finishes each node exactly when all its children are finished: perfect for synthesized attributes. A top-down parser enters each node before its children and leaves it after them, left to right: perfect for attributes that flow down and rightwards. Pick the class that matches your parser and translation costs nothing extra, no tree and no graph. The price is a restriction on how you write the rules: sometimes a translation that is natural in one direction has to be rewritten, as the type-at-the-end declaration of §5.1 showed. (An LR parser can handle L-attributed SDDs too, with some help; §5.4 shows how and where that help runs out.)

So, faced with an SDD, ask three questions in this order:

<!-- fig: id=eval-routes
title: Choosing how to evaluate an SDD
kind: flow
diamond s: all synthesized?
diamond l: each inh uses only head's inh and left siblings?
diamond c: graph has a cycle?
box lr: S-attributed: run at each LR reduction
box rd: L-attributed: one left-to-right pass
box tg: build tree + graph, topological order
box bad: circular: rewrite it
s -> lr: yes
s -> l: no
l -> rd: yes
l -> c: no
c -> bad: yes
c -> tg: no
-->
![Flow chart, top to bottom. all synthesized? yes: S-attributed: run at each LR reduction. all synthesized? no: each inh uses only head's inh and left siblings? each inh uses only head's inh and left siblings? yes: L-attributed: one left-to-right pass. each inh uses only head's inh and left siblings? no: graph has a cycle? graph has a cycle? yes: circular: rewrite it. graph has a cycle? no: build tree + graph, topological order.](fig/05-syntax-directed-translation/eval-routes.svg)

*Figure 5.3f: The questions to ask of an SDD, in order. Only the bottom-left route, "build tree + graph", needs the whole tree and its graph in memory; the S- and L-attributed routes run during the parse. "Has a cycle" means for some tree, which is the test §5.2 called exponential.*

> **GATE trap.** An SDD with inherited attributes can still be L-attributed, and is in most exam questions. Do not answer "not L-attributed" just because you see an inherited attribute; check where each one gets its value from.

**Check yourself**

<!-- q: idea=l-attributed type=decide -->
1. `A → L M` with `L.i = l(A.i)`, `M.i = m(L.s)`, `A.s = f(M.s)`. Is it S-attributed? L-attributed?

<details>
<summary>Answer</summary>

Not S-attributed: L.i and M.i are inherited. **L-attributed**: L.i uses the head's inherited A.i; M.i uses L.s, an attribute of the symbol to its left; A.s is synthesized.

</details>

<!-- q: idea=s-attributed type=decide wrong="L-attributed includes only some S-attributed SDDs" -->
2. True or false: "If an SDD is not L-attributed, it cannot be S-attributed."

<details>
<summary>Answer</summary>

True. Every S-attributed SDD is L-attributed. So "not L-attributed" implies "not S-attributed". (The reverse is false: many L-attributed SDDs are not S-attributed.)

</details>

<!-- q: idea=s-attributed type=predict -->
3. The LR parser with a value column parses `2 * 3 + 4`. Just before the reduction by `E → E₁ + T`, what is in the value column, and what single value replaces those plates? How many reductions has the parser made before that one?

<details>
<summary>Answer</summary>

The top three plates are `E + T` with values `6 _ 4`: 6 is `2 * 3`, already reduced, and 4 is the last digit after F → digit and T → F. The reduction pops them and pushes E with value 6 + 4 = **10**. Before it: F → digit, T → F, F → digit, T → T₁ * F, E → T, F → digit, T → F: **7 reductions**, the same order as in the walk above.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/check1.py: SLR trace of 2 * 3 + 4: E + T with 6 _ 4 before r1, 7 reductions before it, value 10" h=207a2c32 -->

</details>

<!-- q: idea=value-stack type=predict wrong="$1 is the top of the stack" -->
4. In the Bison rule `E : E '+' T { $$ = $1 + $3; }`, which slots of the value stack do `$1` and `$3` read, counted from the top? And what value does `E : T ;`, which has no action, give its head?

<details>
<summary>Answer</summary>

The body has r = 3 symbols, so `$k` is `yyvsp[k − 3]`: `$1` is `yyvsp[-2]` (val[top-2]) and `$3` is `yyvsp[0]` (val[top]). The numbering runs from the left of the body, but the stack's top is the body's right end, which is why `$1` is the deepest. For `E : T` the default action runs, `yyval = yyvsp[1-yylen]`, that is `$$ = $1`, so E gets T's value unchanged. If you said `$1` is the top, you counted from the wrong end.

</details>

<!-- q: idea=value-stack type=apply -->
5. The LR parser with a value column parses `2 * ( 3 + 4 )`. What is the largest number of grammar symbols on the stack at any moment, what are val[top-2] and val[top] at the reduction by `E → E₁ + T`, and how many reductions does the whole parse make?

<details>
<summary>Answer</summary>

The stack is deepest just after the 4 is shifted: `T * ( E + digit`, **6** symbols, with values `2 _ _ 3 _ 4`. At the reduction by `E → E₁ + T` the top three are `E + T` with val[top-2] = **3** and val[top] = **4**, giving 7. Then `F → ( E )` takes val[top-1] = 7, and `T → T₁ * F` gives 2 × 7 = 14. The parse makes 7 shifts and **11** reductions and accepts with 14. Counting states instead of symbols gives 7 (state 0 has no symbol), a common slip.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u1.py: SLR trace of 2 * ( 3 + 4 ): 7 shifts, 11 reductions, max 6 symbols, r1 with val[top-2]=3 val[top]=4, accept 14" h=0e286079 -->

</details>

## 5.4 Translation schemes: actions inside productions

### What, and when

An SDD says *what* to compute and leaves the order to a dependency graph or to the class rules of §5.3. That is fine for values, which do not care when they are computed. It is not fine for anything with a side effect: printing, emitting a line of code, adding to the symbol table. "Print `+`" means one thing before the operands are printed and another after. For those jobs you need to say exactly *when* each piece of work happens.

<!-- teaches: sdt-scheme = syntax-directed translation scheme -->
A **syntax-directed translation scheme** (SDT) says when: it puts program fragments, called **semantic actions**, in braces at exact positions inside production bodies. An action runs at the moment the parser reaches that point: after everything to its left in the body has been recognized, and before anything to its right (Dragon Book 5.4).

<!-- teaches: embedded-action = embedded action -->
```text
E → E₁ + T   { print('+'); }
E → T
T → T₁ * F   { print('*'); }
T → F
F → num      { print(num.val); }
```

Here the number token is called **num** and `num.val` is the number the lexer supplied, as `digit.lexval` was in §5.1 (the GATE papers use both spellings). Every action here is at the end of its body, so each runs when the whole body has been recognized: in an LR parser, at the reduction. In a bottom-up parse of `2 + 3 * 4`, the reductions and the actions happen in this order:

| Reduction | Action | Output so far |
|---|---|---|
| F → num (2) | print 2 | 2 |
| T → F | | 2 |
| E → T | | 2 |
| F → num (3) | print 3 | 2 3 |
| T → F | | 2 3 |
| F → num (4) | print 4 | 2 3 4 |
| T → T₁ * F | print `*` | 2 3 4 * |
| E → E₁ + T | print `+` | 2 3 4 * + |

Output: **`2 3 4 * +`**. That is postfix notation: an operator printed after both its operands. The scheme is an infix-to-postfix translator, and the reason is simple: an action at the end of `E → E₁ + T` runs only after both E₁ and T have been finished, and finishing them printed them.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/sdt_eval.py: postfix SDT reductions and output 2 3 4 * + for 2 + 3 * 4; ( 1 + 2 ) * 3 -> 1 2 + 3 *" h=52ffba37 -->

### The GATE method for "what does this print?"

1. Draw the parse tree of the input (use the grammar's precedence; it is often unusual on purpose).
2. Put each action as an extra leaf at its position in the body.
3. Walk the tree depth-first, left to right, and read the leaves in order; run actions as you meet them.

For a bottom-up parser with actions at the ends of bodies, this is the same as "run the action at each reduction, in reduction order". The tree walk is more general: it also works when actions sit in the middle or at the front of a body.

### Worked: a classic

```text
S → x x W   { print("1"); }
S → y       { print("2"); }
W → S z     { print("3"); }
```

Input `x x x x y z z`. The derivation: S ⇒ x x W ⇒ x x S z ⇒ x x x x W z ⇒ x x x x S z z ⇒ x x x x y z z. Draw the tree with the actions as extra leaves, shown in braces:

<!-- fsm: id=sdt-walk
title: x x x x y z z with the actions as leaves
kind: tree
dir: TB
shape: box
ordering: out
hot: a2 a3i a1i a3 a1
node S: S
node x1: x
node x2: x
node W: W
node a1: {1}  5th
node Si: S
node z2: z
node a3: {3}  4th
node x3: x
node x4: x
node Wi: W
node a1i: {1}  3rd
node Sy: S
node z1: z
node a3i: {3}  2nd
node y: y
node a2: {2}  1st
S -> x1
S -> x2
S -> W
S -> a1
W -> Si
W -> z2
W -> a3
Si -> x3
Si -> x4
Si -> Wi
Si -> a1i
Wi -> Sy
Wi -> z1
Wi -> a3i
Sy -> y
Sy -> a2
-->

![Tree, top to bottom. a2 holds {2}  1st. a3i holds {3}  2nd. a1i holds {1}  3rd. a3 holds {3}  4th. a1 holds {1}  5th. S holds S. x1 holds x. x2 holds x. W holds W. Si holds S. z2 holds z. x3 holds x. x4 holds x. Wi holds W. Sy holds S. z1 holds z. y holds y. S goes to x1. S goes to x2. S goes to W. S goes to a1. W goes to Si. W goes to z2. W goes to a3. Si goes to x3. Si goes to x4. Si goes to Wi. Si goes to a1i. Wi goes to Sy. Wi goes to z1. Wi goes to a3i. Sy goes to y. Sy goes to a2. a2 a3i a1i a3 a1 are highlighted.](fig/05-syntax-directed-translation/sdt-walk.svg)

*Figure 5.4a: Walk depth first, left to right, and keep only the yellow leaves: {2} {3} {1} {3} {1}, printing 23131. Every action sits at the right end of its body, so it is met only after its whole subtree.*

Walk the tree and keep only the braces: {2}, {3}, {1}, {3}, {1}. A bottom-up parser gets the same order from its reductions, which are the derivation reversed: `y` → S (print **2**), `S z` → W (print **3**), `x x W` → S (print **1**), `S z` → W (print **3**), `x x W` → S (print **1**). Output: **23131**.

### Change one thing: move the "1" forward

Now write the first production as `S → x { print("1"); } x W`: the action moves from the end of the body to just after the first `x`. Every other rule stays. The tree is the same; only one kind of brace leaf moves, from the end of each S → x x W node to its second position:

<!-- fsm: id=sdt-moved
title: The same tree with {1} moved after the first x
kind: tree
dir: TB
shape: box
ordering: out
hot: a1 a1i a2 a3i a3
node S: S
node x1: x
node a1: {1}  1st
node x2: x
node W: W
node Si: S
node z2: z
node a3: {3}  5th
node x3: x
node a1i: {1}  2nd
node x4: x
node Wi: W
node Sy: S
node z1: z
node a3i: {3}  4th
node y: y
node a2: {2}  3rd
S -> x1
S -> a1
S -> x2
S -> W
W -> Si
W -> z2
W -> a3
Si -> x3
Si -> a1i
Si -> x4
Si -> Wi
Wi -> Sy
Wi -> z1
Wi -> a3i
Sy -> y
Sy -> a2
-->

![Tree, top to bottom. a1 holds {1}  1st. a1i holds {1}  2nd. a2 holds {2}  3rd. a3i holds {3}  4th. a3 holds {3}  5th. S holds S. x1 holds x. x2 holds x. W holds W. Si holds S. z2 holds z. x3 holds x. x4 holds x. Wi holds W. Sy holds S. z1 holds z. y holds y. S goes to x1. S goes to a1. S goes to x2. S goes to W. W goes to Si. W goes to z2. W goes to a3. Si goes to x3. Si goes to a1i. Si goes to x4. Si goes to Wi. Wi goes to Sy. Wi goes to z1. Wi goes to a3i. Sy goes to y. Sy goes to a2. a1 a1i a2 a3i a3 are highlighted.](fig/05-syntax-directed-translation/sdt-moved.svg)

*Figure 5.4b: Same nodes, same input; only the two {1} leaves have moved left. The walk now meets both of them before it reaches y, so the output starts 11 and becomes 11233.*

Walk it left to right: the outer S prints 1 as soon as its first `x` is read; its W leads to the inner S, which prints 1 after *its* first `x`; that leads down to `y`, which prints 2; then the two `z`s close the two W's, printing 3 and 3. Output: **11233**. Same input, same tree, different output, only because one action moved. That is the whole difference between an SDT and an SDD: position is meaning.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/sdt_eval.py: x x x x y z z -> 23131 (tree walk and reduction order agree); action moved after first x -> 11233" h=fac21267 -->

### Worked: invented operators

```text
E → E₁ # T   { E.val = E₁.val × T.val }
E → T        { E.val = T.val }
T → T₁ & F   { T.val = T₁.val + F.val }
T → F        { T.val = F.val }
F → num      { F.val = num.lexval }
```

Ignore the symbols' looks and read the grammar: `#` is at the E level (lower precedence), `&` at the T level (higher), both left associative. Also `#` *means* multiply and `&` *means* add. For `2 # 3 & 5 # 6 & 4`: the `&`s group first: `2 # (3 & 5) # (6 & 4)` = `2 # 8 # 10` = `(2 × 8) × 10` = **160**. The trap is applying normal arithmetic precedence because `#` computes a product.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/sdt_eval.py: 2 # 3 & 5 # 6 & 4 -> 160; naive (2*3)+(5*6)+4 = 40" h=44c3cbb5 -->

### Actions in the middle, and what they cost an LR parser

An action in the middle of a body, `A → X { act } Y`, runs after X and before Y. An LR parser only does work at reductions, and there is no reduction in the middle of a production. So a generator replaces the action with a new **marker** nonterminal M, with the single production `M → ε`, whose reduction runs the action: `A → X M Y`, `M → ε { act }`. After X, the parser reduces the empty M (popping nothing, §4.3), the action runs, and parsing continues with Y.

That rewrite is not free. The parser must now decide to reduce M right after X, looking only at the first token of Y. If another production also continues after X, the parser may not be able to tell which one it is in yet. Watch it happen in Bison 3.8.2 with three tiny grammars:

```text
s : 'a' 'b' 'c' | 'a' 'b' 'd' ;              no warning
s : 'a' { } 'b' 'c' | 'a' 'b' 'd' ;          1 shift/reduce conflict
s : 'a' { } 'b' 'c' | 'a' { } 'b' 'd' ;      1 reduce/reduce conflict
```

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/g1.y g2.y g3.y with Bison 3.8.2: no warning; 1 shift/reduce + marker rule useless; 1 reduce/reduce + marker rule useless" h=7c693277 -->

The first grammar has no trouble: after `a b`, the next token says which production it was. In the second, after `a` with `b` next, the parser must choose between reducing the marker (first production) and shifting `b` (second production), and the `b` cannot tell them apart: shift/reduce. In the third, two different markers both want to be reduced on `b`: reduce/reduce. An empty action `{ }`, which does nothing at all, was enough to break a perfectly good grammar. Bison also warned that the marker's rule was "useless in parser due to conflicts": its default choices (§4.7) meant one of the actions could never run.

So: actions at the end of a body are free for an LR parser, and actions in the middle can cost conflicts. A top-down parser pays nothing either way: it can run an action anywhere, because it enters every production before reading its body. Keep that in mind, because the next job puts actions in the middle on purpose.

### From an L-attributed SDD to a scheme

<!-- teaches: lsdd-to-sdt = placement rule, L-attributed SDD to SDT -->
An SDD says what; a scheme says when. For an S-attributed SDD the "when" is easy: every rule goes at the end of its body, and you get a postfix SDT. An L-attributed SDD has inherited attributes, and an inherited attribute of a body symbol B must be known *before* the parser goes into B, because B's own rules use it. Two placement rules turn any L-attributed SDD into an SDT that runs in one left-to-right pass (Dragon Book 5.4.5):

1. Put the action that computes an inherited attribute of B **immediately before B** in the body.
2. Put the action that computes a synthesized attribute of the head **at the end** of the body.

Both are forced by the left-to-right walk. When the walk arrives just before B, everything B's inherited attribute may use (by the L condition of §5.3) is already known: the head's inherited attributes and everything to B's left. Any later would be too late, since B's subtree starts there. The head's synthesized attribute may use anything in the body, so it can only run once the whole body is done.

The declaration SDD of §5.1 becomes:

```text
D → T { L.inh = T.type } L
T → int   { T.type = integer }
T → float { T.type = float }
L → { L₁.inh = L.inh } L₁ , id { addType(id.entry, L.inh) }
L → id { addType(id.entry, L.inh) }
```

`addType` is a side effect that uses L.inh, which is known from the start of the production, so it could sit anywhere after the start; the end is the usual place. The T' SDD of §5.3 becomes:

```text
T  → F { T'.inh = F.val } T' { T.val = T'.syn }
T' → * F { T₁'.inh = T'.inh × F.val } T₁' { T'.syn = T₁'.syn }
T' → ε { T'.syn = T'.inh }
F  → digit { F.val = digit.lexval }
```

Compare it with the C functions of §5.3: `T'.inh = F.val` is the argument of the call `Tprime(f)`, made just before descending into T'; `T₁'.inh = T'.inh × F.val` is `Tprime(inh * f)`; the actions at the ends are the `return`s. A recursive-descent parser runs such a scheme exactly as written.

### Inherited attributes on a bottom-up parser

<!-- teaches: marker-nonterminal = marker nonterminal, $0 -->
An LR parser acts only at reductions, so each action in the middle of a body becomes a marker `M → ε`, as you saw above. The new question is where the marker's *result* goes. The answer is neat: the marker's value **is** the inherited attribute. When M is reduced, its value is pushed on the value stack in M's own slot, just in front of the symbol it was computed for, and it stays there while that symbol is parsed. Anything inside that symbol that needs the inherited value finds it at a fixed place: in the slot just below its own body.

Bison names that slot `$0`. In a body of r symbols, `$k` is `yyvsp[k − r]`, so `$0` is `yyvsp[−r]`: one slot *below* `$1`, outside the body altogether. Here is the T' scheme above, written for Bison with mid-rule actions (each `{ $$ = ... }` in the middle is a marker whose value is the inherited attribute):

<!-- code: id=tp-y mode=fragment -->
```c
line : t '\n'                   { printf("= %d\n", $1); } ;
t  : f { $$ = $1; } tp          { $$ = $3; } ;    /* T'.inh = F.val ; T.val = T'.syn  */
tp : '*' f { $$ = $0 * $2; } tp { $$ = $4; }      /* T1'.inh = T'.inh * F.val ; ...   */
   | %empty                     { $$ = $0; } ;    /* T'.syn = T'.inh                  */
f  : DIGIT ;
```

Inside `tp`, `$0` is T'.inh: the slot under a `tp` body always holds the marker that was reduced just before that `tp` began, whose value was the inherited attribute. Bison 3.8.2 builds it with no conflict, and the parser printed `= 30` for `3*5*2`, `= 7` for `7` and `= 120` for `2*3*4*5`. In the generated C, the middle action of `tp` reads `yyval = yyvsp[-2] * yyvsp[0];` (r = 2 symbols, `'*' f`, before it, so `$0` is `yyvsp[-2]`), and the ε action reads `yyval = yyvsp[0];` (r = 0, so `$0` is the top slot itself, the marker just below). With `-Wall`, Bison adds two harmless warnings, `unused value: $2` and `unused value: $3`: it cannot see that the markers' values are read later, through `$0`.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/tp.y, Bison 3.8.2: no conflicts; 3*5*2 -> = 30, 7 -> = 7, 2*3*4*5 -> = 120; tp.c: yyval = yyvsp[-2] * yyvsp[0] (mid action), yyval = yyvsp[0] (empty rule); -Wall: unused value: $2, unused value: $3 [-Wmidrule-values]" h=a72916de -->

### The copy trick: reading below the body

The declarations need no marker at all. Look at where L can be on the stack. L appears in two places: in `D → T L`, right after T, and at the start of `L → L₁ , id`. So whenever *any* L is being reduced, the plate directly under its body is T, with T.type in its value slot. The inherited attribute L.inh is only ever a copy of T.type, so instead of copying it down the spine, read it from T, which never moves:

<!-- code: id=decl-y mode=fragment -->
```c
D : T L                 { printf("reduce D -> T L\n"); } ;
T : INT                 { $$ = 1; } | FLOAT { $$ = 2; } ;
L : L ',' ID            { addType($3, $0); }      /* $0 = yyvsp[-3], val[top-3] */
  | ID                  { addType($1, $0); } ;    /* $0 = yyvsp[-1], val[top-1] */
```

<!-- fig: id=marker-stack
title: Reducing L → L₁ , id: the type is found below the body, at $0
kind: memory
index: off
row stack: $ T=float L , id=rate | hot=1 shade=2-4 $0=1 $1=2 $3=4
-->
![Memory. stack holds $, T=float, L, , and id=rate. stack\[1\] is highlighted. stack\[2\] is greyed out. stack\[3\] is greyed out. stack\[4\] is greyed out. $0 marks stack\[1\]. $1 marks stack\[2\]. $3 marks stack\[4\].](fig/05-syntax-directed-translation/marker-stack.svg)

*Figure 5.4c: The body `L , id` is on top (grey). Every time any L is reduced, T is directly under it, so the type is always at the same depth: `$0`, which Bison compiles to `yyvsp[-3]` (the Dragon Book's val[top-3]).*

With a lexer and an `addType` that prints its arguments (the full file prints names and types), the input `float position, initial, rate` printed:

```text
addType(position, float)
addType(initial, float)
addType(rate, float)
reduce D -> T L
```

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/decl.y, Bison 3.8.2 + gcc: float position, initial, rate -> addType(position, float), addType(initial, float), addType(rate, float), reduce D -> T L (the file also prints the value of $0, 2); decl.c: $0 -> yyvsp[-3] in L : L ',' ID and yyvsp[-1] in L : ID" h=8e647c59 -->

The order is the one of §5.1's table, steps 5 to 7: an LR parser reduces the innermost L first. The first edition of the Dragon Book (§5.6) gives this trick and the markers side by side. It works only because the grammar guarantees what sits under the body; if L could also follow something else, `$0` would read the wrong slot, and nothing would warn you.

### When markers break the grammar

Now try the literal scheme of the placement rules, `L → { L₁.inh = L.inh } L₁ , id`, on the left-recursive declaration grammar. Written for Bison as `L : { $$ = $0; } L ',' ID | ID ;`, it gives `2 shift/reduce conflicts` and `rule useless in parser due to conflicts` for the marker. See why. At the first identifier the parser must already have reduced one marker for every L on the spine, one per comma still to come, before it has read any comma. It cannot know how many; the grammar has become non-LR.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/declm.y, Bison 3.8.2: 2 shift/reduce conflicts, rule useless in parser due to conflicts (the front marker); declm2.y (marker after T in D only): no conflicts" h=ca394906 -->

The prefix scheme of Task 2 in §5.6 fails the same way, for the same reason: its actions sit at the front of left-recursive productions.

The safe case has a clean statement: inserting ε-markers into an LL(1) grammar leaves it LL(1), and every LL(1) grammar is LR(1) (§4.6; Dragon Book 5.5.4). The first half is easy to see: each marker has a single production, so the LL(1) table never has to choose for it, and a marker derives only ε, so the FIRST sets of the bodies it is put into do not change. The T' grammar is LL(1), which is why `tp.y` had no conflict. (Bison builds LALR(1) tables, a little weaker than LR(1); §4.6 shows the rare LL(1) grammar that LALR cannot take.) So on an LR parser:

| Situation | What works |
|---|---|
| S-attributed SDD | postfix SDT, actions at the end, no markers |
| L-attributed SDD on a grammar with no left recursion | markers carry the inherited values; read them with `$0` |
| Inherited copy of a value that is always at a known depth (declarations) | no marker: read it below the body with `$0` |
| Marker needed at the front of a left-recursive production | conflicts: rewrite the grammar, or use a top-down parser |

### Removing left recursion from a scheme

<!-- teaches: left-recursion-sdt = left recursion in a translation scheme -->
Chapter 3 removed left recursion so that a top-down parser could work, and promised (§3.3) that the translation would put left associativity back. Here is the general recipe, for a left-recursive pair with one synthesized attribute (Dragon Book 5.4.4):

```text
A → A₁ Y { A.a = g(A₁.a, Y.y) }
A → X    { A.a = f(X.x) }
```

The grammar part becomes `A → X R`, `R → Y R | ε`, as in §3.3. The attribute is split in two: an inherited `R.i` that carries the result so far down the new right-leaning spine, and a synthesized `R.s` that carries the final answer back up:

```text
A → X { R.i = f(X.x) } R { A.a = R.s }
R → Y { R₁.i = g(R.i, Y.y) } R₁ { R.s = R₁.s }
R → ε { R.s = R.i }
```

Read it as a recipe: what the old `A → X` computed becomes the start value `R.i`; each `Y` applies `g` to the value so far *before* going further down, which is exactly the left-to-right order the left-recursive tree had; and at ε the answer turns round. T' of §5.3 was this recipe with g = multiplication.

Walk it on subtraction, where order matters. Start from `E → E₁ - T { E.val = E₁.val − T.val } | T { E.val = T.val }`. Here A = E, X = T, Y = `- T`, f is "copy" and g(a, y) = a − y:

```text
E → T { R.i = T.val } R { E.val = R.s }
R → - T { R₁.i = R.i − T.val } R₁ { R.s = R₁.s }
R → ε { R.s = R.i }
```

<!-- fsm: id=leftrec-tree
title: 10 - 4 - 3 after left recursion is removed: R.i carries the running result
kind: tree
dir: TB
shape: box
ordering: out
hot: R R1 R2
node E: E.val = R.s = 3
node T10: T.val = 10
node R: R.i = 10  ↓\nR.s = 3   ↑
node m1: -
node T4: T.val = 4
node R1: R₁.i = 10 - 4 = 6  ↓\nR₁.s = 3           ↑
node m2: -
node T3: T.val = 3
node R2: R₂.i = 6 - 3 = 3  ↓\nR₂.s = 3          ↑
node eps: ε
E -> T10
E -> R
R -> m1
R -> T4
R -> R1
R1 -> m2
R1 -> T3
R1 -> R2
R2 -> eps
-->

![Tree, top to bottom. R holds R.i = 10  ↓; R.s = 3   ↑. R1 holds R₁.i = 10 - 4 = 6  ↓; R₁.s = 3           ↑. R2 holds R₂.i = 6 - 3 = 3  ↓; R₂.s = 3          ↑. E holds E.val = R.s = 3. T10 holds T.val = 10. m1 holds -. T4 holds T.val = 4. m2 holds -. T3 holds T.val = 3. eps holds ε. E goes to T10. E goes to R. R goes to m1. R goes to T4. R goes to R1. R1 goes to m2. R1 goes to T3. R1 goes to R2. R2 goes to eps. R R1 R2 are highlighted.](fig/05-syntax-directed-translation/leftrec-tree.svg)

*Figure 5.4d: The right-leaning tree still subtracts left to right: R.i is 10, then 6, then 3, and the 3 comes back up unchanged. Computing the value from the tree's shape alone gives 10 − (4 − 3) = 9, the wrong answer of §4.7.*

For `10 - 4 - 3`: R.i starts at 10; the first `- 4` makes R₁.i = 6; the second `- 3` makes R₂.i = 3; at ε, R₂.s = 3, and 3 is handed up to E.val. That is (10 − 4) − 3 = **3**. As recursive descent, the inherited attribute is a parameter, as in §5.3:

<!-- code: id=rsub mode=fragment -->
```c
int R(int inh) {                     /* inh = R.i                      */
    if (*p == '-') {                 /* R -> - T R1                    */
        p++;
        int t = num();
        return R(inh - t);           /* R1.i = R.i - T.val; R.s = R1.s */
    }
    return inh;                      /* R -> e : R.s = R.i             */
}
int E(void) { return R(num()); }     /* R.i = T.val; E.val = R.s       */
```

Compiled with gcc, it printed 3 for `10-4-3` and 6 for `20-7-5-2`. The same scheme with markers and `$0` in Bison, built like `tp.y`, had no conflict and printed `= 3` and `= 6`.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/rsub.c (gcc 13): 10-4-3 = 3, 20-7-5-2 = 6; scratch/ch05/upd/bison/rsub.y (Bison 3.8.2, markers + $0): no conflicts, = 3, = 6; leftrec.py: R.i 10, 6, 3; naive right-recursive rule 9" h=7889cfe4 -->

Now the tempting shortcut. Someone removes the left recursion from the grammar by flipping it, `E → T - E₁ | T`, and keeps the rule's shape: `E.val = T.val − E₁.val`. The grammar is fine and the parser is happy, but the tree now groups to the right, and the rule follows the tree: 10 − (4 − 3) = **9**. It is the very answer Bison printed in §4.7 for `10 - 4 - 3` when the conflict defaulted to shift, and for the same reason: the subtraction was grouped to the right. A right-leaning tree can only give a left-to-right answer if an inherited attribute carries the running result down it.

### Make the mistakes

**Running actions in leftmost-derivation order.** For a bottom-up parse, someone writes the derivation from S downwards and fires the actions in that order: for the classic above, the outer S → x x W first, printing 1 first. The real first print is 2: the innermost production is the first one *finished*. Use the reductions, or the tree walk with actions as leaves, never the order of a top-down derivation.

**Trusting what an operator looks like.** The invented operators above were built to trap exactly this. Seeing `#` compute a product, a hurried reader gives it the precedence of `*` and works out `2 # 3 & 5 # 6 & 4` as `(2 × 3) + (5 × 6) + 4` = 40. The grammar puts `&` lower in the tree, so `&` binds tighter, and the answer is 160. Precedence comes from the grammar's levels, never from what an operator computes or looks like.

### Why schemes, and what they cost

An SDT is how translation is really written in parser generators: YACC and Bison accept a grammar with actions in braces, and the actions are C code. The scheme is the cheapest way to get output during the parse, with no tree kept. The price is the one you just saw: an action's position is part of the grammar, and for an LR parser a badly placed action is a new conflict. Any S-attributed SDD can be written as a postfix SDT with every action at the end, and so costs nothing. An L-attributed SDD needs actions inside bodies: natural for a top-down parser; on a bottom-up one they become markers, which are safe on a grammar without left recursion and break one with it, unless a copy can be read below the body with `$0` (Dragon Book 5.4.1 and 5.4.5).

> **GATE radar.** "What does this SDT print for this input?" appears almost every year. Draw the tree by the grammar's precedence, put the actions in as leaves, and walk. Two minutes, no reductions to remember.

**Check yourself**


<!-- q: idea=sdt-scheme type=predict -->
1. With the postfix scheme above, what does `( 1 + 2 ) * 3` print? (Add `F → ( E )` with no action.)

<details>
<summary>Answer</summary>

Inside the brackets: `1`, `2`, `+`. Then `3`, then `*`. Output: **`1 2 + 3 *`**. Brackets print nothing; they only shape the tree.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/check2.py: postfix SDT on ( 1 + 2 ) * 3 -> 1 2 + 3 *" h=2de48961 -->

</details>

<!-- q: idea=sdt-scheme type=predict wrong="the usual precedence of * and + applies" -->
2. GATE style. The scheme is `E → E₁ * T { print('1') } | T`, `T → T₁ + F { print('2') } | F`, `F → num { print('3') }`. What does a bottom-up parser print for `2 * 3 + 4`?

<details>
<summary>Answer</summary>

Read the grammar, not the symbols: `*` is at the E level (lower), `+` at the T level (higher). So the tree is `2 * (3 + 4)`. Reductions: F → 2 (print 3), T → F, E → T, F → 3 (print 3), T → F, F → 4 (print 3), T → T₁ + F (print 2), E → E₁ * T (print 1). Output: **33321**. The three 3s are the three numbers; the 2 is the addition, done first; the 1 is the multiplication, done last.

</details>

<!-- q: idea=embedded-action type=decide -->
3. A small Bison grammar has `stmt : IF '(' ID ')' stmt | IF '(' ID ')' stmt ELSE stmt | OTHER ;`. Bison 3.8.2 reports 1 shift/reduce conflict: the dangling else of §3.2, settled by shifting. Someone adds an action to the first production only: `IF '(' ID ')' { start_block(); } stmt`. Now Bison reports 2 shift/reduce conflicts and calls the action's rule useless. Explain, and suggest a fix.

<details>
<summary>Answer</summary>

The action becomes a marker nonterminal that must be reduced right after `)`. The second production reduces nothing there. So after `IF ( ID )`, with the first token of a statement next (`IF` or `OTHER` in this grammar), the parser must choose between reducing the marker and shifting the token: a shift/reduce conflict on each of those tokens. Bison's default is to shift, so the marker is never reduced and `start_block()` never runs: that is what "useless" means. Fix: give both productions the same prefix, carrying the action once, in its own nonterminal: `if_head : IF '(' ID ')' { start_block(); } ;` and `stmt : if_head stmt | if_head stmt ELSE stmt | OTHER ;`. Now the action runs at the reduction of `if_head`, which both productions share, and Bison 3.8.2 is back to the single dangling-else conflict.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/if1.y if2.y if3.y, Bison 3.8.2: 1 s/r; 2 s/r + rule useless; 1 s/r. sdt_eval.py: 5.4 Q2 prints 33321" h=3134e84f -->

</details>

<!-- q: idea=lsdd-to-sdt type=apply wrong="every action goes at the end of the body" -->
4. Turn this L-attributed SDD into a scheme: `S → A B C` with the rules `B.i = A.s`, `C.i = B.s + S.i` and `S.s = C.s`.

<details>
<summary>Answer</summary>

`S → A { B.i = A.s } B { C.i = B.s + S.i } C { S.s = C.s }`. Each inherited action goes immediately before its symbol: B.i once A is finished, C.i once B is finished (S.i, the head's inherited attribute, is known from the start). The head's synthesized S.s goes at the end. Putting all three at the end, as in a postfix SDT, is the usual slip: B would then be parsed before B.i exists.

</details>

<!-- q: idea=marker-nonterminal type=decide wrong="markers always break a list grammar" -->
5. Write the declaration list right-recursively instead, `L → id , L₁ | id`, and put the marker where the placement rule says: Bison `L : ID ',' { addType($1, $0); $$ = $0; } L | ID { addType($1, $0); } ;` under `D : T L`. Does Bison 3.8.2 report a conflict? In which order are position, initial and rate typed?

<details>
<summary>Answer</summary>

**No conflict.** The marker now sits after `id ,`, so the parser reduces it once it has read the comma, when it knows another identifier follows; nothing has to be guessed in advance. Each marker passes the type on as its own value, so under every L there is either T or a marker holding the type, and `$0` finds it (`yyvsp[-2]` inside the marker, `yyvsp[-1]` in `L : ID`). The types are added **position, initial, rate**, left to right, because the addType for each identifier runs in the marker, before its tail is parsed. Compare the left-recursive version: same job, but there the marker had to go at the front and gave 2 shift/reduce conflicts.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/declr.y, Bison 3.8.2: no conflicts (only -Wall unused value: $3); float position, initial, rate -> addType position, initial, rate, reduce D -> T L; declr.c: tname[yyvsp[-2]] in the marker, tname[yyvsp[-1]] in L : ID" h=b48c4dcf -->

</details>

<!-- q: idea=left-recursion-sdt type=apply wrong="flip the recursion and keep the rule" -->
6. Remove the left recursion from `E → E₁ - T { E.val = E₁.val − T.val } | T { E.val = T.val }` and evaluate `20 - 7 - 5 - 2`. What does the naive flip `E → T - E₁ { E.val = T.val − E₁.val }` give?

<details>
<summary>Answer</summary>

`E → T { R.i = T.val } R { E.val = R.s }`; `R → - T { R₁.i = R.i − T.val } R₁ { R.s = R₁.s }`; `R → ε { R.s = R.i }`. R.i goes 20, 13, 8, 6; at ε, R.s = 6 is handed up: **6** = ((20 − 7) − 5) − 2. The naive flip groups to the right: 20 − (7 − (5 − 2)) = 20 − 4 = **16**.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/rsub.c: 20-7-5-2 = 6; leftrec.py: naive right-recursive 16" h=24378ca0 -->

</details>

## 5.5 Type checking and type expressions

### Where did the inttofloat come from?

In chapter 1, desk 3 looked at `position = initial + rate * 60` and slipped an `inttofloat` in front of the `60`. Not in front of `rate`, not around the whole sum: exactly there. And if someone writes `x % 2` with a float `x`, a C compiler refuses the program before it ever runs. Both are the work of the **type checker**, the semantic analyzer's main job. This section shows that it is one more SDD of the kind you have been writing all chapter, with `type` in the backpack instead of `val`, and then gives the pieces an exam expects: how types are written down, when two types are the same, the rules for each kind of expression and statement, automatic conversions, and how much storage a declared type needs.

### Types travel up the tree like values

<!-- teaches: type-checking = type checking -->
**Type checking** makes sure that every operator and every statement gets operands of types it accepts (Dragon Book 6.5). The collection of rules that say which types are acceptable where, and what type each construct then has, is the language's **type system**. Each expression node gets a synthesized attribute `type`; a leaf's type comes from the lexer (`60` is an integer) or from the symbol table (`rate` was entered as float by §5.1's `addType`). A first rule, for `+`:

```text
E → E₁ + E₂  { if E₁.type = integer and E₂.type = integer then E.type = integer
               else if both are numeric then E.type = float   (convert the integer one)
               else type_error() }
```

The rule for `*` has the same shape. Run them on the running line. The types climb the expression's tree exactly as `val` climbed in §5.2:

<!-- fsm: id=typecheck-tree
title: Type checking position = initial + rate * 60
kind: tree
dir: TB
shape: box
ordering: out
hot: conv
node asg: =  : float
node pos: position : float
node plus: +  : float
node ini: initial : float
node mul: *  : float\n(float × integer: widen)
node rate: rate : float
node conv: inttofloat : float\n(inserted here)
node sixty: 60 : integer
asg -> pos
asg -> plus
plus -> ini
plus -> mul
mul -> rate
mul -> conv
conv -> sixty
-->

![Tree, top to bottom. conv holds inttofloat : float; (inserted here). asg holds =  : float. pos holds position : float. plus holds +  : float. ini holds initial : float. mul holds *  : float; (float × integer: widen). rate holds rate : float. sixty holds 60 : integer. asg goes to pos. asg goes to plus. plus goes to ini. plus goes to mul. mul goes to rate. mul goes to conv. conv goes to sixty. conv is highlighted.](fig/05-syntax-directed-translation/typecheck-tree.svg)

*Figure 5.5a: The leaves get their types from the symbol table and the lexer; every operator node computes its type from its children. The only node where an integer meets a float is the `*`, so that is where the one inttofloat goes, wrapped around the integer child.*

At the `*` the children are float and integer: both numeric, not both integer, so the result is float, and the integer side must be converted. The checker records that by putting a conversion node above `60`, which is where desk 3's `inttofloat` came from. At the `+` both children are already float, and nothing more is inserted.

Change one thing: declare `rate` as `int`. Now both children of `*` are integers, the product is an integer, no conversion is inserted there, and the meeting of integer and float happens one level up, at the `+`. gcc agrees. Asked to dump its first internal form (`-fdump-tree-gimple`) for `initial + rate * 60` with `int rate`, it wrote `_1 = rate * 60; _2 = (float) _1;` and then added `initial + _2`: the conversion sits on the product. With a float `rate` and an `int k` in place of 60 it wrote `_1 = (float) k; _2 = rate * _1;`: the conversion sits exactly at the `*`.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd coerce.c, coerce2.c, gcc 13 -fdump-tree-gimple: int rate -> _1 = rate * 60; _2 = (float) _1; initial + _2; float rate, int k -> _1 = (float) k; _2 = rate * _1" h=751624a2 -->

**Static and dynamic checking.** Checking done by the compiler, as above, is **static checking**; checking done while the program runs is **dynamic checking**. Some checks can only be dynamic: whether `a[i]` is inside the array depends on the value of `i`, which the compiler usually cannot know. Java checks array bounds at run time and raises an exception; C does not check them at all (gcc compiles `int a[10]; a[12] = 1;` without an error).

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/st.c, bounds.c, gcc 13 -Wall: a[12] = 1 on int a[10] compiles with no error; % on float, too few arguments, break outside a loop are errors" h=c8831d16 -->

**Sound and strongly typed.** A type system is **sound** if a program that passes the static checks can never have a type error at run time; such a program needs no run-time type checks. A language implementation is **strongly typed** if its compiler guarantees that the programs it accepts will run without type errors (Dragon Book 6.5). C is not strongly typed in this sense: through a union a program can store a float and read its bits back as an int, and gcc compiles it without a warning (storing 1.0 and reading the int gave 1065353216).

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/un.c, gcc 13 -Wall -Wextra: union U { float f; int i; } compiles with no warning; u.f = 1.0f, u.i printed 1065353216. Definitions of sound and strongly typed: Dragon Book 6.5" h=1306bd2d -->

### Type expressions

<!-- teaches: type-expression = type expression -->
To check types the compiler must write them down. It uses **type expressions** (Dragon Book 6.3.1), built like arithmetic expressions:

- a **basic type** is a type expression: `boolean`, `char`, `integer`, `float`, `void` (`void` means "no value", the type of a statement);
- a **type name**, such as a `typedef` name, is a type expression;
- a **type constructor** applied to type expressions gives a type expression:
  - `array(n, t)`: an array of n elements of type t;
  - `pointer(t)`: a pointer to a t;
  - `s × t`: a pair, used for the list of a function's parameters (× groups to the left and binds tighter than →);
  - `s → t`: a function from s to t;
  - `record(...)`: a record (C `struct`) with named fields, written as a product of (name × type) pairs.

Some C declarations, translated. Read a C declarator from the name outwards: suffixes `[]` and `()` before prefixes `*`, and brackets first.

| C declaration | Type expression |
|---|---|
| `int a[3][4]` | array(3, array(4, integer)) |
| `int f(char, int)` | char × integer → integer |
| `struct { int n; char c; } s` | record((n × integer) × (c × char)) |
| `char *(*h)(int)` | pointer(integer → pointer(char)) |

The last one is the hard kind. Start at `h`: the brackets say `*h` first, so h is a pointer. To what? To the thing with `(int)` after it: a function taking an integer. Returning what? The `char *` in front: a pointer to char. gcc accepted `h = hh` for a function declared `char *hh(int)`, which is only legal if the two types match.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/tq.c, gcc 13: h = hh accepted for char *(*h)(int), char *hh(int); types.c: sizeof a = 48, sizeof a[0] = 16 for int a[3][4]" h=52abd68b -->

A type expression is a tree, with the constructor at each inner node and basic types at the leaves:

<!-- fsm: id=type-trees
title: Two type expressions as trees
kind: tree
dir: TB
shape: box
ordering: out
node A1: array
node n3: 3
node A2: array
node n4: 4
node i1: integer
node fn: →
node x: ×
node ch: char
node i2: integer
node i3: integer
A1 -> n3
A1 -> A2
A2 -> n4
A2 -> i1
fn -> x
fn -> i3
x -> ch
x -> i2
-->

![Tree, top to bottom. A1 holds array. n3 holds 3. A2 holds array. n4 holds 4. i1 holds integer. fn holds →. x holds ×. ch holds char. i2 holds integer. i3 holds integer. A1 goes to n3. A1 goes to A2. A2 goes to n4. A2 goes to i1. fn goes to x. fn goes to i3. x goes to ch. x goes to i2.](fig/05-syntax-directed-translation/type-trees.svg)

*Figure 5.5b: array(3, array(4, integer)) and char × integer → integer drawn as trees. Children are in order: an array's length before its element type, a function's parameters before its result. Comparing two types means comparing two such trees.*

### When are two types the same?

<!-- teaches: type-equivalence = structural equivalence, name equivalence -->
"Do the operand's type and the parameter's type match?" needs a precise "same". There are two answers.

Two type expressions are **structurally equivalent** if they are the same basic type, or the same constructor applied to structurally equivalent arguments. The test is a walk over the two trees of Figure 5.5b, side by side (Dragon Book 6.3.2):

```text
sequiv(s, t):
    if s and t are the same basic type:            return true
    if s = array(n1, s1) and t = array(n2, t1):    return n1 = n2 and sequiv(s1, t1)
    if s = s1 × s2 and t = t1 × t2:                return sequiv(s1, t1) and sequiv(s2, t2)
    if s = pointer(s1) and t = pointer(t1):        return sequiv(s1, t1)
    if s = s1 → s2 and t = t1 → t2:                return sequiv(s1, t1) and sequiv(s2, t2)
    otherwise:                                     return false
```

A type name is first replaced by the type it stands for, then the walk runs. Under **name equivalence**, a type name stands only for itself: two types are equivalent only if they are the same basic type or carry the same name. In Pascal-like notation:

```text
type Row = array [1..10] of integer;
var  p : Row;   q : Row;   r : array [1..10] of integer;
```

Structurally, p, q and r all have the same type. By name, p and q have the type `Row`, while r's type has no name at all, so `p := r` is an error under name equivalence.

C does both, which is why the language makes a good test. A `typedef` does not make a new type, only a new name for an old one: after `typedef int A; typedef int B;`, the lines `A x = 1; B y = x;` compile, and gcc reports the type of `x` as plain `int`. But `struct` types are compared by their names (tags): `struct P { int x; }` and `struct Q { int x; }` have identical members, and still gcc rejects `q = p` with `incompatible types when assigning to type 'struct Q' from type 'struct P'`.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/types.c, struct.c, gcc 13: typedef A, B: B y = x compiles, _Generic(x) = int; struct P/Q with identical members: error: incompatible types when assigning to type 'struct Q' from type 'struct P'" h=8cc7d628 -->

### The checking rules, one construct at a time

The semester-exam checker is written for a small language with these declarations and expressions (Dragon Book first edition §6.2): `T → char | integer | array [ num ] of T | ↑ T`, where `↑T` means pointer to T and `E↑` means "follow the pointer E" (C's `*E`). A declaration `id : T` enters `T.type` into the symbol table with `addType`, as in §5.1. Then every expression gets a synthesized `type`:

| Production | Semantic rule |
|---|---|
| E → **literal** | E.type = char |
| E → **num** | E.type = integer |
| E → **id** | E.type = lookup(**id**.entry) |
| E → E₁ **mod** E₂ | E.type = if E₁.type = integer and E₂.type = integer then integer else type_error |
| E → E₁ [ E₂ ] | E.type = if E₂.type = integer and E₁.type = array(s, t) then t else type_error |
| E → E₁ ↑ | E.type = if E₁.type = pointer(t) then t else type_error |
| E → E₁ ( E₂ ) | E.type = if E₂.type = s and E₁.type = s → t then t else type_error |

Each rule says what it needs from the children and what it hands up; `type_error` is handed up when the need is not met, and the compiler reports it. Notice that the rules for `[ ]`, `↑` and `( )` take a *constructor* apart: indexing an array(s, t) gives a t, following a pointer(t) gives a t, calling an s → t with an s gives a t.

Statements have no value, so they get the type `void` when they are correct:

| Production | Semantic rule |
|---|---|
| S → **id** := E | S.type = if **id**.type = E.type then void else type_error |
| S → **if** E **then** S₁ | S.type = if E.type = boolean then S₁.type else type_error |
| S → **while** E **do** S₁ | S.type = if E.type = boolean then S₁.type else type_error |
| S → S₁ ; S₂ | S.type = if S₁.type = void and S₂.type = void then void else type_error |

Walk one. Declare `i : integer; a : array [10] of ↑integer; c : char`, and check `a[i]↑ mod 2`:

| Node | Children's types | Rule | type |
|---|---|---|---|
| `a` | | lookup | array(10, pointer(integer)) |
| `i` | | lookup | integer |
| `a[i]` | array(10, pointer(integer)), integer | index is integer, E₁ is array(s, t) with t = pointer(integer) | pointer(integer) |
| `a[i]↑` | pointer(integer) | E₁ is pointer(t), t = integer | integer |
| `2` | | num | integer |
| `a[i]↑ mod 2` | integer, integer | both integer | **integer** |

Now `a[c]`: the index is char, so the `[ ]` rule hands up **type_error**. And `a↑`: `a` is an array, not a pointer, so **type_error**. The statement `while i do i := 2` fails too: the assignment is fine (void), but the condition is an integer, not a boolean. A checker written from these rules gave exactly these answers.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/tc.py: a[i]^ mod 2 -> integer (steps as tabled); a[c] -> type_error; a^ -> type_error; while i do i := 2 -> type_error; f(i)^ -> char for f : integer -> pointer(char)" h=6665408d -->

### Coercions: widening, max and widen

<!-- teaches: coercion-widening = coercion -->
The `+` rule above had only two numeric types. Real languages have a ladder of them, and a value may be converted only *up* the ladder automatically, to a type that can hold every value of the old one (Dragon Book 6.5.2):

<!-- fig: id=widening
title: Widening conversions (Java's primitive types)
kind: flow
dir: right
box byte: byte
box short: short
box char: char
box int: int
box long: long
box float: float
box double: double
byte -> short
short -> int
char -> int
int -> long
long -> float
float -> double
-->
![Flow chart, top to bottom. byte leads to short. char leads to int. short leads to int. int leads to long. long leads to float. float leads to double.](fig/05-syntax-directed-translation/widening.svg)

*Figure 5.5c: A type may be widened to any type reachable by arrows. The higher of two types is the one further along; char and short have no arrow between them, and both widen to int.*

A conversion the compiler inserts on its own is a **coercion** (implicit); one the programmer writes, such as `(float) k`, is a **cast** (explicit). Narrowing, down the ladder, can lose information. Java refuses to do it without a cast; C does it silently on assignment (`int x = d;` with `d = 3.9` stores 3, and gcc says nothing unless asked with `-Wconversion`).

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/narrow.c, gcc 13 -Wall -Wextra: no warning, prints 3; -Wconversion: conversion from 'double' to 'int' may change value. Java narrowing needs a cast: known (JLS 5.2)" h=1431a3d0 -->

The checker needs two helper functions. `max(t₁, t₂)` returns the higher of two numeric types on the ladder. `widen(a, t, w)` takes an address `a` holding a value of type t and returns an address holding it as type w: if t = w it returns `a` unchanged; otherwise it emits a conversion `temp = (w) a` and returns `temp`. The `+` rule, now generating code as it checks, becomes:

```text
E → E₁ + E₂  { E.type = max(E₁.type, E₂.type);
               a₁ = widen(E₁.addr, E₁.type, E.type);
               a₂ = widen(E₂.addr, E₂.type, E.type);
               E.addr = new Temp(); gen(E.addr '=' a₁ '+' a₂); }
```

`addr`, `Temp` and `gen` are chapter 6's (§6.2); here only the shape matters: find the common type first, then convert each side that is below it.

Walk it on C's `d = c + i * f;` with `char c; int i; float f; double d;`. At `*`: max(int, float) = float, so `i` is widened: **1**. At `+`: max(char, float) = float, so `c` is widened: **2**. At `=`: the float sum must become the double `d`: **3**. gcc's GIMPLE for exactly this line has three conversions and no more: `(float) c`, `(float) i` and `(double)` of the sum. (C first promotes a char to int; gcc folded that and the int-to-float step into one conversion.)

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/conv3.c, gcc 13 -fdump-tree-gimple: _2 = (float) c.0_1; _4 = (float) i.1_3; _6 = _4 * f.2_5; _7 = _2 + _6; _8 = (double) _7" h=b69e5b52 -->

### Overloading and polymorphism

<!-- teaches: polymorphism = overloading, parametric polymorphism -->
An **overloaded** symbol has several meanings, chosen by the types around it. `+` adds two integers with one machine instruction and two floats with another; the checker picks the meaning from the operand types it has just computed, and the code generator emits the matching instruction. The two meanings are separate pieces of code that share a name.

A **polymorphic** function is one piece of code that works for arguments of many types. The function that counts the elements of a list does not care what the elements are: in ML-like languages its type is written `∀α. list(α) → integer`, where `α` is a **type variable** that stands for any type. Calling it on a list of integers and on a list of strings uses the same code. This is **parametric polymorphism** (Dragon Book 6.5.4).

The checker in this section does **type synthesis**: it builds the type of an expression from the types of its parts, which must all be declared. Polymorphic languages use **type inference** instead: they work out the type of a construct from the way it is *used*, solving for the type variables (Dragon Book 6.5.4 and 6.5.5 give the algorithm, unification). Inference is beyond this book's exams; knowing the difference is not.

### How big is a declared type?

The symbol table needs one more thing from a declaration: how many bytes the name needs, so that later desks can give it an address. That is its **width**, and it is computed by the same kind of scheme, here for declarations written type-first as in the Dragon Book (`int[2][3] a;` is C's `int a[2][3];`). It uses two global variables, `t` and `w`, to carry the basic type and its width from B down to the bottom of the brackets: an inherited attribute in all but name (Dragon Book 6.3.4):

```text
T → B { t = B.type; w = B.width } C { T.type = C.type; T.width = C.width }
B → int   { B.type = integer; B.width = 4 }
B → float { B.type = float;   B.width = 8 }
C → ε     { C.type = t; C.width = w }
C → [ num ] C₁ { C.type = array(num.value, C₁.type); C.width = num.value × C₁.width }
```

For `int[2][3]`: B gives integer and 4, stored in t and w. C is right-recursive, so the innermost C is the ε at the end: integer, width 4. One level up, `[3]`: array(3, integer), width 3 × 4 = 12. Top level, `[2]`: array(2, array(3, integer)), width 2 × 12 = **24**. The type builds from the inside out, which is the order of Figure 5.5b's left tree.

Then each declaration takes the next free bytes: a running `offset` starts at 0, and for each `T id ;` the scheme does `addType(id, T.type, offset); offset = offset + T.width` (Dragon Book 6.3.5). For `float x; int y; int[2][3] a; char[5] c;` with char 1 byte, the offsets are x 0, y 8, a 12, c 36, and the declarations need 41 bytes. The running case's `float position, initial, rate` gets offsets 0, 8 and 16. These offsets are what the symbol table hands to chapter 7, where every local is found as frame pointer plus its offset.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/widths.py, upd/u3.py: int[2][3] -> array(2, array(3, integer)), 24; float x; int y; int[2][3] a; char[5] c -> 0, 8, 12, 36, total 41; position, initial, rate -> 0, 8, 16" h=9401655d -->

### When it goes wrong

**Reading a C declarator left to right.** `float *m[5]` read left to right sounds like "a pointer to five floats". It is an array of five pointers: `[]` binds tighter than `*`. gcc settles it: `sizeof m` is 40 (five 8-byte pointers), while `float (*pm)[5]`, the real pointer to an array, has `sizeof pm` 8 and `sizeof *pm` 20.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/types.c, gcc 13 x86-64: sizeof m = 40, sizeof pm = 8, sizeof *pm = 20" h=8958e9fe -->

**Assuming C compares typedef names.** An exam answer that says "`typedef int A; typedef int B;` are different types in C" is wrong about C, though right about name equivalence as a concept. Use a Pascal-style example or C structs to show name equivalence.

**Forgetting the last conversion.** Counting the conversions in `d = c + i * f` as 2 forgets that the assignment is an operator too: its two sides must have the same type, and the float sum is widened to double.

> **GATE radar.** Type expressions for C declarations, "which conversion goes where", and the definitions (static/dynamic, coercion, overloading versus polymorphism, structural versus name equivalence) are the usual questions. Semester papers ask for the checking rules of the two tables above, written out, and a walked example.

**Check yourself**

<!-- q: idea=type-expression type=apply -->
1. Write the type expression for `float *m[5]` (an array of 5 pointers to float) and for `int g(int *, char)`.

<details>
<summary>Answer</summary>

`m`: `array(5, pointer(float))`. `g`: `pointer(integer) × char → integer`. A common slip for `m` is `pointer(array(5, float))`, which is a pointer to an array; in C, `[]` binds tighter than `*`.

</details>

<!-- q: idea=coercion-widening type=predict -->
2. Declare `float initial; int rate;`. Where does the checker put the conversion in `initial + rate * 60`, and how many conversions are there?

<details>
<summary>Answer</summary>

One, at the `+`, around the product. `rate * 60` is integer × integer, so its type is integer and nothing is converted there; only the `+` mixes integer with float, so the integer side, the whole product, is widened. gcc's GIMPLE: `_1 = rate * 60; _2 = (float) _1;` then `initial + _2`. If you put it around `60`, you used the running line's types instead of these.

</details>

<!-- q: idea=type-equivalence type=decide wrong="C compares typedef names" -->
3. In C, does `typedef int A; typedef int B; A x = 1; B y = x;` compile? And `struct P {int x;} p; struct Q {int x;} q; q = p;`? Which kind of equivalence does each show?

<details>
<summary>Answer</summary>

The first compiles: typedef names are synonyms, so A and B are both `int`; that is equivalence after names are replaced by what they stand for. The second does not: gcc says `incompatible types when assigning to type 'struct Q' from type 'struct P'`. The members are identical, so the structures are structurally equivalent, but C compares struct types by their tags: name equivalence.

</details>

<!-- q: idea=type-checking type=apply -->
4. With `i : integer; a : array [10] of ↑integer; c : char; f : integer → ↑char`, give the type of `a[i] mod i`, of `f(i)↑` and of `f(c)`.

<details>
<summary>Answer</summary>

`a[i]` is pointer(integer), and `mod` needs two integers: **type_error**. `f(i)`: the argument is integer and f is integer → pointer(char), so pointer(char); `↑` gives **char**. `f(c)`: the argument is char but the parameter is integer, so **type_error**. Each answer comes from one row of the expression table, applied from the leaves up.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/tc.py: a[i] mod i -> type_error; f(i)^ -> char; f(c) -> type_error" h=52648d48 -->

</details>

<!-- q: idea=type-expression type=apply -->
5. With int 4, float 8 and char 1 bytes, give the type expression and width of `float[4][2]`, and the offsets of the declarations `int k; float[4][2] b; char c;`.

<details>
<summary>Answer</summary>

array(4, array(2, float)); width 4 × (2 × 8) = **64**. Offsets: k 0, b 4, c 68; 69 bytes in all. The inner bracket's width is computed first (2 × 8 = 16), because the scheme builds the type from the inside out.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u3.py: float[4][2] -> array(4, array(2, float)), 64; k 0, b 4, c 68, total 69" h=e8116089 -->

</details>

<!-- q: idea=polymorphism type=decide -->
6. A function `length` returns the number of elements of a list, whatever the elements are. Is that overloading or polymorphism? And `+` on integers and on floats?

<details>
<summary>Answer</summary>

`length` is **parametric polymorphism**: one definition, with type `∀α. list(α) → integer`, the same code for every α. `+` is **overloading**: two different operations (integer add, float add) under one symbol, chosen by the operand types. The test: one piece of code for all types, or one name for several pieces of code?

</details>

## 5.6 Practice: run the translator by hand

You can now attach semantic rules to a grammar, tell synthesized from inherited attributes, annotate a parse tree, order evaluation with a dependency graph, classify SDDs as S- or L-attributed, run them on an LR value stack or by recursive descent, turn an L-attributed SDD into a scheme, predict what a scheme prints, and check the types of expressions and statements.

**Revise this**

- Classify each attribute in an SDD as synthesized or inherited (§5.1).
- Annotate a parse tree and give the final value (§5.2).
- Find an evaluation order from a dependency graph, or a cycle; count the orders (§5.2).
- Decide S-attributed / L-attributed by checking each inherited rule's sources (§5.3).
- Run an S-attributed SDD on the value stack; translate `$k` to `yyvsp[k − r]` (§5.3).
- Run an L-attributed SDD by recursive descent, inherited as parameter, synthesized as return value (§5.3).
- Predict an SDT's output: draw the tree, place actions, walk left to right (§5.4).
- Place the actions of an L-attributed SDD; say when markers work on an LR parser and when `$0` replaces them (§5.4).
- Remove left recursion from a scheme with an inherited "result so far" (§5.4).
- Write type expressions, apply the checking rules, place the coercions, compute widths and offsets (§5.5).

<!-- q: idea=synthesized-attribute type=apply -->
**Task 1 (guided).** Annotate `2 + 3 * 4 n` with the desk calculator. Give every val.

<details>
<summary>Answer</summary>

F.val = 2, T.val = 2, E.val = 2. F.val = 3, T.val = 3, F.val = 4, T.val = 3 × 4 = 12. E.val = 2 + 12 = 14. **Prints 14.** The `*` is lower in the tree, so 12 is computed first.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/sdt_eval.py: 2 + 3 * 4 n -> 14; Task 2 prefix walk -> + 2 * 3 4; Task 3 1101 -> 13; Task 6 a a a c b b b prints 0 1 2 3" h=87d98e95 -->

</details>

<!-- q: idea=embedded-action type=predict unseen="prefix scheme" -->
**Task 2 (guided).** Move each print to the *front* of its body: `E → { print('+') } E₁ + T`, `T → { print('*') } T₁ * F`, `F → num { print(num.val) }`. What does the tree walk print for `2 + 3 * 4`?

<details>
<summary>Answer</summary>

Walking the tree left to right, an action at the front runs before its subtree: `+` (root E), then the left E → T → F prints `2`, then the right T prints `*`, then `3`, then `4`. Output: **`+ 2 * 3 4`**: prefix notation. (A bottom-up parser cannot run these as written. Turning each front action into a marker, `E → M E₁ + T`, `M → ε`, does not rescue it: before reading anything the parser would have to guess how many `M`s to reduce, one per `+` still to come. Bison 3.8.2 reports 4 shift/reduce and 2 reduce/reduce conflicts, calls both actions useless, and the parser it builds prints `2` and then `syntax error` on `2+3*4`. Markers are safe on a grammar without left recursion; §5.4.)
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/pre2.y (pre.y with a lexer), Bison 3.8.2: 4 shift/reduce, 2 reduce/reduce, both prefix rules useless in parser due to conflicts; 2+3*4 prints 2 then syntax error, exit 1" h=c72c3a0b -->

</details>

<!-- q: idea=sdt-scheme type=apply unseen="binary number SDD" -->
**Task 3 (on your own).** SDD for binary numbers: `N → B` {N.val = B.val}, `B → B₁ 0` {B.val = 2 × B₁.val}, `B → B₁ 1` {B.val = 2 × B₁.val + 1}, `B → 1` {B.val = 1}. Evaluate `1101`. Is it S-attributed?

<details>
<summary>Answer</summary>

The tree is left-leaning: B(1) = 1; B(11) = 2·1 + 1 = 3; B(110) = 2·3 = 6; B(1101) = 2·6 + 1 = **13**. All attributes are synthesized: **S-attributed** (and so L-attributed), and it can be evaluated during an LR parse.

</details>

<!-- q: idea=l-attributed type=decide unseen="four-rule SDD" -->
**Task 4 (on your own).** For `A → B C D`: (a) `C.i = B.s`, `D.i = C.s` (b) `B.i = D.s` (c) `A.s = B.s + D.s` (d) `C.i = A.s`. Which make the SDD fail to be L-attributed?

<details>
<summary>Answer</summary>

(a) fine: left siblings. (b) **fails**: D is to B's right. (c) fine: synthesized. (d) **fails**: A.s is a synthesized attribute of the head, which depends on the whole body, including D to C's right.

</details>

<!-- q: idea=inherited-attribute type=apply unseen="Knuth's binary-fraction SDD" wrong="every L-attributed SDD runs in one pass" -->
**Task 5 (on your own).** Knuth's SDD for binary numbers with a point, from the 1968 paper that introduced attribute grammars. The attribute `s` is the scale (the power of 2 a bit is worth), `len` the number of bits in a list, `v` the value:

| Production | Semantic rules |
|---|---|
| N → L₁ . L₂ | N.v = L₁.v + L₂.v; L₁.s = 0; L₂.s = −L₂.len |
| L → L₁ B | L₁.s = L.s + 1; B.s = L.s; L.v = L₁.v + B.v; L.len = L₁.len + 1 |
| L → B | B.s = L.s; L.v = B.v; L.len = 1 |
| B → 0 | B.v = 0 |
| B → 1 | B.v = 2^B.s |

(a) Classify s, len and v. (b) Evaluate `1101.01`. (c) Can one left-to-right pass evaluate it?

<details>
<summary>Answer</summary>

(a) `s` is **inherited**: every rule that defines it (L₁.s, B.s, L₂.s) sits in the production where the owner is in the body. `len` and `v` are **synthesized**. So the SDD is not S-attributed.

(b) Left of the point, L₁.s = 0, and the scale grows by 1 going down the left-leaning list, so the bits of `1101` get scales 3, 2, 1, 0 from left to right: 8 + 4 + 0 + 1 = 13. Right of the point, L₂.len = 2, so L₂.s = −2: the bits of `01` get scales −1 and −2: 0 + 0.25. N.v = **13.25**.

(c) **No.** L₂.s = −L₂.len uses L₂'s *own* synthesized attribute, and len is only known after the whole of L₂ has been read; but s must go *down into* L₂ from the start. The rule passes the letter of §5.3's definition (an attribute of Xᵢ itself, with no cycle: len never depends on s), yet it needs L₂ read twice: once to count the bits, once to give them their scales. Evaluate it with the dependency graph of §5.2, or in two passes. This is the own-attribute clause of §5.3 in action, and the reason exam questions about "one pass" are about the L condition *without* that clause.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/knuth.py: 1101.01 -> 13.25" h=406ffedb -->

</details>

<!-- q: idea=embedded-action type=recall look="the Bison manual, section 'Mid-Rule Actions', or the .output file that bison -v writes" -->
**Task 6 (find it yourself).** §5.4 said a generator turns a mid-rule action into a hidden marker nonterminal with an empty production. Find out what Bison actually *names* that nonterminal, using the tool rather than this book: either read the "Mid-Rule Actions" section of the Bison manual, or write a one-line grammar such as `e : NUM { } '+' NUM ;`, run `bison -v` on it, and read the grammar listed at the top of the `.output` file it writes. Then find how the manual lets you give the marker's value a name of your own.

<details>
<summary>Answer</summary>

Bison names them `$@1`, `$@2`, ... in order. For the one-line grammar, Bison 3.8.2 listed:

```text
    1 $@1: %empty
    2 e: NUM $@1 '+' NUM
```

which is exactly the rewrite of §5.4: a marker with an empty body, placed where the action was. When the action sets a value (`$$ = ...`), Bison 3.8.2 listed the marker as `@1` instead of `$@1`. To use that value by a name of your own, the manual's "named references" let you write the name in brackets after the action, as in `e : NUM { $$ = 1; }[x] '+' NUM { $$ = $x; } ;`, which Bison 3.8.2 accepted without a warning.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/g5.y (.output: $@1: %empty, e: NUM $@1 '+' NUM), g6.y/g7.y ($$ set: @1), g4.y ([x] named reference: no warning), Bison 3.8.2 -Wall" h=2379d06b -->

</details>

<!-- q: idea=sdt-scheme type=build unseen="count-and-print scheme" -->
**Task 7 (chapter project).** Scheme: `S → a S₁ b { S.n = S₁.n + 1; print(S.n) }`, `S → c { S.n = 0; print(S.n) }`. Trace `a a a c b b b` with a bottom-up parser: give the order of reductions, the value of n at each, and the full output. You are done when the checklist is yes.

<!-- checklist: id=count-scheme -->
- [ ] The parse tree has four S nodes, nested.
- [ ] The first reduction is `S → c`.
- [ ] Each later reduction uses the n of the S directly inside it.
- [ ] The output has exactly four numbers.
- [ ] The last number printed equals the number of `a`s.

<details>
<summary>Answer</summary>

Reductions, innermost first: `c` → S (n = 0, prints 0); `a S b` → S (n = 1, prints 1); again (n = 2, prints 2); again (n = 3, prints 3). Output: **0 1 2 3**. The attribute n is synthesized, so the scheme is postfix and S-attributed; it counts how many `a ... b` pairs wrap around the `c`.

</details>

## 5.7 Question bank

This bank is for the week before the exam. Its SDDs, schemes and inputs are new: none of them is worked earlier in the chapter, so you cannot answer from memory of an example. A few deliberately build on the chapter's own material (the desk calculator, the declaration SDD, the SLR table of §4.3, the type checker of §5.5) and ask something the text did not. The GATE items follow the three GATE formats (MCQ, MSQ, NAT); §12.1 explains how each is marked, and §12.4 has a further solved set on this chapter. The semester items come in two sizes: short answers worth 2 to 5 marks, and long answers worth 10 to 16, each with the skeleton to write first and a full model answer.

Each question shows its format, marks, difficulty (★ quick, ★★ standard, ★★★ the kind that separates the top of the class) and the section it tests. Every answer gives the result, the method and the trap: the wrong answer an examiner hopes you will choose, and why it is tempting. Every number here was computed by a program, a Bison run or a gcc run, not by hand. Write your answer before you open one.

### GATE-style: MCQ (one correct option)

<!-- q: idea=dependency-graph type=apply wrong="the arrow runs from the user to what it uses" -->
**Q1** (MCQ, 1 mark, ★, §5.2) The semantic rule `L₁.inh = L.inh` puts which edge into the dependency graph?

- (A) L₁.inh → L.inh
- (B) L.inh → L₁.inh
- (C) both edges
- (D) none: a copy rule adds no edge

<details>
<summary>Answer</summary>

**(B).** An edge runs from the value computed first to the value whose rule uses it, the direction the information flows. Trap (A): drawing "L₁.inh uses L.inh" as an arrow from the user, the backwards arrow of §5.2; a topological order of that graph would compute L₁.inh before its source. (D): a copy is still a dependency; L₁.inh cannot be known before L.inh.

</details>

<!-- q: idea=synthesized-attribute type=apply wrong="a type written at the end can still be passed down" -->
**Q2** (MCQ, 2 marks, ★★, §5.1) In the type-at-the-end SDD (Pascal style, `x, y : real`), one production has the rules `L → , id L₁ { X₁.type = X₂.type; addType(id.entry, X₃.type) }`. Which choice of X₁, X₂, X₃ is correct?

- (A) L, L₁, L₁
- (B) L₁, L, L
- (C) L₁, L, L₁
- (D) L₁, T, L

<details>
<summary>Answer</summary>

**(A).** The type sits at the bottom right of the tree and climbs, so the head L takes it from its child L₁ (synthesized), and this production's identifier is typed from L₁.type, which is known as soon as L₁ is finished. (B) and (C) pass the type down from L to L₁, but nothing above L₁ knows the type: it is written below. (D): T is not a symbol of this production, and a rule may only use symbols of its own production.

</details>

<!-- q: idea=dependency-graph type=decide wrong="checking one chain is enough" -->
**Q3** (MCQ, 2 marks, ★★, §5.2) The dependency graph of `3 * 5` under the T → F T' SDD of §5.3 has the nodes 1 = digit.lexval (3), 2 = digit.lexval (5), 3 = F.val (3), 4 = F.val (5), 5 = T'.inh, 6 = T₁'.inh, 7 = T₁'.syn, 8 = T'.syn, 9 = T.val, and the edges 1→3, 2→4, 3→5, 5→6, 4→6, 6→7, 7→8, 8→9. Which is **not** a valid evaluation order?

- (A) 1 2 3 4 5 6 7 8 9
- (B) 1 3 5 2 4 6 7 8 9
- (C) 2 4 1 3 5 6 7 8 9
- (D) 1 3 2 5 6 4 7 8 9

<details>
<summary>Answer</summary>

**(D).** It computes 6 (T₁'.inh = T'.inh × F.val) before 4 (F.val = 5): the edge 4→6 points backwards. (A), (B) and (C) respect all eight edges. Trap: checking only the chain 1-3-5-6-7-8-9 and forgetting that 6 has a second parent, 4. A program that lists all orders of this graph finds 10 (Q16).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/bank.py: T' graph for 3*5: (A), (B), (C) valid, (D) invalid; 10 orders" h=84f5322d -->

</details>

<!-- q: idea=l-attributed type=decide wrong="a synthesized attribute may not use a right sibling" -->
**Q4** (MCQ, 2 marks, ★★, §5.3) An SDD has the production `X → P Q R` with the rules (i) Q.i = P.s + X.i, (ii) R.i = Q.i, (iii) P.i = R.s, (iv) X.s = P.s + R.s. Removing which single rule makes it L-attributed?

- (A) (i)
- (B) (ii)
- (C) (iii)
- (D) (iv)

<details>
<summary>Answer</summary>

**(C).** (iii) gives P an inherited value from R, its right sibling: P is parsed before R. (i) uses a left sibling and the head's inherited attribute, (ii) a left sibling, both allowed. (iv) is synthesized. Trap (D): "X.s uses R, which is on the right": a synthesized attribute of the head may use any child, because it runs after the whole body.

</details>

<!-- q: idea=embedded-action type=predict wrong="every action fires at its production's reduction" -->
**Q5** (MCQ, 2 marks, ★★, §5.4) The scheme `S → a { print("1") } S b { print("2") } | c { print("3") }` is run on `a a c b b`. The output is

- (A) 11322
- (B) 31212
- (C) 32211
- (D) 12312

<details>
<summary>Answer</summary>

**(A).** Walk the tree with the actions as leaves: each `a` is followed at once by its `{1}`, so the two 1s come first; then `c` and its `{3}`; then each `b` closes its S with `{2}`. Bison 3.8.2 builds this with no conflict (the marker after `a` is reduced once `a` is read, when the next token is known) and the parser printed `11322`. Trap (B): treating both actions of the first production as if they ran at its reduction, after the inner S.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/m5.y, Bison 3.8.2: no conflicts; aacbb prints 11322" h=3a861da5 -->

</details>

<!-- q: idea=marker-nonterminal type=decide wrong="markers rescue any scheme" -->
**Q6** (MCQ, 2 marks, ★★★, §5.4) The prefix scheme `e : { printf("+ "); } e '+' t | t ; t : { printf("* "); } t '*' f | f ; f : NUM { printf("%d ", $1); } ;` is given to Bison 3.8.2. What happens?

- (A) the parser prints `+ 2 * 3 4` for `2+3*4`
- (B) the parser prints `2 3 4 * +` for `2+3*4`
- (C) Bison reports conflicts, and the parser prints `2` and then `syntax error` for `2+3*4`
- (D) Bison refuses to write a parser

<details>
<summary>Answer</summary>

**(C).** Bison reports 4 shift/reduce and 2 reduce/reduce conflicts and marks both prefix rules "useless in parser due to conflicts"; it still writes a parser (so not D), and that parser printed `2`, then `syntax error`. Each front action becomes a marker that must be reduced before anything of its production is read, once per operator still to come, which no lookahead can tell. Trap (A): the tree walk of §5.6 Task 2 is right on paper, but an LR parser cannot run it.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/pre2.y, Bison 3.8.2: 4 s/r, 2 r/r, both prefix rules useless; 2+3*4 -> 2 then syntax error" h=ead4a8dd -->

</details>

<!-- q: idea=marker-nonterminal type=decide wrong="bottom-up parsers cannot use inherited attributes" -->
**Q7** (MCQ, 1 mark, ★, §5.3, §5.4) During a bottom-up parse, with marker nonterminals allowed, inherited attributes can be evaluated

- (A) for every SDD
- (B) for L-attributed SDDs, as long as the grammar with the markers is still LR
- (C) only for S-attributed SDDs
- (D) never

<details>
<summary>Answer</summary>

**(B).** Each marker's value is the inherited attribute, read below the body with `$0`; it works on grammars without left recursion (the T' scheme in Bison) and fails when a marker must go at the front of a left-recursive production. (A): a non-L-attributed SDD needs a value from the right, not yet read. (C): S-attributed SDDs have no inherited attributes at all, so "only" makes no sense. (D) is the common belief that §5.4's `tp.y` and `decl.y` disprove.

</details>

<!-- q: idea=value-stack type=apply wrong="$0 is the first symbol of the body" -->
**Q8** (MCQ, 1 mark, ★★, §5.3, §5.4) Bison compiles the action of `s : 'a' 'b' 'c' 'd' { $$ = $2 + $0; } ;` with `$2` and `$0` replaced by

- (A) `yyvsp[2]` and `yyvsp[0]`
- (B) `yyvsp[-2]` and `yyvsp[-4]`
- (C) `yyvsp[-1]` and `yyvsp[-3]`
- (D) `yyvsp[-2]` and `yyvsp[0]`

<details>
<summary>Answer</summary>

**(B).** The body has r = 4 symbols, and `$k` is `yyvsp[k − r]`: `$2` is `yyvsp[-2]`, `$0` is `yyvsp[-4]`, the slot just below the body. The generated line is `yyval = yyvsp[-2] + yyvsp[-4];`. Trap (D): reading `$0` as "the top" or as "the first symbol of the body"; trap (A): counting from the bottom of the stack.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/m8.y, Bison 3.8.2: yyval = yyvsp[-2] + yyvsp[-4]" h=9bece493 -->

</details>

<!-- q: idea=type-expression type=apply wrong="read a C declarator left to right" -->
**Q9** (MCQ, 2 marks, ★★, §5.5) The type expression of `g` in the C declaration `int *(*g[4])(char);` is

- (A) array(4, pointer(char → pointer(integer)))
- (B) pointer(array(4, char → pointer(integer)))
- (C) array(4, char → pointer(pointer(integer)))
- (D) pointer(char → array(4, pointer(integer)))

<details>
<summary>Answer</summary>

**(A).** From the name outwards: `g[4]` first (suffixes bind tighter), so g is an array of 4; `*` inside the brackets: of pointers; `(char)`: to functions taking a char; `int *` in front: returning a pointer to int. gcc agrees: `sizeof g` is 32 (four 8-byte pointers), and `g[0] = fn` compiles for `int *fn(char)`. Trap (B): reading the `*` before the `[4]`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/m9.c, gcc 13 -Wall: g[0] = fn accepted for int *fn(char); sizeof g = 32, sizeof g[0] = 8" h=709e56d8 -->

</details>

<!-- q: idea=type-equivalence type=decide wrong="equal structure means equal names" -->
**Q10** (MCQ, 1 mark, ★, §5.5) `type Vec = array [1..3] of real; Pt = array [1..3] of real; var u : Vec; v : Pt; w : Vec;` Under **name** equivalence, which variables may be assigned to `u`?

- (A) v and w
- (B) w only
- (C) v only
- (D) neither

<details>
<summary>Answer</summary>

**(B).** Only w has the same type name, `Vec`. Under structural equivalence both v and w would do, since all three are array(3, real) (writing the index range 1..3 as its length). Trap (A): answering for structural equivalence.

</details>

<!-- q: idea=polymorphism type=recall -->
**Q11** (MCQ, 1 mark, ★, §5.5) In ML, `fun id x = x` has the type `∀α. α → α`, and `id 3` and `id "abc"` both run the same code. This is an example of

- (A) coercion
- (B) overloading
- (C) parametric polymorphism
- (D) name equivalence

<details>
<summary>Answer</summary>

**(C).** One definition, a type variable α, the same code for every type. (B) would be several separate definitions under one name, chosen by the argument types. (A) is an automatic conversion of a value, which `id` never does.

</details>

<!-- q: idea=dependency-graph type=recall wrong="circularity cannot be tested at all" -->
**Q12** (MCQ, 1 mark, ★, §5.2) Deciding whether an SDD can produce a cyclic dependency graph for *some* parse tree is

- (A) undecidable
- (B) decidable, but the known algorithm takes exponential time
- (C) decidable in linear time
- (D) never needed, because SDDs with inherited attributes are always circular

<details>
<summary>Answer</summary>

**(B)** (Dragon Book 5.1.2). That cost is why compilers keep to S- and L-attributed SDDs, which are free of cycles by construction. Trap (A): "for some tree" sounds like infinitely many trees to try, but the test works on the grammar, not on trees.

</details>

<!-- q: idea=lsdd-to-sdt type=apply wrong="every action goes at the end of the body" -->
**Q13** (MCQ, 1 mark, ★, §5.4) An L-attributed SDD has `A → B C D` with the rule `C.i = B.s`. When it is turned into a translation scheme, the action `{ C.i = B.s }` goes

- (A) before B
- (B) between B and C
- (C) between C and D
- (D) at the end of the body

<details>
<summary>Answer</summary>

**(B).** An action computing an inherited attribute of C goes immediately before C: B is finished there, so B.s is known, and C's subtree has not started. (A) is too early, B.s does not exist yet; (C) and (D) are too late, C would be parsed with C.i unknown. Trap (D): treating every rule like a postfix SDT's.

</details>

### GATE-style: MSQ (one or more correct options)

<!-- q: idea=s-attributed type=decide wrong="L-attributed SDDs are a kind of S-attributed SDD" -->
**Q14** (MSQ, 2 marks, ★★, §5.3) Which statements are true?

- (A) Every S-attributed SDD is L-attributed.
- (B) Every L-attributed SDD is S-attributed.
- (C) In an L-attributed SDD, an inherited attribute of a body symbol may use attributes of the symbols to its left.
- (D) A postfix SDT can be run on an LR parser's value stack with no marker nonterminals.

<details>
<summary>Answer</summary>

**(A), (C), (D).** (A): an S-attributed SDD has no inherited attributes, so the L condition holds vacuously. (C) is half of the definition. (D): every action is at the end of a body, so it runs at the reduction. (B) is the reverse inclusion, false: the declaration SDD is L-attributed but not S-attributed.

</details>

<!-- q: idea=marker-nonterminal type=decide wrong="any action in the middle causes a conflict" -->
**Q15** (MSQ, 2 marks, ★★, §5.4) The Bison grammar `s : a 'p' | a 'q' ; a : 'x' ;` has no conflict. Which of these edits leave it conflict-free in Bison 3.8.2?

- (A) `s : a { } 'p' | a 'q' ;`
- (B) `s : { } a 'p' | a 'q' ;`
- (C) `s : a { } 'p' | a { } 'q' ;`
- (D) `a : 'x' { } ;`

<details>
<summary>Answer</summary>

**(A), (C), (D).** After `a`, the next token, `p` or `q`, tells the parser whether to reduce a marker and which one, even with two different markers (C). (D) is an action at the end of a body, free. (B) needs its marker reduced before anything is read, while the other production shifts `x` straight away; with `x` next the parser cannot choose: 1 shift/reduce conflict, and the marker rule is useless. Trap: rejecting (C) because §5.4's third tiny grammar had a reduce/reduce conflict there; that happened only because both markers were followed by the same token `b`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/s0.y, sA.y to sD.y, Bison 3.8.2: s0, A, C, D no warnings; B 1 shift/reduce conflict, rule useless in parser due to conflicts" h=6a284a76 -->

</details>

<!-- q: idea=type-checking type=decide wrong="array bounds are checked statically" -->
**Q16** (MSQ, 2 marks, ★, §5.5) Which of these does gcc reject at compile time?

- (A) `x % 2` with `float x`
- (B) `a[12] = 1` with `int a[10]`
- (C) `g(1)` where `int g(int, char)` is declared
- (D) `break;` outside any loop or switch

<details>
<summary>Answer</summary>

**(A), (C), (D).** gcc 13 said `invalid operands to binary %`, `too few arguments to function 'g'` and `break statement not within loop or switch`. (B) compiled: whether index 12 is in range is a question about values, left to run time, and C does not check it even then. Trap: thinking a constant index makes bounds checking part of the type system.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/st.c, gcc 13: the three errors quoted; a[12] = 1 compiles" h=939ea3c0 -->

</details>

<!-- q: idea=value-stack type=decide wrong="$1 is the top of the stack" -->
**Q17** (MSQ, 2 marks, ★★, §5.3, §5.4) About the value stack of a Bison parser, which are true?

- (A) The action's `$$` is held in a variable (`yyval`), which is pushed after the body's slots are popped.
- (B) In a production with no action, Bison sets `$$ = $1`.
- (C) In a body of three symbols, `$1` is the top slot of the value stack.
- (D) `$0` reads the slot just below the body.

<details>
<summary>Answer</summary>

**(A), (B), (D).** (A): the generated parser computes `yyval`, pops r slots and pushes `yyval`. (B): `yyval = yyvsp[1-yylen]` runs before every action, the default `$$ = $1`. (D): `$0` is `yyvsp[−r]`, one below `$1`. (C) is backwards: `$1` is the deepest of the three (`yyvsp[-2]`); `$3` is the top.

</details>

<!-- q: idea=sdt-scheme type=decide wrong="moving an action never changes the output" -->
**Q18** (MSQ, 2 marks, ★★, §5.4) Which are true?

- (A) Moving an action to another position in a body can change what a scheme prints.
- (B) Every S-attributed SDD can be written as a postfix SDT.
- (C) Any L-attributed SDD can be run by an LR parser by putting each inherited action just before its symbol, whatever the grammar.
- (D) A terminal may have an inherited attribute set by its parent.

<details>
<summary>Answer</summary>

**(A), (B).** (A): the classic of §5.4 prints 23131, and 11233 with one action moved. (B): put each rule at the end of its body. (C) is false: on the left-recursive declaration grammar the front marker gave 2 shift/reduce conflicts. (D) is false: a terminal's attributes come from the lexer, and no production has a terminal as its head.

</details>

### GATE-style: NAT (type the number)

<!-- q: idea=sdt-scheme type=predict unseen="invented operators # and %" wrong="the operators keep their usual meaning and grouping" -->
**Q19** (NAT, 2 marks, ★★, §5.4) `S → S₁ # T { S.v = S₁.v + 2 × T.v } | T { S.v = T.v }`, `T → F % T₁ { T.v = F.v − T₁.v } | F { T.v = F.v }`, `F → num { F.v = num.val }`. What is S.v for `8 % 3 % 1 # 4 % 2`?

<details>
<summary>Answer</summary>

**10.** `%` is at the T level, so it binds tighter, and its production is right-recursive, so it groups to the right: `8 % (3 % 1)` = 8 − (3 − 1) = 6, and `4 % 2` = 2. Then `#`: 6 + 2 × 2 = 10. Trap: grouping `%` to the left, (8 − 3) − 1 = 4, which gives 4 + 4 = 8.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/bank.py: N1 grammar SLR without conflicts; 8 % 3 % 1 # 4 % 2 = 10" h=673cd479 -->

</details>

<!-- q: idea=dependency-graph type=apply -->
**Q20** (NAT, 2 marks, ★★, §5.2) How many valid evaluation orders does the dependency graph of Q3 have?

<details>
<summary>Answer</summary>

**10.** Before node 6 can run, two chains must finish: 1-3-5 (three nodes) and 2-4 (two nodes). After 6, the chain 6-7-8-9 is fixed. The orders are the ways to interleave a chain of 3 with a chain of 2: choose which 2 of the 5 places hold 2 and 4, C(5, 2) = 10. Trap: 5! = 120, forgetting that each chain keeps its own order.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/bank.py: 10 orders enumerated" h=88f31478 -->

</details>

<!-- q: idea=value-stack type=apply -->
**Q21** (NAT, 2 marks, ★★, §5.3) The SLR parser of §5.3, with its value column, parses `( 1 + 2 ) * ( 3 + 4 )`. How many reductions does it make?

<details>
<summary>Answer</summary>

**17.** Each of the four digits takes F → digit and T → F (8); the first digit of each bracket also takes E → T (2); each `+` gives E → E₁ + T (2); each bracket gives F → ( E ) (2); the first bracket's F becomes T (1); `T → T₁ * F` (1); and E → T at the end (1). The parser also makes 11 shifts and accepts with 21. Trap: 11, the number of shifts (one per token), or forgetting the unit reductions T → F and E → T.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u1.py: ( 1 + 2 ) * ( 3 + 4 ): 11 shifts, 17 reductions, max 6 symbols, accept 21" h=546a620a -->

</details>

<!-- q: idea=sdt-scheme type=predict wrong="only the final value is printed" -->
**Q22** (NAT, 2 marks, ★★, §5.4) The desk calculator is changed so that `T → T₁ * F` also prints T.val and `E → E₁ + T` also prints E.val (each after computing it). What is the sum of all the numbers printed for `1 + 2 * 3 + 4 * 5`, not counting the final print of L → E n?

<details>
<summary>Answer</summary>

**60.** The prints come in reduction order: 2 × 3 = 6 (T), 1 + 6 = 7 (E), 4 × 5 = 20 (T), 7 + 20 = 27 (E). 6 + 7 + 20 + 27 = 60. Trap: 33, from missing the last E → E₁ + T (27); or counting the multiplications only.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/bank.py: N4 prints 6, 7, 20, 27, sum 60, value 27" h=291cd187 -->

</details>

<!-- q: idea=coercion-widening type=apply wrong="an assignment always converts" -->
**Q23** (NAT, 2 marks, ★★, §5.5) With `int i; long l; float f;`, the widening rules (max and widen, Figure 5.5c) insert how many conversions for `f = i * l + f;`?

<details>
<summary>Answer</summary>

**2.** At `*`: max(int, long) = long, so `i` is widened. At `+`: max(long, float) = float, so the product is widened. At `=`: the sum is already float, like `f`, so nothing. gcc's GIMPLE for this line has exactly two: `(long int) i` and `(float)` of the product. Traps: 3, from converting at the assignment by habit; 1, from widening `i` straight to float and forgetting the product.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u4.py (max/widen on the tree): 2; n5.c gcc 13 -fdump-tree-gimple: _2 = (long int) i; _5 = (float) _4; f = _7" h=bb3786e0 -->

</details>

<!-- q: idea=annotated-tree type=apply unseen="binary fraction 11.101" -->
**Q24** (NAT, 2 marks, ★★, §5.2) With the binary-fraction SDD of §5.2's Check yourself 4, what is N.v for `11.101`?

<details>
<summary>Answer</summary>

**3.625.** I(11) = 3. The fraction tree leans right, so start from the last bit: F(1) = 0.5, F(01) = (0 + 0.5)/2 = 0.25, F(101) = (1 + 0.25)/2 = 0.625. Check: 101 in binary is 5, and 5/8 = 0.625. Trap: reading the fraction bits like integer bits.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/knuth.py, bank.py: 11.101 -> 3.625" h=e018afcc -->

</details>

<!-- q: idea=left-recursion-sdt type=apply -->
**Q25** (NAT, 2 marks, ★★, §5.4) With the left-recursion-free subtraction scheme of §5.4, what is R.i at the R node directly above ε when the input is `30 - 8 - 6 - 4 - 2`?

<details>
<summary>Answer</summary>

**10.** R.i starts at 30 and each `- T` subtracts before going down: 30, 22, 16, 12, 10. At ε, R.s = 10 and that is E.val. Trap: 26, the value of the naive right-grouping rule, 30 − (8 − (6 − (4 − 2))).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u4.py: R.i chain 30, 22, 16, 12, 10; naive 26" h=ff4774ef -->

</details>

<!-- q: idea=dependency-graph type=apply wrong="only the addTypes need ordering" -->
**Q26** (NAT, 2 marks, ★★★, §5.2) How many valid evaluation orders does the dependency graph of `int a, b, c, d, e` have, under the declaration SDD of §5.1?

<details>
<summary>Answer</summary>

**945.** 11 instances (T.type, five `inh`, five `addType`) and 10 arrows, forming a tree that hangs from T.type. The sizes of the parts hanging from the spine nodes are 11, 10, 8, 6, 4, 2 (each addType counts 1), so the count is 11! / (11 · 10 · 8 · 6 · 4 · 2) = 39916800 / 42240 = 945. The sequence 1, 3, 15, 105, 945 multiplies by 3, 5, 7, 9. Trap: 5! = 120, ordering only the five addTypes.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u4.py: orders enumerated 1, 3, 15, 105, 945 for 1 to 5 identifiers; formula 945" h=e3491884 -->

</details>

### Semester: short answers

<!-- q: idea=sdt-scheme type=explain -->
**Q27** (4 marks, ★, §5.1, §5.4) Define a syntax-directed definition and a syntax-directed translation scheme. How do they differ? Give one example where the difference changes the result.

<details>
<summary>Answer</summary>

An **SDD** is a context-free grammar in which each symbol has attributes and each production has semantic rules of the form b = f(c₁, ..., c_k), computing one attribute from others of the same production. It says *what* to compute and leaves the order to the dependencies. An **SDT** is a grammar with program fragments (semantic actions) placed at positions inside production bodies; an action runs when the parser reaches its position, so the order is fixed by the text. For values the two say the same thing; for side effects they differ. Example: `S → x x W { print 1 } | y { print 2 }`, `W → S z { print 3 }` prints 23131 for `x x x x y z z`; moving the first action to just after the first `x` gives 11233, with the same tree.

</details>

<!-- q: idea=inherited-attribute type=explain wrong="attributes on the right of the arrow are synthesized" -->
**Q28** (4 marks, ★, §5.1) Distinguish synthesized and inherited attributes, with an example of each. Why can a terminal not have an inherited attribute?

<details>
<summary>Answer</summary>

A **synthesized** attribute of a node is computed by a rule of the production at that node (the node is the head) from its children's attributes and its own: information flows up. Example: `E.val = E₁.val + T.val` in `E → E₁ + T`. An **inherited** attribute of a node is computed by a rule of the production at its *parent* (the node is in the body) from the parent's and siblings' attributes: information flows down or sideways. Example: `L.inh = T.type` in `D → T L`. To classify, find the production whose rule computes the attribute: owner is the head, synthesized; owner is in the body, inherited. A terminal's value is supplied by the lexer with the token (`digit.lexval`), and no production has a terminal as its head; the grammar only *uses* terminal attributes, so they count as synthesized, and no rule in the parent may set one.

</details>

<!-- q: idea=dependency-graph type=explain -->
**Q29** (5 marks, ★, §5.2) What is a dependency graph? How is an evaluation order obtained from it? Give an example of a circular SDD.

<details>
<summary>Answer</summary>

For one annotated parse tree, the **dependency graph** has a node for every attribute instance and an edge b → c whenever the rule that computes c uses b (side effects such as `addType` get a node of their own). An **evaluation order** is any topological sort of it: a listing in which every edge points forward. Each rule then finds its inputs already computed. Example: for `int a, b`, edges T.type → L.inh, L.inh → L₁.inh, L.inh → addType(b), L₁.inh → addType(a), and 3 valid orders. A **circular** SDD: `A → B` with `A.s = B.i` and `B.i = A.s + 1`, which gives edges both ways between A.s and B.i; no order exists. Whether an SDD can produce a cycle for some tree is decidable, but the test takes exponential time.

</details>

<!-- q: idea=l-attributed type=explain -->
**Q30** (5 marks, ★, §5.3) Define S-attributed and L-attributed SDDs, give an example of each, and state the relation between them.

<details>
<summary>Answer</summary>

**S-attributed**: every attribute is synthesized. Example: the desk calculator (`E.val = E₁.val + T.val`, ..., `F.val = digit.lexval`). It can be evaluated bottom-up, at each LR reduction. **L-attributed**: every attribute is synthesized, or is an inherited attribute of a body symbol Xᵢ in `A → X₁ ... Xₙ` that uses only inherited attributes of A, attributes of X₁ ... Xᵢ₋₁ (the symbols to its left), and Xᵢ's own attributes without forming a cycle. Example: the declaration SDD (`L.inh = T.type`, `L₁.inh = L.inh`). It can be evaluated in one depth-first, left-to-right pass, as a recursive-descent parser does. Relation: every S-attributed SDD is L-attributed (the inherited condition holds vacuously), not conversely (Figure 5.3e).

</details>

<!-- q: idea=value-stack type=explain -->
**Q31** (5 marks, ★★, §5.3) How does a bottom-up parser evaluate an S-attributed SDD? Explain with the reduction by `T → T₁ * F`, and say how YACC writes it.

<details>
<summary>Answer</summary>

The LR parser keeps a value stack parallel to its state stack: one slot per grammar symbol on the stack, holding that symbol's synthesized attribute (a token's slot gets the lexer's value). At a reduction by A → β, the |β| top slots hold the attributes of β's symbols, which are exactly what a synthesized attribute of A may use. The parser computes A's attribute, pops |β| slots and pushes the result with A. For `T → T₁ * F`, the top three slots are T₁.val, (nothing for `*`), F.val: `val[top-2] × val[top]` replaces the three, so `3 _ 5` becomes `15`. In YACC: `T : T '*' F { $$ = $1 * $3; }`; `$k` in a body of r symbols is `yyvsp[k − r]`, so Bison writes `yyval = yyvsp[-2] * yyvsp[0];`, and `$$` (yyval) is pushed after the pop. A production without an action gets the default `$$ = $1`.

</details>

<!-- q: idea=marker-nonterminal type=explain -->
**Q32** (5 marks, ★★, §5.4) What are marker nonterminals? Why does a bottom-up parser need them, how do they carry inherited attributes, and when do they fail?

<details>
<summary>Answer</summary>

An LR parser acts only at reductions, so an action in the middle of a body, `A → X { a } Y`, is turned into `A → X M Y` with a new **marker** `M → ε { a }`; reducing the empty M runs the action between X and Y. For an L-attributed SDD, the marker in front of a symbol computes that symbol's inherited attribute and keeps it as its own value on the value stack, just below the symbol; the symbol's productions read it at a fixed place, the slot below their body (`$0` in Bison). Example: the T' scheme in Bison, which printed 30 for `3*5*2` with no conflict. They fail when the parser cannot decide, from one lookahead, whether to reduce a marker: a marker at the front of a left-recursive production must be reduced once per repetition still to come (the prefix scheme: 4 shift/reduce and 2 reduce/reduce conflicts; the declaration list: 2 shift/reduce). Inserting markers into an LL(1) grammar keeps it LL(1), hence LR(1), so they are safe there. A copy of a value that always sits at a known depth (the type under L) can be read with `$0` and needs no marker.

</details>

<!-- q: idea=type-checking type=explain -->
**Q33** (4 marks, ★, §5.5) Distinguish static and dynamic type checking. What is a sound type system, and when is a language implementation strongly typed?

<details>
<summary>Answer</summary>

**Static** checking is done by the compiler from the program text: gcc rejects `x % 2` for a float `x`. **Dynamic** checking is done at run time, for properties that depend on values: whether `a[i]` is inside the array (Java checks and throws an exception; C does not check). A type system is **sound** if every program that passes its static checks is free of type errors at run time, so no run-time type checks are needed. An implementation is **strongly typed** if its compiler guarantees that the programs it accepts run without type errors. C is not: a union lets a program store a float and read its bits as an int.

</details>

<!-- q: idea=polymorphism type=explain -->
**Q34** (4 marks, ★, §5.5) Distinguish (a) coercion and cast, (b) overloading and polymorphism, with one example each.

<details>
<summary>Answer</summary>

(a) A **coercion** is a conversion the compiler inserts on its own: in `rate * 60` with a float `rate`, the checker wraps `60` in `inttofloat`. A **cast** is a conversion the programmer writes: `(float) k`. Coercions normally only widen (int to float), never lose information silently in a strict language. (b) An **overloaded** symbol has several separate meanings chosen by the types of its operands: `+` on two integers is integer addition, on two floats float addition. A **polymorphic** function has one definition that works for arguments of many types, its type containing a type variable: `length : ∀α. list(α) → integer` counts any list. Overloading is resolved by the checker from types it synthesizes; polymorphic types are usually found by type inference.

</details>

### Semester: long answers

<!-- q: idea=inherited-attribute type=build unseen="int a, b, c full declaration answer" -->
**Q35** (10 marks, ★★, §5.1 to §5.4) Give an SDD for C-style declarations such as `int a, b, c`. Draw the annotated parse tree and the dependency graph for this input, give one valid and one invalid evaluation order, classify the SDD, and explain how a bottom-up parser can evaluate its inherited attribute.

<details>
<summary>Answer</summary>

**Skeleton.** SDD table → annotated tree → dependency graph (nodes, arrows) → one valid order, one invalid, the count → S/L classification → bottom-up evaluation with the stack picture.

**Model answer.**

*SDD.*

| Production | Semantic rules |
|---|---|
| D → T L | L.inh = T.type |
| T → **int** | T.type = integer |
| T → **float** | T.type = float |
| L → L₁ , **id** | L₁.inh = L.inh; addType(**id**.entry, L.inh) |
| L → **id** | addType(**id**.entry, L.inh) |

*Annotated tree.* D has children T and L. T.type = integer (from `int`). The list is left-recursive, so the tree leans left: L → L₁ , id(c); L₁ → L₂ , id(b); L₂ → id(a). L.inh = L₁.inh = L₂.inh = integer, as in Figure 5.1a with three identifiers.

*Dependency graph.* 7 nodes: T.type, L.inh, L₁.inh, L₂.inh, addType(a), addType(b), addType(c). 6 arrows: T.type → L.inh → L₁.inh → L₂.inh; L.inh → addType(c); L₁.inh → addType(b); L₂.inh → addType(a).

*Orders.* Valid: T.type, L.inh, L₁.inh, L₂.inh, addType(a), addType(b), addType(c). Invalid: T.type, L.inh, addType(b), L₁.inh, ... (addType(b) before L₁.inh breaks the arrow L₁.inh → addType(b)). There are 15 valid orders in all: 7! / (7 · 6 · 4 · 2).

*Classification.* L.inh and L₁.inh are inherited, so the SDD is not S-attributed. Each inherited attribute uses only a left sibling (T, for L) or the head's inherited attribute (L.inh, for L₁), so it **is L-attributed**.

*Bottom-up.* An LR parser has no "before L" moment, but it does not need one: L occurs only right after T (in D → T L) and at the start of L → L₁ , id, so whenever any L is reduced, T is directly under its body on the stack, holding T.type. The rules read the type there: in `L → L₁ , id` at val[top-3], in `L → id` at val[top-1]. In Bison, `L : L ',' ID { addType($3, $0); } | ID { addType($1, $0); } ;` with `$0` compiled to `yyvsp[-3]` and `yyvsp[-1]`. Run on `int a, b, c`, it printed `addType(a, integer)`, `addType(b, integer)`, `addType(c, integer)`, then `reduce D -> T L`. (A marker `{ L₁.inh = L.inh }` at the front of the left-recursive `L → L₁ , id` would instead give 2 shift/reduce conflicts.)
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/bison/decl.y, Bison 3.8.2: int a, b, c -> addType(a, integer), addType(b, integer), addType(c, integer), reduce D -> T L; check2.py 7 nodes, 6 arrows, 15 orders; declm.y 2 s/r" h=950106b1 -->

</details>

<!-- q: idea=left-recursion-sdt type=build unseen="9 - 5 - 2 with left recursion removed" -->
**Q36** (12 marks, ★★★, §5.3, §5.4) Eliminate left recursion from the translation scheme `E → E₁ - T { E.val = E₁.val − T.val } | T { E.val = T.val }`, `T → num { T.val = num.val }`. Draw the annotated parse tree for `9 - 5 - 2`, write a recursive-descent evaluator, and explain why the naive rewrite is wrong.

<details>
<summary>Answer</summary>

**Skeleton.** General rule → the new scheme → annotated tree with R.i and R.s → C functions (inherited = parameter, synthesized = return value) → the naive rewrite and its wrong value.

**Model answer.**

*General rule* (Dragon Book 5.4.4). `A → A₁ Y { A.a = g(A₁.a, Y.y) } | X { A.a = f(X.x) }` becomes `A → X { R.i = f(X.x) } R { A.a = R.s }`, `R → Y { R₁.i = g(R.i, Y.y) } R₁ { R.s = R₁.s } | ε { R.s = R.i }`. The inherited R.i carries the result so far down the right-leaning tree; the synthesized R.s carries the final result up.

*New scheme.* Here X = T, Y = `- T`, f = copy, g(a, y) = a − y:

```text
E → T { R.i = T.val } R { E.val = R.s }
R → - T { R₁.i = R.i − T.val } R₁ { R.s = R₁.s }
R → ε { R.s = R.i }
T → num { T.val = num.val }
```

*Annotated tree for `9 - 5 - 2`.* E has children T (val 9) and R. R: i = 9; children `-`, T (val 5), R₁. R₁: i = 9 − 5 = 4; children `-`, T (val 2), R₂. R₂: i = 4 − 2 = 2; child ε, so R₂.s = 2. Back up: R₁.s = 2, R.s = 2, E.val = **2** = (9 − 5) − 2. (Draw it like Figure 5.4d, with ↓ beside each R.i and ↑ beside each R.s.)

*Recursive descent.*

<!-- code: id=bank-rsub mode=fragment -->
```c
int num(void) { int v = 0; while (*p >= '0' && *p <= '9') v = v * 10 + (*p++ - '0'); return v; }
int R(int inh) {                          /* inh = R.i */
    if (*p == '-') { p++; int t = num(); return R(inh - t); }   /* R1.i = R.i - T.val; R.s = R1.s */
    return inh;                           /* R -> e : R.s = R.i */
}
int E(void) { return R(num()); }          /* R.i = T.val; E.val = R.s */
```

On `9-5-2` it returns 2; on `10-4-3`, 3.

*Why the naive rewrite is wrong.* Flipping the recursion, `E → T - E₁ { E.val = T.val − E₁.val }`, is a correct grammar for the same strings, but its tree groups to the right, and the rule follows the tree: 9 − (5 − 2) = **6**. Subtraction is not associative, so the grouping must be restored by passing the running result down as an inherited attribute; that is what R.i does.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/rsub.c (same functions), gcc 13: 9-5-2 = 2, 10-4-3 = 3; leftrec.py: [9, 5, 2] left 2, naive 6, R.i 9, 4, 2" h=c48a2d62 -->

</details>

<!-- q: idea=s-attributed type=build unseen="( 1 + 2 ) * 3 + 4 value-stack trace" -->
**Q37** (10 marks, ★★, §5.2, §5.3) Write the S-attributed SDD of a desk calculator. Show its evaluation on an LR parser's value stack for `( 1 + 2 ) * 3 + 4`, with the stack after every move, and give the YACC form of the rules.

<details>
<summary>Answer</summary>

**Skeleton.** SDD → why S-attributed suits LR → trace table (stack, symbols, values, input, action) → the reductions that compute → YACC rules with `$$`, `$1`, `$3`.

**Model answer.**

*SDD.* E → E₁ + T {E.val = E₁.val + T.val}; E → T {E.val = T.val}; T → T₁ * F {T.val = T₁.val × F.val}; T → F {T.val = F.val}; F → ( E ) {F.val = E.val}; F → digit {F.val = digit.lexval}. All attributes are synthesized, so each rule can run when its production is reduced: the children's values are the top slots of the value stack.

*Trace* (SLR table of §4.3, digit for id; productions numbered 1 to 6 in that order):

| Stack | Symbols | val | Input | Action |
|---|---|---|---|---|
| 0 | | | ( 1 + 2 ) * 3 + 4 $ | s4 |
| 0 4 | ( | _ | 1 + 2 ) * 3 + 4 $ | s5 |
| 0 4 5 | ( digit | _ 1 | + 2 ) * 3 + 4 $ | r6 F = 1 |
| 0 4 3 | ( F | _ 1 | + 2 ) * 3 + 4 $ | r4 T = 1 |
| 0 4 2 | ( T | _ 1 | + 2 ) * 3 + 4 $ | r2 E = 1 |
| 0 4 8 | ( E | _ 1 | + 2 ) * 3 + 4 $ | s6 |
| 0 4 8 6 | ( E + | _ 1 _ | 2 ) * 3 + 4 $ | s5 |
| 0 4 8 6 5 | ( E + digit | _ 1 _ 2 | ) * 3 + 4 $ | r6 F = 2 |
| 0 4 8 6 3 | ( E + F | _ 1 _ 2 | ) * 3 + 4 $ | r4 T = 2 |
| 0 4 8 6 9 | ( E + T | _ 1 _ 2 | ) * 3 + 4 $ | r1 E = 1 + 2 = 3 |
| 0 4 8 | ( E | _ 3 | ) * 3 + 4 $ | s11 |
| 0 4 8 11 | ( E ) | _ 3 _ | * 3 + 4 $ | r5 F = 3 |
| 0 3 | F | 3 | * 3 + 4 $ | r4 T = 3 |
| 0 2 | T | 3 | * 3 + 4 $ | s7 |
| 0 2 7 | T * | 3 _ | 3 + 4 $ | s5 |
| 0 2 7 5 | T * digit | 3 _ 3 | + 4 $ | r6 F = 3 |
| 0 2 7 10 | T * F | 3 _ 3 | + 4 $ | r3 T = 3 × 3 = 9 |
| 0 2 | T | 9 | + 4 $ | r2 E = 9 |
| 0 1 | E | 9 | + 4 $ | s6 |
| 0 1 6 | E + | 9 _ | 4 $ | s5 |
| 0 1 6 5 | E + digit | 9 _ 4 | $ | r6 F = 4 |
| 0 1 6 3 | E + F | 9 _ 4 | $ | r4 T = 4 |
| 0 1 6 9 | E + T | 9 _ 4 | $ | r1 E = 9 + 4 = 13 |
| 0 1 | E | 13 | $ | accept, 13 |

9 shifts, 14 reductions. The computing reductions: r1 inside the brackets (val[top-2] = 1, val[top] = 2, giving 3), r5 F → ( E ) taking val[top-1] = 3, r3 giving 3 × 3 = 9, and the last r1 giving 9 + 4 = 13. The others copy a value up.

*YACC.* `E : E '+' T { $$ = $1 + $3; } | T ; T : T '*' F { $$ = $1 * $3; } | F ; F : '(' E ')' { $$ = $2; } | DIGIT ;`. The productions without an action use the default `$$ = $1`; Bison compiles `$1 + $3` to `yyvsp[-2] + yyvsp[0]` and `$2` in `F` to `yyvsp[-1]`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u1.py: ( 1 + 2 ) * 3 + 4: rows as tabled, 9 shifts, 14 reductions, accept 13; desk.c action lines" h=ab1940ee -->

</details>

<!-- q: idea=type-checking type=build unseen="type checker for a Pascal-like language, new checks" -->
**Q38** (16 marks, ★★★, §5.5) Write a type checker, as a translation scheme, for: `P → D ; S`, `D → D ; D | id : T`, `T → boolean | char | integer | array [ num ] of T | ↑ T | T → T`, `E → literal | num | id | E mod E | E [ E ] | E ↑ | E ( E )`, `S → id := E | if E then S | while E do S | S ; S`. Then check, for `i : integer; b : boolean; c : char; a : array [10] of ↑integer; f : integer → ↑char`, the statements (1) `i := a[i]↑ mod 2`, (2) `c := a[i]↑`, (3) `if b then c := f(i)↑`, (4) `while b do i := f(i)`.

<!-- checklist: id=type-checker -->
- [ ] Every T production gives a type expression (array(n, t), pointer(t), s → t).
- [ ] `id : T` enters T.type into the symbol table.
- [ ] Each of the seven E productions has a rule, and each non-trivial one has a `type_error` case.
- [ ] Each S production gives void when correct and type_error otherwise.
- [ ] Each of the four checks is worked from the leaves up, with a type at every node.
- [ ] Checks (1) and (3) end in void; (2) and (4) in type_error, each with the node where it fails.

<details>
<summary>Answer</summary>

**Skeleton.** Type expressions for T → declarations into the symbol table → one rule per E form → one rule per S form → the four checks as annotated trees (or tables).

**Model answer.**

*Types and declarations.*

```text
P → D ; S
D → D ; D
D → id : T                 { addType(id.entry, T.type) }
T → boolean                { T.type = boolean }
T → char                   { T.type = char }
T → integer                { T.type = integer }
T → array [ num ] of T₁    { T.type = array(num.val, T₁.type) }
T → ↑ T₁                   { T.type = pointer(T₁.type) }
T → T₁ → T₂                { T.type = T₁.type → T₂.type }
```

*Expressions.*

```text
E → literal       { E.type = char }
E → num           { E.type = integer }
E → id            { E.type = lookup(id.entry) }
E → E₁ mod E₂     { E.type = if E₁.type = integer and E₂.type = integer then integer else type_error }
E → E₁ [ E₂ ]     { E.type = if E₂.type = integer and E₁.type = array(s, t) then t else type_error }
E → E₁ ↑          { E.type = if E₁.type = pointer(t) then t else type_error }
E → E₁ ( E₂ )     { E.type = if E₂.type = s and E₁.type = s → t then t else type_error }
```

*Statements.*

```text
S → id := E            { S.type = if lookup(id.entry) = E.type then void else type_error }
S → if E then S₁       { S.type = if E.type = boolean then S₁.type else type_error }
S → while E do S₁      { S.type = if E.type = boolean then S₁.type else type_error }
S → S₁ ; S₂            { S.type = if S₁.type = void and S₂.type = void then void else type_error }
```

Here "=" between types is structural equivalence (§5.5's `sequiv`). The symbol table now holds a : array(10, pointer(integer)) and f : integer → pointer(char).

*Checks.*

(1) `i := a[i]↑ mod 2`: a[i] is pointer(integer) (index integer, a is array(10, t)); `↑` gives integer; `2` is integer; `mod` gives integer; i is integer, so the assignment is **void**.

(2) `c := a[i]↑`: the right side is integer, as in (1); c is char; integer ≠ char, so **type_error** at the `:=`. (This language has no coercions; with C's rules it would be a narrowing conversion instead.)

(3) `if b then c := f(i)↑`: f(i) has argument integer = parameter integer, so pointer(char); `↑` gives char; `c := ...` is void; the condition b is boolean, so the `if` is **void**.

(4) `while b do i := f(i)`: f(i) is pointer(char), and i is integer, so the assignment is type_error; the `while` hands the body's type_error up: **type_error**, found at the `:=`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch05/upd/u4.py with tc.py: i := a[i]^ mod 2 -> void; c := a[i]^ -> type_error; if b then c := f(i)^ -> void; while b do i := f(i) -> type_error (at assign)" h=c7e04954 -->

</details>
