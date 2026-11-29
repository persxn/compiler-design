# Chapter 3: Grammars and top-down parsing

<!-- contents -->
- [3.1 Grammars, derivations and parse trees](#31-grammars-derivations-and-parse-trees)
- [3.2 Ambiguity, and how to get rid of it](#32-ambiguity-and-how-to-get-rid-of-it)
- [3.3 Left recursion and left factoring](#33-left-recursion-and-left-factoring)
- [3.4 FIRST and FOLLOW](#34-first-and-follow)
- [3.5 Building the LL(1) table](#35-building-the-ll1-table)
- [3.6 Recursive descent and the predictive parsing loop](#36-recursive-descent-and-the-predictive-parsing-loop)
- [3.7 Practice: an LL(1) parser on paper](#37-practice-an-ll1-parser-on-paper)
- [3.8 Question bank](#38-question-bank)
<!-- /contents -->

## 3.1 Grammars, derivations and parse trees

The lexer has done its job on the running line: every token is well formed. For the right-hand side, `initial + rate * 60`, it handed over `<id,2> <+> <id,3> <*> <number,60>`. The Dragon Book, and this chapter, writes that as plain `id + id * id`: the parser only looks at token names, and a number sits in exactly the places a name can, so for now treat both as `id`. Each word is fine. But is the *sentence* fine? `+ id id * id` uses the same words and is nonsense. Telling the two apart is the second desk's job, and it needs a stronger tool than the first desk had.

### Where the parser sits

The parser does not receive a finished list of tokens. It *asks* for them, one at a time, by calling the lexer's `getNextToken()`; §2.1 walked one such call through, character by character, and Figure 2.1a drew it. Each token it gets, it checks against the grammar: can the sentence so far still be completed into a legal one? Its output is a parse tree, handed to the rest of the front end. In a real compiler that tree is often never stored: the checking and translating of the later desks are done in the middle of parsing, as each piece is recognised (chapter 5 shows how). All three desks read and write the same notebook, the symbol table of §1.4.

<!-- fig: id=parser-place
title: Where the parser sits (Dragon Book Fig. 4.1)
box src: source program
box lex: lexical analyzer
box par: parser
box rest: rest of front end
box ir: intermediate\ncode (chapter 6)
store sym: symbol table
src -> lex
lex -> par: token
par ..> lex: `getNextToken()`
par -> rest: parse tree
rest -> ir
lex -- sym
par -- sym
rest -- sym
hot: par
-->
![Flow chart, top to bottom. source program leads to lexical analyzer. lexical analyzer leads to parser (token). lexical analyzer is joined to symbol table. parser leads back to lexical analyzer by a dashed arrow (getNextToken()). parser leads to rest of front end (parse tree). parser is joined to symbol table. rest of front end leads to intermediate code (chapter 6). rest of front end is joined to symbol table. parser is highlighted.](fig/03-grammars-and-top-down-parsing/parser-place.svg)

*Figure 3.1a: The parser asks desk 1 for one token at a time with getNextToken() (the call itself is Figure 2.1a), checks the sequence against the grammar, and passes a tree on. The symbol table is shared by all of them.*

There are three families of parsers. *Universal* methods can parse with any grammar at all, but too slowly for a compiler (the end of this section says why). *Top-down* methods build the tree from the root down to the leaves: this chapter. *Bottom-up* methods build it from the leaves up to the root: chapter 4. Both of the last two read the input left to right, one token at a time.

### Why a grammar, and not a regular expression?

Regular expressions, and the DFAs of chapter 2, cannot even check that brackets are balanced. Suppose a DFA had 5 states. Feed it `(`, then `((`, and so on up to six open brackets: six different prefixes, only five states, so two of them, say three open and five open, must end in the same state. From then on the DFA cannot tell them apart. If it accepts `((()))`, three open and three closed, it must also accept `((((()))`, five open and three closed, which is unbalanced. More states only move the problem deeper, because nesting can go deeper than any fixed number. Sentence structure needs a tool that can remember nesting: a grammar (Dragon Book 4.2).

The machine behind a grammar is a finite automaton with a stack added, called a *pushdown automaton*. The stack is the memory that a DFA lacks: push on every `(`, pop on every `)`, and the depth is never forgotten, however deep it goes. The parsers of this chapter and the next are exactly that: a small control program plus a stack.

This places the first three desks on a ladder of machines, each strictly stronger than the one below it:

<!-- fig: id=chomsky
title: Which machine checks what
kind: layers
layer re: Regular (DFA) @ desk 1: lexer
in re: r1 = `id`, `60`, `<=`
layer cf: Context-free (grammar + stack) @ desk 2: parser
in cf: c1 = balanced ( ); c2 = nested if-else
layer cs: Beyond context-free @ desk 3: semantics
in cs: s1 = declared before use; s2 = arg count
-->
![Layers, top to bottom. Regular (DFA) (desk 1: lexer) holds id, 60, <=. Context-free (grammar + stack) (desk 2: parser) holds balanced ( ) and nested if-else. Beyond context-free (desk 3: semantics) holds declared before use and arg count.](fig/03-grammars-and-top-down-parsing/chomsky.svg)

*Figure 3.1b: Each desk needs a stronger machine than the one before. A DFA cannot count brackets; a grammar with its stack can. "Declared before use" and "as many arguments as parameters" are beyond a context-free grammar, so the semantic desk checks them (chapter 5).*

The top band is not hypothetical. "Every variable is declared before it is used" boils down to the language { w c w }: a string w (the declaration), something in between, then the *same* w again (the use). "A call passes as many arguments as the function has parameters" boils down to { aⁿ bᵐ cⁿ dᵐ }: two counts that must each match, crossed over. Neither language has a context-free grammar (Dragon Book 4.3.5). A stack can match one count against one later count, last in first out, but it cannot compare a whole string with a later copy of itself, or keep two crossed counts. So the grammar checks the shape of the program, and the semantic desk, with the symbol table in hand, checks these.
<!-- checked: how=known date=2026-11-29 ref="Dragon Book 4.3.5: L1 = {wcw} abstracts declare-before-use, L2 = {a^n b^m c^n d^m} abstracts parameter count; neither is context-free" h=78a99046 -->

The ladder also works the other way: anything a regular expression can describe, a grammar can describe too. Take any NFA, give each state i a nonterminal Aᵢ, and turn each arrow into a production: an arrow from i to j on `a` becomes `Aᵢ → a Aⱼ`, an ε-arrow becomes `Aᵢ → Aⱼ`, and an accepting state i gets `Aᵢ → ε` (Dragon Book 4.3.1). For `(a|b)*abb`, with the four-state NFA below:

```text
A0 → a A0 | b A0 | a A1
A1 → b A2
A2 → b A3
A3 → ε
```

<!-- fsm: id=nfa-grammar
title: NFA for (a|b)*abb: each state is a nonterminal
start: A0
accept: A3
A0 -> A0: a, b
A0 -> A1: a
A1 -> A2: b
A2 -> A3: b
-->

![State diagram, left to right. Start state A0. Accepting: A3. A0 goes to itself on a, b. A0 goes to A1 on a. A1 goes to A2 on b. A2 goes to A3 on b.](fig/03-grammars-and-top-down-parsing/nfa-grammar.svg)

*Figure 3.1c: Each state is a nonterminal, each arrow a production. A0 → a A1 is the arrow from A0 to A1 on a; A3 accepts, so A3 → ε. Deriving a string from A0 is walking the NFA, one arrow per step.*

A throwaway program compared this grammar with the regular expression on every string of a's and b's up to length 9, and they agree on all of them.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/c7.py: A0..A3 grammar vs re.fullmatch('(a|b)*abb') on all strings over {a,b} up to length 9: identical" h=1c702cdb -->

So why not let the parser do the lexer's work as well, with one grammar down to single characters? Because the split pays: a DFA is much faster than a stack machine on the characters, which are the bulk of the input; the grammar stays small because it never mentions white space or spelling; and each desk can be changed without the other. §2.1 gave the full argument.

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

Read it in plain words: an expression is terms joined by `+`; a term is factors joined by `*`; a factor is a bracketed expression or an identifier. The bar `|` is shorthand: `E → E + T | T` is two productions, `E → E + T` and `E → T`, so the grammar has six.

Written formally, a grammar is a 4-tuple **G = (V, T, P, S)**, the four parts in that order (some books call the nonterminals N instead of V). For the expression grammar: V = { E, T, F }; T = { +, \*, (, ), id }; P = the six productions; S = E. A semester question that says "define a CFG" wants exactly this tuple and one example.

"Context-free" means a nonterminal can be rewritten the same way wherever it appears: the rule for F does not care what is next to F. Every head is one nonterminal standing alone. A *context-sensitive* rule may look at the neighbours, in the form αAβ → αγβ: "A may become γ, but only between α and β". That extra power is what { w c w } would need, and it is exactly what no practical parser can afford.

### Notation used from here on

Exam papers and the Dragon Book (4.2.2) write grammars with a fixed set of letter conventions, so that a production can be read without a list of which symbol is what:

| Written as | Means | Example |
|---|---|---|
| a, b, c; operators; digits; bold or quoted names | terminals | `id`, `+`, `if` |
| A, B, C; S; E, T, F | nonterminals (S, or the head of the first production, is the start symbol) | E, T' |
| X, Y, Z | one grammar symbol, terminal or nonterminal | X in "FIRST(X)" |
| u, v, ..., z | strings of terminals only (possibly empty) | w = `id + id` |
| α, β, γ | strings of grammar symbols (possibly empty) | in `A → α B β` |

So `A → α` is "some production with head A", and `A → αBβ` is "a production whose body contains B somewhere, with α before it and β after it". Section 3.3 onwards uses these letters all the time.

### Derivations: growing a sentence

<!-- teaches: derivation = derivation, leftmost derivation -->
A **derivation** starts from the start symbol and applies one production at a time until only terminals remain. Every string along the way, from the start symbol itself down to the finished sentence, is called a **sentential form**. Here is the right side of the running line, `id + id * id`, grown step by step, always rewriting the *leftmost* nonterminal. That is a **leftmost derivation**:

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

The arrow ⇒ means "becomes, in exactly one step". Two more arrows save writing the steps out. **⇒\*** means "in zero or more steps", so E ⇒\* id + id * id says "E derives this sentence, somehow". **⇒⁺** means "in one or more steps": at least one production is used. A sentential form with no nonterminals left is a **sentence**, and the set of all sentences is the **language** of the grammar:

L(G) = { w | S ⇒\* w, and w is made of terminals only }

Two grammars with the same language are called *equivalent*. Section 3.3 changes a grammar's productions and has to promise that the language stays the same; that promise is "the new grammar is equivalent to the old one".

Look at step 1. How did the derivation "know" to start with `E → E + T` and not `E → T`? It did not; the person writing it looked ahead at the whole sentence and chose. A parser cannot cheat like that, and how it makes that choice from one token is what §3.4 and §3.5 are about.

A **rightmost derivation** always rewrites the rightmost nonterminal instead:

```text
E ⇒ E + T ⇒ E + T * F ⇒ E + T * id ⇒ E + F * id ⇒ E + id * id ⇒ T + id * id ⇒ F + id * id ⇒ id + id * id
```
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/c1.py: leftmost and rightmost derivations of id + id * id read off the one E/T/F tree, 8 steps each, as printed" h=5f8a4f4a -->

Both take 8 steps and use the same productions, just in a different order. Why care? Because parsers *are* derivations: a top-down parser (this chapter) builds the leftmost derivation; a bottom-up parser (chapter 4) builds the rightmost derivation *in reverse*. Remember that sentence; it is half of parsing theory. The rightmost derivation is also called the *canonical* derivation, because it is the one bottom-up parsing is built on.

### Left-sentential and right-sentential forms

<!-- teaches: sentential-form = sentential form -->
A sentential form that appears in some leftmost derivation is a **left-sentential form**; one that appears in some rightmost derivation is a **right-sentential form**. The two derivations above share only their first two strings and their last one: `E`, `E + T` and the sentence are both. The others belong to one side only, and you can tell which by looking:

- `id + T * F` is left-sentential only. That `id` was once an F standing to the left of the T. A rightmost derivation always rewrites the rightmost nonterminal, so it would not touch that F until the T and everything to its right were finished. A finished `id` on the left next to an open T and F therefore never appears in a rightmost derivation.
- `E + T * id` is right-sentential only, by the mirror argument. The `id` at the right end was once an F to the right of E, and a leftmost derivation does not touch anything to the right of E while E is still open.
- `T + T * F` is a sentential form (E ⇒ E + T ⇒ T + T ⇒ T + T * F), but neither. To get it, someone rewrote the right-hand T while the left-hand T was still waiting, which is not leftmost, and then left an open F at the right end with an open T before it, which is not rightmost either.

A throwaway program listed every sentential form of the expression grammar with up to 7 symbols: 1,476 of them, of which 316 are left-sentential, 316 right-sentential, 78 both and 922 neither. Most sentential forms belong to no tidy derivation at all; the two tidy orders are what parsers use. Chapter 4 cares about right-sentential forms in particular: the *handles* a bottom-up parser looks for are pieces of right-sentential forms (§4.1).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u1.py forms(): E/T/F sentential forms up to 7 symbols: 1476 all, 316 left, 316 right, 78 both, 922 neither; E + T * id right only, id + T * F left only, E + T both, T + T * F neither" h=7fffda61 -->

**Change one thing.** Swap the operators: `id * id + id`. The leftmost derivation still starts with `E → E + T`, because `+` is still the last thing done, but now the left E must grow the `*`:

```text
E ⇒ E + T ⇒ T + T ⇒ T * F + T ⇒ F * F + T ⇒ id * F + T ⇒ id * id + T ⇒ id * id + F ⇒ id * id + id
```

Again 8 steps. Step 3 is where it differs: the first T is rewritten with `T → T * F`, so the multiplication hangs under the left side of the `+` this time. The *top* production depends on which operator is done last, never on which one is written first.

### Parse trees: the derivation without the order

<!-- teaches: parse-tree = parse tree -->
A **parse tree** shows which production was applied to which nonterminal, but forgets the order. Root: the start symbol. Each interior node: a nonterminal, with its children being the body of the production used. Leaves, read left to right: the sentence (the tree's *yield*).

<!-- fsm: id=etf-tree
title: id + id * id: L = leftmost step, R = rightmost
dir: TB
shape: box
node e1: E\nL1 · R1
node e2: E\nL2 · R6
node t1: T\nL3 · R7
node f1: F\nL4 · R8
node i1: id
node p: +
node t2: T\nL5 · R2
node t3: T\nL6 · R4
node f2: F\nL7 · R5
node i2: id
node s: *
node f3: F\nL8 · R3
node i3: id
e1 -> e2
e1 -> p
e1 -> t2
e2 -> t1
t1 -> f1
f1 -> i1
t2 -> t3
t2 -> s
t2 -> f3
t3 -> f2
f2 -> i2
f3 -> i3
-->

![State diagram, top to bottom. e1 holds E; L1 · R1. e2 holds E; L2 · R6. t1 holds T; L3 · R7. f1 holds F; L4 · R8. i1 holds id. p holds +. t2 holds T; L5 · R2. t3 holds T; L6 · R4. f2 holds F; L7 · R5. i2 holds id. s holds *. f3 holds F; L8 · R3. i3 holds id. e1 goes to e2. e1 goes to p. e1 goes to t2. e2 goes to t1. t1 goes to f1. f1 goes to i1. t2 goes to t3. t2 goes to s. t2 goes to f3. t3 goes to f2. f2 goes to i2. f3 goes to i3.](fig/03-grammars-and-top-down-parsing/etf-tree.svg)

*Figure 3.1d: The parse tree for id + id * id. Each interior node is one derivation step. L is its step in the leftmost derivation (top down, left child first), R its step in the rightmost derivation (top down, right child first). One tree, two orders, 8 steps each. The * sits deeper than the +, so it is done first.*
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/c6.py: L and R step numbers of every interior node of the E/T/F tree, as labelled; agree with both derivations above" h=773b23cb -->

Both derivations above produce this one tree. Follow the L numbers and you replay the leftmost derivation; follow the R numbers and you replay the rightmost one. That is the key fact: **one parse tree ↔ exactly one leftmost derivation ↔ exactly one rightmost derivation**. Different derivation orders of the same tree are not "different parses".

### Parse tree or syntax tree?

Compare Figure 3.1d with the tree of §1.1. That one kept only the operators and operands; this one also shows every grammar rule used to get there, which is why it is taller. The two are different objects with different jobs, and a semester paper often asks for the difference:

<!-- teaches: syntax-tree-vs-parse-tree = parse tree versus syntax tree -->
| | Parse tree | Syntax tree (§6.1) |
|---|---|---|
| Interior nodes | nonterminals (E, T, F) | operators (`+`, `*`) |
| Leaves | every terminal of the sentence, brackets included | operands only |
| Chain steps like E → T → F → id | all kept | dropped |
| Who makes it | the shape of the parser's work | the translation, built on purpose (§5, §6.1) |
| For id + id * id | 13 nodes, 8 of them interior | 5 nodes: `+`, `*` and three `id` |

The parse tree records *how the grammar matched*; the syntax tree records *what the program means* (§6.1). The parser need not build the parse tree at all; chapter 5 shows how to build the smaller tree directly while parsing.

### The whole running line

So far only the right-hand side has been parsed. The running line is a statement, `position = initial + rate * 60`, tokens `id = id + id * id` with the number counted as `id`. One more production covers it: a statement is a name, an `=`, and an expression.

```text
S → id = E
```

S becomes the start symbol, and the leftmost derivation takes one step more than before:

```text
S ⇒ id = E ⇒ id = E + T ⇒ id = T + T ⇒ id = F + T ⇒ id = id + T ⇒ id = id + T * F ⇒ id = id + F * F ⇒ id = id + id * F ⇒ id = id + id * id
```

Nine steps, and a tree of 16 nodes with 9 interior ones: Figure 3.1d hung under a new root.

<!-- fsm: id=running-tree
title: position = initial + rate * 60
dir: TB
shape: box
node s: S
node i0: id\nposition
node eq: =
node e1: E
node e2: E
node t1: T
node f1: F
node i1: id\ninitial
node p: +
node t2: T
node t3: T
node f2: F
node i2: id\nrate
node st: *
node f3: F
node i3: id\n60
s -> i0
s -> eq
s -> e1
e1 -> e2
e1 -> p
e1 -> t2
e2 -> t1
t1 -> f1
f1 -> i1
t2 -> t3
t2 -> st
t2 -> f3
t3 -> f2
f2 -> i2
f3 -> i3
hot: s
-->

![State diagram, top to bottom. s holds S. i0 holds id; position. eq holds =. e1 holds E. e2 holds E. t1 holds T. f1 holds F. i1 holds id; initial. p holds +. t2 holds T. t3 holds T. f2 holds F. i2 holds id; rate. st holds *. f3 holds F. i3 holds id; 60. s goes to i0. s goes to eq. s goes to e1. e1 goes to e2. e1 goes to p. e1 goes to t2. e2 goes to t1. t1 goes to f1. f1 goes to i1. t2 goes to t3. t2 goes to st. t2 goes to f3. t3 goes to f2. f2 goes to i2. f3 goes to i3. s is highlighted.](fig/03-grammars-and-top-down-parsing/running-tree.svg)

*Figure 3.1e: The running line's parse tree, with each leaf's lexeme under its token name (the number 60 enters as id, as agreed above). The highlighted root is the one new production; everything under the E is Figure 3.1d.*
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u1.py: S -> id = E plus E/T/F: id = id + id * id has 1 tree, 16 nodes, 9 interior; leftmost derivation 9 steps as printed" h=f50dca01 -->

### Why the tree's shape matters

The tree decides meaning. Evaluating from the leaves up, `id * id` under T is computed first, then added. If a grammar allowed a tree with `+` deeper than `*`, the program `2 + 3 * 4` could mean 20 instead of 14. The next section is about grammars that allow two trees.

Why not just use the most powerful grammars and parsers there are? The universal methods (the CYK and Earley algorithms) parse with any context-free grammar, but take time that grows with the cube of the input length in the worst case. Double the size of a source file and such a parser could take eight times as long. Compilers instead restrict themselves to grammars that can be parsed in one left-to-right sweep, in time proportional to the length. This chapter's LL(1) grammars and chapter 4's LR grammars are those restricted families, and most of this chapter is about bending a grammar until it fits.
<!-- checked: how=known date=2026-11-29 ref="Dragon Book 4.1.1: universal parsing methods (CYK, Earley) parse any grammar, cubic time in the worst case; too inefficient for compilers" h=cf11e1d1 -->

### Where it goes wrong

- Mixing up "the derivation is leftmost" with "the parse goes left to right". Both kinds of parser read input left to right; leftmost and rightmost are about *which nonterminal is expanded*.
- Writing a derivation step that rewrites two nonterminals at once. Each `⇒` is exactly one production on one nonterminal.
- Writing `E ⇒ E + T ⇒ E + T * F` and calling it leftmost. Every step is a legal rewrite, so it *is* a derivation, but step 2 rewrote T while E was still to its left. An examiner who asked for the leftmost derivation gives it no marks; a checker program flags exactly that step.
- Counting steps: the number of steps equals the number of interior nodes of the tree (one production per nonterminal node). Figure 3.1d has 8 interior nodes, and both derivations have 8 steps.
- Writing ⇒ where ⇒\* is meant. `E ⇒ id + id * id` claims a single step, and no single production of E has that body.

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

<!-- q: idea=sentential-form type=apply wrong="every sentential form is left- or right-sentential" -->
4. In the expression grammar: is `F * F` left-sentential, right-sentential, both or neither? And `T * id`? And `T * F + T`?

<details>
<summary>Answer</summary>

`F * F`: **left-sentential only** (E ⇒ T ⇒ T * F ⇒ F * F, rewriting the leftmost T). It is not right-sentential: the F at the right end is still open, so a rightmost derivation would have expanded it before touching the left one.

`T * id`: **right-sentential only** (E ⇒ T ⇒ T * F ⇒ T * id). A leftmost derivation would never write the `id` on the right while T on the left is still open.

`T * F + T`: **left-sentential only** (E ⇒ E + T ⇒ T + T ⇒ T * F + T). The tempting answer "neither" comes from seeing open nonterminals on both sides. But a leftmost derivation may leave nonterminals open further right, as long as each step rewrites the first one, and the derivation shown does exactly that. It is not right-sentential: the T at the right end is open while the `*` part on the left was already opened. (A program agrees on all three.)

</details>

<!-- q: idea=syntax-tree-vs-parse-tree type=explain -->
5. Draw the syntax tree (the operator tree of §1.1 and §6.1) of `id * id + id` next to its parse tree. How many nodes does each have, and what exactly did the syntax tree throw away?

<details>
<summary>Answer</summary>

The syntax tree (§6.1) has `+` at the root, with the `*` node (two `id` children) on its left and an `id` on its right: **5 nodes**. The parse tree is the mirror case of Figure 3.1d: E → E + T at the root, the left E going down E → T → T * F, the right T going down T → F → id: **13 nodes**, 8 interior, one per derivation step. The syntax tree dropped every nonterminal and every chain step (E → T, T → F, F → id); the operators moved up to become the interior nodes. Both trees agree on what matters: the `*` is below the `+`.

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

*Figure 3.2a: Tree (1), + at the root: 3 * 4 is computed first, 2 + 12 = 14.*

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

*Figure 3.2b: Tree (2), * at the root: 2 + 3 is computed first, 5 × 4 = 20.*

Put numbers in: `2 + 3 * 4`. Tree (1) works out `3 * 4` first, because it is deeper, and gets 2 + 12 = **14**. Tree (2) works out `2 + 3` first and gets 5 × 4 = **20**. One line of source, two meanings, and the grammar does not say which one the programmer meant. A compiler built on this grammar could translate your program either way.

Two different trees for one sentence: the grammar is **ambiguous**. A grammar is ambiguous if *some* sentence has more than one parse tree (equivalently, more than one leftmost derivation, or more than one rightmost derivation).

### A real tool finds the same two trees

Parser generators notice ambiguity for you. Give Bison 3.8.2 this grammar in its own notation and ask it, with the option `-Wcounterexamples`, to show an example of every problem it meets:

```text
e : e '+' e | e '*' e | '(' e ')' | ID ;
```

It reports 4 conflicts, one for each pair of operators (`+` then `+`, `+` then `*`, and so on). Here is the one for `+` then `*`, cut to the part that matters:

<!-- code: id=bison-amb mode=fragment -->
```text
amb.y: warning: 4 shift/reduce conflicts [-Wconflicts-sr]
amb.y: warning: shift/reduce conflict on token '*' [-Wcounterexamples]
  Example: e '+' e . '*' e
  Shift derivation
    e
    `-> 1: e '+' e
                 `-> 2: e . '*' e
  Reduce derivation
    e
    `-> 2: e                '*' e
           `-> 1: e '+' e .
```
<!-- checked: how=run date=2026-11-29 ref="bison 3.8.2 -Wcounterexamples on scratch/ch03/bison/amb.y: 4 shift/reduce conflicts; the '*' block printed as shown" h=e7f907f9 -->

Read the `Example` line as the sentence `e + e * e`, with the dot marking where the parser stood when it got stuck: it has read `e + e` and sees `*` next. The two derivations under it are the two trees. The first has production 1 (`e '+' e`) at the root and the `*` grown inside its right operand: that is Figure 3.2a. The second has production 2 (`e '*' e`) at the root with the `+` inside its left operand: Figure 3.2b. The words "shift" and "reduce" are the two moves of a bottom-up parser and belong to chapter 4 (§4.1); what matters here is that a real tool, handed this grammar, finds exactly the two trees you found by hand.

### Counting trees: a GATE numerical

With `E → E + E | id`, how many parse trees does `id + id + id + id` have? Each tree is a way to fully bracket 4 operands: `((a+b)+c)+d`, `(a+(b+c))+d`, `(a+b)+(c+d)`, `a+((b+c)+d)`, `a+(b+(c+d))`. Five. In general, n operators give the Catalan number Cₙ = (2n)! / ((n+1)! n!) trees: 1, 2, 5, 14, 42 for n = 1 to 5, the same counts a throwaway tree-counting program gives. A favourite one-mark question.

The operators do not have to be the same. With `E → E + E | E * E | id`, `id + id * id + id` has 3 operators, so C₃ = **5** trees: the grammar treats `+` and `*` alike, so any bracketing is allowed. Only the number of operators matters.

### Removing ambiguity: precedence and associativity

<!-- teaches: precedence-grammar = precedence, associativity -->
There is no general algorithm that removes ambiguity. There is not even one that *detects* it: deciding whether a context-free grammar is ambiguous is undecidable, so no program can answer the question for every grammar. For expressions, though, there is a standard recipe, and the E/T/F grammar is its result:
<!-- checked: how=known date=2026-11-29 ref="ambiguity of context-free grammars is undecidable (Cantor 1962; Floyd 1962; Chomsky and Schutzenberger 1963)" h=871650c3 -->

1. **One nonterminal per precedence level**, lowest first. `+` is lowest: E. `*` next: T. Atoms: F. A lower level can only contain a higher level as a whole, so `*` always ends up deeper in the tree than `+`.

<!-- fig: id=ladder
title: One nonterminal per precedence level
kind: layers
layer e: E → E + T | T @ lowest: + (done last)
in e: e1 = `+` joins T's
layer t: T → T * F | F @ higher: *
in t: t1 = `*` joins F's
layer f: F → ( E ) | id @ atoms (done first)
in f: f1 = `id`; f2 = `( E )` restarts at E
-->
![Layers, top to bottom. E → E + T | T (lowest: + (done last)) holds + joins T's. T → T * F | F (higher: *) holds * joins F's. F → ( E ) | id (atoms (done first)) holds id and ( E ) restarts at E.](fig/03-grammars-and-top-down-parsing/ladder.svg)

*Figure 3.2c: The grammar is a ladder. A + can only join whole T's, and a T can only hold a + inside brackets (the way back up to E). So every unbracketed * ends up below every +, which is what "* binds tighter" means.*

Why does the ladder force the shape? Follow where a `+` can be born. The only production with a `+` in it is `E → E + T`, so every `+` node has an E above it. Below a T, the only way back to E is `F → ( E )`, which brings a pair of brackets with it. So a `+` that is not inside brackets can never be under a T, and in particular never under the T of `T → T * F`. Every unbracketed `*` must be inside one of the T's that a `+` joins. Operators of equal precedence share a level: subtraction joins `+` on E's level as `E → E + T | E - T | T`, and division joins `*` as `T → T * F | T / F | F`.

2. **Associativity from the side of the recursion.** `E → E + T` is *left* recursive, so `a + b + c` groups as `(a + b) + c`: left associative. For a right-associative operator like exponent, recurse on the right: `P → F ^ P | F`, so `2 ^ 3 ^ 2` groups as `2 ^ (3 ^ 2)`.

The reason is the same kind of argument. In `E → E - T`, the right operand of each `-` is a T, and a T cannot hold an unbracketed `-`. So in `9 - 5 - 2` the right operand of the top `-` can only be the lone `2`, which makes the *last* `-` the top one and pushes the first `-` down into the left E. Flip the recursion to `E → T - E` and the left operand must be the lone `9`, so the first `-` is on top.

<!-- fig: id=assoc-left
title: E → E - T: (9 - 5) - 2 = 2
kind: tree
box e1: E
box e2: E
box p1: -
box tc: T: 2
box e3: E
box p2: -
box tb: T: 5
box ta: T: 9
e1 -> e2
e1 -> p1
e1 -> tc
e2 -> e3
e2 -> p2
e2 -> tb
e3 -> ta
hot: p2
-->
![Tree, top to bottom. E leads to E. E leads to -. E leads to T: 2. E leads to E. E leads to -. E leads to T: 5. E leads to T: 9. - is highlighted.](fig/03-grammars-and-top-down-parsing/assoc-left.svg)

*Figure 3.2d: Recursing on the left grows the tree down the left, so the first - is deepest and done first: (9 - 5) - 2 = 2, the answer C gives.*

<!-- fig: id=assoc-right
title: E → T - E: 9 - (5 - 2) = 6
kind: tree
box e1: E
box ta: T: 9
box p1: -
box e2: E
box tb: T: 5
box p2: -
box e3: E
box tc: T: 2
e1 -> ta
e1 -> p1
e1 -> e2
e2 -> tb
e2 -> p2
e2 -> e3
e3 -> tc
hot: p2
-->
![Tree, top to bottom. E leads to T: 9. E leads to -. E leads to E. E leads to T: 5. E leads to -. E leads to E. E leads to T: 2. - is highlighted.](fig/03-grammars-and-top-down-parsing/assoc-right.svg)

*Figure 3.2e: Right recursion grows it down the right, so the last - is done first: 9 - (5 - 2) = 6. The highlighted - is the one computed first.*

Watch rule 1 forbid tree (2). In E/T/F, for `*` to be at the top of `id + id * id`, the tree would need `T → T * F` with the left T producing `id + id`. But T can only produce a `+` inside brackets, through `F → ( E )`. There are no brackets in the sentence, so that tree cannot be built. Only tree (1)'s shape survives, and a tree-counting program agrees: E/T/F gives `id + id * id` exactly one tree, and `id + id * id + id` exactly one too.

Change one thing: write the brackets, `( id + id ) * id`. Now `F → ( E )` is available, the `+` hides inside an F, and the `*` is at the top. The grammar did not forbid adding first; it only insists that you say so.

### Some languages cannot be cured

<!-- teaches: inherent-ambiguity = inherently ambiguous language -->
For expressions the recipe always works, so it is tempting to believe that every ambiguous grammar has an unambiguous twin for the same language. It does not. Some languages have no unambiguous grammar at all; they are called **inherently ambiguous**. The standard example is

{ aⁱ bʲ cᵏ | i = j or j = k }

strings of a's, then b's, then c's, where the a's and b's match, or the b's and c's match (or both). Any grammar must have one way to produce "a's match b's" and another to produce "b's match c's", and a string where all three counts are equal fits both. A natural grammar shows it:

```text
S → X C | A Y
X → a X b | ε        C → c C | ε
A → a A | ε          Y → b Y c | ε
```

A tree-counting program gives `abc` 2 trees (one through `X C`, one through `A Y`) and `aabbc` only 1, because there the b's and c's do not match. It is a theorem, not just this grammar's bad luck, that *every* grammar for this language gives some string with all three counts equal two trees. Programming languages never need a construct like this, which is why the expression recipe is all a compiler writer needs.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank3.py count_eps: abc 2 trees, aabbc 1 tree with the grammar shown" h=a0485c9c -->
<!-- checked: how=known date=2026-11-29 ref="{a^i b^j c^k | i=j or j=k} is inherently ambiguous (Hopcroft and Ullman, Introduction to Automata Theory, Languages and Computation, inherent ambiguity via Ogden's lemma)" h=a0485c9c -->

### The dangling else

The other famous ambiguity:

```text
S → if E then S | if E then S else S | other
```

`if E1 then if E2 then S1 else S2` has two trees: the `else` can belong to the inner or the outer `if`.

<!-- fsm: id=else-inner
title: (1) else joins the inner if (C's choice)
dir: TB
shape: box
node s: S
node i1: if
node c1: E1
node t1: then
node s2: S
node i2: if
node c2: E2
node t2: then
node a: S1
node el: else
node b: S2
s -> i1
s -> c1
s -> t1
s -> s2
s2 -> i2
s2 -> c2
s2 -> t2
s2 -> a
s2 -> el
s2 -> b
hot: el
-->

![State diagram, top to bottom. s holds S. i1 holds if. c1 holds E1. t1 holds then. s2 holds S. i2 holds if. c2 holds E2. t2 holds then. a holds S1. el holds else. b holds S2. s goes to i1. s goes to c1. s goes to t1. s goes to s2. s2 goes to i2. s2 goes to c2. s2 goes to t2. s2 goes to a. s2 goes to el. s2 goes to b. el is highlighted.](fig/03-grammars-and-top-down-parsing/else-inner.svg)

*Figure 3.2f: Tree (1) for if E1 then if E2 then S1 else S2: the else belongs to the nearest if. With E1 true and E2 false, S2 runs.*

<!-- fsm: id=else-outer
title: (2) else joins the outer if
dir: TB
shape: box
node s: S
node i1: if
node c1: E1
node t1: then
node s2: S
node el: else
node b: S2
node i2: if
node c2: E2
node t2: then
node a: S1
s -> i1
s -> c1
s -> t1
s -> s2
s -> el
s -> b
s2 -> i2
s2 -> c2
s2 -> t2
s2 -> a
hot: el
-->

![State diagram, top to bottom. s holds S. i1 holds if. c1 holds E1. t1 holds then. s2 holds S. el holds else. b holds S2. i2 holds if. c2 holds E2. t2 holds then. a holds S1. s goes to i1. s goes to c1. s goes to t1. s goes to s2. s goes to el. s goes to b. s2 goes to i2. s2 goes to c2. s2 goes to t2. s2 goes to a. el is highlighted.](fig/03-grammars-and-top-down-parsing/else-outer.svg)

*Figure 3.2g: Tree (2): the same tokens with the else moved up to the outer if. With E1 true and E2 false, nothing runs. The matched/unmatched grammar below cannot build this tree.*

It matters. With E1 true and E2 false, "inner" runs S2; "outer" runs nothing. With E1 false, "inner" runs nothing; "outer" runs S2. Same code, opposite behaviour.

Every language with this form of `if` (C, Java, Pascal) picks tree (1): "the `else` matches the nearest unmatched `then`". Others avoid the form altogether: Ada closes every `if` with `end if`, and Python uses indentation, so the question never arises. The rule can be written into the grammar by separating statements whose every `then` already has its `else` (matched, M) from the rest (unmatched, U):
<!-- checked: how=source date=2026-11-29 ref="Dragon Book 4.3.2: in all programming languages with conditional statements of this form, the first parse tree is preferred; Ada end if and Python indentation avoid the form" h=540daa51 -->

```text
S → M | U
M → if E then M else M | other
U → if E then S | if E then M else U
```

The trick is that only a matched statement may sit between `then` and `else`, so an `else` can never skip over an inner `if` that is still waiting for one. Walk it on the same tokens. Tree (2) needs the outer `if` to own the `else`, so the outer statement must use one of the two productions that contain an `else`: `M → if E then M else M` or `U → if E then M else U`. Both demand that the part between `then` and `else`, here `if E2 then S1`, is an M. But an M that starts with `if` must have its own `else` (M's only `if` production has one), and `if E2 then S1` has none. So the part cannot be an M, and tree (2) cannot be built. Tree (1) goes through without trouble: the outer statement is `U → if E then S`, and its S is `M → if E2 then M else M`, with S1 and S2 both `other`.

A tree-counting program finds exactly one tree for `if b then if b then other else other` with this grammar, against two with the original, and the same set of sentences up to length 9. Parser generators usually keep the short ambiguous grammar instead and settle the conflict with a rule (§4.7); Bison, run on the short grammar, reports 1 shift/reduce conflict with the counterexample `IF E THEN IF E THEN s . ELSE s`, exactly this sentence.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/c1.py dangling 2 trees vs M/U 1, languages equal up to length 13; bison 3.8.2 -Wcounterexamples on scratch/ch03/bison/else.y: 1 shift/reduce conflict, Example: IF E THEN IF E THEN s . ELSE s" h=a454cfa7 -->

### What the cure costs

The unambiguous grammar is bigger, and it makes the parser work harder. In `E → E + E | E * E | ( E ) | id`, a lone `id` is derived in one step. In E/T/F it takes three: E ⇒ T ⇒ F ⇒ id. Every operand in every expression of every program pays for those chain steps. That is the price of having the grammar itself say which tree is meant, and it is one reason tools like YACC let you keep the short grammar and state precedence separately.

### Where it goes wrong

- Showing two *derivations* is not proof of ambiguity; showing two different *leftmost* derivations (or two trees) is. A leftmost and a rightmost derivation of `id + id * id` in E/T/F are two derivations and one tree.
- An unambiguous grammar can still be unusable for top-down parsing: the E/T/F grammar is unambiguous but left recursive (§3.3).
- Proving a grammar unambiguous by trying a few sentences and finding one tree each. One sentence with two trees proves ambiguity; no number of sentences with one tree proves the opposite.
- Giving `^` a left-recursive rule because the other operators have one. Exponent is right associative: `P → F ^ P`, not `P → P ^ F`.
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

<!-- q: idea=inherent-ambiguity type=decide wrong="every ambiguous grammar can be rewritten unambiguously" -->
4. A friend says: "If a grammar is ambiguous, rewrite it. There is always an unambiguous grammar for the same language; for expressions we just did it." True?

<details>
<summary>Answer</summary>

**No.** Some languages are *inherently ambiguous*: every grammar for { aⁱbʲcᵏ | i = j or j = k } gives some string with i = j = k two trees (with the grammar of this section, `abc` has 2). Your friend's experience is real but narrow: for expression grammars and the dangling else, an unambiguous grammar exists, and this section built both. The trap is generalising from the cases you have fixed to all cases.

</details>

## 3.3 Left recursion and left factoring

A top-down parser starts at E and must choose which production to use by looking at the next token, with no going back. That is a stricter game than the derivations of §3.1, where you could look at the whole sentence before choosing. Two features of a grammar make the game impossible to win, and this section removes both.

### Left recursion: the parser chasing its own tail

<!-- teaches: left-recursion = left recursion -->
`E → E + T` is **left recursive**: E appears as the first symbol of its own body. In general, a grammar is left recursive if some nonterminal A can derive, in one or more steps, a string that starts with A again: **A ⇒⁺ Aα** for some α. A production like `E → E + T`, where it happens in one step, is called *immediate* (or direct) left recursion; the indirect kind, over several steps, comes later in this section.

Write the parser the obvious way, one function per nonterminal, and the function for E begins by calling the function for E:

<!-- code: id=leftrec mode=fragment -->
```c
void E(void) {
    E();          /* E → E + T: first parse an E ... */
    match('+');
    T();
}
```

(`match('+')` means "check that the next token is `+` and move past it"; §3.6 writes it out.) Walk it on `id + id`. `E()` is called with the next token `id`. Its first act is to call `E()`, which has not read anything, so the next token is still `id`, and the new `E()` calls `E()` again, and so on. No call ever reaches `match`, no token is ever consumed, and each call takes a little more of the stack. A version of this function compiled with gcc on this machine got about 500,000 calls deep before the program died with `Segmentation fault`. The parser did not reject the input; it never got to look at it.
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0, 8 MB stack (ulimit -s 8192), scratch/ch03/leftrec.c: progress print at depth 500000, then SIGSEGV, exit 139" h=38cb1255 -->

<!-- fig: id=leftrec-loop
title: E → E + T as a function
kind: sequence
actor e1: E() #1
actor e2: E() #2
actor e3: E() #3
actor in: input
e1 -> e2: next token `id`
e2 -> e3: still `id`
note over e3: no match, ever
note over in: `id + id $` untouched
-->
![Sequence between E() #1, E() #2, E() #3 and input, in time order. E() #1 sends next token id to E() #2. E() #2 sends still id to E() #3. Note over E() #3: no match, ever. Note over input: id + id $ untouched.](fig/03-grammars-and-top-down-parsing/leftrec-loop.svg)

*Figure 3.3a: Each E() starts by calling E() with the same next token, so no call ever reaches match. On this machine the chain was about 500,000 calls deep when gcc's program died with a segmentation fault.*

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

<!-- teaches: general-left-recursion = indirect left recursion -->
It can hide across nonterminals. Take the Dragon Book's own case (Example 4.20):

```text
S → A a | b
A → A c | S d | ε
```

A → A c is direct and easy to spot. But also S ⇒ A a ⇒ S d a: S comes back as the first symbol of something S produced, with no token read in between. No single production shows it, so the recipe above, which looks at one nonterminal's productions at a time, cannot see it. The Dragon Book's Algorithm 4.19 removes every kind of left recursion, direct and indirect:

```text
arrange the nonterminals in some order A1, A2, ..., An
for i = 1 to n:
    for j = 1 to i - 1:
        replace each production Ai → Aj γ by Ai → δ1 γ | δ2 γ | ... | δk γ,
            where Aj → δ1 | δ2 | ... | δk are Aj's current productions
    remove the immediate left recursion among the Ai productions
```

Why does it work? Look at what is true after round i. Every production of A₁ to Aᵢ that starts with a nonterminal now starts with a *later* one: Aᵢ → Aⱼγ only with j > i. Round i makes that true for Aᵢ: the inner loop substitutes away every earlier Aⱼ at the front (Aⱼ's own productions already start with something later than Aⱼ, so each substituted body starts either with a nonterminal that a later turn of the inner loop will handle, or with Aᵢ itself, or with a terminal), and the last line removes any Aᵢ at the front. So a chain of "starts with" steps can only climb upwards through the order, never come back down, and a nonterminal can never reappear at the front of its own derivation.

Run it on Example 4.20 with the order S first, then A:

1. Round S: S's bodies start with A (later) or `b`; nothing to substitute, no immediate recursion. S is left alone.
2. Round A, inner loop with S: replace the leading S in `A → S d` by S's bodies. `A → S d` becomes `A → A a d | b d`. Now A's productions are `A → A c | A a d | b d | ε`: all the recursion is direct.
3. Round A, last line: remove the direct recursion. α₁ = `c`, α₂ = `a d`, β₁ = `b d`, β₂ = ε:

```text
S  → A a | b
A  → b d A' | A'
A' → c A' | a d A' | ε
```

A throwaway program, running the algorithm itself, produced exactly this grammar, and checked that it and the original accept the same strings up to length 9. The one slip to avoid is in step 3: β₂ = ε gives `A → A'`, not nothing.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py remove_lr (Algorithm 4.19) on Ex. 4.20, order S, A: result as shown; equal languages up to length 9 (scratch/ch03/upd/u1.py)" h=d4939f61 -->

**The fine print.** Algorithm 4.19 is guaranteed to work only on grammars with **no cycles** (no A ⇒⁺ A) and **no ε-productions** (Dragon Book 4.3.3). Here `A → ε` turns out to be harmless, as the Dragon Book notes; the two conditions say when it can bite.

- *A cycle.* With `A → A | a`, the "α" of `A → A α` is empty. The recipe makes `A → a A'` and `A' → A' | ε`, and `A' → A'` is the same cycle again, one name further on.
- *An ε-production in front.* The algorithm only looks at the *first* symbol of each body. Take `S → B S a | b` with `B → c | ε`. When B vanishes, S ⇒ B S a ⇒ S a: left recursion. But no body of S *starts* with S or with a nonterminal later in the order, so the algorithm changes nothing, and a throwaway program confirms that its output is still left recursive. In Example 4.20 the ε is harmless because A only ever stands in front of a terminal (`A a`, `A c`), so a vanishing A never exposes a nonterminal behind it.
<!-- checked: how=known date=2026-11-29 ref="Dragon Book 4.3.3: Algorithm 4.19 is guaranteed to work if the grammar has no cycles or epsilon-productions; Example 4.20 notes A -> epsilon is harmless" h=2601eee8 -->
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u2.py: S -> B S a | b, B -> c | eps is left recursive (S =>+ S a); remove_lr with order S, B returns it unchanged, still left recursive" h=2601eee8 -->

In an exam, use the order the question gives; if it gives none, use the order in which the nonterminals are written. The order changes the grammar you get, though never its language (Check yourself 4 shows this).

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

As an algorithm (Dragon Book Algorithm 4.21):

1. For each nonterminal A, find the longest prefix α that two or more of its alternatives share.
2. If α is not ε, replace `A → αβ₁ | ... | αβₙ | γ` (γ standing for the alternatives that do not start with α) by `A → αA' | γ` and `A' → β₁ | ... | βₙ`, with A' a new nonterminal.
3. Repeat until no two alternatives of any nonterminal share a prefix.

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
- Running Algorithm 4.19 on a grammar with an ε-production in front of a nonterminal, and trusting the result. Check the result for hidden recursion, or remove the ε-productions first.
- Left recursion is a problem only for top-down parsers. LR parsers (chapter 4) are perfectly happy with it, and actually prefer it: with left recursion, a bottom-up parser can read a list of any length in bounded stack space.
<!-- checked: how=known date=2026-11-29 ref="Bison manual, Recursive Rules: left recursion should be used for sequences because it parses any number of elements in bounded stack space" h=7d7cf0ad -->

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

<!-- q: idea=general-left-recursion type=predict wrong="the order of the nonterminals does not matter" -->
4. Run Algorithm 4.19 on the grammar of question 3, but with the order **A, S** instead of S, A. What comes out? Is it the same language?

<details>
<summary>Answer</summary>

Round A: A's bodies start with S (later in this order) or `d`, so A is left alone: `A → S a | d`. Round S: substitute A's bodies into `S → A b`, giving `S → S a b | d b | c`; then remove the direct recursion (α = `a b`, β₁ = `d b`, β₂ = `c`):

```text
A  → S a | d
S  → d b S' | c S'
S' → a b S' | ε
```

A different grammar from question 3's answer, but the **same language** (a program compared both with the original on every string up to length 9: `c`, `c a b`, `d b`, `c a b a b`, ...). If you expected the same grammar, notice that the order decides which nonterminal gets substituted *into*; in an exam, use the order given.

</details>

## 3.4 FIRST and FOLLOW

The parser sits at nonterminal E' with the next token `+`. Should it use `E' → + T E'` or `E' → ε`? It needs two lookup tables that answer, before parsing starts, "which tokens can this begin with?" and "which tokens can come right after this?". Those are FIRST and FOLLOW (Dragon Book 4.4.2), and computing them is one of the most frequently tested skills in compiler questions.

### FIRST: what can this string start with?

<!-- teaches: first-set = FIRST set -->
**FIRST(α)** is the set of terminals that begin strings derived from α, plus ε if α can derive the empty string.

Rules:

1. If X is a terminal: FIRST(X) = {X}.
2. If X → ε is a production: add ε to FIRST(X).
3. If X → Y₁ Y₂ ... Yₖ: add FIRST(Y₁) without ε. If Y₁ can vanish (ε ∈ FIRST(Y₁)), also add FIRST(Y₂) without ε; if Y₂ can vanish too, add FIRST(Y₃); and so on. If *all* Yᵢ can vanish, add ε.
4. For a *string* X₁ X₂ ... Xₙ (not just one symbol): the same walk as rule 3. Take FIRST(X₁) without ε; while the symbol just used can vanish, add the next one's FIRST without ε; add ε only if every Xᵢ can vanish. For the empty string, FIRST(ε) = {ε}.

Think of it as "look at the first symbol; if it might be invisible, look through it to the next". Rule 4 is the one the rest of the chapter leans on most: FOLLOW's rule 2 needs FIRST(β) of whatever stands after a nonterminal, and the table of §3.5 needs FIRST of each whole production body. For example, with the sets computed just below, FIRST(T E') = FIRST(T) = { `(`, `id` }, because T cannot vanish and the walk stops there; FIRST(E' T') would be { `+`, `*`, ε }, because both can vanish.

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

A sanity check: in this grammar, FOLLOW grows as you go down the precedence levels (F's FOLLOW contains T's, which contains E's), because whatever can follow a bigger piece can follow its last part. That is a property of this grammar's shape, not a law: in another grammar FOLLOW sets need not nest at all.

### Why "repeat until nothing changes" is not a formality

The walk above was done in a clever order: it looked at `F → ( E )` second, so `)` was in FOLLOW(E) before anything copied from it. It helps to draw who feeds whom first:

<!-- fig: id=follow-deps
title: Where each FOLLOW member comes from
note dol: `$` (rule 1)
note rp: `)` from F → ( E )
note plus: `+` from E → T E'
note star: `*` from T → F T'
box fe: FOLLOW(E)
box fep: FOLLOW(E')
box ft: FOLLOW(T)
box ftp: FOLLOW(T')
box ff: FOLLOW(F)
dol -> fe
rp -> fe
fe => fep
fe => ft
plus -> ft
ft => ftp
ft => ff
star -> ff
-->
![Flow chart, top to bottom. $ (rule 1) leads to FOLLOW(E). ) from F → ( E ) leads to FOLLOW(E). + from E → T E' leads to FOLLOW(T). * from T → F T' leads to FOLLOW(F). FOLLOW(E) leads to FOLLOW(E') by the highlighted path. FOLLOW(E) leads to FOLLOW(T) by the highlighted path. FOLLOW(T) leads to FOLLOW(T') by the highlighted path. FOLLOW(T) leads to FOLLOW(F) by the highlighted path.](fig/03-grammars-and-top-down-parsing/follow-deps.svg)

*Figure 3.4a: Black arrows are rule 2 (a FIRST set copied in); red arrows are rule 3 (a whole FOLLOW set copied down, because the nonterminal is last or the rest can vanish). The ) enters at FOLLOW(E) and must travel down every red arrow. A pass that copies E's set before the ) arrives leaves four sets short.*

Each red arrow is a copy that must happen *after* its source is complete. Now do it the mechanical way instead, visiting the productions in the order they are written (E, E', T, T', F), and see what each pass gives:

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

The most common lost mark is rule 3: in `A → α B β` with β able to vanish, applying rule 2 and forgetting rule 3. Make it happen on our grammar. In `T → F T'`, T' is last, so rule 3 copies FOLLOW(T) = { `+`, `)`, `$` } into FOLLOW(T'). Forget it and FOLLOW(T') comes out empty. The table of §3.5 then has no entry at M[T', `+`], and the parser rejects the perfectly good input `id + id` at the `+`, because nobody told it that T' may vanish when a `+` is next. §3.6 shows that run, row by row, once you can read a parser's moves. The symptom to recognise: valid input rejected right where a nonterminal that can vanish should have done so.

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
| E | (1) E → T E' | | | (1) E → T E' | | |
| E' | | (2) E' → + T E' | | | **(3) E' → ε** | **(3) E' → ε** |
| T | (4) T → F T' | | | (4) T → F T' | | |
| T' | | **(6) T' → ε** | (5) T' → * F T' | | **(6) T' → ε** | **(6) T' → ε** |
| F | (8) F → id | | | (7) F → ( E ) | | |

Every cell has at most one production, so the grammar is **LL(1)**. Thirteen cells are filled, five of them (in bold) with an ε-production, each sitting under a member of a FOLLOW set. This is the Dragon Book's Fig. 4.17.
<!-- checked: how=source date=2026-11-29 ref="Dragon Book Fig. 4.17 (parsing table M for Example 4.32): same 13 entries; recomputed by scratch/ch03/g.py table()" h=b47775e2 -->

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

The slip that costs the most is putting an ε-production under FIRST instead of FOLLOW: since FIRST(ε) has no terminals, rule 1 puts it nowhere, and productions 3 and 6 vanish from the table. The five bold cells are empty, and the parser then rejects even the simplest input there is, `id`, at the very end: after matching the `id` it stands at T' with `$` next, and M[T', $] is empty, because T' was never allowed to vanish. §3.6 runs it row by row. If your table rejects inputs at `)` or `$`, look at the ε-productions first.

Two more:

- Putting `A → α` (where α can vanish but is not just ε, like `A → B C` with both B and C able to vanish) only under FIRST(α): rule 2 applies to it too.
- Concluding "LL(1)" after checking only condition 1.

### Why one token, and what it costs

An LL(1) parser does a fixed, small amount of work per token: one table lookup, one push or pop. That makes it fast, and simple enough to write by hand, which is why many production compilers use hand-written top-down parsers built on exactly this idea (GCC's C and C++ front ends and Clang's are hand-written recursive descent, §3.6). The price is paid by the grammar writer: the grammar must be free of left recursion, left factored, and still pass condition 3, which some perfectly reasonable grammars never do. Chapter 4's LR parsers accept far more grammars, at the cost of tables too big to build by hand for a real language.
<!-- checked: how=known date=2026-11-29 ref="GCC's C/C++ parsers (c-parser.cc, cp/parser.cc) and Clang's parser are hand-written recursive descent" h=85541295 -->

### Seeing further: LL(k)

<!-- teaches: ll-k = LL(k) -->
The 1 in LL(1) is a choice, not a law. An **LL(k)** parser looks at the next k tokens before it picks a production, and its table is indexed by a nonterminal and a string of up to k tokens. FIRST becomes FIRSTₖ: the set of strings of the first k terminals (or fewer, if the whole string is shorter) of what α can derive. A grammar is LL(k) when k tokens are always enough to tell the alternatives apart: roughly, the FIRSTₖ sets of the alternatives of each nonterminal A, each followed by whatever can come after A, never overlap. For k = 1 that is exactly the test of the previous subsection; for larger k the precise definition also looks at what stood before A, a detail exam questions do not need.

Three grammars show what that buys:

- `S → a S b | a b` is not LL(1): both alternatives start with `a`, so M[S, a] gets both. With two tokens, FIRST₂(a S b) = { aa } and FIRST₂(a b) = { ab }, which do not overlap: it is **LL(2)**. Left factoring (`S → a S'`, `S' → S b | b`) makes it LL(1) as well.
- `S → A a`, `A → a | ε`, the grammar above that failed only condition 3, is LL(2). Standing at A with input `a`, the next two "tokens" are `a $`, so A must vanish; with input `a a` they are `a a`, so A takes the first `a`. The second token settles what one could not.
- `S → A b | B c`, `A → a A | ε`, `B → a B | d` is **LL(k) for no k at all**, although it is unambiguous. To choose S's production the parser must know whether a `b` or a `d` comes after the a's, and the inputs aᵏb and aᵏdc begin with the same k tokens for every k. No fixed lookahead is enough.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank3.py and upd/u1.py: S -> aSb | ab conflict M[S,a], FIRST2 {aa} vs {ab}, factored form LL(1), equal languages; S -> Aa: (a,$) vs (a,a); S -> Ab | Bc: no ambiguous string up to length 8, a^k b and a^k d c share prefix a^k" h=f354d126 -->

Bigger k is rarely worth it: the table grows with every combination of k tokens, and rewriting the grammar (as with the left factoring above) usually gets back to k = 1. Every LL(k) grammar is also LR(k), and chapter 4's §4.6 puts all these families on one ladder.

### Quick facts for multiple choice

- Left recursive ⇒ not LL(1). Ambiguous ⇒ not LL(1). Not left factored (two alternatives with a common first terminal) ⇒ not LL(1).

The first two are worth being able to prove, in two lines each, because a long answer may ask why.

*Left recursive ⇒ not LL(1).* Take `A → Aα | β`, and let a be a terminal that begins some string derived from β. Then a ∈ FIRST(β), and since A ⇒ Aα ⇒ βα, also a ∈ FIRST(Aα). Both productions land in M[A, a]. (If β can only vanish, then A can vanish, so FIRST(α) ⊆ FOLLOW(A) through `A → Aα`; the ε-path puts β under those same tokens, where `A → Aα` already is: condition 3 fails instead.)

*Ambiguous ⇒ not LL(1).* An LL(1) parser is deterministic: each cell holds at most one production, so for a given input it makes exactly one sequence of moves, which spells out one leftmost derivation. An ambiguous grammar has a sentence with two leftmost derivations. Follow them until the first step where they differ: there, the same leftmost nonterminal A faces the same next token a, and the two derivations use different productions. Both lead to the sentence, so both belong in M[A, a]: a conflict.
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

<!-- q: idea=ll-k type=decide wrong="not LL(1) means no top-down parser can do it" -->
4. Is `S → a S b | a b` LL(1)? Is it LL(2)? Make it LL(1).

<details>
<summary>Answer</summary>

**Not LL(1)**: both alternatives start with `a`, so M[S, a] holds both. **LL(2)**: FIRST₂(a S b) = { aa } (the inner S starts with another `a`) and FIRST₂(a b) = { ab } do not overlap. To make it LL(1), left factor: `S → a S'`, `S' → S b | b`. Now M[S', a] = `S' → S b` and M[S', b] = `S' → b`, with no conflict (a program built the table and compared the languages). The tempting conclusion "not LL(1), so not top-down" ignores both extra lookahead and rewriting.

</details>

## 3.6 Recursive descent and the predictive parsing loop

The table of §3.5 is a list of decisions: "standing at this nonterminal, seeing this token, use this production". It does not yet parse anything. This section turns it into a running parser in two costumes: a set of recursive functions you could write by hand this afternoon, and a loop with an explicit stack that a parser generator would produce. Then it makes both of them fail, on purpose, and shows how a parser carries on after an error instead of stopping at the first one.

### What the parser holds: `lookahead` and `match()`

Both costumes read the input the same way. The parser keeps exactly one token in hand, in a variable conventionally called **`lookahead`**: the next token it has not yet used. At the start it fills it with one call to the lexer's `getNextToken()` (§2.1). After that, the only thing that ever moves through the input is `match(t)`:

```text
match(t):
    if lookahead == t:  lookahead = getNextToken()     -- the expected token: use it up, fetch the next
    else:               report a syntax error          -- something else is here
```

That is the whole of "reading" for a predictive parser. A production is *chosen* by looking at `lookahead`; a terminal in its body is *checked and consumed* by `match`. The parser never looks at a second token and never moves back.

### Recursive descent: one function per nonterminal

<!-- teaches: recursive-descent = recursive descent, backtracking -->
In **recursive descent** each nonterminal becomes a function, and the table becomes the `if`s inside it. The recipe, for a nonterminal A:

1. One function `A()`.
2. For each production `A → α`, the tokens that choose it are the ones whose cell in row A holds it: FIRST(α), and, if α can vanish, FOLLOW(A). Test `lookahead` against them.
3. The chosen body becomes a sequence of steps, left to right: `match(t)` for a terminal t, a call `B()` for a nonterminal B. An ε-body is no steps at all: just return.
4. Any other `lookahead` is an empty cell: report a syntax error.

Here is the whole parser for the E' grammar, built by that recipe. Tokens are single characters, so that it can be run on a string typed on the command line: `i` stands for `id`, and the end of the string acts as `$`. The function `next()` plays the lexer's `getNextToken()`. Each function also prints the production it chose, indented by how deep the call is:

<!-- code: id=rd mode=fragment -->
```c
#include <stdio.h>
#include <stdlib.h>
/* Recursive-descent parser for E -> T E', E' -> + T E' | eps,
   T -> F T', T' -> * F T' | eps, F -> ( E ) | id.
   Tokens: 'i' for id, '+', '*', '(', ')', '$' for end. */
static const char *in;          /* the token string */
static int lookahead;           /* the current token */
static int depth = 0;

static int next(void) { return *in ? *in++ : '$'; }
static void match(int t) {
    if (lookahead == t) lookahead = next();
    else { printf("syntax error: expected '%c', found '%c'\n", t, lookahead); exit(1); }
}
static void E(void); static void Eprime(void); static void T(void);
static void Tprime(void); static void F(void);
static void say(const char *p) { printf("%*s%s\n", 2 * depth, "", p); }

static void E(void)      { say("E  -> T E'");  depth++; T(); Eprime(); depth--; }
static void Eprime(void) {
    if (lookahead == '+') { say("E' -> + T E'"); depth++; match('+'); T(); Eprime(); depth--; }
    else if (lookahead == ')' || lookahead == '$') say("E' -> eps");
    else { printf("syntax error: '%c' cannot follow an expression\n", lookahead); exit(1); }
}
static void T(void)      { say("T  -> F T'");  depth++; F(); Tprime(); depth--; }
static void Tprime(void) {
    if (lookahead == '*') { say("T' -> * F T'"); depth++; match('*'); F(); Tprime(); depth--; }
    else if (lookahead == '+' || lookahead == ')' || lookahead == '$') say("T' -> eps");
    else { printf("syntax error: '%c' cannot follow a term\n", lookahead); exit(1); }
}
static void F(void) {
    if (lookahead == '(') { say("F  -> ( E )"); depth++; match('('); E(); match(')'); depth--; }
    else if (lookahead == 'i') { say("F  -> id"); match('i'); }
    else { printf("syntax error: expected id or '(', found '%c'\n", lookahead); exit(1); }
}
int main(int argc, char **argv) {
    in = argc > 1 ? argv[1] : "i+i*i";
    lookahead = next();
    E();
    if (lookahead == '$') printf("accepted\n");
    else printf("syntax error: extra input at '%c'\n", lookahead);
    return 0;
}
```

Read `Eprime` against row E' of the table. `+` is FIRST(+ T E'): take production 2, which is `match('+')`, then `T()`, then `Eprime()`. `)` and `$` are FOLLOW(E'): take production 3, the ε-body, which does nothing. Anything else is an empty cell of row E', so it is an error. `Tprime` is row T' in the same way, with FOLLOW(T') = { `+`, `)`, `$` } as its ε-test. E and T have a single production each, so they make no test at all: they just call. `F` has two productions, told apart by FIRST: `(` or `id`.

Compiled with `gcc -Wall -Wextra` (no warnings) and run on the running line's right-hand side, `i+i*i`:

```text
E  -> T E'
  T  -> F T'
    F  -> id
    T' -> eps
  E' -> + T E'
    T  -> F T'
      F  -> id
      T' -> * F T'
        F  -> id
        T' -> eps
    E' -> eps
accepted
```
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -Wall -Wextra, no warnings, scratch/ch03/rd/rd.c: ./rd 'i+i*i' prints these 11 lines and accepted; ./rd 'i+*i' prints E, T, F, T', E', T lines then syntax error: expected id or '(', found '*'; ./rd 'ii' syntax error: 'i' cannot follow a term; ./rd 'i)' syntax error: extra input at ')'" h=acdcdcaf -->

Eleven lines, one per function call, each naming the production that call chose. Read them top to bottom and you have the leftmost derivation of `id + id * id` in the E' grammar; read the indentation and you have the tree:

<!-- fig: id=rd-calls
title: Recursive-descent calls for id + id * id
kind: tree
dir: right
box e: E
box t1: T
box f1: F\nid
box tp1: T'\nε
box ep1: E'\n+
box t2: T
box ep2: E'\nε
box f2: F\nid
box tp2: T'\n*
box f3: F\nid
box tp3: T'\nε
e -> t1
e -> ep1
t1 -> f1
t1 -> tp1
ep1 -> t2
ep1 -> ep2
t2 -> f2
t2 -> tp2
tp2 -> f3
tp2 -> tp3
-->
![Tree, left to right. E leads to T. E leads to E' +. T leads to F id. T leads to T' ε. E' + leads to T. E' + leads to E' ε. T leads to F id. T leads to T' *. T' * leads to F id. T' * leads to T' ε.](fig/03-grammars-and-top-down-parsing/rd-calls.svg)

*Figure 3.6a: The calls the program makes, each box one function call and its second line the token it matched (ε: it chose the empty body). 11 calls, the same 11 productions as the table-driven trace below. Reading the boxes top to bottom, parent before children, gives the leftmost derivation again.*

The call tree *is* the parse tree of the E' grammar. The program never builds it as a data structure; it exists only as the pattern of calls and returns, which is why chapter 5 can hang translation work on those calls instead of on a stored tree.

Now feed it a broken line, `i+*i`:

```text
E  -> T E'
  T  -> F T'
    F  -> id
    T' -> eps
  E' -> + T E'
    T  -> F T'
syntax error: expected id or '(', found '*'
```

After `+`, `Eprime` called `T`, which has only one production and so tests nothing; it called `F`, and `F` found `*` where its row has only `(` and `id`. The error is caught at the first token that cannot fit, with nothing consumed after the `+`. The other runs behave the same way: `ii` stops with `'i' cannot follow a term` (row T' has nothing under `id`), and `i)` gets through E with E' choosing ε on `)`, then stops in `main` with `extra input at ')'`, because the whole expression is finished and the input is not.

### Backtracking: what "predictive" saves you from

Recursive descent does not need a table. The general form simply tries the alternatives of a nonterminal one after another, in the order written, and if one fails further on, it moves the input back to where it was and tries the next. That is **backtracking**. Take the Dragon Book's small example (Example 4.29):

```text
S → c A d
A → a b | a
```

on the input `cad`:

| Step | What happens | Input position |
|---|---|---|
| 1 | try `S → c A d`; match `c` | after `c` |
| 2 | try `A → a b`; match `a` | after `a` |
| 3 | expect `b`, see `d`: this alternative fails | |
| 4 | move the input back to where A started | after `c` |
| 5 | try `A → a`; match `a` | after `a` |
| 6 | back in S: match `d`; input finished: accept | end |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u3.py backtracking simulator on S -> c A d, A -> a b | a, input cad: try A -> a b, fail b vs d, reset input to 1, try A -> a, accept; 1 alternative retried" h=633bbda8 -->

One backtrack, and it worked. Three things make this a bad plan for a compiler. Each failed alternative wastes the work done under it, and with nested choices the wasted work multiplies: in the worst case the time grows exponentially with the length of the input. The parser must be able to rewind the lexer, so tokens have to be kept around. And it does not cure left recursion: if A's first alternative starts with A, the function calls itself before any token is matched, and no alternative ever fails, so it never gets to try the next one.

Predictive parsing removes the need to guess. Left factor A into `A → a A'`, `A' → b | ε`, and the table decides with one token: M[A', b] holds `A' → b`, and M[A', d] holds `A' → ε`, because FOLLOW(A') = { d }. On `cad` the parser stands at A' with `d` in hand, takes the ε-body, and never goes back. The price was paid once, by the grammar writer, instead of on every run.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u3.py g.py on S -> c A d, A -> a A', A' -> b | eps: FOLLOW(A') = {d}, M[A',b] = A' -> b, M[A',d] = A' -> eps, LL(1), trace of cad accepts" h=65cb3f37 -->

### The table-driven parser

<!-- teaches: predictive-model = table-driven predictive parser -->
The second costume replaces the recursion with an explicit stack. The **table-driven predictive parser** has four parts and a driver program (Dragon Book 4.4.4):

<!-- fig: id=predictive-model
title: The predictive parser (Dragon Book Fig. 4.19)
box inp: input buffer\n`id + id * id $`
box stk: stack, top right\n`$ E' T`
box drv: parsing program
store tab: table M
box out: output
inp -> drv: token a
stk -> drv: top X
drv ..> stk: pop, push
drv -> tab: M[X, a]
drv -> out: production
hot: drv
-->
![Flow chart, top to bottom. input buffer id + id * id $ leads to parsing program (token a). parsing program leads to stack, top right $ E' T by a dashed arrow (pop, push). parsing program leads to table M (M\[X, a\]). parsing program leads to output (production). stack, top right $ E' T leads back to parsing program (top X). parsing program is highlighted.](fig/03-grammars-and-top-down-parsing/predictive-model.svg)

*Figure 3.6b: Four parts and a driver. The program looks only at the top of the stack X and the next token a, asks the table M[X, a], rewrites the stack, and writes each production it uses to the output. That output, read top to bottom, is the leftmost derivation. The stack shown is the second row of the trace below.*

- The **input buffer** holds the tokens, with `$` after the last one. In a real compiler this is just `lookahead` plus `getNextToken()`.
- The stack holds grammar symbols: the part of the sentential form not yet matched. It starts as `$ S`, with `$` at the bottom as an end marker and the start symbol on top. This book writes the top on the **right**.
- The **table** M is the one of §3.5.
- The **output** is the list of productions used.

The driver is one loop (Dragon Book Algorithm 4.34):

```text
a = first token;  push $;  push S
X = top of the stack
while X ≠ $:
    if X == a:                    pop;  a = next token               -- match
    else if X is a terminal:      error
    else if M[X, a] is empty:     error
    else:                         let M[X, a] = X → Y1 Y2 ... Yk
                                  output X → Y1 Y2 ... Yk
                                  pop;  push Yk, ..., Y2, Y1         -- Y1 ends on top
    X = top of the stack
if a == $: accept   else: error
```

Every move does one of three things, and the flowchart shows which. The error boxes in it also show what a parser that recovers does instead of stopping; that is the last part of this section.

<!-- fig: id=ll1-loop
title: One move of the predictive parser
diamond acc: X = a = $?
round ok: accept
diamond term: X terminal?
diamond same: X = a?
box mat: match
box pop1: error,\npop X
diamond cell: M[X, a]
box exp: expand
box skip: error,\nskip a
box popn: error,\npop X
acc -> ok: yes
acc -> term: no
term -> same: yes
same -> mat: yes
same -> pop1: no
term -> cell: no
cell -> exp: rule
cell -> skip: blank
cell -> popn: synch
-->
![Flow chart, top to bottom. X = a = $? yes: accept. X = a = $? no: X terminal? X terminal? yes: X = a? X terminal? no: M\[X, a\]. X = a? yes: match. X = a? no: error, pop X. M\[X, a\] rule: expand. M\[X, a\] blank: error, skip a. M\[X, a\] synch: error, pop X.](fig/03-grammars-and-top-down-parsing/ll1-loop.svg)

*Figure 3.6c: One move, with panic-mode recovery added. Without recovery, all three error boxes just stop. With it, a blank cell skips the input token, a synch cell pops the nonterminal, and an unmatched terminal on top is popped, as if it had been inserted.*

Why push the body reversed? The stack is read from the top, and the body must be worked through from its *left* end, because its first symbol covers the next tokens of the input. Pushing Yk first and Y1 last leaves Y1 on top, to be expanded or matched next.

<!-- teaches: predictive-trace = predictive parsing trace -->
Trace `id + id * id` (Dragon Book Fig. 4.21). Each row shows the stack and the remaining input *before* the move, and the move made:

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
<!-- checked: how=source date=2026-11-29 ref="Dragon Book Fig. 4.21 (moves on id + id * id); recomputed row by row by scratch/ch03/g.py trace: 17 rows, 11 productions, 5 matches" h=c5098301 -->

The productions in the Action column, read top to bottom, are exactly the leftmost derivation: the output of Figure 3.6b. Eleven productions, five matches. At every row, the tokens already matched followed by the stack read from top to bottom make up the current left-sentential form: in row 6, `id` has been matched and the stack reads `E'` from the top, so the form is `id E'`.

The two parsers are one machine in two costumes. At any moment, the stack of the loop holds exactly the work the recursive-descent functions still owe: in the third row, `$ E' T' F`, the function for F is running, T's function will finish its T' next, and E's function its E' after that. Recursion keeps that list on the C call stack; the loop keeps it in an array you can print.

### When it goes wrong: the parser's own bugs

**The usual slip** is pushing the body in reading order, `T` then `E'`, which leaves `E'` on top. Push it reversed: `E'` first, then `T`, so that T is on top and is expanded first. Get it wrong and `id + id * id` dies at once: after `E → T E'` the stack is `$ T E'`, M[E', id] is empty, and the parser reports an error at the very first token.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/c5.py: body pushed unreversed; after E -> T E' the stack is $ T E', error M[E',id] empty at the first token" h=12fea5a6 -->

Two slips from earlier sections also show up here, as wrong tables that reject good input. §3.4 warned against forgetting FOLLOW's rule 3, which leaves FOLLOW(T') empty and the cells M[T', +], M[T', )] and M[T', $] blank. Run the input `id + id` with that table:

| Stack | Input | Action |
|---|---|---|
| $ E | id+id$ | E → T E' |
| $ E' T | id+id$ | T → F T' |
| $ E' T' F | id+id$ | F → id |
| $ E' T' id | id+id$ | match id |
| $ E' T' | +id$ | error: M[T', +] is empty |

§3.5 warned against putting an ε-production under FIRST, which leaves all five bold cells blank. Run the input `id`:

| Stack | Input | Action |
|---|---|---|
| $ E | id$ | E → T E' |
| $ E' T | id$ | T → F T' |
| $ E' T' F | id$ | F → id |
| $ E' T' id | id$ | match id |
| $ E' T' | $ | error: M[T', $] is empty |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/c3.py g.py trace with M[T',+],M[T',)],M[T',$] removed: id + id errors at M[T',+] after 4 rows; with the eps-production cells removed: id errors at M[T',$]" h=7e37f19a -->

Both die in the same place, with a T' on top that ought to vanish. That is the pattern to recognise: a correct input rejected right where a nonterminal that can vanish should have done so means an ε-production is missing from a FOLLOW cell.

A genuinely broken line looks different. Feed the correct table `id id`. After `E → T E'`, `T → F T'`, `F → id` and `match id`, the stack is `$ E' T'` and the next token is `id`. M[T', id] is empty: error, reported at the second `id`, the first token that could not possibly fit.

### When the input is wrong: error recovery

<!-- teaches: ll-error-recovery = panic-mode recovery, synchronizing set, phrase-level recovery -->
A compiler that stops at the first syntax error makes you recompile once per mistake. Real parsers report the error and then try to get back in step with the input, so that one run finds several errors. A predictive parser detects an error in exactly two places: a terminal on top of the stack that does not match the next token, or an empty cell M[A, a]. In both cases it has not yet consumed the offending token, and everything it has matched so far can still be completed to a legal sentence: LL parsers report an error as early as the input allows (Dragon Book 4.1.3).
<!-- checked: how=known date=2026-11-29 ref="Dragon Book 4.1.3: LL and LR methods detect an error as soon as possible (viable-prefix property)" h=738a3637 -->

**Panic mode.** The simplest recovery skips input tokens until one appears that belongs to a chosen **synchronizing set**, then carries on. Everything depends on choosing the synch set for each nonterminal A well. The Dragon Book (4.4.5) gives five rules of thumb:

1. Put every token of **FOLLOW(A)** in A's synch set. Skip until one of them arrives, pop A, and the parser carries on as if A had been parsed: the token after a broken expression is often a `)` or `;` that can follow it.
2. Add the tokens that **begin bigger constructs**, such as the keywords that start statements. Otherwise a missing `;` makes the parser skip the keyword of the next statement too.
3. Add **FIRST(A)**. On one of those, the parser does not pop A; it resumes parsing A.
4. If A can derive ε, use that production **as a default** in A's blank cells. This only delays the error to a later cell; it never hides it.
5. If a **terminal on top** does not match, pop it and report that it was missing, as if it had been inserted.

In table terms, three things happen (they are the three error boxes of Figure 3.6c). A **blank** cell M[A, a]: skip a. A **synch** cell: pop A. An unmatched **terminal** on top: pop it.

For the E' grammar, rule 1 marks as synch every blank cell M[A, b] with b in FOLLOW(A). The result is nine synch cells:

| | id | + | * | ( | ) | $ |
|---|---|---|---|---|---|---|
| E | E → T E' | | | E → T E' | synch | synch |
| E' | | E' → + T E' | | | E' → ε | E' → ε |
| T | T → F T' | synch | | T → F T' | synch | synch |
| T' | | T' → ε | T' → * F T' | | T' → ε | T' → ε |
| F | F → id | synch | synch | F → ( E ) | synch | synch |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py synch_trace: synch cells (E,$) (E,)) (T,+) (T,)) (T,$) (F,+) (F,*) (F,)) (F,$); E' and T' none" h=138a9c19 -->

E' and T' get no synch cells: every token of their FOLLOW sets already holds their ε-production (rule 4 is built in). This is the Dragon Book's Fig. 4.22.

Now feed it `id * + id`, a multiplication with its right operand missing:

| Stack | Input | Action |
|---|---|---|
| $ E | id * + id $ | E → T E' |
| $ E' T | id * + id $ | T → F T' |
| $ E' T' F | id * + id $ | F → id |
| $ E' T' id | id * + id $ | match id |
| $ E' T' | * + id $ | T' → * F T' |
| $ E' T' F * | * + id $ | match * |
| $ E' T' F | + id $ | **error**, M[F, +] = synch: pop F |
| $ E' T' | + id $ | T' → ε |
| $ E' | + id $ | E' → + T E' |
| $ E' T + | + id $ | match + |
| $ E' T | id $ | T → F T' |
| $ E' T' F | id $ | F → id |
| $ E' T' id | id $ | match id |
| $ E' T' | $ | T' → ε |
| $ E' | $ | E' → ε |
| $ | $ | end (1 error reported) |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py synch_trace on id * + id: 16 rows, one error at M[F,+] = synch: pop F, then a normal finish" h=652d6740 -->

Walk the error row. After `*` the parser needs an F, and the next token is `+`. No production of F starts with `+`, but `+` can *follow* an F, so the cell says synch. Popping F means "pretend the missing operand was there". The parser is back in step at once: T' vanishes on `+`, the `+` starts a new term, and the rest of the line parses normally. One message, no tokens lost.

**Change one thing: a blank cell.** Feed it `( id id )`, two operands with no operator between them:

| Stack | Input | Action |
|---|---|---|
| $ E | ( id id ) $ | E → T E' |
| $ E' T | ( id id ) $ | T → F T' |
| $ E' T' F | ( id id ) $ | F → ( E ) |
| $ E' T' ) E ( | ( id id ) $ | match ( |
| $ E' T' ) E | id id ) $ | E → T E' |
| $ E' T' ) E' T | id id ) $ | T → F T' |
| $ E' T' ) E' T' F | id id ) $ | F → id |
| $ E' T' ) E' T' id | id id ) $ | match id |
| $ E' T' ) E' T' | id ) $ | **error**, M[T', id] blank: skip id |
| $ E' T' ) E' T' | ) $ | T' → ε |
| $ E' T' ) E' | ) $ | E' → ε |
| $ E' T' ) | ) $ | match ) |
| $ E' T' | $ | T' → ε |
| $ E' | $ | E' → ε |
| $ | $ | end (1 error reported) |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py synch_trace on ( id id ): 15 rows, one error at M[T',id] blank: skip id" h=b1891b83 -->

This time the cell is blank, not synch: `id` can neither start nor follow a T'. So the parser keeps T' and throws the token away. The next token, `)`, is in FOLLOW(T'), T' vanishes, and the bracket closes normally.

**Where the plain rule fails.** Start a line with a stray bracket: `) id * + id`. The stack holds only `$ E`, and M[E, )] is synch, because `)` can follow an E. The plain rule pops E, which leaves nothing on the stack but `$`, so every remaining token is skipped one by one: five more error messages and no parsing at all. Popping is a poor choice when the nonterminal is the only work left. A parser that skips the token in that case instead (the `)` here) would then meet `id * + id` with E still on the stack, and recover exactly as in the first trace.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py synch_trace on ) id * + id: pop E at M[E,)] synch, then skip ), id, *, +, id; 7 rows" h=961ba26a -->

**Phrase-level recovery.** Panic mode only skips and pops, and its messages can only say "syntax error". The alternative is to fill each blank cell with a pointer to a small error routine written for that situation. A routine may insert, delete or replace a token, or change the stack, and it prints a message that says what went wrong: in M[F, +], "missing operand after `*`"; in M[T', id], "missing operator between operands". The danger is a routine that fixes nothing: one that inserts a token which leads straight back to the same cell makes the parser loop forever. So every routine must consume at least one input token or pop at least one stack symbol (or guarantee that the next move will), and then the parse always ends.

**Check yourself**

<!-- q: idea=predictive-trace type=predict -->
1. Using the table of §3.5, where exactly does the parser report an error on `id + * id`?

<details>
<summary>Answer</summary>

After matching `id` and `+` (via E → TE', T → FT', F → id, match, T' → ε, E' → +TE', match +), the stack is `$ E' T` and the next token is `*`. M[T, *] is empty: error, at the `*`. That is the earliest point any parser could notice, because `id +` is a valid prefix and `id + *` is not. (The recursive-descent program reports it one call later, in `F`, because its `T` has only one production and tests nothing; the token is the same.)

</details>

<!-- q: idea=recursive-descent type=explain wrong="recursive descent and the table loop are different algorithms" -->
2. In the trace of `id + id * id`, the row `$ E' T' F * ` shows the stack just after `T' → * F T'`. Which recursive-descent functions would be active at that moment, and which one is about to call `match('*')`?

<details>
<summary>Answer</summary>

`E` called `Eprime`, which called `T`, which called `Tprime`; `Tprime` has chosen `T' → * F T'` and is about to call `match('*')`, then `F()`, then `Tprime()` again. The stack `$ E' T' F *` lists that same unfinished work, read from the top: `*`, F and T' are what `Tprime` still owes, and E' is the recursive call `Eprime` will make once `T` returns.

</details>

<!-- q: idea=predictive-model type=predict wrong="the body is pushed in reading order" -->
3. A student's parser pushes bodies in reading order, Y1 first and Yk last. Before running it: what does it do on `id + id * id`, and is there any input it parses correctly?

<details>
<summary>Answer</summary>

It fails at once. After `E → T E'` the stack is `$ T E'`, with E' on top, and M[E', id] is empty: error at the first token. In general the last symbol of each body is worked on first, so the parser is trying to match the input against the sentence written backwards. Every input starts with `id` or `(`, and every first move leaves E' on top facing that token, whose cells in row E' are empty: so **no** input is accepted. The tempting thought "it just builds the tree in a different order" forgets that the stack top must match the *next* token, and the next token belongs to the body's first symbol.

</details>

<!-- q: idea=recursive-descent type=predict -->
4. A backtracking parser tries alternatives in the order written. With `S → c A d`, `A → a b | a`, list its attempts on `cabd`. How many times does it move the input back?

<details>
<summary>Answer</summary>

Try `S → c A d`, match `c`; try `A → a b`, match `a`, match `b`; back in S, match `d`; input finished: accept. **No** backtracking: the first alternative of A was the right one. Compare `cad` (one move back, the table above): how much a backtracking parser wastes depends on the input and on the order the alternatives are written in, which is one more reason compilers avoid it.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u3.py backtracking simulator on cabd: try A -> a b, accept, 0 alternatives retried" h=d3b88f65 -->

</details>

<!-- q: idea=ll-error-recovery type=apply -->
5. With the synch table above, trace `id + ) id`. Where are errors reported, and does the parser reach the end of the input?

<details>
<summary>Answer</summary>

| Stack | Input | Action |
|---|---|---|
| $ E | id + ) id $ | E → T E' |
| $ E' T | id + ) id $ | T → F T' |
| $ E' T' F | id + ) id $ | F → id |
| $ E' T' id | id + ) id $ | match id |
| $ E' T' | + ) id $ | T' → ε |
| $ E' | + ) id $ | E' → + T E' |
| $ E' T + | + ) id $ | match + |
| $ E' T | ) id $ | **error**, M[T, )] = synch: pop T |
| $ E' | ) id $ | E' → ε |
| $ | ) id $ | **error**: skip ) |
| $ | id $ | **error**: skip id |
| $ | $ | end (3 errors reported) |

The first error is the real one: a `+` with no right operand, and popping T is the right repair. But the stray `)` then empties the stack, as in "Where the plain rule fails", and the last `id` is skipped with nothing left to parse it. Three messages for one or two mistakes: panic mode is cheap, not clever.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py synch_trace on id + ) id: 12 rows, pop T at M[T,)], then skip ) and id" h=d2e0f434 -->

</details>

<!-- q: idea=recursive-descent type=build -->
6. Write the recursive-descent function for `S' → e S | ε` of the factored dangling-else grammar (§3.3), with the error check, given FOLLOW(S') = { e, $ } from §3.5. What goes wrong, and what does a real parser do?

<details>
<summary>Answer</summary>

By the recipe: on `e`, take `S' → e S`; on FOLLOW(S') = { e, $ }, take ε; otherwise error.

```c
void Sprime(void) {
    if (lookahead == 'e') { match('e'); S(); }   /* S' -> e S : attach the else here */
    else if (lookahead == '$') ;                 /* S' -> eps                        */
    else error("unexpected token after a statement");
}
```

The recipe asks you to test `e` twice, once for each production: that is the conflict in M[S', e]. Writing `if` before `else if` silently settles it in favour of `S' → e S`, which attaches the `else` to the nearest `if`, the choice every language with this form of `if` makes (§3.2). A hand-written parser resolves the conflict by the order of its tests; a table-driven one needs the cell chosen by hand.

</details>

## 3.7 Practice: an LL(1) parser on paper

You can now write and read grammars, spot and remove ambiguity for expressions, remove left recursion and left factor, compute FIRST and FOLLOW, build and test an LL(1) table, and run the predictive parser, with or without error recovery. This practice climbs from one FOLLOW set to a full LL(1) design, and ends with one fact to find in a real tool. Exam-format questions on the whole chapter follow in §3.8.

**Revise this**

- Write leftmost and rightmost derivations, tell left- from right-sentential forms, and draw the parse tree (§3.1).
- Prove ambiguity with two trees; count trees with Catalan numbers; explain why layering gives precedence (§3.2).
- Remove direct left recursion; run Algorithm 4.19, knowing its preconditions; left factor until no common prefixes remain (§3.3).
- Compute FIRST and FOLLOW, remembering `$` and the "can vanish" rule (§3.4).
- Fill an LL(1) table; test LL(1) with the three conditions; say when LL(2) helps (§3.5).
- Write a recursive-descent parser from the table; trace the predictive parser with stack, input and action; recover with synch sets (§3.6).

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
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/g.py trace on ( id ): 14 rows, 3 matches, as shown" h=224f15e1 -->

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
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py: boolean grammar FIRST/FOLLOW as stated, no conflicts, equal to the original up to 7 tokens" h=1eb196df -->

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
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py: list grammar FIRST/FOLLOW, table and 11-row trace as shown, 5 matches; equal to the original up to length 9" h=a2385ee9 -->

</details>

<!-- q: idea=ambiguity type=recall look="bison --help, the list of warning categories" unseen="bison -Wall leaves out counterexamples" -->
**Task 6 (find it yourself).** §3.2 showed Bison's counterexamples. A friend wants every warning Bison has and runs `bison -Wall amb.y` on the same grammar. They get the conflict count and a note, but no counterexamples. Find out from Bison's own help text, not from this book, why `-Wall` leaves them out, and what the shortest spelling of the option is.

<details>
<summary>Answer</summary>

Run `bison --help` and read the list under "Warning categories include". The line for `all` says it means "all the warnings except 'counterexamples', 'dangling-alias' and 'yacc'", so `-Wall` deliberately leaves counterexamples out. The same list gives the category's short name: `counterexamples, cex`, so `-Wcex` is the shortest spelling, and `bison -Wall -Wcex amb.y` gets both. Bison 3.8.2's `-Wall` run even ends with the hint `note: rerun with option '-Wcounterexamples' to generate conflict counterexamples`. Where to look next time: a tool's `--help` (or its manual's list of options) usually says what an "all" switch does not include.
<!-- checked: how=run date=2026-11-29 ref="bison 3.8.2: bison --help warning categories line 'all  all the warnings except counterexamples, dangling-alias and yacc' and 'counterexamples, cex'; bison -Wall amb.y prints 4 shift/reduce conflicts and the rerun note; -Wcex prints the counterexamples" h=e8c9f3c0 -->

</details>

## 3.8 Question bank

This bank is for the week before the exam. Most problems are new: their grammars and input strings do not appear earlier in the chapter, so you cannot answer from memory of a worked example. A few deliberately build on a grammar you met (the boolean grammar of Task 4, the `^` grammar of §3.2) and ask something the chapter did not. The essay items ask for the standard definitions, algorithms and tables, as real papers do. The GATE items follow the three GATE formats (MCQ, MSQ, NAT); §12.1 explains how each is marked, so read that first if you have not. The semester items come in two sizes: short answers worth 2 to 5 marks, and long answers worth 10, each with the skeleton to write first and a full model answer.

Each question shows its format, marks, difficulty (★ quick, ★★ standard, ★★★ the kind that separates the top of the class) and the section it tests. Every answer gives the result, the method and the trap: the wrong answer an examiner hopes you will choose, and why it is tempting. Every number here was computed by a program, not by hand. Write your answer before you open one.

### GATE-style: MCQ (one correct option)

<!-- q: idea=sentential-form type=apply wrong="every sentential form appears in the leftmost or the rightmost derivation" -->
**Q1** (MCQ, 1 mark, ★, §3.1) In the grammar E → E + T | T, T → T * F | F, F → ( E ) | id, which of these is **not** a string in the rightmost derivation of `id + id * id`?

- (A) `E + T * id`
- (B) `E + F * id`
- (C) `T + T * F`
- (D) `T + id * id`

<details>
<summary>Answer</summary>

**(C).** The rightmost derivation is E ⇒ E + T ⇒ E + T * F ⇒ E + T * id ⇒ E + F * id ⇒ E + id * id ⇒ T + id * id ⇒ F + id * id ⇒ id + id * id, which contains (A), (B) and (D). `T + T * F` is a sentential form (E ⇒ E + T ⇒ T + T ⇒ T + T * F), but it is in neither the leftmost nor the rightmost derivation: it rewrote the right T while the left T was still open, and then left an F open at the right end. Trap (A): it looks odd to have an `id` finished at the right while E is still open, but that is exactly what "rightmost" does.

</details>

<!-- q: idea=parse-tree type=explain wrong="two derivations prove ambiguity" -->
**Q2** (MCQ, 1 mark, ★, §3.1, §3.2) Which statement is true?

- (A) A sentence with two different derivations proves that the grammar is ambiguous.
- (B) In an unambiguous grammar, every sentence has exactly one leftmost derivation.
- (C) The leftmost and the rightmost derivation of a sentence always build different parse trees.
- (D) The number of steps in a derivation equals the number of leaves of the parse tree.

<details>
<summary>Answer</summary>

**(B).** One tree ↔ one leftmost derivation; unambiguous means one tree per sentence. (A) is the classic trap: a leftmost and a rightmost derivation of the same tree are two derivations, and prove nothing; only two *leftmost* (or two *rightmost*) derivations, or two trees, do. (C) is false: they build the same tree (Figure 3.1d). (D) is false: steps equal *interior* nodes, one production each.

</details>

<!-- q: idea=cfg type=decide wrong="every rule about programs is the parser's job" unseen="which desk checks what" -->
**Q3** (MCQ, 1 mark, ★, §3.1) In a typical compiler, which of these is checked by the **parser** (using the context-free grammar), and not by the lexer or the semantic analyser?

- (A) every variable is declared before it is used
- (B) the parentheses in an expression are balanced
- (C) a call passes as many arguments as the function has parameters
- (D) `9x` is not a valid identifier

<details>
<summary>Answer</summary>

**(B).** Balanced brackets need a stack and nothing more: exactly what a context-free grammar provides. (A) and (C) look like syntax but are not context-free: declare-before-use is the pattern { w c w } and argument counting is { aⁿbᵐcⁿdᵐ } (Dragon Book 4.3.5), so the semantic analyser checks them with the symbol table. (D) is decided when the characters are cut into tokens, by the lexer. Trap (A): it is reported as an error at compile time, so it feels like a grammar rule.

</details>

<!-- q: idea=ambiguity type=decide unseen="four small grammars, one ambiguous" -->
**Q4** (MCQ, 2 marks, ★★, §3.2) Which grammar is ambiguous?

- (A) S → a S b | ε
- (B) S → a S | S a | a
- (C) S → a S b | a b
- (D) S → a B, B → b B | ε

<details>
<summary>Answer</summary>

**(B).** `a a` already has two trees: S → a S with the inner S → a, or S → S a with the inner S → a. (A program counts 2 trees for `a a` and 4 for `a a a`.) The others give every string one tree: in (A) and (C) each string aⁿbⁿ can only be built from the outside in, and in (D) the b's can only be produced one way, left to right. Trap: (A) and (C) look symmetrical, and symmetry feels like a source of two trees, but the a and the b are added together, in one production, every time.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py M4 with count_eps up to length 6: only S -> aS | Sa | a ambiguous (a a 2 trees, a a a 4)" h=c20b9599 -->

</details>

<!-- q: idea=precedence-grammar type=apply unseen="operators # and $" -->
**Q5** (MCQ, 2 marks, ★★, §3.2) In the grammar E → E # T | T, T → F $ T | F, F → id, which is true?

- (A) # has higher precedence than $; both are left associative.
- (B) $ has higher precedence than #; # is left associative and $ is right associative.
- (C) $ has higher precedence than #; both are right associative.
- (D) # has higher precedence than $; # is right associative and $ is left associative.

<details>
<summary>Answer</summary>

**(B).** The deeper level binds tighter: $ lives on T's level, below E's, so $ has higher precedence. `E → E # T` recurses on the left, so # is left associative; `T → F $ T` recurses on the right, so $ is right associative (Figures 3.2c to 3.2e). Trap (A): reading the operators in the order they are written in the grammar and assuming "first is strongest". It is the other way round: the first level is the weakest.

</details>

<!-- q: idea=ambiguity type=predict wrong="the else belongs to the outer if" unseen="nested if with a true and b false" -->
**Q6** (MCQ, 1 mark, ★, §3.2) In C, `if (a) if (b) s1; else s2;` runs with a true and b false. What is executed?

- (A) s1
- (B) s2
- (C) nothing
- (D) s1 and then s2

<details>
<summary>Answer</summary>

**(B) s2.** C, like every language with this form of `if`, attaches the `else` to the nearest unmatched `if` (Figure 3.2f): the `else` belongs to `if (b)`, and b is false. Trap (C): that is the outer reading (Figure 3.2g), where the `else` belongs to `if (a)`; since a is true, it would run nothing. The indentation of the source does not matter: the grammar decides.

</details>

<!-- q: idea=left-recursion type=apply wrong="the new tail needs no epsilon" unseen="X with plus and minus" -->
**Q7** (MCQ, 1 mark, ★, §3.3) Removing left recursion from X → X + Y | X - Y | Y gives:

- (A) X → Y X', X' → + Y X' | - Y X' | ε
- (B) X → Y X', X' → + Y X' | - Y X'
- (C) X → X' Y, X' → X' + | X' - | ε
- (D) X → + Y X | - Y X | Y

<details>
<summary>Answer</summary>

**(A).** Here β = Y, α₁ = `+ Y`, α₂ = `- Y`, and the recipe gives X → β X', X' → α₁ X' | α₂ X' | ε. A program confirmed that (A) and the original generate the same strings up to length 9. (B) has no ε, so X' can never finish and the grammar generates nothing. (C) is still left recursive (X' → X' + ...). (D) puts the operators in front of their operands. Trap (B): forgetting the ε is the most common slip in this transformation.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank3.py M6 (with Y -> id): original and (A) equal languages up to length 9" h=fabc525a -->

</details>

<!-- q: idea=follow-set type=apply wrong="FOLLOW ignores a nullable symbol's FIRST" unseen="S -> A B c | d grammar" -->
**Q8** (MCQ, 2 marks, ★★, §3.4) For S → A B c | d, A → a A | ε, B → b | A, FOLLOW(A) is:

- (A) { b, c }
- (B) { a, b, c }
- (C) { a, b, c, $ }
- (D) { c }

<details>
<summary>Answer</summary>

**(B).** Find every place A stands in a body. In `S → A B c`, A is followed by `B c`: FIRST(B c) = FIRST(B) without ε, plus `c` because B can vanish. FIRST(B) = { b } ∪ FIRST(A) = { a, b, ε }, so this adds a, b and c. In `A → a A`, A ends its own body: FOLLOW(A) ⊆ FOLLOW(A), nothing new. In `B → A`, A ends B's body: FOLLOW(B) = { c } goes in, nothing new. So { a, b, c }. No `$`: A never ends a body whose head can be followed by `$`. Trap (A): missing that `B → A` puts `a` into FIRST(B). (The grammar is not LL(1): M[A, a] holds both A → a A and A → ε.)
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py M8: FOLLOW(A) = {a, b, c}, FOLLOW(B) = {c}; conflict M[A,a]" h=5e12a419 -->

</details>

<!-- q: idea=ll1-table type=apply wrong="epsilon productions go under FIRST" unseen="S -> a A | b grammar" -->
**Q9** (MCQ, 1 mark, ★, §3.5) For S → a A | b, A → c S | ε, the LL(1) table entry M[A, $] is:

- (A) A → c S
- (B) A → ε
- (C) empty
- (D) both A → c S and A → ε

<details>
<summary>Answer</summary>

**(B).** A ends S's body `a A`, so FOLLOW(A) = FOLLOW(S) = { $ }, and A → ε goes under `$`. A → c S goes under FIRST(c S) = { c } only. No cell holds two productions, so the grammar is LL(1). Trap (C): putting the ε-production under FIRST, where it lands nowhere.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank3.py M3: FOLLOW(A) = {$}, M[A,c] = A -> c S, M[A,$] = A -> eps, no conflicts" h=fe46cc8e -->

</details>

<!-- q: idea=ll1-test type=decide unseen="S -> A b | B c grammar" -->
**Q10** (MCQ, 2 marks, ★★, §3.5) For S → A b | B c, A → a A | ε, B → a B | d, which cell of the LL(1) table holds two productions?

- (A) M[S, a]
- (B) M[S, b]
- (C) M[A, b]
- (D) M[B, a]

<details>
<summary>Answer</summary>

**(A).** FIRST(A b) = { a, b } (A can vanish, so b too) and FIRST(B c) = { a, d }. Both contain `a`. (B) holds only S → A b; (C) holds only A → ε (b is FOLLOW(A)); (D) holds only B → a B. Going further (★★★): the grammar is unambiguous, yet no amount of lookahead helps. The inputs aᵏb and aᵏdc share their first k tokens for every k, so the grammar is not LL(k) for any k (§3.5). Trap: hunting for the conflict in A's or B's row, where each alternative has its own first token.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py M7: only conflict M[S,a] = {S -> A b, S -> B c}; upd/u1.py no ambiguous string up to length 8" h=7d01f6ae -->

</details>

<!-- q: idea=ll-k type=apply wrong="LL(2) is always enough" unseen="lookahead-three grammar" -->
**Q11** (MCQ, 2 marks, ★★★, §3.5) What is the smallest k for which S → a a a S | a a b is LL(k)?

- (A) 1
- (B) 2
- (C) 3
- (D) no such k

<details>
<summary>Answer</summary>

**(C) 3.** Both alternatives begin `a a`, so with one or two tokens of lookahead they look the same: FIRST₂ is { aa } for both. The third token tells them apart: FIRST₃(a a a S) = { aaa }, FIRST₃(a a b) = { aab }. The language is (aaa)ⁿ a a b, and every string has one tree. Trap (B): the grammar "looks like" the LL(2) example `S → a S b | a b`, but here the alternatives share *two* symbols, not one. Left factoring twice (`S → a a S'`, `S' → a S | b`) makes it LL(1).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u4.py: FIRST_k of the two alternatives overlap for k = 1, 2 and are disjoint for k = 3; no ambiguous string up to length 14" h=befa67ea -->

</details>

<!-- q: idea=predictive-model type=apply wrong="the body is pushed in reading order" -->
**Q12** (MCQ, 1 mark, ★, §3.6) A predictive parser has X on top of its stack and a as the next token, and M[X, a] = X → Y Z W. With the top of the stack written on the right, after this move the stack ends with:

- (A) … Y Z W
- (B) … W Z Y
- (C) … X Y Z W
- (D) … W Z Y X

<details>
<summary>Answer</summary>

**(B).** Pop X, then push the body reversed (W, then Z, then Y), so that Y, the symbol that covers the next tokens, is on top. Trap (A): pushing in reading order leaves W on top, and the parser then tries to match the input against the body's *last* symbol (§3.6, "When it goes wrong"). (C) and (D) forget to pop X.

</details>

<!-- q: idea=recursive-descent type=predict wrong="a backtracking parser never moves back on a valid input" unseen="S -> x A y with three alternatives" -->
**Q13** (MCQ, 2 marks, ★★, §3.6) A backtracking recursive-descent parser tries alternatives in the order written. With S → x A y and A → a b c | a b | a, how many times does it move the input back on the input `x a y`?

- (A) 0
- (B) 1
- (C) 2
- (D) 3

<details>
<summary>Answer</summary>

**(C) 2.** Try A → a b c: match `a`, expect `b`, see `y`: fail, move back to the start of A. Try A → a b: match `a`, expect `b`, see `y`: fail, move back again. Try A → a: match `a`; back in S, match `y`: accept. Trap (A): thinking like a predictive parser, which reads one token and never moves back. Trap (D): counting the final, successful attempt as a move back.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u3.py backtracking simulator on xay: two resets, accept on A -> a" h=969514ba -->

</details>

### GATE-style: MSQ (one or more correct options)

<!-- q: idea=ll1-test type=decide wrong="unambiguous means LL(1)" -->
**Q14** (MSQ, 2 marks, ★★, §3.2, §3.5) Which are true?

- (A) Every LL(1) grammar is unambiguous.
- (B) Every unambiguous grammar is LL(1).
- (C) A grammar with an ε-production can be LL(1).
- (D) A left-recursive grammar becomes LL(1) once it is left factored.

<details>
<summary>Answer</summary>

**(A) and (C).** (A) is the proof of §3.5: a deterministic parser builds one leftmost derivation. (C): the E' grammar has two ε-productions and is LL(1). (B) is false: `S → A a`, `A → a | ε` (§3.5) is unambiguous and not LL(1), and Q10's grammar is unambiguous and not LL(k) for any k. (D) is false: left factoring does not remove left recursion, and with `A → Aα | β` the FIRST(β) tokens still land in M[A, a] twice. Trap (B): reading "LL(1) ⇒ unambiguous" backwards.

</details>

<!-- q: idea=follow-set type=apply wrong="FOLLOW only looks at productions where the symbol appears directly" unseen="S -> X Y z grammar" -->
**Q15** (MSQ, 2 marks, ★★, §3.4) For S → X Y z, X → x X | Y, Y → y | ε, which are in FOLLOW(Y)?

- (A) y
- (B) z
- (C) x
- (D) $

<details>
<summary>Answer</summary>

**(A) and (B).** In `S → X Y z`, z follows Y. In `X → Y`, Y ends X's body, so FOLLOW(X) ⊆ FOLLOW(Y). FOLLOW(X) comes from `S → X Y z`: FIRST(Y z) = { y, z } (Y can vanish). So FOLLOW(Y) = { y, z }. No x: nothing ever puts x after a Y. No `$`: Y never ends S's body. Trap: stopping at the obvious `z` and missing the `y` that arrives through `X → Y`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py S2: FOLLOW(Y) = {y, z}, FOLLOW(X) = {y, z}" h=81f5a0fa -->

</details>

<!-- q: idea=ll1-test type=decide unseen="four grammars to test for LL(1)" -->
**Q16** (MSQ, 2 marks, ★★★, §3.5) Which grammars are LL(1)?

- (A) S → a T, T → S | ε
- (B) S → A a | b, A → b | ε
- (C) S → ( S ) S | ε
- (D) S → A | B, A → a A | c, B → a B | d

<details>
<summary>Answer</summary>

**(A) and (C).** (A): FIRST(S) = { a } and FOLLOW(T) = FOLLOW(S) = { $ }, so M[T, a] = T → S and M[T, $] = T → ε: no clash. (C): FIRST(( S ) S) = { ( } and FOLLOW(S) = { ), $ } do not meet, so condition 3 holds. (B): M[S, b] holds S → A a (through A → b) and S → b. (D): M[S, a] holds both S → A and S → B. Trap (C): seeing `S` twice in one body and expecting trouble; it is also unambiguous (no string up to length 8 has two trees).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py M10/S3: B and D LL(1), C conflict M[S,b], H conflict M[S,a]; bank3.py: S -> ( S ) S | eps no ambiguous string up to length 8" h=cb659a3b -->

</details>

<!-- q: idea=general-left-recursion type=decide wrong="removing left recursion makes a grammar LL(1)" -->
**Q17** (MSQ, 2 marks, ★★, §3.3) Removing left recursion from a grammar: which statements hold?

- (A) The language generated does not change.
- (B) The result is always LL(1).
- (C) The general algorithm (Dragon Book Algorithm 4.19) is guaranteed only for grammars without cycles and without ε-productions.
- (D) The parse trees of a left-associative operator now lean to the right.

<details>
<summary>Answer</summary>

**(A), (C) and (D).** (A): that is the whole point; the new grammar is equivalent. (C): the fine print of §3.3. (D): in E' → + T E', the second `+` hangs under the first, so the translation must restore left associativity (§5.3). (B) is false: the result for Example 4.20 in §3.3 still has conflicts at M[S, b] and M[A', a]. Trap (B): treating "no left recursion" as the whole LL(1) test.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u2.py: Ex. 4.20 result conflicts M[S,b] (S -> A a, S -> b), M[A',a] (A' -> a d A', A' -> eps)" h=16dbf5d5 -->

</details>

<!-- q: idea=ll-error-recovery type=recall wrong="a mismatched terminal makes the parser skip input" -->
**Q18** (MSQ, 1 mark, ★★, §3.6) In panic-mode recovery for a table-driven LL(1) parser (Dragon Book 4.4.5), which hold?

- (A) The tokens of FOLLOW(A) are marked synch in A's blank cells.
- (B) On a blank cell, the input token is skipped.
- (C) On a synch cell, the nonterminal on top of the stack is popped.
- (D) A terminal on top that does not match makes the parser delete input tokens until one matches.

<details>
<summary>Answer</summary>

**(A), (B) and (C).** Those are rule 1 and the two table moves (Figure 3.6c). (D) is false: an unmatched terminal on top is *popped*, as if it had been inserted (rule 5); the input is left alone. Trap (D): it sounds like "panic", which is about skipping input, but skipping happens only on blank cells.

</details>

### GATE-style: NAT (type the number)

<!-- q: idea=derivation type=apply unseen="id * ( id + id )" -->
**Q19** (NAT, 1 mark, ★, §3.1) In E → E + T | T, T → T * F | F, F → ( E ) | id, how many steps does the leftmost derivation of `id * ( id + id )` take?

<details>
<summary>Answer</summary>

**11.** E ⇒ T ⇒ T * F ⇒ F * F ⇒ id * F ⇒ id * ( E ) ⇒ id * ( E + T ) ⇒ id * ( T + T ) ⇒ id * ( F + T ) ⇒ id * ( id + T ) ⇒ id * ( id + F ) ⇒ id * ( id + id ). Method: count the interior nodes of the tree instead of writing the derivation: E, T, T, F, F, E, E, T, F, T, F is 11. Trap: 8 or 9, from forgetting the E ⇒ T ⇒ F chain under the brackets.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u4.py: id * ( id + id ) one tree, leftmost derivation 11 steps as shown" h=f47d1c65 -->

</details>

<!-- q: idea=ambiguity type=apply wrong="count the operands, not the joins" unseen="S -> S S | a" -->
**Q20** (NAT, 1 mark, ★★, §3.2) With S → S S | a, how many parse trees does `a a a a a` have?

<details>
<summary>Answer</summary>

**14.** Five a's need 4 joins, and each tree is a way to bracket them: Catalan C₄ = 14. A tree-counting program gives 1, 1, 2, 5, 14, 42 for 1 to 6 a's. Trap 42: using the number of a's (5) instead of the number of joins (4) in the Catalan formula.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py N2: S -> S S | a tree counts 1, 1, 2, 5, 14, 42, 132 for 1..7 a's" h=9ced375a -->

</details>

<!-- q: idea=precedence-grammar type=apply unseen="2 # 3 $ 2 # 1" -->
**Q21** (NAT, 2 marks, ★★, §3.2) Take Q5's grammar, E → E # T | T, T → F $ T | F, F → id, and let # mean subtraction and $ mean exponent. What is the value of `2 # 3 $ 2 # 1`?

<details>
<summary>Answer</summary>

**−8.** $ binds tighter, so 3 $ 2 = 9 is grouped first; # is left associative, so the tree is ((2 # (3 $ 2)) # 1) = (2 − 9) − 1 = −8. The grammar gives this string exactly one tree. Traps: −6 (treating # as right associative: 2 − (9 − 1)) and −1 (treating # as the stronger operator: (2 − 3) $ (2 − 1) = (−1)¹ = −1).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py N3: 1 tree, shape ((id # (id $ id)) # id), value -8" h=eed52c58 -->

</details>

<!-- q: idea=ll1-table type=apply -->
**Q22** (NAT, 2 marks, ★★, §3.5) Task 4 of §3.7 made the boolean grammar LL(1): B → C B', B' → or C B' | ε, C → D C', C' → and D C' | ε, D → not D | ( B ) | true | false. How many cells of its LL(1) table are non-empty?

<details>
<summary>Answer</summary>

**19.** Count production by production. B → C B': FIRST = { not, (, true, false }, 4 cells. B' → or C B': 1. B' → ε: FOLLOW(B') = { ), $ }, 2. C → D C': 4. C' → and D C': 1. C' → ε: FOLLOW(C') = { or, ), $ }, 3. D's four productions: 1 each, 4. Total 4 + 1 + 2 + 4 + 1 + 3 + 4 = 19, of which 5 hold an ε-production. Trap 14: forgetting the ε-productions, which live under FOLLOW.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py N4: boolean table 19 cells, 5 epsilon cells, no conflicts" h=52f19b48 -->

</details>

<!-- q: idea=ll1-test type=apply wrong="the same production twice in a cell is a conflict" -->
**Q23** (NAT, 2 marks, ★★, §3.5) For Q15's grammar (S → X Y z, X → x X | Y, Y → y | ε), how many cells of the LL(1) table hold two **different** productions?

<details>
<summary>Answer</summary>

**1**: M[Y, y], with Y → y (FIRST) and Y → ε (y ∈ FOLLOW(Y)). Trap 2: M[X, y] receives X → Y twice, once because y ∈ FIRST(Y) and once because Y can vanish and y ∈ FOLLOW(X). That is the same production written twice, not a conflict. The grammar is still not LL(1), and in fact ambiguous: `y z` has 2 trees (the y can come from the X or from the Y).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank3.py: distinct conflicts only (Y,y); count_eps y z = 2 trees" h=77161c50 -->

</details>

<!-- q: idea=predictive-trace type=apply unseen="id + id + id" -->
**Q24** (NAT, 2 marks, ★★, §3.6) The predictive parser for the E' grammar (table of §3.5) parses `id + id + id`. How many of its moves expand a nonterminal (as opposed to matching a token or accepting)?

<details>
<summary>Answer</summary>

**13.** Each `id` costs T → F T', F → id and T' → ε (9 in all); each `+` costs E' → + T E' (2); plus E → T E' at the start and E' → ε at the end: 9 + 2 + 2 = 13. With the 5 matches and the accept, the trace has 19 rows. Trap 11: copying the count from `id + id * id`, which has the same number of tokens but a different shape.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py N6: id + id + id 19 rows, 13 expansions, 4 epsilon, 5 matches" h=8c36f8ae -->

</details>

<!-- q: idea=predictive-trace type=apply wrong="epsilon moves happen only at the end" unseen="( ( id ) )" -->
**Q25** (NAT, 2 marks, ★★★, §3.6) Same parser, input `( ( id ) )`. How many moves use an ε-production?

<details>
<summary>Answer</summary>

**6.** Every closing bracket needs the open T' and E' inside it to vanish first: T' → ε and E' → ε before the first `)`, the same again before the second `)`, and once more at `$` for the outermost T' and E'. Three places, two ε-moves each. The whole trace has 15 expansions, 5 matches and 21 rows. Trap 2: counting only the ε-moves at the end of the input.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py N7: ( ( id ) ) 21 rows, 15 expansions, 6 epsilon, 5 matches" h=64116c84 -->

</details>

<!-- q: idea=follow-set type=apply -->
**Q26** (NAT, 2 marks, ★★, §3.4) Take the `^` grammar of §3.2's Check yourself 2 and make it LL(1): E → T E', E' → + T E' | ε, T → P T', T' → * P T' | ε, P → F P', P' → ^ P | ε, F → ( E ) | id. How many tokens (counting `$`) are in FOLLOW(F)?

<details>
<summary>Answer</summary>

**5**: FOLLOW(F) = { ^, \*, +, ), $ }. F is followed by P', so FIRST(P') without ε gives `^`; P' can vanish, so FOLLOW(P) comes in; FOLLOW(P) = FOLLOW(P') = { \*, +, ), $ } by the same reasoning one level up. As in §3.4, the deepest level collects everything that can follow the levels above it. The grammar is LL(1). Trap 4: forgetting the `^` that P' puts in directly.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank3.py: P grammar FOLLOW(F) = {$, ), *, +, ^}, no conflicts, equal to the original up to 7 tokens" h=e6b2fcc9 -->

</details>

### Semester: short answers

<!-- q: idea=cfg type=explain -->
**Q27** (3 marks, ★, §3.1) Define a context-free grammar formally. Write the expression grammar E/T/F in that form. What does "context-free" mean?

<details>
<summary>Answer</summary>

A context-free grammar is a 4-tuple **G = (V, T, P, S)**: V a finite set of nonterminals, T a finite set of terminals (disjoint from V), P a finite set of productions of the form A → α with A ∈ V and α a string over V ∪ T, and S ∈ V the start symbol. Its language is L(G) = { w ∈ T\* | S ⇒\* w }.

For the expression grammar: V = { E, T, F }; T = { +, \*, (, ), id }; P = { E → E + T, E → T, T → T \* F, T → F, F → ( E ), F → id }; S = E.

"Context-free" means that the left side of every production is a single nonterminal, so it may be rewritten wherever it appears, whatever stands next to it. A context-sensitive production αAβ → αγβ may rewrite A only between α and β. Marks are lost for listing the four parts without saying which set each production's head and body come from.

</details>

<!-- q: idea=sentential-form type=apply unseen="( id * id ) + id" -->
**Q28** (4 marks, ★★, §3.1) For `( id * id ) + id` in the E/T/F grammar, give the leftmost and the rightmost derivations. Name one sentential form that is left-sentential only, one that is right-sentential only, and one that is both.

<details>
<summary>Answer</summary>

Leftmost (11 steps): E ⇒ E + T ⇒ T + T ⇒ F + T ⇒ ( E ) + T ⇒ ( T ) + T ⇒ ( T \* F ) + T ⇒ ( F \* F ) + T ⇒ ( id \* F ) + T ⇒ ( id \* id ) + T ⇒ ( id \* id ) + F ⇒ ( id \* id ) + id.

Rightmost (11 steps): E ⇒ E + T ⇒ E + F ⇒ E + id ⇒ T + id ⇒ F + id ⇒ ( E ) + id ⇒ ( T ) + id ⇒ ( T \* F ) + id ⇒ ( T \* id ) + id ⇒ ( F \* id ) + id ⇒ ( id \* id ) + id.

Left-sentential only: for example `F + T`. Right-sentential only: for example `T + id`. Both: `E`, `E + T` and the sentence itself. Both derivations take 11 steps because the one tree has 11 interior nodes. One line to finish: a top-down parser produces the leftmost derivation; an LR parser produces the rightmost one in reverse.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u4.py: ( id * id ) + id one tree; LM and RM 11 steps as shown; left only includes F + T, right only includes T + id, both E, E + T, sentence" h=0eac45f5 -->

</details>

<!-- q: idea=syntax-tree-vs-parse-tree type=explain -->
**Q29** (3 marks, ★, §3.1) Distinguish a parse tree from a syntax tree (§6.1), using `id + id * id`.

<details>
<summary>Answer</summary>

Draw both: Figure 3.1d, and the syntax tree of §6.1, with `+` at the root, `id` on its left and the `*` node with two `id`s on its right. Then compare them on four points (interior nodes, leaves, chain productions, who builds it):

- *Parse tree:* interior nodes are nonterminals; the leaves are every terminal, brackets included; chain productions (E → T → F → id) are all present; it is the trace of the parser's work.
- *Syntax tree (§6.1):* interior nodes are operators; the leaves are the operands only; chain productions are dropped; it is built on purpose by the translation, as the intermediate representation.

For `id + id * id`: 13 nodes (8 interior) against 5. Both put the `*` below the `+`.

</details>

<!-- q: idea=ambiguity type=explain -->
**Q30** (5 marks, ★★, §3.2) Show that S → if E then S | if E then S else S | other is ambiguous. Give an equivalent unambiguous grammar and explain why the sentence you used now has only one parse tree.

<details>
<summary>Answer</summary>

*Ambiguous.* The sentence `if E then if E then other else other` has two parse trees: in one the `else` belongs to the inner `if` (Figure 3.2f), in the other to the outer `if` (Figure 3.2g). Two trees for one sentence is the definition.

*Unambiguous grammar* (matched/unmatched):

```text
S → M | U
M → if E then M else M | other
U → if E then S | if E then M else U
```

*Why one tree.* Both productions that contain an `else` require the statement between `then` and `else` to be an M, and an M that begins with `if` has its own `else`. In the outer-else tree, that statement would be `if E then other`, which has no `else`, so it cannot be an M: the tree cannot be built. The inner-else tree is built as S → U → if E then S, with that S → M → if E then M else M and both M → other. A tree-counting program finds 1 tree with this grammar against 2 with the original, and the two grammars generate the same sentences (compared up to 13 tokens). This is the "else matches the nearest unmatched then" rule written into the grammar.

</details>

<!-- q: idea=left-recursion type=apply unseen="S -> S a | S b | c | d" -->
**Q31** (4 marks, ★★, §3.3) Why does left recursion make a top-down parser loop? Eliminate it from S → S a | S b | c | d.

<details>
<summary>Answer</summary>

*Why it loops.* A top-down parser has one procedure per nonterminal. For `S → S a`, the procedure for S begins by calling S, before it has matched any token, so the new call sees the same lookahead and makes the same choice again. No token is ever consumed, and the calls go on until the stack runs out (on the machine that checked this book, a gcc-compiled version died with a segmentation fault about 500,000 calls deep). Formally, a grammar is left recursive if A ⇒⁺ Aα for some A.

*Elimination.* A → Aα₁ | Aα₂ | β₁ | β₂ becomes A → β₁A' | β₂A', A' → α₁A' | α₂A' | ε. Here α₁ = a, α₂ = b, β₁ = c, β₂ = d:

```text
S  → c S' | d S'
S' → a S' | b S' | ε
```

The language, (c | d)(a | b)\*, is unchanged (a program compared both grammars up to length 8), and the new grammar is LL(1): M[S, c], M[S, d], M[S', a], M[S', b] and M[S', $] hold one production each.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u1.py SA5: equal languages up to 8; table S c:1 d:2, S' a:3 b:4 $:5, no conflicts" h=4dceefaa -->

</details>

<!-- q: idea=first-set type=apply unseen="P -> Q R | R s grammar" -->
**Q32** (5 marks, ★★, §3.4, §3.5) State the rules for FIRST and FOLLOW. Compute both for P → Q R | R s, Q → q Q | ε, R → r | ε (P is the start symbol). Is the grammar LL(1)?

<details>
<summary>Answer</summary>

*Rules.* FIRST: for a terminal, itself; for X → ε, add ε; for X → Y₁…Yₖ, add FIRST(Y₁) − {ε}, and move on to Y₂, Y₃, … only while the symbols so far can vanish; add ε if all can. FOLLOW: `$` into FOLLOW(start); for A → αBβ, FIRST(β) − {ε} into FOLLOW(B); if β is empty or can vanish, FOLLOW(A) into FOLLOW(B); repeat until nothing changes.

*Sets.*

| | FIRST | FOLLOW |
|---|---|---|
| P | q, r, s, ε | $ |
| Q | q, ε | r, $ |
| R | r, ε | s, $ |

FIRST(P): from Q R, q, then r (Q can vanish), then ε (both can); from R s, r, then s. FOLLOW(Q): R follows Q, giving r, and R can vanish, so FOLLOW(P) = { $ }. FOLLOW(R): from R s, s; from Q R, where R is last, FOLLOW(P) = { $ }.

*LL(1)?* **No.** M[P, r] holds P → Q R (Q vanishes, R → r) and P → R s. With one token of lookahead the parser cannot tell the input `r` from `r s`. The grammar is not ambiguous (no string up to length 6 has two trees); it just needs a second token.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u1.py SA6: FIRST/FOLLOW as tabled, conflict M[P,r] = {P -> Q R, P -> R s}; no ambiguous string up to length 6" h=ab525177 -->

</details>

<!-- q: idea=ll1-test type=explain -->
**Q33** (4 marks, ★★, §3.5) State the conditions for a grammar to be LL(1). Prove that a left-recursive grammar, and an ambiguous grammar, can never be LL(1).

<details>
<summary>Answer</summary>

*Conditions.* For every pair of alternatives A → α | β: (1) FIRST(α) ∩ FIRST(β) contains no terminal; (2) at most one of α and β can derive ε; (3) if β ⇒\* ε, then FIRST(α) ∩ FOLLOW(A) = ∅. Equivalently, no cell of the LL(1) table holds two productions.

*Left recursive.* Let A → Aα | β, and let a begin some string derived from β. Then a ∈ FIRST(β), and since A ⇒ Aα ⇒ βα, a ∈ FIRST(Aα) as well, which breaks condition 1: M[A, a] gets both productions. (If β can only derive ε, then FIRST(α) ⊆ FOLLOW(A) through A → Aα, and condition 3 fails instead.) Indirect left recursion reaches the same clash through the substituted bodies.

*Ambiguous.* An LL(1) parser is deterministic: one production per cell, so one sequence of moves per input, which spells one leftmost derivation. An ambiguous grammar has a sentence with two leftmost derivations. At the first step where they differ, the same leftmost nonterminal A faces the same next token a and uses two different productions; both lead to the sentence, so both belong in M[A, a]. That is a conflict.

</details>

<!-- q: idea=recursive-descent type=explain -->
**Q34** (5 marks, ★★, §3.6) Compare backtracking recursive descent with predictive parsing. Illustrate backtracking with S → c A d, A → a b | a on `cad`. Write the procedure for T' in the E' grammar.

<details>
<summary>Answer</summary>

*Backtracking.* Try alternatives in order; on failure, move the input back and try the next. On `cad`: try S → c A d, match c; try A → a b, match a, `b` ≠ `d`, fail; move the input back to after c; try A → a, match a; match d; accept. One backtrack.

*Comparison.*

| | Backtracking | Predictive |
|---|---|---|
| Choice of production | try each alternative in turn | one table look-up on the lookahead |
| Input pointer | must be saved and restored | only moves forward |
| Time | exponential in the worst case | proportional to the input |
| Left recursion | still loops | must be removed first |
| Grammar | any non-left-recursive grammar | must be LL(1): left factored, condition 3 |

Left factoring A into A → a A', A' → b | ε makes the example predictive: M[A', d] = A' → ε, since FOLLOW(A') = { d }.

*Procedure for T'* (productions T' → \* F T' | ε, FOLLOW(T') = { +, ), $ }):

```c
void Tprime(void) {
    if (lookahead == '*') { match('*'); F(); Tprime(); }        /* T' -> * F T' */
    else if (lookahead == '+' || lookahead == ')' || lookahead == '$')
        ;                                                        /* T' -> eps    */
    else error("unexpected token after a term");
}
```

The ε-branch tests FOLLOW(T'), exactly row T' of the table; anything else is an empty cell.

</details>

### Semester: long answers

<!-- q: idea=precedence-grammar type=apply unseen="four-operator expression grammar" -->
**Q35** (10 marks, ★★, §3.1, §3.2) Define an ambiguous grammar. Show that E → E + E | E − E | E \* E | E / E | ( E ) | id is ambiguous. Construct an equivalent unambiguous grammar in which \* and / bind tighter than + and −, and all four are left associative. Explain why it is unambiguous, and give the parse tree of `id − id * id + id`.

<details>
<summary>Answer</summary>

**Skeleton.** Definition → two trees for one sentence (and their values) → the layered grammar → why it is unambiguous: precedence by layering, associativity by the side of the recursion → the tree and its leftmost derivation → the cost.

**Model answer.**

1. *Definition.* A grammar is ambiguous if some sentence has two (or more) parse trees; equivalently, two leftmost derivations, or two rightmost derivations.
2. *Ambiguous.* `id − id − id` has two trees, (id − id) − id and id − (id − id): with the values 9, 5, 2 they give 2 and 6. `id + id * id` has two as well (Figures 3.2a and 3.2b). In this grammar, `id − id * id + id` even has 5 trees (3 operators, Catalan C₃).
3. *Unambiguous grammar.*

```text
E → E + T | E − T | T
T → T * F | T / F | F
F → ( E ) | id
```

   A program compared it with the ambiguous grammar on every string up to 7 tokens: same language.
4. *Why it is unambiguous.* One nonterminal per precedence level: + and − share E's level, \* and / share T's level. A T can contain a + or − only inside brackets (F → ( E )), so every unbracketed \* or / ends up below every + and − (Figure 3.2c). Within a level, the recursion is on the left (E → E + T), and the right operand of each operator is a T, which cannot contain an unbracketed operator of that level; so the last operator of a level is always the top one, and the operators group from the left (Figure 3.2d).
5. *Tree of `id − id * id + id`* (the only one): ((id − (id \* id)) + id). The + is the root; its left E is E − T, whose T is T \* F. Leftmost derivation, 11 steps: E ⇒ E + T ⇒ E − T + T ⇒ T − T + T ⇒ F − T + T ⇒ id − T + T ⇒ id − T \* F + T ⇒ id − F \* F + T ⇒ id − id \* F + T ⇒ id − id \* id + T ⇒ id − id \* id + F ⇒ id − id \* id + id.
6. *Cost.* Every operand now takes the chain E ⇒ T ⇒ F ⇒ id, and there is no general algorithm for removing ambiguity: deciding ambiguity is undecidable, and some languages are inherently ambiguous. The layering recipe works for expressions.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/upd/u1.py L1: ambiguous grammar id-id*id+id 5 trees, id-id-id 2, id+id*id 2; layered grammar 1 tree, LM 11 steps as shown; equal languages up to 7 tokens" h=fa7060ca -->

</details>

<!-- q: idea=ll1-table type=build unseen="S -> ( L ) | a list grammar" -->
**Q36** (10 marks, ★★★, §3.3 to §3.6) For S → ( L ) | a, L → L , S | S: eliminate left recursion, compute FIRST and FOLLOW, construct the LL(1) parsing table, and show the moves of the predictive parser on `( a , ( a , a ) )`. You are done when every checklist line is yes.

<!-- checklist: id=list-pairs-ll1 -->
- [ ] L's left recursion is removed with a new nonterminal and an ε-alternative.
- [ ] `$` is in FOLLOW(S), and FOLLOW(L') equals FOLLOW(L).
- [ ] Every ε-production sits under a FOLLOW token, never under FIRST.
- [ ] No table cell holds two productions.
- [ ] The trace ends with `$` on the stack and `$` as the input.
- [ ] The number of matches equals the number of tokens (9).

<details>
<summary>Answer</summary>

**Skeleton.** Remove left recursion → number the productions → FIRST → FOLLOW (with `$`) → table → verdict → the parser model in two lines → trace → count the matches.

**Model answer.**

*Left recursion.* L → L , S | S has α = `, S` and β = S:

```text
1  S  → ( L )        4  L' → , S L'
2  S  → a            5  L' → ε
3  L  → S L'
```

The new grammar generates the same strings as the old one (compared up to length 9).

*FIRST.* S: { (, a }. L: FIRST(S) = { (, a }. L': { `,`, ε }.

*FOLLOW.* `$` ∈ FOLLOW(S). From S → ( L ): `)` ∈ FOLLOW(L). From L → S L': FIRST(L') − ε = { `,` } goes into FOLLOW(S), and L' can vanish, so FOLLOW(L) = { ) } too; L' is last, so FOLLOW(L') = FOLLOW(L) = { ) }. From L' → , S L': again `,` and FOLLOW(L') into FOLLOW(S). Result: FOLLOW(S) = { $, `,`, ) }, FOLLOW(L) = FOLLOW(L') = { ) }.

*Table.*

| | ( | ) | a | , | $ |
|---|---|---|---|---|---|
| S | S → ( L ) | | S → a | | |
| L | L → S L' | | L → S L' | | |
| L' | | L' → ε | | L' → , S L' | |

Six non-empty cells, none with two productions: the grammar is **LL(1)**.

*Model.* Stack starts `$ S`; on a nonterminal X with token a, pop X and push the body of M[X, a] reversed; on a terminal, match; accept on `$`/`$`.

*Trace* (top of the stack on the right):

| Stack | Input | Action |
|---|---|---|
| $ S | (a,(a,a))$ | S → ( L ) |
| $ ) L ( | (a,(a,a))$ | match ( |
| $ ) L | a,(a,a))$ | L → S L' |
| $ ) L' S | a,(a,a))$ | S → a |
| $ ) L' a | a,(a,a))$ | match a |
| $ ) L' | ,(a,a))$ | L' → , S L' |
| $ ) L' S , | ,(a,a))$ | match , |
| $ ) L' S | (a,a))$ | S → ( L ) |
| $ ) L' ) L ( | (a,a))$ | match ( |
| $ ) L' ) L | a,a))$ | L → S L' |
| $ ) L' ) L' S | a,a))$ | S → a |
| $ ) L' ) L' a | a,a))$ | match a |
| $ ) L' ) L' | ,a))$ | L' → , S L' |
| $ ) L' ) L' S , | ,a))$ | match , |
| $ ) L' ) L' S | a))$ | S → a |
| $ ) L' ) L' a | a))$ | match a |
| $ ) L' ) L' | ))$ | L' → ε |
| $ ) L' ) | ))$ | match ) |
| $ ) L' | )$ | L' → ε |
| $ ) | )$ | match ) |
| $ | $ | accept |

21 rows: 11 expansions, 9 matches (one per token), and accept. Each L' vanishes on `)`, because `)` is FOLLOW(L'). The mark-winning step is that FOLLOW set: FOLLOW(L') = FOLLOW(L) = { ) } is what puts L' → ε under `)`, where every list, inner or outer, ends.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank.py L2: FIRST/FOLLOW as shown, 6 cells, no conflicts, equal languages up to 9; trace 21 rows, 11 expansions, 9 matches" h=bbbb6cd5 -->

</details>

<!-- q: idea=ll-error-recovery type=apply unseen="id + * id with synch entries" -->
**Q37** (10 marks, ★★, §3.6) Explain the model of a non-recursive predictive parser and its algorithm. How does it detect and recover from errors in panic mode? Construct the synchronizing entries for the LL(1) table of E → T E', E' → + T E' | ε, T → F T', T' → \* F T' | ε, F → ( E ) | id, and show the moves on `id + * id`.

<details>
<summary>Answer</summary>

**Skeleton.** The four parts (Figure 3.6b) → the algorithm → where errors are detected → panic mode and the synch-set rules → the synch table → the trace → a word on phrase level.

**Model answer.**

*Model.* An input buffer (tokens, then `$`); a stack of grammar symbols, starting as `$ E`; the parsing table M; an output list of productions; and a driver program that looks only at the top of the stack X and the next token a.

*Algorithm.* While X ≠ `$`: if X = a, pop and advance (match); else if X is a terminal, error; else if M[X, a] is empty, error; else output X → Y₁…Yₖ, pop X and push Yₖ…Y₁, so that Y₁ is on top. When X = `$`, accept if a = `$`. The output is the leftmost derivation.

*Detection.* Only two places: a terminal on top that does not match a, or an empty M[X, a]. At that moment nothing invalid has been consumed.

*Panic mode.* Skip input until a token of a synchronizing set appears. Synch set of A (Dragon Book 4.4.5): (1) FOLLOW(A); (2) tokens that begin larger constructs, such as statement keywords; (3) FIRST(A), to resume A instead of popping it; (4) if A ⇒ ε, use that production as a default; (5) an unmatched terminal on top is popped, as if inserted. In the table: a blank cell skips the token, a synch cell pops the nonterminal.

*Synch table.* Mark synch in each blank M[A, b] with b ∈ FOLLOW(A):

| | id | + | * | ( | ) | $ |
|---|---|---|---|---|---|---|
| E | E → T E' | | | E → T E' | synch | synch |
| E' | | E' → + T E' | | | E' → ε | E' → ε |
| T | T → F T' | synch | | T → F T' | synch | synch |
| T' | | T' → ε | T' → * F T' | | T' → ε | T' → ε |
| F | F → id | synch | synch | F → ( E ) | synch | synch |

Nine synch cells; E' and T' have none, because their FOLLOW cells already hold their ε-productions.

*Moves on `id + * id`:*

| Stack | Input | Action |
|---|---|---|
| $ E | id + * id $ | E → T E' |
| $ E' T | id + * id $ | T → F T' |
| $ E' T' F | id + * id $ | F → id |
| $ E' T' id | id + * id $ | match id |
| $ E' T' | + * id $ | T' → ε |
| $ E' | + * id $ | E' → + T E' |
| $ E' T + | + * id $ | match + |
| $ E' T | * id $ | **error**, M[T, \*] blank: skip \* |
| $ E' T | id $ | T → F T' |
| $ E' T' F | id $ | F → id |
| $ E' T' id | id $ | match id |
| $ E' T' | $ | T' → ε |
| $ E' | $ | E' → ε |
| $ | $ | end (1 error reported) |

M[T, \*] is blank, not synch, because `*` can neither start nor follow a T; so the `*` is skipped and T is kept, and the next `id` becomes its operand. One message, and the parse finishes.

*Phrase level.* Fill blank cells with pointers to error routines that insert, delete or replace a token and print a specific message; each routine must consume input or pop the stack, or the parser can loop.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py synch_trace on id + * id: synch cells as tabled, 14 rows, one error: skip * at M[T,*]" h=eeb303bf -->

</details>

<!-- q: idea=general-left-recursion type=apply unseen="three-nonterminal cycle A B C" -->
**Q38** (10 marks, ★★★, §3.3, §3.5) Why must left recursion be removed before top-down parsing? Give the algorithm that eliminates all left recursion, with its preconditions. Apply it to A → B x | y, B → C z | w, C → A v | u, with the order A, B, C. Is the result LL(1)?

<details>
<summary>Answer</summary>

**Skeleton.** The loop (and the definition A ⇒⁺ Aα) → the algorithm, its invariant and its preconditions → the rounds → the result → FIRST and FOLLOW → the conflicts → the lesson.

**Model answer.**

*Why.* A top-down parser expanding A by a body that starts with A calls A again without consuming a token: an infinite recursion. The grammar here is left recursive although no production shows it: A ⇒ B x ⇒ C z x ⇒ A v z x.

*Algorithm* (Dragon Book Algorithm 4.19). Order the nonterminals A₁ … Aₙ. For i = 1 to n: for j = 1 to i − 1, replace every Aᵢ → Aⱼγ by Aᵢ → δγ for each production Aⱼ → δ; then remove the immediate left recursion of Aᵢ. Invariant: after round i, every production Aₖ → Aₗγ with k ≤ i has l > k, so no chain of first symbols can return to where it started. *Preconditions:* no cycles (A ⇒⁺ A) and no ε-productions; this grammar has neither.

*Rounds.*

1. Round A: A's bodies start with B (later) or y. No change.
2. Round B: B's bodies start with C (later) or w. No change.
3. Round C, j = A: substitute A's bodies into C → A v: C → B x v | y v | u.
4. Round C, j = B: substitute B's bodies into C → B x v: C → C z x v | w x v | y v | u.
5. Round C, immediate recursion: α = `z x v`; β = `w x v`, `y v`, `u`:

```text
A  → B x | y
B  → C z | w
C  → w x v C' | y v C' | u C'
C' → z x v C' | ε
```

The language is unchanged (a program compared both up to length 10: y, w x, u z x, y v z x, w x v z x, …).

*LL(1)?* FIRST(A) = FIRST(B) = FIRST(C) = { u, w, y }; FIRST(C') = { z, ε }. FOLLOW(A) = { $ }, FOLLOW(B) = { x }, FOLLOW(C) = FOLLOW(C') = { z }. **Not LL(1)**, with three conflicts:

- M[A, y]: A → B x (B → C z, C → y v C') and A → y.
- M[B, w]: B → C z (C → w x v C') and B → w.
- M[C', z]: C' → z x v C' and C' → ε, because FOLLOW(C') = { z }.

*Lesson.* Removing left recursion is necessary for LL(1), not sufficient: the conditions of §3.5 still have to be checked on the result.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch03/bank2.py remove_lr on A -> Bx|y, B -> Cz|w, C -> Av|u, order A, B, C: result as shown, equal languages up to 10; conflicts M[A,y], M[B,w], M[C',z]" h=a6d03eab -->

</details>

