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

The lexer has done its job on the running line: every token is well formed. For the right-hand side, `initial + rate * 60`, it handed over `<id,2> <+> <id,3> <*> <number,60>`. The Dragon Book, and this chapter, writes that as plain `id + id * id`: the parser only looks at token names, and a number sits in exactly the places a name can, so for now treat both as `id`. Each word is fine. But is the *sentence* fine? `+ id id * id` uses the same words and is nonsense. Telling the two apart is the second desk's job, and it needs a stronger tool than the first desk had.

Why stronger? Regular expressions, and the DFAs of chapter 2, cannot even check that brackets are balanced. Suppose a DFA had 5 states. Feed it `(`, then `((`, and so on up to six open brackets: six different prefixes, only five states, so two of them, say three open and five open, must end in the same state. From then on the DFA cannot tell them apart. If it accepts `((()))`, three open and three closed, it must also accept `((((()))`, five open and three closed, which is unbalanced. More states only move the problem deeper, because nesting can go deeper than any fixed number. Sentence structure needs a tool that can remember nesting: a grammar (Dragon Book 4.2).

### A grammar is a set of rewrite rules

<!-- teaches: cfg = context-free grammar, nonterminal -->
A **context-free grammar** (CFG) has four parts. You met the first two in automata theory:

- **Terminals**: the token names, such as `id`, `+`, `*`, `(`, `)`. They are the leaves; they never get rewritten.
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

<!-- teaches: derivation = derivation, leftmost derivation -->
A **derivation** starts from the start symbol and applies one production at a time until only terminals remain. Each in-between string is called a sentential form. Here is the right side of the running line, `id + id * id`, grown step by step, always rewriting the *leftmost* nonterminal. That is a **leftmost derivation**:

| Step | Sentential form before | Leftmost nonterminal | Production used | After |
|---|---|---|---|---|
| 1 | E | E | E → E + T | E + T |
| 2 | E + T | E | E → T | T + T |
| 3 | T + T | T (the first one) | T → F | F + T |
| 4 | F + T | F | F → id | id + T |
| 5 | id + T | T | T → T * F | id + T * F |
| 6 | id + T * F | T | T → F | id + F * F |
| 7 | id + F * F | F (the first one) | F → id | id + id * F |
| 8 | id + id * F | F | F → id | id + id * id |

In one line:

```text
E ⇒ E + T ⇒ T + T ⇒ F + T ⇒ id + T ⇒ id + T * F ⇒ id + F * F ⇒ id + id * F ⇒ id + id * id
```

Look at step 1. How did the derivation "know" to start with `E → E + T` and not `E → T`? It did not; the person writing it looked ahead at the whole sentence and chose. A parser cannot cheat like that, and how it makes that choice from one token is what §3.4 and §3.5 are about.

A **rightmost derivation** always rewrites the rightmost nonterminal instead:

```text
E ⇒ E + T ⇒ E + T * F ⇒ E + T * id ⇒ E + F * id ⇒ E + id * id ⇒ T + id * id ⇒ F + id * id ⇒ id + id * id
```

Both take 8 steps and use the same productions, just in a different order. Why care? Because parsers *are* derivations: a top-down parser (this chapter) builds the leftmost derivation; a bottom-up parser (chapter 4) builds the rightmost derivation *in reverse*. Remember that sentence; it is half of parsing theory.

**Change one thing.** Swap the operators: `id * id + id`. The leftmost derivation still starts with `E → E + T`, because `+` is still the last thing done, but now the left E must grow the `*`:

```text
E ⇒ E + T ⇒ T + T ⇒ T * F + T ⇒ F * F + T ⇒ id * F + T ⇒ id * id + T ⇒ id * id + F ⇒ id * id + id
```

Again 8 steps. Step 3 is where it differs: the first T is rewritten with `T → T * F`, so the multiplication hangs under the left side of the `+` this time. The *top* production depends on which operator is done last, never on which one is written first.

### Parse trees: the derivation without the order

<!-- teaches: parse-tree = parse tree -->
A **parse tree** shows which production was applied to which nonterminal, but forgets the order. Root: the start symbol. Each interior node: a nonterminal, with its children being the body of the production used. Leaves, read left to right: the sentence (the tree's *yield*).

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

Both derivations above produce this one tree. That is the key fact: **one parse tree ↔ exactly one leftmost derivation ↔ exactly one rightmost derivation**. Different derivation orders of the same tree are not "different parses". Compare it with the tree in §1.1: that one kept only the operators and operands; this one also shows every grammar rule used to get there, which is why it is taller.

### Why the tree's shape matters

The tree decides meaning. Evaluating from the leaves up, `id * id` under T is computed first, then added. If a grammar allowed a tree with `+` deeper than `*`, the program `2 + 3 * 4` could mean 20 instead of 14. The next section is about grammars that allow two trees.

Why not just use the most powerful grammars and parsers there are? Because a parser for *any* context-free grammar takes time that grows with the cube of the input length in the worst case. Double the size of a source file and such a parser could take eight times as long. Compilers instead restrict themselves to grammars that can be parsed in one left-to-right sweep, in time proportional to the length. This chapter's LL(1) grammars and chapter 4's LR grammars are those restricted families, and most of this chapter is about bending a grammar until it fits.

### Where it goes wrong

- Mixing up "the derivation is leftmost" with "the parse goes left to right". Both kinds of parser read input left to right; leftmost and rightmost are about *which nonterminal is expanded*.
- Writing a derivation step that rewrites two nonterminals at once. Each `⇒` is exactly one production on one nonterminal.
- Writing `E ⇒ E + T ⇒ E + T * F` and calling it leftmost. Every step is a legal rewrite, so it *is* a derivation, but step 2 rewrote T while E was still to its left. An examiner who asked for the leftmost derivation gives it no marks; a checker program flags exactly that step.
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

<!-- q: idea=derivation type=apply wrong="the first operator written is the top production" -->
3. Write the rightmost derivation of `id * id + id`. Which production is used first, and how many steps does it take?

<details>
<summary>Answer</summary>

E ⇒ E + T ⇒ E + F ⇒ E + id ⇒ T + id ⇒ T * F + id ⇒ T * id + id ⇒ F * id + id ⇒ id * id + id. **8 steps**, starting with `E → E + T`, because `+` is done last even though `*` is written first. The rightmost derivation finishes the right-hand `id` before it even opens up the `*`.

</details>

## 3.2 Ambiguity, and how to get rid of it

<!-- teaches: ambiguity = ambiguous grammar -->
The E/T/F grammar has three nonterminals and six productions just to say "plus, times, brackets, names". Here is a simpler-looking grammar for the same expressions, the one most people would write first:

```text
E → E + E | E * E | ( E ) | id
```

It generates exactly the same strings. So why does this book not use it? Derive `id + id * id` leftmost, two ways:

```text
(1) E ⇒ E + E ⇒ id + E ⇒ id + E * E ⇒ id + id * E ⇒ id + id * id
(2) E ⇒ E * E ⇒ E + E * E ⇒ id + E * E ⇒ id + id * E ⇒ id + id * id
```

Both are honest leftmost derivations: at every step the leftmost E is rewritten. They differ at step 1, where (1) picks `E → E + E` and (2) picks `E → E * E`. Here are the two trees they build:

<!-- fig: id=amb-plus
title: Tree (1): + at the root
kind: tree
box r: E
box a: E
box plus: +
box b: E
box x: id
box c: E
box times: *
box d: E
box y: id
box z: id
r -> a
r -> plus
r -> b
a -> x
b -> c
b -> times
b -> d
c -> y
d -> z
hot: plus
-->
![Tree, top to bottom. E leads to E. E leads to +. E leads to E. E leads to id. E leads to E. E leads to *. E leads to E. E leads to id. E leads to id. + is highlighted.](fig/03-grammars-and-top-down-parsing/amb-plus.svg)

<!-- fig: id=amb-times
title: Tree (2): * at the root
kind: tree
box r: E
box a: E
box times: *
box b: E
box c: E
box plus: +
box d: E
box x: id
box y: id
box z: id
r -> a
r -> times
r -> b
a -> c
a -> plus
a -> d
c -> x
d -> y
b -> z
hot: times
-->
![Tree, top to bottom. E leads to E. E leads to *. E leads to E. E leads to E. E leads to +. E leads to E. E leads to id. E leads to id. E leads to id. * is highlighted.](fig/03-grammars-and-top-down-parsing/amb-times.svg)

Put numbers in: `2 + 3 * 4`. Tree (1) works out `3 * 4` first, because it is deeper, and gets 2 + 12 = **14**. Tree (2) works out `2 + 3` first and gets 5 × 4 = **20**. One line of source, two meanings, and the grammar does not say which one the programmer meant. A compiler built on this grammar could translate your program either way.

Two different trees for one sentence: the grammar is **ambiguous**. A grammar is ambiguous if *some* sentence has more than one parse tree (equivalently, more than one leftmost derivation, or more than one rightmost derivation).

### Counting trees: a GATE numerical

With `E → E + E | id`, how many parse trees does `id + id + id + id` have? Each tree is a way to fully bracket 4 operands: `((a+b)+c)+d`, `(a+(b+c))+d`, `(a+b)+(c+d)`, `a+((b+c)+d)`, `a+(b+(c+d))`. Five. In general, n operators give the Catalan number Cₙ = (2n)! / ((n+1)! n!) trees: 1, 2, 5, 14, 42 for n = 1 to 5, the same counts a throwaway tree-counting program gives. A favourite one-mark question.

The operators do not have to be the same. With `E → E + E | E * E | id`, `id + id * id + id` has 3 operators, so C₃ = **5** trees: the grammar treats `+` and `*` alike, so any bracketing is allowed. Only the number of operators matters.

### Removing ambiguity: precedence and associativity

<!-- teaches: precedence-grammar = precedence, associativity -->
There is no general algorithm that removes ambiguity (deciding whether a CFG is ambiguous is undecidable). For expressions, though, there is a standard recipe, and the E/T/F grammar is its result:

1. **One nonterminal per precedence level**, lowest first. `+` is lowest: E. `*` next: T. Atoms: F. A lower level can only contain a higher level as a whole, so `*` always ends up deeper in the tree than `+`.
2. **Associativity from the side of the recursion.** `E → E + T` is *left* recursive, so `a + b + c` groups as `(a + b) + c`: left associative. For a right-associative operator like exponent, recurse on the right: `P → F ^ P | F`, so `2 ^ 3 ^ 2` groups as `2 ^ (3 ^ 2)`.

Watch rule 1 forbid tree (2). In E/T/F, for `*` to be at the top of `id + id * id`, the tree would need `T → T * F` with the left T producing `id + id`. But T can only produce a `+` inside brackets, through `F → ( E )`. There are no brackets in the sentence, so that tree cannot be built. Only tree (1)'s shape survives, and a tree-counting program agrees: E/T/F gives `id + id * id` exactly one tree, and `id + id * id + id` exactly one too.

Change one thing: write the brackets, `( id + id ) * id`. Now `F → ( E )` is available, the `+` hides inside an F, and the `*` is at the top. The grammar did not forbid adding first; it only insists that you say so.

### The dangling else

The other famous ambiguity:

```text
S → if E then S | if E then S else S | other
```

`if E1 then if E2 then S1 else S2` has two trees: the `else` can belong to the inner or the outer `if`. It matters. With E1 true and E2 false, "inner" runs S2; "outer" runs nothing. With E1 false, "inner" runs nothing; "outer" runs S2. Same code, opposite behaviour.

Every real language picks "the `else` matches the nearest unmatched `then`". This can be written into the grammar by separating statements whose every `then` already has its `else` (matched, M) from the rest (unmatched, U):

```text
S → M | U
M → if E then M else M | other
U → if E then S | if E then M else U
```

The trick is that only a matched statement may sit between `then` and `else`, so an `else` can never skip over an inner `if` that is still waiting for one. A tree-counting program finds exactly one tree for `if b then if b then other else other` with this grammar, against two with the original, and the same set of sentences up to length 9. Parser generators usually keep the short ambiguous grammar instead and settle the conflict with a rule (§4.7).

### What the cure costs

The unambiguous grammar is bigger, and it makes the parser work harder. In `E → E + E | E * E | ( E ) | id`, a lone `id` is derived in one step. In E/T/F it takes three: E ⇒ T ⇒ F ⇒ id. Every operand in every expression of every program pays for those chain steps. That is the price of having the grammar itself say which tree is meant, and it is one reason tools like YACC let you keep the short grammar and state precedence separately.

### Where it goes wrong

- Showing two *derivations* is not proof of ambiguity; showing two different *leftmost* derivations (or two trees) is. A leftmost and a rightmost derivation of `id + id * id` in E/T/F are two derivations and one tree.
- An unambiguous grammar can still be unusable for top-down parsing: the E/T/F grammar is unambiguous but left recursive (§3.3).
- Proving a grammar unambiguous by trying a few sentences and finding one tree each. One sentence with two trees proves ambiguity; no number of sentences with one tree proves the opposite.
- An ambiguous grammar is **never** LL(1) (§3.5) and **never** LR(k) (chapter 4). Remember this; it settles many multiple-choice options at once.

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

<!-- q: idea=ambiguity type=apply wrong="the count depends on which operators appear" -->
3. With `E → E + E | E * E | id`, how many parse trees does `id * id + id * id + id` have? With E/T/F, how many?

<details>
<summary>Answer</summary>

Four operators, so C₄ = **14** trees in the ambiguous grammar: the mix of `+` and `*` does not matter, only the count of operators. In E/T/F, exactly **1**: precedence and left associativity fix the shape as `((id * id) + (id * id)) + id`.

</details>

## 3.3 Left recursion and left factoring

A top-down parser starts at E and must choose which production to use by looking at the next token, with no going back. That is a stricter game than the derivations of §3.1, where you could look at the whole sentence before choosing. Two features of a grammar make the game impossible to win, and this section removes both.

### Left recursion: the parser chasing its own tail

<!-- teaches: left-recursion = left recursion -->
`E → E + T` is **left recursive**: E appears as the first symbol of its own body. Write the parser the obvious way, one function per nonterminal, and the function for E begins by calling the function for E:

<!-- code: id=leftrec mode=fragment -->
```c
void E(void) {
    E();          /* E → E + T: first parse an E ... */
    match('+');
    T();
}
```

Walk it on `id + id`. `E()` is called with the next token `id`. Its first act is to call `E()`, which has not read anything, so the next token is still `id`, and the new `E()` calls `E()` again, and so on. No call ever reaches `match`, no token is ever consumed, and each call takes a little more of the stack. A version of this function compiled with gcc on this machine got about 500,000 calls deep before the program died with `Segmentation fault`. The parser did not reject the input; it never got to look at it.

Notice that `E → T` would not have saved it. The function cannot know that it should pick `E → T` this time, because both alternatives can start with `id`; it would need to know how many `+` signs are coming before it has read any.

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

This is the grammar the rest of the chapter parses. It generates exactly the same strings (a throwaway program compared both grammars on every string of up to 6 tokens). Now walk `id + id` leftmost in the new grammar:

```text
E ⇒ T E' ⇒ F T' E' ⇒ id T' E' ⇒ id E' ⇒ id + T E' ⇒ id + F T' E' ⇒ id + id T' E' ⇒ id + id E' ⇒ id + id
```

Every step either eats a token or makes a choice that the next token settles. At `id T' E'` the next token is `+`, and T' can only start with `*`, so T' must vanish; at `id E'` the `+` matches `E' → + T E'` exactly; at the end, with no tokens left, both T' and E' vanish. Nine steps, against six for `id + id` in E/T/F: the ε-steps are the price.

There is a second price. The trees now lean right: in `a - b - c`, the second `-` hangs *under* the first instead of above it, so the tree no longer shows that `-` groups to the left. Left associativity must be restored later by the translation (§5.3).

With several alternatives, `A → Aα₁ | Aα₂ | β₁ | β₂` becomes `A → β₁A' | β₂A'` and `A' → α₁A' | α₂A' | ε`.

Why not write the grammar with right recursion from the start, `E → T + E | T`? It removes the loop just as well, but it makes `+` right associative in the tree, and both of its alternatives still start with T, so it would need left factoring next. Grammar writers for top-down parsers end up with the E' form either way; the recipe above just gets there in one step.

### Indirect left recursion

It can hide across nonterminals. Take the Dragon Book's own case (Example 4.20):

```text
S → A a | b
A → A c | S d | ε
```

A → A c is direct and easy to spot. But also S ⇒ A a ⇒ S d a: S comes back as the first symbol of something S produced, with no token read in between. The algorithm (Dragon Book 4.3.3) orders the nonterminals, S first, then A, and removes the recursion in two moves:

1. In A's productions, replace a leading S by S's bodies. `A → S d` becomes `A → A a d | b d`. Now A's productions are `A → A c | A a d | b d | ε`: all the recursion is direct.
2. Remove the direct recursion. α₁ = `c`, α₂ = `a d`, β₁ = `b d`, β₂ = ε:

```text
S  → A a | b
A  → b d A' | A'
A' → c A' | a d A' | ε
```

A throwaway program checked that this grammar and the original accept exactly the same strings up to length 7. The one slip to avoid is in step 2: β₂ = ε gives `A → A'`, not nothing.

### Left factoring: postponing a decision

<!-- teaches: left-factoring = left factoring -->
```text
S → if E then S else S | if E then S
```

Seeing the token `if`, which alternative? Both start the same way, and the difference (an `else` or not) is far away, after a whole condition and a whole statement. A one-token parser cannot decide yet. **Left factoring** pulls out the common prefix and defers the choice until the parser has seen enough:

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

Walk `i b t a e a` ("if b then other else other"). On `i`, only one production of S starts with `i`: take it, no choice needed. Match `i`, parse `E` as `b`, match `t`, parse the inner S as `a`. Now the parser stands at S' with the next token `e`, and only now does it decide: `e` means `S' → e S`. The decision that was impossible at the start has become easy, because it was moved to the exact point where the deciding token arrives.

### Where it goes wrong

- Removing left recursion and forgetting the `ε` alternative in A'. Then `E' → + T E'` is the only rule for E', every E' must produce another E', and no derivation can ever finish: the grammar generates no sentences at all. A parser built from it rejects even `id`.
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

<!-- q: idea=left-recursion type=predict wrong="only direct left recursion matters" -->
3. `S → A b | c`, `A → S a | d`. Is there left recursion? If so, remove it.

<details>
<summary>Answer</summary>

Yes, indirect: S ⇒ A b ⇒ S a b. Substitute S into A: `A → A b a | c a | d`. Now remove the direct recursion: `A → c a A' | d A'`, `A' → b a A' | ε`, with `S → A b | c` unchanged. The grammar generates `c`, and `c a` or `d` followed by any number of `b a`, then a final `b`.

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

Every member is a promise you can check. `(` is in FIRST(E) because E ⇒ T E' ⇒ F T' E' ⇒ ( E ) T' E': a string that starts with `(`. If you ever doubt a member, find such a derivation; if you cannot, the member is probably wrong.

### FOLLOW: what can come right after this?

<!-- teaches: follow-set = FOLLOW set -->
**FOLLOW(A)** is the set of terminals that can appear immediately to the right of A in some sentential form. It never contains ε. The end-of-input marker `$` counts as a terminal here.

Rules:

1. Put `$` in FOLLOW(S), S the start symbol. Always do this first.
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

<!-- checked: how=run date=2026-11-29 ref="throwaway script tools/grammar.py on E→TE', E'→+TE'|ε, T→FT', T'→*FT'|ε, F→(E)|id: FIRST and FOLLOW match all five rows" h=513e85c4 -->

A sanity check: FOLLOW grows as you go down the precedence levels (F's FOLLOW contains T's, which contains E's), because whatever can follow a bigger piece can follow its last part.

### Why "repeat until nothing changes" is not a formality

The walk above was done in a clever order: it looked at `F → ( E )` second, so `)` was in FOLLOW(E) before anything copied from it. Do it the mechanical way instead, visiting the productions in the order they are written (E, E', T, T', F), and see what each pass gives:

| | After pass 1 | After pass 2 | After pass 3 |
|---|---|---|---|
| FOLLOW(E) | $ ) | $ ) | $ ) |
| FOLLOW(E') | $ | $ ) | $ ) |
| FOLLOW(T) | + $ | + $ ) | + $ ) |
| FOLLOW(T') | + $ | + $ ) | + $ ) |
| FOLLOW(F) | * + $ | * + $ ) | * + $ ) |

In pass 1, E' copied FOLLOW(E) when it was still just { `$` }, because `F → ( E )` comes last. The `)` arrived too late for that pass. Pass 2 copies it everywhere, and pass 3 changes nothing, which is how you know you are done. Stop after one pass and four of your five FOLLOW sets are missing `)`. In an exam, either use a clever order and then check once more, or do a second pass; never trust one.

### Checking a FOLLOW set with witnesses

Like FIRST, each FOLLOW member is a promise: some sentential form has that terminal right after the nonterminal. Here are witnesses for all four members of FOLLOW(F):

- `*`: E ⇒ T E' ⇒ F T' E' ⇒ F * F T' E'
- `+`: E ⇒ T E' ⇒ F T' E' ⇒ F E' ⇒ F + T E'
- `)`: E ⇒ T E' ⇒ F T' E' ⇒ ( E ) T' E' ⇒ ( T E' ) T' E' ⇒ ( F T' E' ) T' E' ⇒ ( F E' ) T' E' ⇒ ( F ) T' E'
- `$`: E ⇒ T E' ⇒ F T' E' ⇒ F E' ⇒ F, and the end of input comes right after it

Look at how the `+` and `)` witnesses work: T' and E' vanish, so F ends up next to whatever came after them. That is rule 3 in action.

### Why compute them in advance?

A parser could, in principle, work out "can E' start with `+`?" on the spot, by trying derivations. That would mean searching at every token of every program. FIRST and FOLLOW move all that searching to one moment, before parsing starts, and boil it down to sets you can look up. The parser then never searches; it reads one token and looks up one answer. The cost is that the sets only describe the grammar, not the input, so they can only help when one token is enough to decide. When it is not, the sets show you exactly where, as the next section's conflicts will.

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script tools/grammar.py on S→aBDh grammar: FIRST(D)={g,f,ε}, FOLLOW B,C={g,f,h}, D={h}, E={f,h}, F={h}" h=673aa846 -->

### Where it goes wrong

The most common lost mark is rule 3: in `A → α B β` with β able to vanish, applying rule 2 and forgetting rule 3. Make it happen on our grammar. In `T → F T'`, T' is last, so rule 3 copies FOLLOW(T) = { `+`, `)`, `$` } into FOLLOW(T'). Forget it and FOLLOW(T') comes out empty. The table of §3.5 then has no entry at M[T', `+`], and the parser, given the perfectly good input `id + id`, does this:

| Stack | Input | Action |
|---|---|---|
| $ E | id+id$ | E → T E' |
| $ E' T | id+id$ | T → F T' |
| $ E' T' F | id+id$ | F → id |
| $ E' T' id | id+id$ | match id |
| $ E' T' | +id$ | error: M[T', +] is empty |

It rejects a correct program at the `+`, because nobody told it that T' may vanish when a `+` is next. (§3.6 explains how to read a trace like this.) The symptom to recognise: valid input rejected right where a nonterminal that can vanish should have done so.

The other usual slips:

- Putting ε in a FOLLOW set. Never.
- Forgetting `$` in FOLLOW of the start symbol.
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

<!-- q: idea=follow-set type=apply -->
3. Give a witness derivation showing that `)` is in FOLLOW(T').

<details>
<summary>Answer</summary>

E ⇒ T E' ⇒ F T' E' ⇒ ( E ) T' E' ⇒ ( T E' ) T' E' ⇒ ( F T' E' ) T' E' ⇒ ( F T' ) T' E'. The inner E' vanished, so the inner T' now stands right before `)`.

</details>

## 3.5 Building the LL(1) table

<!-- teaches: ll1-table = LL(1) parsing table, predictive parsing table -->
With FIRST and FOLLOW in hand, building the **LL(1) parsing table** is a mechanical fill-in. LL(1) means: scan input **L**eft to right, build a **L**eftmost derivation, using **1** token of lookahead. The table M[A, a] says which production to use when the parser must expand A and the next token is a (Dragon Book 4.4.3). It is the answer to the question §3.1 left open: how does a parser choose the production at each step without seeing the whole sentence? It looks it up.

### The rule

For each production `A → α`:

1. For each terminal a in FIRST(α): put `A → α` in M[A, a].
2. If ε ∈ FIRST(α): for each b in FOLLOW(A) (including `$`), put `A → α` in M[A, b].

Empty cells are errors.

Rule 2 is the clever part. When should E' vanish? Exactly when the next token is something that can legally come *after* E': its FOLLOW set. If the next token is `)`, the parser is at the end of a bracketed expression, and E' has nothing more to add.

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

Read row T' as a story. On `*`, there is more multiplying to do: production 5. On `+`, `)` or `$`, the term is finished and T' bows out: production 6. On `id` or `(`, the cell is empty, and it should be: an `id` straight after a complete term (as in `id id`) is a syntax error, and this empty cell is exactly where the parser will report it.

<!-- teaches: ll1-test = LL(1) condition -->
### The LL(1) test without building the table

A grammar is LL(1) exactly when, for every pair of alternatives `A → α | β`:

1. FIRST(α) and FIRST(β) share no terminal.
2. At most one of α, β can derive ε.
3. If β can derive ε, then FIRST(α) and FOLLOW(A) share no terminal.

Condition 3 is the one people forget. It is exactly the clash that rule 2 of the construction creates.

### Change one thing: a grammar that fails only condition 3

```text
S → A a
A → a | ε
```

The alternatives of A are `a` and ε: FIRST sets {a} and {ε}, no shared terminal, so conditions 1 and 2 hold. But FOLLOW(A) = { a } (from `S → A a`), and FIRST(a) = { a }. Condition 3 fails, and the table shows it: `A → a` goes in M[A, a] by rule 1, and `A → ε` goes in M[A, a] by rule 2. Two productions in one cell.

In plain words: the parser is at A and sees an `a`. Is that the A's own `a`, or the `a` that comes after A? With input `a`, A must vanish; with input `a a`, A must take the first `a`. One token of lookahead cannot tell, because both inputs start with the same token. The grammar is not ambiguous; it just needs to see further than LL(1) allows.

### Watch a conflict appear: the dangling else

```text
S  → i E t S S' | a        S' → e S | ε        E → b
```

FOLLOW(S) contains `$` (start symbol) and, from `S → i E t S S'`, FIRST(S') = { e }. FOLLOW(S') = FOLLOW(S) = { e, $ }.

Now fill row S': `S' → e S` goes in M[S', e]. `S' → ε` goes in FOLLOW(S') = { e, $ }: in M[S', e] too. **Two productions in one cell**: the grammar is not LL(1). The conflict is the ambiguity itself: on seeing `else`, attach it here or leave it for an outer `if`? Parsers settle it by always choosing `S' → e S` (attach to the nearest `if`).

<!-- checked: how=run date=2026-11-29 ref="throwaway script tools/grammar.py on dangling-else grammar: FOLLOW(S')={e,$}, only LL(1) conflict at M[S',e]" h=eb76e0c4 -->

### A GATE-style table question

```text
S → a A b B | b A a B | ε
A → S
B → S
```

Exams ask: which productions go in M[S, a], M[S, b] and M[B, $], and is the grammar LL(1)? Work it in order.

- FIRST(S) = { a, b, ε }, and since A → S and B → S, FIRST(A) = FIRST(B) = { a, b, ε }.
- FOLLOW(S): `$` first. A → S and B → S put FOLLOW(A) and FOLLOW(B) into FOLLOW(S). FOLLOW(A) = { b, a } (A is followed by `b` in the first body and by `a` in the second). FOLLOW(B) = FOLLOW(S), since B ends both bodies. So FOLLOW(S) = { $, a, b }.
- M[S, a]: `S → a A b B` by rule 1, and `S → ε` by rule 2, since `a` ∈ FOLLOW(S). Two entries.
- M[S, b]: `S → b A a B` and `S → ε`. Two entries.
- M[S, $]: `S → ε` only.
- M[B, $]: `B → S` (S can vanish and `$` ∈ FOLLOW(B)). Likewise M[A, a] and M[A, b] hold `A → S`.

Not LL(1): conflicts in M[S, a] and M[S, b], both of the condition-3 kind. A throwaway program built the same table with the same two conflicts.

### Where it goes wrong

The slip that costs the most is putting an ε-production under FIRST instead of FOLLOW: since FIRST(ε) has no terminals, rule 1 puts it nowhere, and productions 3 and 6 vanish from the table. Feed the parser the simplest input there is, `id`:

| Stack | Input | Action |
|---|---|---|
| $ E | id$ | E → T E' |
| $ E' T | id$ | T → F T' |
| $ E' T' F | id$ | F → id |
| $ E' T' id | id$ | match id |
| $ E' T' | $ | error: M[T', $] is empty |

A one-token program rejected, at the very end, because T' was never allowed to vanish. If your table rejects inputs at `)` or `$`, look at the ε-productions first.

Two more:

- Putting `A → α` (where α can vanish but is not just ε, like `A → B C` with both B and C able to vanish) only under FIRST(α): rule 2 applies to it too.
- Concluding "LL(1)" after checking only condition 1.

### Why one token, and what it costs

An LL(1) parser does a fixed, small amount of work per token: one table lookup, one push or pop. That makes it fast, and simple enough to write by hand, which is why many production compilers use hand-written top-down parsers built on exactly this idea. The price is paid by the grammar writer: the grammar must be free of left recursion, left factored, and still pass condition 3, which some perfectly reasonable grammars never do. Chapter 4's LR parsers accept far more grammars, at the cost of tables too big to build by hand for a real language.

### Quick facts for multiple choice

- Left recursive ⇒ not LL(1). Ambiguous ⇒ not LL(1). Not left factored (two alternatives with a common first terminal) ⇒ not LL(1).
- Removing left recursion and left factoring does **not** guarantee LL(1) (the dangling else is factored and still fails).
- Every LL(1) grammar is unambiguous, and every LL(1) grammar is also LR(1) (chapter 4).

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

<!-- q: idea=ll1-test type=decide wrong="a conflict means the grammar is ambiguous" -->
3. Is the grammar `S → A a`, `A → a | ε` ambiguous? What does its LL(1) conflict tell you, then?

<details>
<summary>Answer</summary>

Not ambiguous: it generates exactly `a` and `a a`, each with one tree. The conflict at M[A, a] only says that one token of lookahead is not enough to choose; it says nothing about ambiguity. Ambiguous implies not LL(1), but not LL(1) does not imply ambiguous.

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

The productions in the Action column, read top to bottom, are exactly the leftmost derivation. Eleven productions, five matches.

**The usual slip** is pushing the body in the wrong order: push `E'` first, then `T`, so that T is on top and gets expanded first.

The two parsers are one machine in two costumes. At any moment, the stack of the loop holds exactly the work the recursive-descent functions still owe: in the third row, `$ E' T' F`, the function for F is running, T's function will finish its T' next, and E's function its E' after that. Recursion keeps that list on the C call stack; the loop keeps it in an array you can print.

Feed it a broken line, `id id`. After `E → T E'`, `T → F T'`, `F → id` and `match id`, the stack is `$ E' T'` and the next token is `id`. M[T', id] is empty: error, reported at the second `id`, the first token that could not possibly fit.

**Check yourself**

<!-- q: idea=predictive-trace type=predict -->
1. Using the table of §3.5, where exactly does the parser report an error on `id + * id`?

<details>
<summary>Answer</summary>

After matching `id` and `+` (via E → TE', T → FT', F → id, match, T' → ε, E' → +TE', match +), the stack is `$ E' T` and the next token is `*`. M[T, *] is empty: error, at the `*`. That is the earliest point any parser could notice, because `id +` is a valid prefix and `id + *` is not.

</details>

<!-- q: idea=recursive-descent type=explain wrong="recursive descent and the table loop are different algorithms" -->
2. In the trace of `id + id * id`, the row `$ E' T' F * ` shows the stack just after `T' → * F T'`. Which recursive-descent functions would be active at that moment, and which one is about to call `match('*')`?

<details>
<summary>Answer</summary>

`E` called `Eprime`, which called `T`, which called `Tprime`; `Tprime` has chosen `T' → * F T'` and is about to call `match('*')`, then `F()`, then `Tprime()` again. The stack `$ E' T' F *` lists that same unfinished work, read from the top: `*`, F and T' are what `Tprime` still owes, and E' is the recursive call `Eprime` will make once `T` returns.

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
