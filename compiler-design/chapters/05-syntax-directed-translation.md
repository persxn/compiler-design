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

The parser of chapter 4 can say "yes, `3 * 5 + 4` is a valid expression" and build a tree. But a compiler must do something *with* the tree: compute a value, check a type, produce code. Syntax-directed translation is the trick of hanging that work on the grammar itself, rule by rule, so it runs as the parse runs (Dragon Book 5.1).

### Every symbol carries a backpack

<!-- teaches: sdd = syntax-directed definition, attribute, semantic rule -->
Give every grammar symbol a backpack of named values called **attributes**: `E.val` (the value of an expression), `T.type`, `S.code`. Then attach to each production a **semantic rule** saying how to fill the backpacks of the symbols in that production. A grammar plus these rules is a **syntax-directed definition** (SDD).

The desk calculator (Dragon Book Fig. 5.1). `digit.lexval` is the number value the lexer supplied:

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

### Two directions of flow

<!-- teaches: synthesized-attribute = synthesized attribute -->
A **synthesized attribute** of a node is computed from its **children** (and itself). Information flows **up** the tree. Every `val` above is synthesized: a node's value comes from the values below it. Terminals have only synthesized attributes, supplied by the lexer.

<!-- teaches: inherited-attribute = inherited attribute -->
An **inherited attribute** of a node is computed from its **parent and siblings**. Information flows **down** or **sideways**. You need it when a node's meaning depends on its context. The classic: a declaration `int a, b, c`. The type is written once on the left, but each identifier on the right must learn it:

| Production | Semantic rules |
|---|---|
| D → T L | L.inh = T.type |
| T → **int** | T.type = integer |
| T → **float** | T.type = float |
| L → L₁ , **id** | L₁.inh = L.inh; addType(**id**.entry, L.inh) |
| L → **id** | addType(**id**.entry, L.inh) |

`T.type` is synthesized (from the keyword below). `L.inh` is inherited: L gets it from its sibling T through the parent D, then passes it down to L₁. Each `addType` writes the type into the symbol table (§1.4). Calls like `addType` and `print` that do something rather than compute a value are **side effects**; think of them as computing a dummy attribute.

### Where it goes wrong

- Deciding synthesized versus inherited by where the attribute *appears*. Decide by where its rule *lives*: an attribute of X computed by the rule of a production where X is the **head** is synthesized; one computed in a production where X is in the **body** is inherited.
- Thinking inherited attributes are exotic. Any context-dependent fact (a type flowing to a list, a starting offset, the "base" in a number) is inherited.

**Check yourself**

<!-- q: idea=inherited-attribute type=decide wrong="attributes on the right side are synthesized" -->
1. In `A → B C` with rules `B.x = A.y + 1` and `A.z = C.w`, classify x, y, z and w as far as these rules tell you.

<details>
<summary>Answer</summary>

`B.x` is **inherited**: B is in the body and its value comes from the parent A. `A.z` is **synthesized**: A is the head and its value comes from a child. `A.y` and `C.w` are only *used* here; their own rules are elsewhere, so this production alone does not tell you.

</details>

## 5.2 Annotated parse trees and dependency graphs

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

Values are filled from the leaves up: digits 3, 5, 4; then F.val = 3, T.val = 3, F.val = 5, T.val = 3 × 5 = 15, E.val = 15, the right side's F.val = 4 and T.val = 4, and finally E.val = 15 + 4 = 19.

<!-- teaches: dependency-graph = dependency graph, topological sort, circular SDD -->
### In which order may rules run?

With only synthesized attributes the order is obvious: children first. With inherited attributes it is not. Draw a **dependency graph**: one node per attribute instance in the tree, and an arrow from b to c whenever c's rule uses b. Any **topological sort** of this graph (an order in which every arrow points forward) is a valid evaluation order.

For `int a, b`, with the parse tree D → T L, T → int, L → L₁ , id(b), L₁ → id(a):

```text
T.type ──► L.inh ──► L₁.inh ──► addType(a)
                │
                └──► addType(b)
```

A valid order: T.type, L.inh, L₁.inh, addType(a), addType(b). Another valid order: T.type, L.inh, addType(b), L₁.inh, addType(a). Both are topological sorts.

If the graph has a **cycle**, no order works; such an SDD is **circular** and cannot be evaluated. Testing whether an arbitrary SDD can ever produce a cycle is possible but takes exponential time, so compilers stick to classes guaranteed to be cycle-free (§5.3).

<!-- risk: claim that circularity testing for SDDs is exponential (Dragon Book 5.2.2 mentions exponential time) -->

### Where it goes wrong

- Drawing dependency arrows from the user to the thing it uses. The arrow points from the value that must be computed **first** to the one that uses it.
- Treating "evaluate left to right" as always valid. It is only valid if no rule uses an attribute of a symbol to its right (§5.3).

**Check yourself**

<!-- q: idea=annotated-tree type=apply -->
1. Annotate `( 2 + 3 ) * 4 n`. What is E.val at the root's E, and what is printed?

<details>
<summary>Answer</summary>

Inside the brackets: F.val = 2, T.val = 2, E.val = 2; F.val = 3, T.val = 3; E.val = 2 + 3 = 5. Then F → ( E ): F.val = 5, T.val = 5. Then `* 4`: F.val = 4, T.val = 5 × 4 = 20. The root's E.val = 20 and **20 is printed**.

</details>

## 5.3 S-attributed and L-attributed definitions

Some SDDs can be evaluated *while parsing*, with no tree kept at all. Two classes matter, and the exam asks you to classify SDDs into them constantly (Dragon Book 5.2.3 and 5.2.4).

<!-- teaches: s-attributed = S-attributed definition -->
### S-attributed: everything flows up

An SDD is **S-attributed** if every attribute is synthesized. Each production's rule computes the head's attributes from the body's. That is exactly what an LR parser can do: when it reduces by `A → β`, the attributes of β's symbols are sitting on its stack beside them; compute A's attributes, pop β, push A with its value. The desk calculator is S-attributed. Writing each rule at the end of its production gives a **postfix SDT**:

```text
E → E₁ + T   { E.val = E₁.val + T.val; }
```

<!-- teaches: l-attributed = L-attributed definition -->
### L-attributed: flow up, and down-and-rightward

An SDD is **L-attributed** if every attribute is either:

- synthesized, or
- inherited, and for a production `A → X₁ X₂ ... Xₙ`, the inherited attribute of Xᵢ uses only: inherited attributes of the head A, and attributes (inherited or synthesized) of the symbols **to its left**, X₁ ... Xᵢ₋₁. Also Xᵢ's own attributes, as long as no cycle forms.

The "L" means information can flow from left to right, never from right to left. That is exactly what a single depth-first, left-to-right walk of the tree can provide, and so what a top-down parser can evaluate as it goes. The declaration SDD of §5.1 is L-attributed: L.inh uses its left sibling T.

**Every S-attributed SDD is L-attributed** (it has no inherited attributes, so the extra condition is vacuous).

### The one rule to check

Look for an inherited attribute that uses something on its **right** (or a synthesized attribute of the head, which is only ready after the whole body). Example:

| Production | Rule |
|---|---|
| A → B C | A.s = B.b |
| | B.i = f(C.c, A.s) |

`B.i` uses `C.c`, an attribute of a symbol to B's right. **Not L-attributed.** (It also uses A.s, a synthesized attribute of the head, which is the same problem.)

### Getting left associativity back

§3.3 removed left recursion to make the grammar LL(1), and the trees became right-leaning. An L-attributed SDD restores the correct grouping by passing the "value so far" down as an inherited attribute (Dragon Book Fig. 5.4):

| Production | Rules |
|---|---|
| T → F T' | T'.inh = F.val; T.val = T'.syn |
| T' → * F T₁' | T₁'.inh = T'.inh × F.val; T'.syn = T₁'.syn |
| T' → ε | T'.syn = T'.inh |
| F → **digit** | F.val = **digit**.lexval |

For `3 * 5 * 2`: T'.inh starts at 3; the next T' gets 3 × 5 = 15; the next 15 × 2 = 30; at ε, syn = 30, and it is passed back up. The multiplication is done left to right, as it should be, even though the tree leans right.

### Where it goes wrong

- Calling an SDD "not L-attributed" because it has inherited attributes. Inherited is allowed, as long as each one looks only up or left.
- Missing that `X.i` depending on the head's **synthesized** attribute breaks L-attribution: A.s depends on the whole body, including things to X's right.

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

## 5.4 Translation schemes: actions inside productions

<!-- teaches: sdt-scheme = syntax-directed translation scheme -->
An SDD says *what* to compute. A **syntax-directed translation scheme** (SDT) says *when*: it puts program fragments, called **semantic actions**, in braces at exact positions inside production bodies. An action runs at the moment the parser reaches that point: after everything to its left has been recognized (Dragon Book 5.4).

<!-- teaches: embedded-action = embedded action -->
```text
E → E₁ + T   { print('+'); }
E → T
T → T₁ * F   { print('*'); }
T → F
F → num      { print(num.val); }
```

Every action is at the end of its body, so each runs at the reduction. In a bottom-up parse of `2 + 3 * 4`, reductions happen in this order: F → 2 (print 2), T → F, E → T, F → 3 (print 3), T → F, F → 4 (print 4), T → T * F (print `*`), E → E + T (print `+`). Output: **`2 3 4 * +`**. That is postfix notation: the scheme is an infix-to-postfix translator.

### The GATE method for "what does this print?"

1. Draw the parse tree of the input (use the grammar's precedence; it is often unusual on purpose).
2. Put each action as an extra leaf at its position in the body.
3. Do a depth-first, left-to-right walk (a preorder of the leaves); run actions as you meet them.

For a bottom-up parser with actions at the ends of bodies, this is the same as "print at each reduction, in reduction order".

### Worked: a classic

```text
S → x x W   { print("1"); }
S → y       { print("2"); }
W → S z     { print("3"); }
```

Input `x x x x y z z`. The derivation: S ⇒ x x W ⇒ x x S z ⇒ x x x x W z ⇒ x x x x S z z ⇒ x x x x y z z. A bottom-up parser reduces in the reverse order: `y` → S (print **2**), `S z` → W (print **3**), `x x W` → S (print **1**), `S z` → W (print **3**), `x x W` → S (print **1**). Output: **23131**.

### Worked: invented operators

```text
E → E₁ # T   { E.val = E₁.val × T.val }
E → T        { E.val = T.val }
T → T₁ & F   { T.val = T₁.val + F.val }
T → F        { T.val = F.val }
F → num      { F.val = num.lexval }
```

Ignore the symbols' looks and read the grammar: `#` is at the E level (lower precedence), `&` at the T level (higher), both left associative. Also `#` *means* multiply and `&` *means* add. For `2 # 3 & 5 # 6 & 4`: the `&`s group first: `2 # (3 & 5) # (6 & 4)` = `2 # 8 # 10` = `(2 × 8) × 10` = **160**. The trap is applying normal arithmetic precedence because `#` computes a product.

### Actions in the middle

An action in the middle of a body, `A → X { act } Y`, runs after X and before Y. A bottom-up parser cannot run code in the middle of a production, so a generator replaces the action with a new **marker** nonterminal `M → ε` whose reduction runs it: `A → X M Y`, `M → ε { act }`. This can create new conflicts in the LR table, because the parser must now decide to reduce M before seeing much of Y.

### Where it goes wrong

- Running actions in the order of a *leftmost* derivation for a bottom-up parse. Use reductions (or the tree walk).
- Assuming `*`-looking operators bind tighter. Only the grammar decides.

**Check yourself**

<!-- q: idea=sdt-scheme type=predict -->
1. With the postfix scheme above, what does `( 1 + 2 ) * 3` print? (Add `F → ( E )` with no action.)

<details>
<summary>Answer</summary>

Inside the brackets: `1`, `2`, `+`. Then `3`, then `*`. Output: **`1 2 + 3 *`**. Brackets print nothing; they only shape the tree.

</details>

## 5.5 Type checking and type expressions

<!-- teaches: type-checking = type checking, static checking, coercion -->
**Type checking** is the semantic analyzer's main job: make sure every operator gets operands of acceptable types (Dragon Book 6.5). It is mostly done with SDDs like the ones above: each expression node gets a synthesized `type` attribute.

```text
E → E₁ + E₂  { if E₁.type = integer and E₂.type = integer then E.type = integer
               else if both are numeric then E.type = float   (widen, insert inttofloat)
               else type_error() }
```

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

<!-- q: idea=sdt-scheme type=build unseen="count-and-print scheme" -->
**Task 5 (chapter project).** Scheme: `S → a S₁ b { S.n = S₁.n + 1; print(S.n) }`, `S → c { S.n = 0; print(S.n) }`. Trace `a a a c b b b` with a bottom-up parser: give the order of reductions, the value of n at each, and the full output. You are done when the checklist is yes.

<!-- checklist: id=count-scheme -->
- [ ] The parse tree has four S nodes, nested.
- [ ] The first reduction is `S → c`.
- [ ] Each later reduction uses the n of the S directly inside it.
- [ ] The output has exactly four numbers.
- [ ] The last number printed equals the number of `a`s.

<details>
<summary>Answer</summary>

Reductions, innermost first: `c` → S (n = 0, prints 0); `a S b` → S (n = 1, prints 1); again (n = 2, prints 2); again (n = 3, prints 3). Output: **0 1 2 3**. The attribute n is synthesized, so the scheme is postfix and S-attributed; it counts the nesting depth.

</details>
