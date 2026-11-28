# Chapter 3: Grammars and top-down parsing

<!-- contents -->
- [3.1 Grammars, derivations and parse trees](#31-grammars-derivations-and-parse-trees)
- [3.2 Ambiguity, and how to get rid of it](#32-ambiguity-and-how-to-get-rid-of-it)
- [3.3 Left recursion and left factoring](#33-left-recursion-and-left-factoring)
- [3.4 FIRST and FOLLOW](#34-first-and-follow)
- [3.5 Building the LL(1) table](#35-building-the-ll1-table)
- [3.6 Recursive descent and the predictive parsing loop](#36-recursive-descent-and-the-predictive-parsing-loop)
- [3.7 Practice: an LL(1) parser on paper](#37-practice-an-ll1-parser-on-paper)
<!-- /contents -->

## 3.1 Grammars, derivations and parse trees

The lexer handed over `<id> <=> <id> <+> <id> <*> <number>`. Each word is fine. But is the *sentence* fine? `= + id id *` uses the same words and is nonsense. Regular expressions cannot tell the difference in general: they cannot even check that brackets are balanced, because that needs counting without limit. Sentence structure needs a stronger tool: a grammar (Dragon Book 4.2).

### A grammar is a set of rewrite rules

<!-- teaches: cfg = context-free grammar, terminal, nonterminal -->
A **context-free grammar** (CFG) has four parts:

- **Terminals**: the tokens, such as `id`, `+`, `*`, `(`, `)`. They are the leaves; they never get rewritten.
- **Nonterminals**: names for groups of strings, such as E (expression), T (term), F (factor).
- **Productions**: rules `head → body` meaning "the head may be replaced by the body".
- **A start symbol**: the nonterminal every sentence grows from.

This book's expression grammar:

```text
E → E + T | T
T → T * F | F
F → ( E ) | id
```

Read it in plain words: an expression is terms joined by `+`; a term is factors joined by `*`; a factor is a bracketed expression or an identifier. "Context-free" means a nonterminal can be rewritten the same way wherever it appears: the rule for F does not care what is next to F.

### Derivations: growing a sentence

<!-- teaches: derivation = derivation, leftmost derivation, rightmost derivation -->
A **derivation** starts from the start symbol and applies one production at a time until only terminals remain. Each in-between string is a **sentential form**. Derive `id + id * id`:

**Leftmost derivation** (always rewrite the leftmost nonterminal):

```text
E ⇒ E + T ⇒ T + T ⇒ F + T ⇒ id + T ⇒ id + T * F ⇒ id + F * F ⇒ id + id * F ⇒ id + id * id
```

**Rightmost derivation** (always rewrite the rightmost nonterminal):

```text
E ⇒ E + T ⇒ E + T * F ⇒ E + T * id ⇒ E + F * id ⇒ E + id * id ⇒ T + id * id ⇒ F + id * id ⇒ id + id * id
```

Both take 8 steps and use the same productions, just in a different order. Why care? Because parsers *are* derivations: a top-down parser (this chapter) builds the leftmost derivation; a bottom-up parser (chapter 4) builds the rightmost derivation *in reverse*. Remember that sentence; it is half of parsing theory.

### Parse trees: the derivation without the order

<!-- teaches: parse-tree = parse tree, yield -->
A **parse tree** shows which production was applied to which nonterminal, but forgets the order. Root: the start symbol. Each interior node: a nonterminal, with its children being the body of the production used. Leaves, read left to right: the sentence (the tree's **yield**).

```text
                 E
           ┌─────┼─────┐
           E     +     T
           │       ┌───┼───┐
           T       T   *   F
           │       │       │
           F       F       id
           │       │
           id      id
```

*Figure 3.1a: parse tree for id + id * id. The `*` sits deeper than the `+`, so it is done first.*

Both derivations above produce this one tree. That is the key fact: **one parse tree ↔ exactly one leftmost derivation ↔ exactly one rightmost derivation**. Different derivation orders of the same tree are not "different parses".

### Why the tree's shape matters

The tree decides meaning. Evaluating from the leaves up, `id * id` under T is computed first, then added. If a grammar allowed a tree with `+` deeper than `*`, the program `2 + 3 * 4` could mean 20 instead of 14. The next section is about grammars that allow two trees.

### Where it goes wrong

- Mixing up "the derivation is leftmost" with "the parse goes left to right". Both kinds of parser read input left to right; leftmost and rightmost are about *which nonterminal is expanded*.
- Writing a derivation step that rewrites two nonterminals at once. Each `⇒` is exactly one production on one nonterminal.
- Counting steps: the number of steps equals the number of interior nodes of the tree (one production per nonterminal node). Figure 3.1a has 8 interior nodes, and both derivations have 8 steps.

**Check yourself**

<!-- q: idea=derivation type=apply -->
1. Give the leftmost derivation of `( id )` in the expression grammar. How many steps?

<details>
<summary>Answer</summary>

E ⇒ T ⇒ F ⇒ ( E ) ⇒ ( T ) ⇒ ( F ) ⇒ ( id ). **6 steps**, one for each interior node (E, T, F, E, T, F). Only one nonterminal is present at each step, so leftmost and rightmost are identical here.

</details>

<!-- q: idea=parse-tree type=explain wrong="two derivations mean two parse trees" -->
2. A friend says "`id + id * id` has two parse trees because it has a leftmost and a rightmost derivation". What is wrong?

<details>
<summary>Answer</summary>

A leftmost and a rightmost derivation of the same tree are just two orders of applying the same productions to the same nodes; they build one tree. Two parse trees would need two different *leftmost* derivations (or two different rightmost ones). In the E/T/F grammar there is only one.

</details>

## 3.2 Ambiguity, and how to get rid of it

<!-- teaches: ambiguity = ambiguous grammar -->
Here is a simpler-looking grammar for the same expressions:

```text
E → E + E | E * E | ( E ) | id
```

Derive `id + id * id` leftmost, two ways:

```text
(1) E ⇒ E + E ⇒ id + E ⇒ id + E * E ⇒ id + id * E ⇒ id + id * id
(2) E ⇒ E * E ⇒ E + E * E ⇒ id + E * E ⇒ id + id * E ⇒ id + id * id
```

Derivation (1) builds a tree with `+` at the root: `id + (id * id)`. Derivation (2) puts `*` at the root: `(id + id) * id`. Two different trees for one sentence: the grammar is **ambiguous**. A grammar is ambiguous if *some* sentence has more than one parse tree (equivalently, more than one leftmost derivation, or more than one rightmost derivation).

### Counting trees

With `E → E + E | id`, how many parse trees does `id + id + id + id` have? Each tree is a way to fully bracket 4 operands: that is the Catalan number C₃ = 5. In general, n operators give Cₙ = (2n)! / ((n+1)! n!) trees: 1, 2, 5, 14, 42 for n = 1 to 5. A favourite one-mark question.

<!-- risk: Catalan counts for bracketings; standard result -->

### Removing ambiguity: precedence and associativity

<!-- teaches: precedence-grammar = precedence, associativity -->
There is no general algorithm that removes ambiguity (deciding whether a CFG is ambiguous is undecidable). For expressions, though, there is a standard recipe, and the E/T/F grammar is its result:

1. **One nonterminal per precedence level**, lowest first. `+` is lowest: E. `*` next: T. Atoms: F. A lower level can only contain a higher level as a whole, so `*` always ends up deeper in the tree than `+`.
2. **Associativity from the side of the recursion.** `E → E + T` is *left* recursive, so `a + b + c` groups as `(a + b) + c`: left associative. For a right-associative operator like exponent, recurse on the right: `P → F ^ P | F`, so `2 ^ 3 ^ 2` groups as `2 ^ (3 ^ 2)`.

### The dangling else

The other famous ambiguity:

```text
S → if E then S | if E then S else S | other
```

`if E1 then if E2 then S1 else S2` has two trees: the `else` can belong to the inner or the outer `if`. Every real language picks "the `else` matches the nearest unmatched `then`". This can be written into the grammar with "matched" and "unmatched" statement nonterminals, but parser generators usually keep the ambiguous grammar and resolve the conflict by a rule instead (§4.7).

### Where it goes wrong

- Showing two *derivations* is not proof of ambiguity; showing two different *leftmost* derivations (or two trees) is.
- An unambiguous grammar can still be unusable for top-down parsing: the E/T/F grammar is unambiguous but left recursive (§3.3).
- An ambiguous grammar is **never** LL(1) and **never** LR(k). Remember this; it settles many multiple-choice options at once.

**Check yourself**

<!-- q: idea=ambiguity type=apply -->
1. With `E → E - E | num`, how many parse trees does `9 - 5 - 2` have, and what values do they give?

<details>
<summary>Answer</summary>

Two operators: C₂ = 2 trees. `(9 - 5) - 2 = 2` and `9 - (5 - 2) = 6`. Different values, so the ambiguity changes the meaning; a language must make `-` left associative to get 2.

</details>

<!-- q: idea=precedence-grammar type=build -->
2. Write an unambiguous grammar for `+` (left associative, lowest), `*` (left associative) and `^` (right associative, highest), with `id` and brackets.

<details>
<summary>Answer</summary>

```text
E → E + T | T
T → T * P | P
P → F ^ P | F
F → ( E ) | id
```

`^` sits on the deepest level, and its rule recurses on the right, so it is right associative. A common error is writing `P → P ^ F`, which makes `^` left associative.

</details>

## 3.3 Left recursion and left factoring

A top-down parser starts at E and must guess which production to use by looking at the next token. Two features of a grammar break it.

### Left recursion: the parser chasing its own tail

<!-- teaches: left-recursion = left recursion -->
`E → E + T` is **left recursive**: E appears as the first symbol of its own body. A top-down parser for E would say "to parse E, first parse E", call itself without reading any input, and loop forever.

The fix uses a simple observation. `A → Aα | β` generates β followed by any number of α's: `β α α α ...`. Write that directly, with a new nonterminal A' for "the α tail":

```text
A  → β A'
A' → α A' | ε
```

Apply it to the expression grammar. For E: A = E, α = `+ T`, β = T. For T: α = `* F`, β = F.

```text
E  → T E'
E' → + T E' | ε
T  → F T'
T' → * F T' | ε
F  → ( E ) | id
```

This is the grammar the rest of the chapter parses. It generates exactly the same strings. (The trees look different, and left associativity must be restored later by the translation, §5.3.)

With several alternatives, `A → Aα₁ | Aα₂ | β₁ | β₂` becomes `A → β₁A' | β₂A'` and `A' → α₁A' | α₂A' | ε`.

**Indirect left recursion** hides across nonterminals: `S → Aa | b` and `A → Sd | ε` give `S ⇒ Aa ⇒ Sda`. The algorithm (Dragon Book 4.3.3) orders the nonterminals, substitutes earlier ones into later ones until the recursion is direct, then removes it as above.

### Left factoring: postponing a decision

<!-- teaches: left-factoring = left factoring -->
```text
S → if E then S else S | if E then S
```

Seeing the token `if`, which alternative? Both start the same way. The parser cannot decide yet. **Left factoring** pulls out the common prefix and defers the choice until the parser has seen enough:

```text
A → αβ₁ | αβ₂     becomes     A  → α A'
                              A' → β₁ | β₂
```

The dangling-else grammar, abbreviated (`i` = if, `t` = then, `e` = else, `a` = other, `b` = a condition):

```text
S  → i E t S S' | a
S' → e S | ε
E  → b
```

### Where it goes wrong

- Removing left recursion and forgetting the `ε` alternative in A'. Without it, the tail can never stop.
- Thinking left factoring removes ambiguity. It does not: the factored dangling-else grammar is still ambiguous, and §3.5 will show the exact table cell where that bites.
- Left recursion is a problem only for top-down parsers. LR parsers (chapter 4) are perfectly happy with it, and actually prefer it.

**Check yourself**

<!-- q: idea=left-recursion type=apply wrong="A' keeps beta" -->
1. Remove left recursion: `S → S a b | S c | d`.

<details>
<summary>Answer</summary>

α₁ = `a b`, α₂ = `c`, β = `d`:

```text
S  → d S'
S' → a b S' | c S' | ε
```

Check: the original generates `d` followed by any mix of `ab` and `c`, and so does the new one.

</details>

<!-- q: idea=left-factoring type=apply -->
2. Left factor: `A → a b c | a b d | a e`.

<details>
<summary>Answer</summary>

The longest common prefix of all three is `a`: `A → a A'`, `A' → b c | b d | e`. Two alternatives of A' still share `b`, so factor again: `A' → b A'' | e`, `A'' → c | d`. Factoring once is a common slip; keep going until no two alternatives of the same nonterminal share a first symbol.

</details>

## 3.4 FIRST and FOLLOW

The parser sits at nonterminal E' with the next token `+`. Should it use `E' → + T E'` or `E' → ε`? It needs two lookup tables that answer, before parsing starts, "which tokens can this begin with?" and "which tokens can come right after this?". Those are FIRST and FOLLOW (Dragon Book 4.4.2), and computing them is the single most frequently tested skill in compiler questions.

### FIRST: what can this string start with?

<!-- teaches: first-set = FIRST set -->
**FIRST(α)** is the set of terminals that begin strings derived from α, plus ε if α can derive the empty string.

Rules:

1. If X is a terminal: FIRST(X) = {X}.
2. If X → ε is a production: add ε to FIRST(X).
3. If X → Y₁ Y₂ ... Yₖ: add FIRST(Y₁) without ε. If Y₁ can vanish (ε ∈ FIRST(Y₁)), also add FIRST(Y₂) without ε; if Y₂ can vanish too, add FIRST(Y₃); and so on. If *all* Yᵢ can vanish, add ε.

Think of it as "look at the first symbol; if it might be invisible, look through it to the next".

### FIRST for our grammar

```text
E  → T E'          E' → + T E' | ε
T  → F T'          T' → * F T' | ε
F  → ( E ) | id
```

Work bottom-up, from the nonterminals that start with terminals:

- FIRST(F) = { `(`, `id` }
- FIRST(T) = FIRST(F) = { `(`, `id` } (F cannot vanish, so stop there)
- FIRST(E) = FIRST(T) = { `(`, `id` }
- FIRST(E') = { `+`, ε }
- FIRST(T') = { `*`, ε }

### FOLLOW: what can come right after this?

<!-- teaches: follow-set = FOLLOW set -->
**FOLLOW(A)** is the set of terminals that can appear immediately to the right of A in some sentential form. It never contains ε. The end-of-input marker `$` counts as a terminal here.

Rules:

1. Put `$` in FOLLOW(S), S the start symbol.
2. For each production `A → α B β`: everything in FIRST(β) except ε goes into FOLLOW(B).
3. For each production `A → α B`, or `A → α B β` where β can vanish: everything in FOLLOW(A) goes into FOLLOW(B). In words: "if B can be last in A's body, whatever follows A also follows B".

Repeat until nothing changes.

### FOLLOW for our grammar, step by step

- Rule 1: FOLLOW(E) ∋ `$`.
- `F → ( E )`: `)` follows E. FOLLOW(E) = { `$`, `)` }.
- `E → T E'`: E' is last, so FOLLOW(E) ⊆ FOLLOW(E'). FOLLOW(E') = { `$`, `)` }.
- `E → T E'`: FIRST(E') without ε = { `+` } goes into FOLLOW(T). And E' can vanish, so FOLLOW(E) also goes into FOLLOW(T). FOLLOW(T) = { `+`, `$`, `)` }.
- `E' → + T E'`: same pattern, adds nothing new.
- `T → F T'`: T' is last: FOLLOW(T') = FOLLOW(T) = { `+`, `$`, `)` }.
- `T → F T'`: FIRST(T') without ε = { `*` } into FOLLOW(F), and T' can vanish, so FOLLOW(T) too. FOLLOW(F) = { `*`, `+`, `$`, `)` }.

| | FIRST | FOLLOW |
|---|---|---|
| E | ( id | ) $ |
| E' | + ε | ) $ |
| T | ( id | + ) $ |
| T' | * ε | + ) $ |
| F | ( id | * + ) $ |

<!-- risk: FIRST/FOLLOW table worked by hand; confirmed by throwaway script and matches Dragon Book Example 4.30 -->

A sanity check: FOLLOW grows as you go down the precedence levels (F's FOLLOW contains T's, which contains E's), because whatever can follow a bigger piece can follow its last part.

### A trickier one, GATE style

```text
S → a B D h        B → c C          C → b C | ε
D → E F            E → g | ε        F → f | ε
```

- FIRST(D): FIRST(E) = {g, ε}, E can vanish so add FIRST(F) = {f, ε}; both vanish, so ε. FIRST(D) = { g, f, ε }.
- FOLLOW(D): in `S → a B D h`, h follows D. FOLLOW(D) = { h }.
- FOLLOW(B): FIRST(D h) = { g, f } plus, since D can vanish, h. FOLLOW(B) = { g, f, h }.
- FOLLOW(C): C ends B's body, so FOLLOW(C) = FOLLOW(B) = { g, f, h }.
- FOLLOW(E): FIRST(F) without ε = { f }; F can vanish, so add FOLLOW(D) = { h }. FOLLOW(E) = { f, h }.
- FOLLOW(F): ends D's body: FOLLOW(F) = FOLLOW(D) = { h }.

<!-- risk: FIRST/FOLLOW of the S→aBDh grammar; confirmed by throwaway script -->

### Where it goes wrong

- Putting ε in a FOLLOW set. Never.
- Forgetting `$` in FOLLOW of the start symbol.
- In `A → α B β` with β able to vanish, applying only rule 2 and forgetting rule 3. This is the most common lost mark: in the example above, forgetting it gives FOLLOW(B) = { g, f } without h.
- Computing FOLLOW(X) from productions whose *head* is X. FOLLOW looks at where X appears in *bodies*.

**Check yourself**

<!-- q: idea=first-set type=apply wrong="FIRST stops at a nullable symbol" -->
1. `S → A B c`, `A → a | ε`, `B → b | ε`. Find FIRST(S).

<details>
<summary>Answer</summary>

FIRST(A) = {a, ε}: A can vanish, so look through to B. FIRST(B) = {b, ε}: B can vanish too, so look through to `c`. FIRST(S) = { a, b, c }. No ε, because `c` cannot vanish.

</details>

<!-- q: idea=follow-set type=apply wrong="FOLLOW uses the head's productions" -->
2. `S → A a A b | B b B a`, `A → ε`, `B → ε`. Find FOLLOW(A) and FOLLOW(B).

<details>
<summary>Answer</summary>

A appears twice in S's first body: followed by `a`, then by `b`. FOLLOW(A) = { a, b }. Likewise FOLLOW(B) = { b, a }. A and B's own productions (`→ ε`) are irrelevant to their FOLLOW sets.

</details>

## 3.5 Building the LL(1) table

<!-- teaches: ll1-table = LL(1) parsing table, predictive parsing table -->
With FIRST and FOLLOW in hand, building the **LL(1) parsing table** is a mechanical fill-in. LL(1) means: scan input **L**eft to right, build a **L**eftmost derivation, using **1** token of lookahead. The table M[A, a] says which production to use when the parser must expand A and the next token is a (Dragon Book 4.4.3).

### The rule

For each production `A → α`:

1. For each terminal a in FIRST(α): put `A → α` in M[A, a].
2. If ε ∈ FIRST(α): for each b in FOLLOW(A) (including `$`), put `A → α` in M[A, b].

Empty cells are errors.

Rule 2 is the clever part. When should E' vanish? Exactly when the next token is something that can legally come *after* E': its FOLLOW set.

### Fill it for our grammar

Number the productions:

```text
1  E  → T E'        5  T' → * F T'
2  E' → + T E'      6  T' → ε
3  E' → ε           7  F  → ( E )
4  T  → F T'        8  F  → id
```

- (1) FIRST(T E') = { (, id } → M[E, (], M[E, id].
- (2) FIRST(+ T E') = { + } → M[E', +].
- (3) ε: FOLLOW(E') = { ), $ } → M[E', )], M[E', $].
- (4) FIRST(F T') = { (, id } → M[T, (], M[T, id].
- (5) → M[T', *].
- (6) ε: FOLLOW(T') = { +, ), $ } → M[T', +], M[T', )], M[T', $].
- (7) → M[F, (]. (8) → M[F, id].

| | id | + | * | ( | ) | $ |
|---|---|---|---|---|---|---|
| E | 1 | | | 1 | | |
| E' | | 2 | | | 3 | 3 |
| T | 4 | | | 4 | | |
| T' | | 6 | 5 | | 6 | 6 |
| F | 8 | | | 7 | | |

Every cell has at most one production, so the grammar is **LL(1)**. This is the Dragon Book's Fig. 4.17.

<!-- teaches: ll1-test = LL(1) condition -->
### The LL(1) test without building the table

A grammar is LL(1) exactly when, for every pair of alternatives `A → α | β`:

1. FIRST(α) and FIRST(β) share no terminal.
2. At most one of α, β can derive ε.
3. If β can derive ε, then FIRST(α) and FOLLOW(A) share no terminal.

Condition 3 is the one people forget. It is exactly the clash that rule 2 of the construction creates.

### Watch a conflict appear: the dangling else

```text
S  → i E t S S' | a        S' → e S | ε        E → b
```

FOLLOW(S) contains `$` (start symbol) and, from `S → i E t S S'`, FIRST(S') = { e }. FOLLOW(S') = FOLLOW(S) = { e, $ }.

Now fill row S': `S' → e S` goes in M[S', e]. `S' → ε` goes in FOLLOW(S') = { e, $ }: in M[S', e] too. **Two productions in one cell**: the grammar is not LL(1). The conflict is the ambiguity itself: on seeing `else`, attach it here or leave it for an outer `if`? Parsers settle it by always choosing `S' → e S` (attach to the nearest `if`).

<!-- risk: dangling-else LL(1) conflict at M[S', e]; confirmed by throwaway script -->

### Quick facts for multiple choice

- Left recursive ⇒ not LL(1). Ambiguous ⇒ not LL(1). Not left factored (two alternatives with a common first terminal) ⇒ not LL(1).
- Removing left recursion and left factoring does **not** guarantee LL(1) (the dangling else is factored and still fails).
- Every LL(1) grammar is unambiguous, and every LL(1) grammar is also LR(1) (chapter 4).

### Where it goes wrong

- Putting an ε-production under FIRST instead of FOLLOW.
- Putting `A → α` (where α can vanish but is not just ε, like `A → B C` with both nullable) only under FIRST(α): rule 2 applies to it too.
- Concluding "LL(1)" after checking only condition 1.

**Check yourself**

<!-- q: idea=ll1-table type=apply -->
1. Build the LL(1) table for `S → A B`, `A → a A | ε`, `B → b B | ε`. Is it LL(1)?

<details>
<summary>Answer</summary>

FIRST(A) = {a, ε}, FIRST(B) = {b, ε}, FIRST(S) = {a, b, ε}. FOLLOW(S) = {$}, FOLLOW(A) = {b, $}, FOLLOW(B) = {$}.

| | a | b | $ |
|---|---|---|---|
| S | S → AB | S → AB | S → AB |
| A | A → aA | A → ε | A → ε |
| B | | B → bB | B → ε |

No cell holds two productions: **LL(1)**. Note `S → AB` lands under `$` too, because AB can vanish and `$` ∈ FOLLOW(S).

</details>

<!-- q: idea=ll1-test type=decide wrong="disjoint FIRST sets are enough" -->
2. Is `S → a S b S | b S a S | ε` LL(1)? Use the three conditions.

<details>
<summary>Answer</summary>

Conditions 1 and 2 hold: FIRST of the bodies are {a}, {b}, {ε}. Condition 3: ε is an alternative, so check FIRST(a S b S) = {a} against FOLLOW(S). From `a S b S`, `b` follows S; from `b S a S`, `a` follows S. FOLLOW(S) = { a, b, $ }, which contains `a`. Conflict at M[S, a] (and at M[S, b]): **not LL(1)**. The grammar is in fact ambiguous (`abab` has two trees).

</details>

## 3.6 Recursive descent and the predictive parsing loop

<!-- teaches: recursive-descent = recursive descent, backtracking -->
There are two ways to turn the table into a running parser.

**Recursive descent**: one function per nonterminal. Each function looks at the next token and calls the functions for the body it picks. For `E' → + T E' | ε`:

<!-- code: id=eprime mode=fragment -->
```c
void Eprime(void) {
    if (lookahead == '+') {   /* M[E', +] = E' → + T E' */
        match('+'); T(); Eprime();
    }
    /* otherwise E' → ε: do nothing, return.
       (A careful parser checks lookahead is ) or $ here.) */
}
```

When the choice can be made from one token, as here, this is **predictive**: no **backtracking** (going back and trying another alternative after a failure). General recursive descent may backtrack, which is slow and messy, and left recursion makes it loop forever.

<!-- teaches: predictive-trace = predictive parsing trace -->
**The table-driven loop** replaces the recursion with an explicit stack. Start with `$ E` on the stack (top on the right), and the input followed by `$`:

- Top is a terminal: if it equals the next token, pop it and advance (**match**); else error.
- Top is a nonterminal A: look up M[A, next token]; pop A and push the body *reversed* (so its first symbol is on top). Empty cell: error.
- Top and input both `$`: accept.

Trace `id + id * id` (Dragon Book Fig. 4.21):

| Stack | Input | Action |
|---|---|---|
| $ E | id+id*id$ | E → T E' |
| $ E' T | id+id*id$ | T → F T' |
| $ E' T' F | id+id*id$ | F → id |
| $ E' T' id | id+id*id$ | match id |
| $ E' T' | +id*id$ | T' → ε |
| $ E' | +id*id$ | E' → + T E' |
| $ E' T + | +id*id$ | match + |
| $ E' T | id*id$ | T → F T' |
| $ E' T' F | id*id$ | F → id |
| $ E' T' id | id*id$ | match id |
| $ E' T' | *id$ | T' → * F T' |
| $ E' T' F * | *id$ | match * |
| $ E' T' F | id$ | F → id |
| $ E' T' id | id$ | match id |
| $ E' T' | $ | T' → ε |
| $ E' | $ | E' → ε |
| $ | $ | accept |

The productions in the Action column, read top to bottom, are exactly the leftmost derivation. Eight productions, five matches.

**The usual slip** is pushing the body in the wrong order: push `E'` first, then `T`, so that T is on top and gets expanded first.

**Check yourself**

<!-- q: idea=predictive-trace type=predict -->
1. Using the table of §3.5, where exactly does the parser report an error on `id + * id`?

<details>
<summary>Answer</summary>

After matching `id` and `+` (via E → TE', T → FT', F → id, match, T' → ε, E' → +TE', match +), the stack is `$ E' T` and the next token is `*`. M[T, *] is empty: error, at the `*`. That is the earliest point any parser could notice, because `id +` is a valid prefix and `id + *` is not.

</details>

## 3.7 Practice: an LL(1) parser on paper

You can now write and read grammars, spot and remove ambiguity for expressions, remove left recursion and left factor, compute FIRST and FOLLOW, build and test an LL(1) table, and run the predictive parser. This practice climbs from one FOLLOW set to a full LL(1) design.

**Revise this**

- Write leftmost and rightmost derivations, and draw the parse tree (§3.1).
- Prove ambiguity with two trees; count trees with Catalan numbers (§3.2).
- Remove direct left recursion; left factor until no common prefixes remain (§3.3).
- Compute FIRST and FOLLOW, remembering `$` and the "can vanish" rule (§3.4).
- Fill an LL(1) table; test LL(1) with the three conditions (§3.5).
- Trace the predictive parser with stack, input and action (§3.6).

<!-- q: idea=follow-set type=apply -->
**Task 1 (guided).** In the grammar of §3.4's GATE example, someone writes FOLLOW(C) = { h }. Find the mistake.

<details>
<summary>Answer</summary>

C ends B's body (`B → c C`), so FOLLOW(C) = FOLLOW(B). B is followed by `D h` in S's body; FIRST(D) = {g, f, ε}, and D can vanish, so FOLLOW(B) = { g, f, h }. They jumped straight to h, skipping D because they forgot D's FIRST set.

</details>

<!-- q: idea=predictive-trace type=apply -->
**Task 2 (guided).** Trace the predictive parser on `( id )` with the table of §3.5. How many matches?

<details>
<summary>Answer</summary>

| Stack | Input | Action |
|---|---|---|
| $ E | (id)$ | E → T E' |
| $ E' T | (id)$ | T → F T' |
| $ E' T' F | (id)$ | F → ( E ) |
| $ E' T' ) E ( | (id)$ | match ( |
| $ E' T' ) E | id)$ | E → T E' |
| $ E' T' ) E' T | id)$ | T → F T' |
| $ E' T' ) E' T' F | id)$ | F → id |
| $ E' T' ) E' T' id | id)$ | match id |
| $ E' T' ) E' T' | )$ | T' → ε |
| $ E' T' ) E' | )$ | E' → ε |
| $ E' T' ) | )$ | match ) |
| $ E' T' | $ | T' → ε |
| $ E' | $ | E' → ε |
| $ | $ | accept |

**3 matches**, one per token. T' and E' vanish on `)` because `)` is in their FOLLOW sets.

</details>

<!-- q: idea=ll1-test type=decide unseen="statement grammar with assignment and call" -->
**Task 3 (on your own).** `Stmt → id = Expr | id ( Args )`. Is it LL(1)? If not, fix it so a one-token lookahead parser can handle it.

<details>
<summary>Answer</summary>

Not LL(1): both alternatives start with `id` (condition 1 fails). Left factor:

```text
Stmt  → id Rest
Rest  → = Expr | ( Args )
```

Now `Rest` chooses on `=` or `(`. This is exactly how real parsers handle "is this identifier the start of an assignment or a call?".

</details>

<!-- q: idea=left-recursion type=apply unseen="boolean grammar" -->
**Task 4 (on your own).** Make this grammar LL(1)-ready and compute FIRST and FOLLOW: `B → B or C | C`, `C → C and D | D`, `D → not D | ( B ) | true | false`.

<details>
<summary>Answer</summary>

Remove left recursion:

```text
B  → C B'          B' → or C B' | ε
C  → D C'          C' → and D C' | ε
D  → not D | ( B ) | true | false
```

FIRST(D) = FIRST(C) = FIRST(B) = { not, (, true, false }; FIRST(B') = { or, ε }; FIRST(C') = { and, ε }.

FOLLOW(B) = FOLLOW(B') = { ), $ }; FOLLOW(C) = FOLLOW(C') = { or, ), $ }; FOLLOW(D) = { and, or, ), $ }. It has the same shape as E/T/F, and it is LL(1).

</details>

<!-- q: idea=ll1-table type=build unseen="list grammar" -->
**Task 5 (chapter project).** Grammar for a comma-separated list in square brackets: `L → [ I ] | [ ]`, `I → I , n | n`. Make it LL(1), compute FIRST and FOLLOW, build the table, and trace `[ n , n ]`. You are done when every checklist line is yes.

<!-- checklist: id=list-ll1 -->
- [ ] The left recursion in I is removed and the common `[` in L is factored out.
- [ ] Every ε-production is placed under FOLLOW, not FIRST.
- [ ] No table cell has two productions.
- [ ] The trace ends with `$` on stack and `$` as input.
- [ ] The number of matches equals the number of tokens (5).

<details>
<summary>Answer</summary>

Transformed grammar:

```text
1 L  → [ L'          4 I  → n I'
2 L' → I ]           5 I' → , n I'
3 L' → ]             6 I' → ε
```

FIRST: L = {[}, L' = {n, ]}, I = {n}, I' = {',', ε}. FOLLOW: L = {$}, L' = {$}, I = {]}, I' = {]}.

| | [ | ] | , | n | $ |
|---|---|---|---|---|---|
| L | 1 | | | | |
| L' | | 3 | | 2 | |
| I | | | | 4 | |
| I' | | 6 | 5 | | |

Trace of `[ n , n ]`:

| Stack | Input | Action |
|---|---|---|
| $ L | [n,n]$ | L → [ L' |
| $ L' [ | [n,n]$ | match [ |
| $ L' | n,n]$ | L' → I ] |
| $ ] I | n,n]$ | I → n I' |
| $ ] I' n | n,n]$ | match n |
| $ ] I' | ,n]$ | I' → , n I' |
| $ ] I' n , | ,n]$ | match , |
| $ ] I' n | n]$ | match n |
| $ ] I' | ]$ | I' → ε |
| $ ] | ]$ | match ] |
| $ | $ | accept |

Five matches for five tokens.

</details>
