# Chapter 5: Syntax-directed translation

<!-- contents -->
- [5.1 Attributes: a backpack for every grammar symbol](#51-attributes-a-backpack-for-every-grammar-symbol)
- [5.2 Annotated parse trees and dependency graphs](#52-annotated-parse-trees-and-dependency-graphs)
- [5.3 S-attributed and L-attributed definitions](#53-s-attributed-and-l-attributed-definitions)
- [5.4 Translation schemes: actions inside productions](#54-translation-schemes-actions-inside-productions)
- [5.5 Type checking and type expressions](#55-type-checking-and-type-expressions)
- [5.6 Practice: run the translator by hand](#56-practice-run-the-translator-by-hand)
<!-- /contents -->

## 5.1 Attributes: a backpack for every grammar symbol

### The parser said yes. Now what?

At the end of chapter 4 the parser accepted `initial + rate * 60`. It shifted, it reduced, it said "accept". That is all it said. It did not notice that `rate` is a float and `60` an integer, so that desk 3 of chapter 1 has to insert an `inttofloat`. It did not compute anything, check anything or write any code. A yes/no answer is not a translation.

The information desk 3 needs is scattered. The fact that `rate` is a float was written many tokens earlier, in a declaration like `float position, initial, rate;`. The fact that `60` is an integer comes from the lexer. Somebody has to carry the first fact from the declaration into the symbol table, and then carry types up through the expression until the `*` can see both of them. **Syntax-directed translation** is the trick of hanging that work on the grammar itself, one small rule per production, so that it happens as the parse happens (Dragon Book 5.1). The parser already visits every production once; the rules ride along.

### Every symbol carries a backpack

<!-- teaches: sdd = syntax-directed definition, attribute, semantic rule -->
Give every grammar symbol a backpack of named values called **attributes**: `E.val` (the value of an expression), `T.type` (a type), `S.code` (some generated code). Every *node* of the parse tree gets its own backpack: two E nodes in one tree have two different `E.val`s. Then attach to each production a **semantic rule** saying how to fill the backpacks of the symbols in that production. A grammar plus these rules is a **syntax-directed definition** (SDD).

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

`T.type` is synthesized (from the keyword below). `L.inh` is inherited: L gets it from its sibling T through the parent D, then passes it down to L₁. Each `addType` writes the type into the symbol table (§1.4). Calls like `addType` and `print` that do something rather than compute a value are **side effects**; think of them as computing a dummy attribute.

### Walk it: `float position, initial, rate`

This is the declaration the running line needs, and the SDD above already has `T → float`. The list is left-recursive, so the parse tree leans left:

```text
                  D
          ┌───────┴───────┐
          T               L
          │       ┌───────┼────────┐
        float     L₁      ,     id(rate)
              ┌───┼───────┐
              L₂  ,   id(initial)
              │
         id(position)
```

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

Because the grammar is the one thing that already describes the program's structure. Hanging a rule on each production means each rule is tiny and local, and the same grammar can carry different SDDs for different jobs: values here, types in §5.5, intermediate code in chapter 6. The cost is a question an SDD alone does not answer: in what *order* may the rules run? Step 5 above must wait for step 4, and step 4 for step 2. §5.2 answers it.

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

</details>

## 5.2 Annotated parse trees and dependency graphs

### Rules are local; trees are not

An SDD gives you one small rule per production. A real input uses dozens of productions, and the rules have to run over a whole parse tree, each at its own node, each after the rules it depends on. For the desk calculator that is easy to picture. For the declaration of §5.1 you already saw that the order mattered: `addType(position, ...)` had to wait until `float` had travelled down to L₂. This section makes the order visible, first by writing the values onto the tree, then by drawing who-needs-whom as a graph.

<!-- teaches: annotated-tree = annotated parse tree -->
An **annotated parse tree** is a parse tree with the attribute values written at each node. For `3 * 5 + 4 n` with the desk calculator:

```text
                     L                       prints 19
                 ┌───┴───┐
             E.val=19     n
         ┌───────┼───────┐
     E.val=15    +     T.val=4
         │                │
     T.val=15          F.val=4
    ┌────┼────┐           │
T.val=3  *  F.val=5    digit.lexval=4
    │          │
 F.val=3   digit.lexval=5
    │
digit.lexval=3
```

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

Four arrows. T.type must come first: everything depends on it. L.inh must come second. After that there is a choice, and listing every order gives exactly **3**:

```text
T.type, L.inh, L₁.inh, addType(a), addType(b)
T.type, L.inh, L₁.inh, addType(b), addType(a)
T.type, L.inh, addType(b), L₁.inh, addType(a)
```

Each one respects every arrow. `addType(b)` may run as early as third, because it needs only L.inh; `addType(a)` must wait for L₁.inh. The declaration of §5.1, `float position, initial, rate`, has one more level, and its graph (seven nodes, six arrows) already has **15** valid orders. A compiler does not care which one it uses; a GATE question may ask you to spot the one listed order that breaks an arrow.

Notice that the graph belongs to one *tree*, not to the SDD. The SDD is the same for every declaration; the graph grows with the list. For `int a` alone the tree is D → T L, L → id(a), and the graph is a straight line of three nodes, T.type → L.inh → addType(a), with exactly one valid order. Each extra identifier adds an L node, so one more `inh` and one more `addType`, and the number of valid orders grows quickly (1, then 3, then 15). The rules never change; only the tree they are applied to does. That is also why a compiler cannot work out the graph once, when it is built: it would have to do it again for every declaration it reads.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/deps.py: topological orders 1 (int a), 3 (int a, b; the three listed), 15 (7 nodes, 6 arrows); Q2 (c) only invalid; Q3 and A -> B graphs have 0 orders (cycle); Dragon Book 5.1.2 footnote: decidable, exponential time" h=b08e7e71 -->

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

</details>

<!-- q: idea=dependency-graph type=decide wrong="any order that computes the head last is valid" -->
2. GATE style. For `int a, b` (the graph above), which of these is **not** a valid evaluation order? (a) T.type, L.inh, addType(b), L₁.inh, addType(a). (b) T.type, L.inh, L₁.inh, addType(b), addType(a). (c) T.type, addType(b), L.inh, L₁.inh, addType(a).

<details>
<summary>Answer</summary>

**(c)**. It runs addType(b) before L.inh, but the arrow L.inh → addType(b) says L.inh must come first: `b` would be entered with no type. (a) and (b) are two of the three valid orders listed above.

</details>

<!-- q: idea=dependency-graph type=fix -->
3. Find the fault. An SDD for `A → B C` has the rules `B.i = C.s`, `C.i = B.s`, `B.s = B.i + 1`, `C.s = C.i * 2`. Draw the dependency graph for one use of this production. Can it be evaluated?

<details>
<summary>Answer</summary>

Arrows: C.s → B.i, B.s → C.i, B.i → B.s, C.i → C.s. Follow them: B.i → B.s → C.i → C.s → B.i. A **cycle** through all four attributes: no order works, the SDD is circular. Each rule is harmless alone; together, B waits for C and C waits for B.

</details>

## 5.3 S-attributed and L-attributed definitions

### Evaluating with no tree at all

§5.2 ended with an expensive recipe: build the tree, build the graph, sort it, then run the rules. Most compilers skip all of it. They run the rules *while parsing*, in the order the parser visits the productions anyway, and throw each piece away as soon as it is used. That only works if the parser's order is always a valid order. Two classes of SDD guarantee it, one for each kind of parser you know, and the exam asks you to classify SDDs into them constantly (Dragon Book 5.2.3 and 5.2.4).

<!-- teaches: s-attributed = S-attributed definition -->
### S-attributed: everything flows up

An SDD is **S-attributed** if every attribute is synthesized. Each production's rule computes the head's attributes from the body's. That is exactly what an LR parser can do: when it reduces by `A → β`, the symbols of β are the top plates of its stack, so their attributes can sit right beside them; compute A's attributes, pop β, push A with its value. The desk calculator is S-attributed. Writing each rule at the end of its production gives a **postfix SDT** (the word "SDT" is explained in §5.4; here it just means "rules placed at the end"):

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

That is the whole trick behind YACC's `$$ = $1 + $3`: `$1` and `$3` are the values one and three plates into the body, and `$$` is the value pushed with the head. The calculator you saw Bison run in §4.7 worked exactly this way.

<!-- teaches: l-attributed = L-attributed definition -->
### L-attributed: flow up, and down-and-rightward

An SDD is **L-attributed** if every attribute is either:

- synthesized, or
- inherited, and for a production `A → X₁ X₂ ... Xₙ`, the inherited attribute of Xᵢ uses only: inherited attributes of the head A, and attributes (inherited or synthesized) of the symbols **to its left**, X₁ ... Xᵢ₋₁. Also Xᵢ's own attributes, as long as no cycle forms.

The "L" means information can flow from left to right, never from right to left. That is exactly what a single depth-first, left-to-right walk of the tree can provide, and so what a top-down parser can evaluate as it goes. The declaration SDD of §5.1 is L-attributed: L.inh uses its left sibling T.

Why is that the right condition? Picture the walk arriving at Xᵢ, about to descend into it. What has already happened? The walk has been through the head A on the way down, so A's inherited attributes are known. It has finished X₁ to Xᵢ₋₁ completely, so all their attributes are known. It has not yet touched Xᵢ₊₁ onwards, and it has not yet come back up to A, so A's synthesized attributes are not known. The L-attributed condition lists exactly the things that are known at that moment.

**Every S-attributed SDD is L-attributed** (it has no inherited attributes, so the extra condition is vacuous).

### Walk it: inherited attributes as parameters

In a recursive-descent parser (§3.6) there is one function per nonterminal, and the two kinds of attribute have a natural home: an **inherited attribute is a parameter**, passed in when the function is called, and a **synthesized attribute is the return value**, handed back when it finishes. Here is the multiplication part of the left-recursion-free grammar of §3.3, with the rules of Dragon Book Fig. 5.4:

| Production | Rules |
|---|---|
| T → F T' | T'.inh = F.val; T.val = T'.syn |
| T' → * F T₁' | T₁'.inh = T'.inh × F.val; T'.syn = T₁'.syn |
| T' → ε | T'.syn = T'.inh |
| F → **digit** | F.val = **digit**.lexval |

T'.inh is the "value so far", passed down; T'.syn is the final answer, passed back up. As C functions reading single digits from a string `p`:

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

| Call | Reads | Parameter (inh) | Returns (syn) |
|---|---|---|---|
| T() | F reads 3 | | 30 |
| Tprime(3) | `*`, F reads 5 | 3 | 30 |
| Tprime(15) | `*`, F reads 2 | 15 | 30 |
| Tprime(30) | end of input: ε | 30 | 30 |

On the way down, the value so far grows 3, 15, 30: the multiplications happen left to right, `(3 × 5) × 2`, even though the tree of `T' → * F T'` leans right. On the way back up, 30 is handed unchanged through every level. This is how an L-attributed SDD gets left associativity back after §3.3 took the left recursion away. (Compiled and run with `3*5*2`, the program printed 30.)

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/rev05/tprime.c with gcc: 3*5*2 -> 30, 7 -> 7, 2*3*4*5 -> 120" h=943a520c -->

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

And the inclusion: every S-attributed SDD is L-attributed, not the other way round.

### Why these two classes

Because they are the two orders a parser visits a tree in anyway. An LR parser finishes each node exactly when all its children are finished: perfect for synthesized attributes. A top-down parser enters each node before its children and leaves it after them, left to right: perfect for attributes that flow down and rightwards. Pick the class that matches your parser and translation costs nothing extra, no tree and no graph. The price is a restriction on how you write the rules: sometimes a translation that is natural in one direction has to be rewritten, as the type-at-the-end declaration of §5.1 showed.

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

Every action here is at the end of its body, so each runs when the whole body has been recognized: in an LR parser, at the reduction. In a bottom-up parse of `2 + 3 * 4`, the reductions and the actions happen in this order:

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

```text
S
├─ x
├─ x
├─ W
│  ├─ S
│  │  ├─ x
│  │  ├─ x
│  │  ├─ W
│  │  │  ├─ S
│  │  │  │  ├─ y
│  │  │  │  └─ {2}
│  │  │  ├─ z
│  │  │  └─ {3}
│  │  └─ {1}
│  ├─ z
│  └─ {3}
└─ {1}
```

Read the leaves top to bottom and keep only the braces: {2}, {3}, {1}, {3}, {1}. A bottom-up parser gets the same order from its reductions, which are the derivation reversed: `y` → S (print **2**), `S z` → W (print **3**), `x x W` → S (print **1**), `S z` → W (print **3**), `x x W` → S (print **1**). Output: **23131**.

### Change one thing: move the "1" forward

Now write the first production as `S → x { print("1"); } x W`: the action moves from the end of the body to just after the first `x`. Every other rule stays. The tree is the same; only one kind of brace leaf moves, from the end of each S → x x W node to its second position:

```text
S:  x  {1}  x  W
             └ W:  S  z  {3}
                   └ S:  x  {1}  x  W
                                 └ W:  S  z  {3}
                                       └ S:  y  {2}
```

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

The moral for exams and for real grammars: actions at the end of a body are free for an LR parser; actions in the middle can cost conflicts. A top-down parser pays nothing either way: it can run an action anywhere, because it enters every production before reading its body.

### Make the mistakes

**Running actions in leftmost-derivation order.** For a bottom-up parse, someone writes the derivation from S downwards and fires the actions in that order: for the classic above, the outer S → x x W first, printing 1 first. The real first print is 2: the innermost production is the first one *finished*. Use the reductions, or the tree walk with actions as leaves, never the order of a top-down derivation.

**Trusting what an operator looks like.** The invented operators above were built to trap exactly this. Seeing `#` compute a product, a hurried reader gives it the precedence of `*` and works out `2 # 3 & 5 # 6 & 4` as `(2 × 3) + (5 × 6) + 4` = 40. The grammar puts `&` lower in the tree, so `&` binds tighter, and the answer is 160. Precedence comes from the grammar's levels, never from what an operator computes or looks like.

### Why schemes, and what they cost

An SDT is how translation is really written in parser generators: YACC and Bison accept a grammar with actions in braces, and the actions are C code. The scheme is the cheapest way to get output during the parse, with no tree kept. The price is the one you just saw: an action's position is part of the grammar, and for an LR parser a badly placed action is a new conflict. Any S-attributed SDD can be written as a postfix SDT with every action at the end, and so costs nothing; an L-attributed SDD needs actions inside bodies, which is natural for a top-down parser and costs marker nonterminals in a bottom-up one (Dragon Book 5.4.1 and 5.4.5).

> **GATE radar.** "What does this SDT print for this input?" appears almost every year. Draw the tree by the grammar's precedence, put the actions in as leaves, and walk. Two minutes, no reductions to remember.

**Check yourself**


<!-- q: idea=sdt-scheme type=predict -->
1. With the postfix scheme above, what does `( 1 + 2 ) * 3` print? (Add `F → ( E )` with no action.)

<details>
<summary>Answer</summary>

Inside the brackets: `1`, `2`, `+`. Then `3`, then `*`. Output: **`1 2 + 3 *`**. Brackets print nothing; they only shape the tree.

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

## 5.5 Type checking and type expressions

<!-- teaches: type-checking = type checking, static checking, coercion -->
**Type checking** is the semantic analyzer's main job: make sure every operator gets operands of acceptable types (Dragon Book 6.5). It is mostly done with SDDs like the ones above: each expression node gets a synthesized `type` attribute.

```text
E → E₁ + E₂  { if E₁.type = integer and E₂.type = integer then E.type = integer
               else if both are numeric then E.type = float   (widen, insert inttofloat)
               else type_error() }
```

Run it on the running line. After §5.1 the symbol table says `initial` and `rate` are float; the lexer says `60` is an integer. A synthesized `type` climbs the tree of `initial + rate * 60` like `val` did in §5.2:

| Node | Children's types | Rule's decision | E.type |
|---|---|---|---|
| `rate` | (symbol table) | | float |
| `60` | (lexer) | | integer |
| `rate * 60` | float, integer | both numeric, not both integer: widen, insert `inttofloat` around `60` | float |
| `initial` | (symbol table) | | float |
| `initial + rate * 60` | float, float | both numeric: float | float |

The `inttofloat` that desk 3 inserted in chapter 1 came from exactly one rule firing at exactly one node: the `*`, the only place where an integer met a float. Had `rate` been declared `int`, both children of `*` would be integers, no conversion would be inserted there, and the widening would happen one level up, at the `+`, where `initial` is still float.

Checking at compile time is **static checking**; checking while the program runs (array bounds in Java, for example) is **dynamic**. Converting a value automatically, as `inttofloat` did in chapter 1, is **coercion** (implicit); a cast written by the programmer is explicit. An operator with several meanings by type (`+` on ints and floats) is **overloaded**.

<!-- teaches: type-expression = type expression, structural equivalence, name equivalence -->
### Type expressions

Types are described as **type expressions** built from basic types with constructors:

- basic: `integer`, `float`, `char`, `boolean`, `void`
- `array(n, T)`: `int a[3][4]` is `array(3, array(4, integer))`
- `pointer(T)`, records, and `T₁ × T₂` for pairs
- functions: `T₁ → T₂`, e.g. `int f(char, int)` is `char × int → integer`

Two type expressions are **structurally equivalent** if they are built the same way from the same basic types. **Name equivalence** treats each type *name* as distinct: with `typedef int A; typedef int B;`, A and B are equivalent structurally but not by name.

**Check yourself**

<!-- q: idea=type-expression type=apply -->
1. Write the type expression for `float *m[5]` (an array of 5 pointers to float) and for `int g(int *, char)`.

<details>
<summary>Answer</summary>

`m`: `array(5, pointer(float))`. `g`: `pointer(integer) × char → integer`. A common slip for `m` is `pointer(array(5, float))`, which is a pointer to an array; in C, `[]` binds tighter than `*`.

</details>

## 5.6 Practice: run the translator by hand

You can now attach semantic rules to a grammar, tell synthesized from inherited attributes, annotate a parse tree, order evaluation with a dependency graph, classify SDDs as S- or L-attributed, and predict what a translation scheme prints.

**Revise this**

- Classify each attribute in an SDD as synthesized or inherited (§5.1).
- Annotate a parse tree and give the final value (§5.2).
- Find an evaluation order from a dependency graph, or a cycle (§5.2).
- Decide S-attributed / L-attributed by checking each inherited rule's sources (§5.3).
- Predict an SDT's output: draw the tree, place actions, walk left to right (§5.4).
- Write type expressions for C declarations (§5.5).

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

Walking the tree left to right, an action at the front runs before its subtree: `+` (root E), then the left E → T → F prints `2`, then the right T prints `*`, then `3`, then `4`. Output: **`+ 2 * 3 4`**: prefix notation. (A bottom-up parser could not run these as written; they would need marker nonterminals, §5.4.)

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

<!-- q: idea=embedded-action type=recall look="the Bison manual, section 'Mid-Rule Actions', or the .output file that bison -v writes" -->
**Task 5 (find it yourself).** §5.4 said a generator turns a mid-rule action into a hidden marker nonterminal with an empty production. Find out what Bison actually *names* that nonterminal, using the tool rather than this book: either read the "Mid-Rule Actions" section of the Bison manual, or write a one-line grammar such as `e : NUM { } '+' NUM ;`, run `bison -v` on it, and read the grammar listed at the top of the `.output` file it writes. Then find how the manual lets you give the marker's value a name of your own.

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
**Task 6 (chapter project).** Scheme: `S → a S₁ b { S.n = S₁.n + 1; print(S.n) }`, `S → c { S.n = 0; print(S.n) }`. Trace `a a a c b b b` with a bottom-up parser: give the order of reductions, the value of n at each, and the full output. You are done when the checklist is yes.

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
