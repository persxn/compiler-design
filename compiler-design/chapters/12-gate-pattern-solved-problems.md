# Chapter 12: GATE-pattern solved problems

<!-- contents -->
- [12.1 Solved: lexical analysis](#121-solved-lexical-analysis)
- [12.2 Solved: grammars, FIRST, FOLLOW and LL(1)](#122-solved-grammars-first-follow-and-ll1)
- [12.3 Solved: the LR family](#123-solved-the-lr-family)
- [12.4 Solved: syntax-directed translation](#124-solved-syntax-directed-translation)
- [12.5 Solved: intermediate code and basic blocks](#125-solved-intermediate-code-and-basic-blocks)
- [12.6 Solved: run time and parameter passing](#126-solved-run-time-and-parameter-passing)
- [12.7 Solved: optimization and data flow](#127-solved-optimization-and-data-flow)
- [12.8 Practice: a timed GATE mock](#128-practice-a-timed-gate-mock)
<!-- /contents -->

## 12.1 Solved: lexical analysis

<!-- teaches: gate-lexing = GATE lexing pattern -->
Every problem in this chapter follows a pattern that has appeared in GATE CS papers again and again, rewritten here with fresh numbers. The problems are original; the *shapes* are the examiner's. This section's shape is the **GATE lexing pattern**: count the tokens in a piece of C, name the phase that catches an error, predict what a Lex specification does, or give the size of a DFA or NFA. Each section works problems first, every one with its method and its trap, then gives more under **Check yourself** to try before opening. Do them with a pen and a timer: a one-mark question in about a minute, a two-mark one in about three.

GATE uses three question types, and you will meet all three here. An **MCQ** has four options and exactly one is right; a wrong answer costs you a third of the marks (one-mark) or two-thirds (two-mark). An **MSQ** has four options and *one or more* are right; you get marks only for exactly the right set, and there is no negative marking. A **NAT** (numerical answer type) asks you to type a number; no options to eliminate, no negative marking. These are the rules of recent papers (GATE 2026 among them); check the information brochure for your year.
<!-- checked: how=source date=2026-11-29 ref="iitk.ac.in/gate/question-paper-pattern.php (official GATE 2026 pattern page): 1/3 and 2/3 for wrong 1- and 2-mark MCQ, no negative for MSQ or NAT, no partial marking in MSQ" h=722c2f66 -->

### How a lexing question is built

The examiner's favourite trick is to put something in the code that *looks* like several tokens but is one, or looks like one but is several. A string literal full of `%d` and commas is one token. A `/* ... */` comment vanishes, unless it is inside quotes, where it is just more string. `+++++` is not five pluses: the lexer is a word chopper that always cuts the longest word it can (maximal munch, §2.2), so it cuts `++`, `++`, `+`. The method never changes: delete comments and white space, chop left to right taking the longest token, **write the tokens in a list, then count the list**. Counting in your head is where the marks go.

The DFA questions are built the same way: the language is described in words, and the trap is in the counting. Name what each state *remembers* before you count states, and you will rarely be off by one.

### Problem 1 (1 mark, NAT)

How many tokens are in this C code?

```c
int main() { int x = 5; printf("%d", x++); return 0; }
```

**Solution.** One statement per line, then count:

```text
int | main | ( | ) | {                          5
int | x | = | 5 | ;                             5
printf | ( | "%d" | , | x | ++ | ) | ;          8
return | 0 | ;                                  3
}                                               1
```

**22 tokens.**

**Trap.** `"%d"` is one token (a string literal, quotes included), and `++` is one token. Counting `"`, `%d`, `"` separately gives 24; splitting `++` gives 23.

### Problem 2 (1 mark, NAT)

Tokens in `a = b /* c */ + c // d` followed on the next line by `;`?

**Solution.** Step 1, delete comments: `/* c */` goes, and `// d` goes up to the end of its line. What is left is `a = b + c` and, on the next line, `;`. List: `a | = | b | + | c | ;` → **6 tokens**.

**Trap.** The `//` comment ends at the end of the line, not at the end of the statement, so the `;` on the next line survives. Answering 5 means you let the comment eat it.

### Problem 3 (1 mark, MCQ)

Which phase reports the error in each? (i) `int 3d;` (ii) `x = ;` (iii) `float f; f();` (iv) `char c = '@';`

**Solution.** Ask of each: is a single word badly formed (lexical), are good words in a bad order (syntax), or is a good sentence meaningless (semantic)?

- (i) **lexical**, in exam convention: `3d` is a malformed identifier.
- (ii) **syntax**: every token is fine, but `=` followed by `;` breaks the grammar.
- (iii) **semantic**: `f()` is a perfectly shaped call, but f is a float, not a function.
- (iv) **no error**: `'@'` is a valid character constant.

**Trap.** `@` is illegal in C only *outside* quotes. Inside a character or string literal it is just a character.

### Problem 4 (2 marks, NAT)

How many states does the minimal DFA have for strings over {a, b} whose **third symbol from the end is b**?

**Solution.** The DFA cannot know where the end is, so it must remember the last three symbols read: every one of them might turn out to be "third from the end". Three symbols, two choices each: 2³ = **8** states. All 8 are reachable, and any two differ in some position, so a suitable suffix tells them apart: all distinguishable.

The regular expression is `(a|b)*b(a|b)(a|b)`. Its subset construction gives 9 states: the start state and the state for "no b among the last three symbols" carry different NFA sets but behave identically, and minimization merges those two: 8.

**Trap.** "k-th from the end" needs 2ᵏ states; "k-th from the start" needs only about k + 2 (count up to k, then a dead state or an accepting sink). Students mix the two up.

<!-- checked: how=run date=2026-11-29 ref="throwaway script tools/auto.py on (a|b)*b(a|b)(a|b): subset 9 states, minimal 8 (start merges with one other); scratch/ch12/check12.py: window DFA minimizes to 8, third-from-start to 5 = k + 2" h=be7ab4d3 -->

### Problem 5 (1 mark, MCQ)

A Lex specification lists, in order: `[a-z]+ { return ID; }`, `"if" { return IF; }`. What tokens does `if iffy` produce?

**Solution.** Lex's two rules, applied in this order: the **longest match** wins; on a tie, the **first-listed** rule wins (§2.7).

- `if`: both rules match 2 characters, a tie; the first-listed rule is `[a-z]+`: **ID**.
- `iffy`: `[a-z]+` matches 4 characters, `"if"` only 2; longest wins: **ID**.

Output: **ID ID**.

**Trap.** In this order the keyword rule can never fire: every keyword is also matched, at the same length, by the earlier identifier rule. That is why real Lex files list keywords first.

### Problem 6 (1 mark, NAT)

How many tokens?

```c
printf("/* not a comment */ %d\n", a/*b*/+c);
```

**Solution.** Step 1 deletes comments, but only real ones. The first `/*` is inside double quotes, so it is part of a string literal, not a comment. The second, `/*b*/`, is a real comment and vanishes.

```text
printf | ( | "/* not a comment */ %d\n" | , | a | + | c | ) | ;
```

**9 tokens.**

**Trap.** Deleting the "comment" inside the string first, then counting the leftover pieces. The lexer reads left to right: by the time it reaches the `/*`, it is already inside a string, where nothing is special except the closing quote and backslash escapes.

### Problem 7 (2 marks, MCQ)

For `x=a+++++b;`, how many tokens does a C lexer produce, and which phase then reports an error?
(A) 7, no error (B) 8, syntax analysis (C) 8, semantic analysis (D) 7, lexical analysis

**Solution.** Chop greedily: `x`, `=`, `a`, then at `+++++` the longest operator starting here is `++`, then `++` again, then a lone `+`, then `b`, `;`:

```text
x | = | a | ++ | ++ | + | b | ;
```

8 tokens. The token stream reads `(a++)++ + b`. The grammar happily allows a postfix `++` after any postfix expression, so the parser is satisfied. But `a++` is a value, not a variable, and you cannot increment a value: that is a check on meaning, so **semantic analysis** complains. Answer **(C)**.

**Trap.** A human reads `a++ + ++b` and gets 7 tokens. The lexer is greedy, not clever: it never looks back to choose a split that would make the program valid.

### Problem 8 (2 marks, NAT)

For `a(a|b)*b` over {a, b}: how many states does the Thompson NFA have (in the book's construction, where concatenation merges the end of one piece with the start of the next, §2.4)? And how many states does the minimal complete DFA have?

**Solution.** Count the bricks:

- `a` alone: 2 states.
- `(a|b)`: two 2-state bricks plus a new start and accept: 6. The star adds a new start and accept: 8.
- Concatenating `a` with the starred part merges one state: 2 + 8 − 1 = 9. Concatenating `b` adds a 2-state brick, again minus one: **10 NFA states**.

For the DFA, name what each state remembers:

| State | Remembers | on a | on b |
|---|---|---|---|
| → S | nothing read yet | A | D |
| A | started with a, last symbol was a | A | B |
| * B | started with a, last symbol was b | A | B |
| D | started with b: hopeless | D | D |

**4 states**, one of them the dead state D.

**Trap.** Leaving the dead state out gives 3. Read the question: "minimal DFA" in most GATE answers means the complete DFA (every state has a move on every symbol), so the dead state counts. If the options contain both 3 and 4, the word "complete" or the expected convention decides; when nothing is said, count it.

### Problem 9 (2 marks, NAT)

Minimal DFA states for binary strings (read most significant bit first) whose value is divisible by 3? And for divisible by 4 (take the empty string as value 0)?

**Solution.** Keep the remainder so far. Reading bit b after a number with remainder r gives the number 2·r + b, so the new remainder is (2r + b) mod 3:

| Remainder | on 0 | on 1 |
|---|---|---|
| → * 0 | 0 | 1 |
| 1 | 2 | 0 |
| 2 | 1 | 2 |

Three remainders, all distinguishable (only 0 accepts; from 1, reading `1` accepts, from 2 it does not): **3 states**.

For 4, the same recipe gives four remainders, 0 to 3. Now try to tell 1 and 3 apart. On 0: 2·1 = 2 and 2·3 = 6 ≡ 2. On 1: 3 and 7 ≡ 3. They go to the same places on every bit and neither accepts, so they merge. Minimal: **3 states**. It makes sense: divisibility by 4 depends only on the last two bits, so the DFA needs to know "ends in 00", "ends in 0 but not 00", "ends in 1".

**Trap.** "Divisible by n needs n states" is true for 3 (and every odd n) but not for powers of two, which only look at the last few bits.

### Problem 10 (2 marks, MSQ)

Which of these does the **lexical analyzer** of a C compiler report? (A) `x = 5 @ 3;` (B) `char *s = "abc;` with the closing quote missing (C) `fi (x > 0) y = 1;` (D) `a = b +* c;`

**Solution.** The lexer sees one word at a time.

- (A) `@` cannot start any C token: lexical. Yes.
- (B) the string never ends before the end of the line: the lexer cannot finish the token. Yes.
- (C) `fi` is a perfectly good identifier; the parser (or the checker of declarations) complains. No.
- (D) `+` and `*` are each fine tokens. The parser is happy too: `+* c` reads as `b + (*c)`, a unary `*`. If c is not a pointer, it is the type checker that complains (GCC: "invalid type argument of unary '*'"). No.

Answer **(A) and (B)**.

**Trap.** (C) is the classic: it is wrong *to you* because you know `if`, but the lexer has no idea what you meant.

### Problem 11 (1 mark, NAT)

Minimal DFA states for strings over {a, b} whose length is divisible by 2 **or** by 3?

**Solution.** Whether a length is divisible by 2 or 3 depends on the length mod 6, so start with 6 states, lengths 0 to 5 mod 6. Accepting: 0, 2, 3, 4. Could any two merge? Take 2 and 4, both accepting: one more symbol takes 2 to 3 (accept) and 4 to 5 (reject), so they differ. Take 0 and 3: after one symbol, 1 (reject) and 4 (accept): differ. Checking the rest the same way, no pair merges: **6 states**.

**Trap.** Answering 5 (2 + 3, as if two separate counters could share a start) or 4 (the accepting ones). "Or" and "and" both need the product construction, here the cycle of 6.

### Where these marks are lost

Almost every wrong answer in this section comes from the same three habits: counting in your head instead of from a written list; forgetting that a string or character literal swallows everything inside it, including things that look like comments; and dropping or adding the dead state in a DFA count. Make the list, put brackets around each literal before you count, and name every DFA state's memory.

**Check yourself**

<!-- q: idea=gate-lexing type=apply -->
1. Tokens in `for(i=0;i<=n-1;++i) s+=a[i]*b[i];`?

<details>
<summary>Answer</summary>

`for ( i = 0 ; i <= n - 1 ; ++ i ) s += a [ i ] * b [ i ] ;`: **27**. Watch `<=`, `++`, `+=` as single tokens.

</details>

<!-- q: idea=gate-lexing type=apply -->
2. Tokens in `x = y+++z--;`?

<details>
<summary>Answer</summary>

`x = y ++ + z -- ;`: **8**. Greedy chopping takes `++` before the lone `+`.

</details>

<!-- q: idea=gate-lexing type=apply -->
3. Tokens in `char *p = "a\"b"; p++;` (the string contains an escaped quote)?

<details>
<summary>Answer</summary>

`char * p = "a\"b" ; p ++ ;`: **9**. The escaped quote does not end the string, so `"a\"b"` is one token.

</details>

<!-- q: idea=gate-lexing type=apply -->
4. Minimal DFA states for `(a|b)*a` (strings ending in a)? States in its Thompson NFA?

<details>
<summary>Answer</summary>

Minimal DFA: **2** (last symbol was a / was not). Thompson NFA: `a|b` = 6, star = 8, then `a` glued on = 9 states.

</details>

<!-- q: idea=gate-lexing type=apply -->
5. Tokens in `struct node *p = &list[2]; p->val <<= 1;`?

<details>
<summary>Answer</summary>

`struct | node | * | p | = | & | list | [ | 2 | ] | ; | p | -> | val | <<= | 1 | ;`: **17**. `->` and `<<=` are one token each; `<<=` is a three-character operator, and maximal munch takes all three.

</details>

<!-- q: idea=gate-lexing type=apply -->
6. Minimal DFA states for strings over {a, b} with an even number of a's and an odd number of b's?

<details>
<summary>Answer</summary>

**4**: one state per pair (parity of a's, parity of b's). Only (even, odd) accepts. All four are distinguishable: from each, a different shortest suffix reaches acceptance (none, `a`, `b`, `ab`).

</details>

## 12.2 Solved: grammars, FIRST, FOLLOW and LL(1)

<!-- teaches: gate-ll = GATE LL pattern -->
The **GATE LL pattern**: compute one FIRST or FOLLOW set, fill one cell of the LL(1) table, decide whether a grammar is LL(1), remove left recursion, or count parse trees. All of it is mechanical with the rules of chapter 3. The marks are lost on two words: **can vanish**. A nonterminal that can derive ε lets FIRST and FOLLOW leak through it to whatever stands behind it, and every wrong option in these questions is built from a set where somebody forgot a leak.

### The method, once

Before any FOLLOW, write the FIRST sets and mark which nonterminals can vanish. Then for FOLLOW(X), find **every** place X appears on a right-hand side, and for each one walk right:

1. Look at the symbol after X. Add its FIRST (without ε).
2. If that symbol can vanish, step over it and repeat with the next symbol.
3. If you step off the end of the body, add FOLLOW of the head.

And put `$` in FOLLOW of the start symbol first, always. To decide LL(1) without drawing the whole table, use the LL(1) condition of §3.5: for every pair of alternatives A → α | β, FIRST(α) and FIRST(β) must not overlap, and if β can vanish, FIRST(α) must not overlap FOLLOW(A). A grammar fails it exactly when some table cell gets two productions, so "which cell conflicts?" and "is it LL(1)?" are the same question.

### Problem 1 (2 marks, NAT-style sets)

```text
S → A C B | C b B | B a
A → d a | B C
B → g | ε
C → h | ε
```

Find FOLLOW(A), FOLLOW(B), FOLLOW(C).

**Solution.** FIRST first. FIRST(B) = {g, ε}, FIRST(C) = {h, ε}, FIRST(A) = {d} ∪ FIRST(B C) = {d, g, h, ε}: A can vanish, because B and C both can.

- FOLLOW(S) = {$}.
- A appears once, in `S → A C B`. After it comes C: add h. C can vanish, so step to B: add g. B can vanish too, so we fall off the end: add FOLLOW(S) = {$}. **FOLLOW(A) = {h, g, $}**.
- B appears in four places. `S → A C B`: last, so FOLLOW(S) = {$}. `S → C b B`: last again, {$}. `S → B a`: a follows. `A → B C`: C follows (h), and C can vanish, so FOLLOW(A) = {h, g, $} too. **FOLLOW(B) = {a, g, h, $}**.
- C appears in three places. `S → A C B`: FIRST(B) = {g}, B can vanish, so FOLLOW(S). `S → C b B`: b. `A → B C`: last, FOLLOW(A). **FOLLOW(C) = {b, g, h, $}**.

**Trap.** Stop the walk too early and the sets shrink: forgetting that C can vanish in `S → A C B` gives FOLLOW(A) = {h} only, and an option with exactly that set will be waiting for you.

<!-- checked: how=run date=2026-11-29 ref="throwaway script tools/grammar.py: FOLLOW(A) = {g, h, $}, FOLLOW(B) = {a, g, h, $}, FOLLOW(C) = {b, g, h, $}" h=5cd007fb -->

### Problem 2 (1 mark, MCQ)

For `S → a S b S | b S a S | ε`, which LL(1) table entries hold more than one production?

**Solution.** FIRST(aSbS) = {a}, FIRST(bSaS) = {b}. FOLLOW(S): S is followed by b in the first body, by a in the second, and ends both bodies (adding FOLLOW(S) to itself, nothing new), plus $: FOLLOW(S) = {a, b, $}. The ε-alternative goes under every symbol of FOLLOW(S). So **M[S, a] = {S → aSbS, S → ε}** and **M[S, b] = {S → bSaS, S → ε}**; M[S, $] = {S → ε} alone. Not LL(1).

**Trap.** Reporting only one conflicting cell. The ε-production lands under all three FOLLOW symbols, and two of them collide.

### Problem 3 (1 mark, MCQ)

Is `S → A a | b`, `A → c | ε` LL(1)?

**Solution.** For S: FIRST(A a) = {c, a} (A can vanish, so a leaks in), FIRST(b) = {b}: disjoint. For A: FIRST(c) = {c}; the ε-alternative goes under FOLLOW(A) = {a}; {c} ∩ {a} = ∅. **Yes, LL(1).**

**Trap.** Writing FIRST(A a) = {c} and forgetting the leak. Here it does not change the verdict, but in the next grammar it would.

### Problem 4 (1 mark)

Remove left recursion: `E → E + E | E * E | a`.

**Solution.** The rule `A → A α₁ | A α₂ | β` becomes `A → β A'`, `A' → α₁ A' | α₂ A' | ε`. Here α₁ = `+ E`, α₂ = `* E`, β = `a`: `E → a E'`, `E' → + E E' | * E E' | ε`.

**Trap.** Believing the result is now LL(1). The grammar is still ambiguous, and no ambiguous grammar is LL(1): FIRST(+EE') = {+} and FOLLOW(E') contains + as well, so M[E', +] gets two entries. Removing left recursion does not fix ambiguity.

### Problem 5 (1 mark, NAT)

How many parse trees does `id * id * id * id` have with `E → E * E | id`?

**Solution.** A parse tree is a full bracketing of the operands. With n operators the count is the Catalan number Cₙ = (2n)! / ((n + 1)! n!). Three operators: C₃ = 720 / (24 × 6) = **5**.

**Trap.** Answering 3! = 6 (orders of applying the operators). Two orders can give the same tree, which is why the Catalan number is smaller.

### Problem 6 (2 marks, MSQ)

Which of these grammars are LL(1)?

```text
(A)  S → A b | c          A → S d | ε
(B)  S → A B C d          A → a | ε    B → b | ε    C → c | ε
(C)  S → a A | a B        A → c        B → d
(D)  S → a S | ε
```

**Solution.**

- (A) S → A b → S d b: **indirect left recursion**. In the table it shows as M[S, c]: `S → c` goes there, and so does `S → A b`, because FIRST(A b) contains FIRST(S) ∋ c. Also M[A, b]: `A → ε` goes under FOLLOW(A) = {b}, and `A → S d` too, since FIRST(S d) ∋ b. Not LL(1).
- (B) Each of A, B, C has one real alternative and ε. FOLLOW(A) = {b, c, d}, and FIRST(a) = {a} does not meet it; FOLLOW(B) = {c, d} against {b}; FOLLOW(C) = {d} against {c}. **LL(1).**
- (C) Both alternatives of S start with a: M[S, a] has two entries. It needs left factoring. Not LL(1).
- (D) FIRST(a S) = {a}, FOLLOW(S) = {$}: disjoint. **LL(1).**

Answer **(B) and (D)**.

**Trap.** (A) has no production of the form S → S..., so a quick glance calls it free of left recursion. Always follow the chain one step: S → A..., A → S... is a loop.

### Problem 7 (2 marks)

For grammar (B) of Problem 6, give FIRST(S) and FOLLOW(A), FOLLOW(B), FOLLOW(C).

**Solution.** FIRST(S): walk A B C d. A gives a and can vanish; B gives b and can vanish; C gives c and can vanish; then d, which cannot. **FIRST(S) = {a, b, c, d}**, and no ε, because d always appears.

FOLLOW(A): after A in `A B C d`: b, then (B vanishes) c, then (C vanishes) d, and d stops the walk. **{b, c, d}**. FOLLOW(B) = **{c, d}**. FOLLOW(C) = **{d}**. No `$` in any of them: none of A, B, C can be last.

**Trap.** Adding `$` to FOLLOW(C) out of habit. `$` enters only when you fall off the end of a body whose head has `$`, and here d always stands in the way.

### Problem 8 (1 mark, NAT)

In the LL(1) table of the expression grammar after left-recursion removal (E → TE', E' → +TE' | ε, T → FT', T' → *FT' | ε, F → (E) | id), how many cells are non-empty, and how many of them hold an ε-production?

**Solution.** Count production by production, as in §3.5. E → TE': FIRST = {(, id}: 2 cells. E' → +TE': 1. E' → ε: FOLLOW(E') = {), $}: 2. T → FT': 2. T' → *FT': 1. T' → ε: FOLLOW(T') = {+, ), $}: 3. F → (E): 1. F → id: 1. Total 2 + 1 + 2 + 2 + 1 + 3 + 1 + 1 = **13 non-empty cells**, of which **5** hold an ε-production (2 for E', 3 for T').

**Trap.** Forgetting that an ε-production occupies one cell per FOLLOW symbol, not one cell in total.

### Problem 9 (2 marks, NAT)

The predictive parser for the same grammar parses `( id + id ) * id`. How many times does it expand the top of the stack by an ε-production?

**Solution.** Run the loop of §3.6, but only far enough to see each ε-expansion. An ε-expansion happens whenever E' or T' is on top and the next token is in its FOLLOW instead of starting it:

| Moment | Top | Next token | Production |
|---|---|---|---|
| after matching the first id | T' | + | T' → ε |
| after matching the second id | T' | ) | T' → ε |
| straight after that | E' | ) | E' → ε |
| after matching the last id | T' | $ | T' → ε |
| straight after that | E' | $ | E' → ε |

**5 ε-expansions.** The full trace has 24 rows: 16 expansions (one per interior node of the parse tree), 7 matches (one per token) and the accept.

**Trap.** Missing the pair inside the brackets: when `)` arrives, *both* the inner T' and the inner E' must vanish before `)` can be matched.

### Problem 10 (1 mark)

Left factor `S → i E t S | i E t S e S | a`, `E → b`.

**Solution.** The longest common prefix of the first two alternatives is `i E t S`. Pull it out and give the rest a new nonterminal: `S → i E t S S' | a`, `S' → e S | ε`, `E → b`.

**Trap.** Factoring out only `i` (gives a new nonterminal that still has two alternatives starting with E). Take the *longest* common prefix. And the factored grammar is still not LL(1): M[S', e] holds both `S' → e S` and `S' → ε`, which is the dangling else (§3.5).

### Problem 11 (2 marks)

Remove all left recursion, direct and indirect, from `S → A a | b`, `A → A c | S d | ε`, ordering the nonterminals S, A. Is the result LL(1)?

**Solution.** Dragon Book Algorithm 4.19, the one the exam expects:

1. S (first in order) has no direct left recursion. Leave it.
2. A: replace every `A → S γ` by substituting S's bodies: `A → S d` becomes `A → A a d | b d`. Now A's productions are `A → A c | A a d | b d | ε`.
3. Remove A's direct left recursion with α₁ = `c`, α₂ = `a d`, β₁ = `b d`, β₂ = ε:

```text
S  → A a | b
A  → b d A' | A'
A' → c A' | a d A' | ε
```

(The algorithm assumes no ε-productions; here `A → ε` happens to be harmless.)

Not LL(1): FIRST(A a) contains b (through A → b d A'), so M[S, b] holds both `S → A a` and `S → b`; and FOLLOW(A') = {a}, so M[A', a] holds both `A' → a d A'` and `A' → ε`.

**Trap.** Substituting into S instead of A, or substituting before checking the order. And, once more: no left recursion does not mean LL(1).

**Check yourself**

<!-- q: idea=gate-ll type=apply -->
1. In the E/T/F LL(1) grammar (E → TE', E' → +TE' | ε, ...), what is in M[E', )] and M[T', *]?

<details>
<summary>Answer</summary>

M[E', )] = **E' → ε** (`)` ∈ FOLLOW(E')). M[T', *] = **T' → * F T'**.

</details>

<!-- q: idea=gate-ll type=decide -->
2. `S → i E t S S' | a`, `S' → e S | ε`, `E → b`. Which cell conflicts?

<details>
<summary>Answer</summary>

**M[S', e]**: `S' → e S` (FIRST) and `S' → ε` (e ∈ FOLLOW(S')). The dangling else.

</details>

<!-- q: idea=gate-ll type=apply -->
3. `S → A B`, `A → a | ε`, `B → b | ε`. FIRST(S) and FOLLOW(A)?

<details>
<summary>Answer</summary>

FIRST(S) = **{a, b, ε}**; FOLLOW(A) = FIRST(B) − ε ∪ FOLLOW(S) = **{b, $}**.

</details>

<!-- q: idea=gate-ll type=decide -->
4. True or false: "If a grammar has no left recursion and is left factored, it is LL(1)."

<details>
<summary>Answer</summary>

**False.** Ambiguity, or a FIRST/FOLLOW clash on an ε-alternative, can still break it (dangling else is factored and not LL(1)).

</details>

<!-- q: idea=gate-ll type=decide wrong="a nullable nonterminal never causes a conflict" -->
5. Is `S → A B`, `A → a A | ε`, `B → a` LL(1)? If not, name the cell.

<details>
<summary>Answer</summary>

**Not LL(1).** FOLLOW(A) = FIRST(B) = {a}, so `A → ε` goes under a; `A → a A` also goes under a. **M[A, a]** has two entries. In words: on seeing an a, the parser cannot tell whether it belongs to A or is the single a of B.

</details>

<!-- q: idea=gate-ll type=apply -->
6. `S → A a A b | B b B a`, `A → ε`, `B → ε`. FOLLOW(A), FOLLOW(B), and is it LL(1)?

<details>
<summary>Answer</summary>

FOLLOW(A) = **{a, b}** (a after the first A, b after the second), FOLLOW(B) = **{a, b}**. FIRST(A a A b) = {a} and FIRST(B b B a) = {b} are disjoint, and A and B have one production each: **LL(1)**. Keep this grammar in mind: §12.3 shows it is not SLR(1).

</details>

## 12.3 Solved: the LR family

<!-- teaches: gate-lr = GATE LR pattern -->
The **GATE LR pattern**: count states or items, place a grammar on the parser hierarchy of §4.6, find a conflict and name its kind, trace a few moves of the parser, or say what YACC does with an ambiguous grammar. Almost none of these questions needs the full table. They need the right *piece* of the automaton, built carefully: the state where two items fight.

### The method, once

1. **Augment** (S' → S) and **number** the productions. Every slip in a state count starts with skipping this.
2. Build I0 = CLOSURE({S' → ·S}). Then GOTO on each symbol after a dot. A new state is new only if its *set of items* is new; most GOTOs land on old states.
3. To find conflicts, look only at states holding a **complete item** (dot at the end). A complete item next to a shift item, or next to another complete item, is a *potential* conflict. Then ask each parser in turn whether it is real: LR(0) says yes always; SLR checks FOLLOW of the head; LALR and CLR check the item's own lookaheads.
4. For the hierarchy: LR(0) ⊂ SLR(1) ⊂ LALR(1) ⊂ CLR(1), every LL(1) grammar is LR(1), no ambiguous grammar is in any of them, and LR(0), SLR and LALR automata always have the **same number of states**; CLR usually has more.

Think of the LR(0) automaton as the stack of plates with a state number under each plate. Every question in this section is about what one state number can see, and what it cannot.

### Problem 1 (2 marks, NAT)

How many states in the LR(0) automaton of `S → ( L ) | x`, `L → L , S | S`? Is it SLR(1)?

**Solution.** Augment with S' → S.

```text
I0: S' → ·S   S → ·( L )   S → ·x
I1: S' → S·
I2: S → (·L )  L → ·L , S  L → ·S  S → ·( L )  S → ·x
I3: S → x·
I4: L → S·
I5: S → ( L·)  L → L·, S
I6: S → ( L )·
I7: L → L ,·S  S → ·( L )  S → ·x
I8: L → L , S·
```

**9 states.** Every complete item is alone in its state, so there is nothing to fight over: the grammar is even **LR(0)**, and therefore SLR(1), LALR(1) and CLR(1).

**Trap.** Creating a tenth state for GOTO(I7, `(`). It is exactly I2's item set, so it *is* I2.

<!-- checked: how=run date=2026-11-29 ref="throwaway script tools/grammar.py: 9 LR(0) states, no LR(0), SLR, LALR or CLR conflicts" h=fad5490e -->

### Problem 2 (1 mark, NAT)

How many items are in I0 for the expression grammar `E → E + T | T`, `T → T * F | F`, `F → ( E ) | id`?

**Solution.** I0 = CLOSURE({E' → ·E}): E' → ·E, then E's two items, then (dot before T) T's two, then (dot before F) F's two: E' → ·E, E → ·E + T, E → ·T, T → ·T * F, T → ·F, F → ·( E ), F → ·id: **7 items**.

**Trap.** Stopping after E's items. CLOSURE repeats until nothing new appears: a dot before T pulls in T's items, which put a dot before F.

### Problem 3 (1 mark, MCQ)

The grammar `S → L = R | R`, `L → * R | id`, `R → L` is: (A) LL(1) (B) SLR(1) but not LALR(1) (C) LALR(1) but not SLR(1) (D) ambiguous.

**Solution.** After `L` from I0, the state holds `S → L· = R` (shift `=`) and `R → L·` (complete). SLR reduces `R → L` on FOLLOW(R), and `=` ∈ FOLLOW(R): `S → L = R` puts `=` after L, and `L → * R` makes everything that follows L follow R too. Shift/reduce conflict on `=`. In LALR, that item's lookahead is only `$`: at the very start of a sentence, an R that is the whole right side can only be followed by the end. No conflict. **(C).** It is not LL(1) either: both alternatives of S can start with `*` or `id`.

**Trap.** Choosing (B). No grammar is SLR(1) but not LALR(1): every SLR(1) grammar is LALR(1).

### Problem 4 (1 mark, NAT)

`S → C C`, `C → c C | d`. Number of states in CLR(1) and in LALR(1)?

**Solution.** The LR(1) collection is built in §4.4: 10 states. Three pairs share a core (the "inside the first C" and "inside the second C" copies of `C → c·C`, `C → d·` and `C → c C·`), and LALR merges each pair: 10 − 3 = 7, the LR(0) count. **10** and **7**.

**Trap.** Merging by *equal lookaheads*. LALR merges states with the same *core* (items without lookaheads), whatever their lookaheads.

### Problem 5 (2 marks, NAT)

YACC with `%left '-'` then `%right '^'` and the ambiguous `E → E - E | E ^ E | num`, actions computing subtraction and power. Value of `8 - 2 - 1` and `2 ^ 3 ^ 2`?

**Solution.** Later declarations bind tighter, so `^` beats `-` (§4.7). `-` is left associative: on `8 - 2` with another `-` coming, YACC reduces first: (8 − 2) − 1 = **5**. `^` is right associative: on `2 ^ 3` with another `^` coming, it shifts: 2 ^ (3 ^ 2) = 2⁹ = **512**. In `8 - 2 ^ 2` the `^` binds tighter: 8 − 4 = 4.

**Trap.** Computing (2³)² = 64 by reading left to right.

### Problem 6 (1 mark, MCQ)

In a right sentential form `E + T * id` of the expression grammar, what is the handle?

**Solution.** **`id`** (by F → id). The rightmost derivation produced `id` last: E ⇒ E + T ⇒ E + T * F ⇒ E + T * id. Undoing it, `id` must be reduced first. `T` is not a handle: reducing `E + T` to E now would leave `E * id`, which is not a right sentential form of this grammar.

**Trap.** Picking the leftmost reducible piece. A handle is defined by the rightmost derivation, not by where a body appears first.

### Problem 7 (1 mark, MCQ)

`S → A a A b | B b B a`, `A → ε`, `B → ε`. The grammar is (A) LL(1) and SLR(1) (B) LL(1) but not SLR(1) (C) SLR(1) but not LL(1) (D) neither.

**Solution.** LL(1): yes, worked in §12.2 (FIRST of the two bodies are {a} and {b}). SLR: look at I0.

```text
I0: S' → ·S    S → ·A a A b    S → ·B b B a    A → ·    B → ·
```

Two complete items, `A → ·` and `B → ·`, in one state. SLR reduces `A → ε` on FOLLOW(A) = {a, b} and `B → ε` on FOLLOW(B) = {a, b}: a **reduce/reduce conflict** on a and on b. Not SLR(1). Answer **(B)**.

In LR(1), the lookaheads are exact: `[A → ·, a]` (an A at the start is followed by a) and `[B → ·, b]`. No conflict, so the grammar is LALR(1) and CLR(1). This is the standard example that LL(1) is *not* contained in SLR(1).

**Trap.** "LL(1) ⊂ SLR(1)" sounds right because LR parsers are more powerful. They are, but only from LALR(1) up: every LL(1) grammar is LR(1), and most are LALR(1), yet SLR's FOLLOW sets are too blunt for this one.

### Problem 8 (2 marks, NAT)

For `S → a S b | a b`: how many states in the LR(0) automaton, and in the canonical LR(1) automaton?

**Solution.** LR(0):

```text
I0: S' → ·S   S → ·a S b   S → ·a b
I1: S' → S·
I2: S → a·S b   S → a·b   S → ·a S b   S → ·a b
I3: S → a S·b
I4: S → a b·
I5: S → a S b·
```

GOTO(I2, a) = I2. **6 states**, and the two complete items (I4, I5) are alone: an LR(0) grammar.

LR(1): the outermost `a ... b` is followed by `$`, every inner one by `b`. So I2, I3, I4, I5 each split into a `$` copy and a `b` copy, while I0 and I1 do not: 2 + 4 × 2 = **10 states**.

**Trap.** Assuming "no conflicts, so CLR has the same states as LR(0)". The state count of CLR depends on how many different lookaheads a core can carry, not on conflicts.

### Problem 9 (2 marks, NAT)

For the ambiguous `E → E + E | E * E | id`, how many states does the LR(0) automaton have, and how many cells of the SLR table hold a conflict?

**Solution.** Seven states: I0, I1 (after E), I2 (after id), I3 (after E +), I4 (after E *), I5 (after E + E) and I6 (after E * E). The fights are in I5 and I6:

```text
I5: E → E + E·    E → E·+ E    E → E·* E
I6: E → E * E·    E → E·+ E    E → E·* E
```

FOLLOW(E) = {+, *, $}. In I5, reduce by E → E + E goes under +, *, $, and shifts go under + and *: conflicts on **+** and **\***. The same in I6. **4 conflict cells**, all shift/reduce.

YACC's way out, with `%left '+'` then `%left '*'`: in I5 on `*`, shift (`*` binds tighter); in I5 on `+`, reduce (left associative); in I6 on both, reduce (`*` beats `+`, and `*` is left associative).

**Trap.** Counting 2 ("two states have conflicts"). The question asks for cells; each state has two.

### Problem 10 (2 marks, NAT)

The SLR parser for the expression grammar (table in §4.3) parses `id + id * id`. How many reduce moves does it make, and what is the largest number of states on the stack, counting state 0?

**Solution.** Every reduce builds one interior node of the parse tree, so count the nodes. Each `id` needs F → id and then T → F: but the third id stops at F, because it becomes the right operand of `T * F`. Walk it:

- first id: F → id, T → F, E → T (3 reduces);
- second id: F → id, T → F (2), then `*` is shifted, because in state 9 on `*` the table says s7;
- third id: F → id (1), then T → T * F (1), then E → E + T (1).

**8 reduces** (and 5 shifts, one per token). The stack is deepest just after the last `id` is shifted: states 0 1 6 9 7 5, **6 states**.

**Trap.** Reducing `E → E + T` as soon as `E + T` is on the stack. With `*` next, state 9 shifts; that single table entry is where precedence lives.

### Problem 11 (1 mark, NAT)

How many LR(1) items are in I0 of the canonical LR(1) collection for `S → C C`, `C → c C | d`, if an item with two lookaheads counts as two items?

**Solution.** From §4.4: `[S' → ·S, $]`, `[S → ·C C, $]`, then C's two productions with lookaheads FIRST(C $) = {c, d}: `[C → ·c C, c]`, `[C → ·c C, d]`, `[C → ·d, c]`, `[C → ·d, d]`. **6 items.**

**Trap.** Answering 4 (counting `c/d` as one item) when the question says how to count, or giving C's items lookahead `$` copied from the parent item. For comparison, I0 of the expression grammar has 7 cores but 17 LR(1) items once every lookahead is counted.

### Where these marks are lost

Three slips account for most wrong answers here: creating a "new" state that is really an old one (compare item sets, not the path you took to reach them); calling a state a conflict because it *looks* busy, without checking FOLLOW or the lookaheads; and believing the hierarchy is a straight line from LL(1) upward. It is a straight line only from LR(0) to CLR(1); LL(1) sits beside SLR(1), inside LR(1).

**Check yourself**

<!-- q: idea=gate-lr type=decide -->
1. `S → A`, `A → A b | b`. LR(0)? SLR(1)?

<details>
<summary>Answer</summary>

Not LR(0): the state {S → A·, A → A·b} has a complete item and a shift. **SLR(1)**: reduce S → A only on FOLLOW(S) = {$}.

</details>

<!-- q: idea=gate-lr type=decide -->
2. Which statement is false? (A) Every SLR(1) grammar is LALR(1). (B) LALR merging can produce a shift/reduce conflict. (C) LALR and SLR have the same number of states. (D) Every LL(1) grammar is LR(1).

<details>
<summary>Answer</summary>

**(B)** is false: merging can only produce reduce/reduce conflicts.

</details>

<!-- q: idea=gate-lr type=apply -->
3. `E → E - T | T`, `T → T / F | F`, `F → num`. How many LR(0) states, and which states have LR(0) conflicts?

<details>
<summary>Answer</summary>

**9 states** (the expression grammar without brackets). Conflicts in the states with {E → T·, T → T·/F} and {E → E − T·, T → T·/F}: shift `/` versus reduce. SLR resolves both (`/` ∉ FOLLOW(E)).

</details>

<!-- q: idea=gate-lr type=decide -->
4. `S → a A d | b B d | a B e | b A e`, `A → c`, `B → c`. Which is the most powerful parser class it is NOT in?

<details>
<summary>Answer</summary>

It is CLR(1) but **not LALR(1)** (reduce/reduce after merging the two `c·` states).

</details>

<!-- q: idea=gate-lr type=decide wrong="left recursion breaks LR parsing" -->
5. The postfix grammar `S → S S + | S S * | a` is left recursive. Is it LR(0)? How many LR(0) states?

<details>
<summary>Answer</summary>

**Yes, LR(0), with 6 states**: I0, after S, after S S, after a, after S S +, after S S *. The only complete items (`S → a·`, `S → S S +·`, `S → S S *·`) are each alone in their state; the state after the first S holds `S' → S·`, which only accepts on `$`. Left recursion is a problem for top-down parsers, never for LR.

</details>

<!-- q: idea=gate-lr type=apply -->
6. During the SLR parse of `( id ) * id` with the expression grammar, which reduce happens right after `)` is shifted, and what is on the stack after it?

<details>
<summary>Answer</summary>

After shifting `)` the stack is `0 4 8 11` (symbols `( E )`). State 11 reduces **F → ( E )**: pop three states, leaving 0; GOTO(0, F) = 3. Stack **`0 3`** with symbol F. Then T → F, and the `*` is shifted from state 2.

</details>

## 12.4 Solved: syntax-directed translation

<!-- teaches: gate-sdt = GATE SDT pattern -->
The **GATE SDT pattern** has two faces. The first asks "what does this print?" or "what value does this compute?" for a grammar with actions; the second asks "which of these definitions is S-attributed or L-attributed?". The first face is where the marks are, and the examiner's favourite trick is to dress the operators up: a `*` that means minus, a `−` that binds tighter than `*`, an action in the middle of a body. The grammar is the only thing that tells the truth.

### The method, once

For "what does it compute?":

1. **Group the input by the grammar**, not by habit. An operator introduced at a lower level (closer to the start symbol) binds *looser*. Left recursion (`E → E op T`) makes it left associative; right recursion (`E → T op E`) makes it right associative.
2. **Then** apply the meanings the actions give, innermost group first.

For "what does it print?", with a syntax-directed translation scheme (§5.4): draw the parse tree, hang each action as an extra leaf at its place in the body, and walk the tree depth-first, left to right, running actions as you meet them. With every action at the end of its body this is simply "print at each reduction, in the order a bottom-up parser reduces".

The usual wrong answer comes from doing step 2 before step 1: you see `8 * 2 − 3` and your arithmetic reflex groups `8 * 2` first, before checking which level the grammar put `*` on.

### Problem 1 (2 marks, NAT)

```text
E → E₁ * T   { E.val = E₁.val − T.val }
E → T        { E.val = T.val }
T → T₁ − F   { T.val = T₁.val × F.val }
T → F        { T.val = F.val }
F → num      { F.val = num.val }
```

Evaluate `8 * 2 − 3 * 4`.

**Solution.** Step 1: `−` lives at the T level (binds tighter), `*` at the E level (looser), both left associative. Group: `(8 * (2 − 3)) * 4`. Step 2, the *meanings*, innermost first: `2 − 3` means 2 × 3 = 6; `8 * 6` means 8 − 6 = 2; `2 * 4` means 2 − 4 = **−2**.

**Trap.** Grouping `(8 * 2) − (3 * 4)` from normal arithmetic and getting a different number (with these meanings, (8 − 2) × (3 − 4) = −6). The symbols' looks mean nothing.

### Problem 2 (1 mark, NAT)

```text
S → x S y   { print("1") }
S → z       { print("2") }
```

Output of a bottom-up parser on `x x z y y`?

**Solution.** The innermost piece is reduced first: z → S (**2**), then the inner `x S y` → S (**1**), then the outer `x S y` → S (**1**). Output **211**.

**Trap.** Printing in the order you read the input (`1 1 2`). Actions at the end of a body run when the body is *finished*, and the outer body finishes last.

### Problem 3 (1 mark, NAT)

```text
S → x x W  { print "1" }     S → y  { print "2" }     W → S z  { print "3" }
```

Output on `x x x x y z z`?

**Solution.** The parse: S → x x W, W → S z, that S → x x W, that W → S z, that S → y. Reductions from the inside out: y (**2**), S z (**3**), x x W (**1**), S z (**3**), x x W (**1**): **23131** (worked in full in §5.4).

**Trap.** Stopping at "2313": there are two `x x W` reductions, one per pair of x's.

### Problem 4 (1 mark, MCQ)

Which is L-attributed? (P) `A → B C`, B.i = A.i, C.i = B.s. (Q) `A → B C`, B.i = C.s.

**Solution.** The L-attributed rule: an inherited attribute of a body symbol may use only inherited attributes of the head and attributes of symbols to its **left**. P: B.i uses A.i (allowed), C.i uses B.s (B is left of C: allowed). Q: B.i uses C, which is to its right. **P only.**

**Trap.** Thinking "uses a synthesized attribute" is the problem. C.i = B.s uses a synthesized attribute and is fine; the direction is what matters.

### Problem 5 (2 marks, NAT)

Binary SDD: `N → B` {N.v = B.v}, `B → B₁ b` {B.v = 2·B₁.v + b.v}, `B → b` {B.v = b.v}. Value for `10110`?

**Solution.** The left recursion means the leftmost bit is reduced first, and each new bit doubles what came before and adds itself: 1 → 2·1 + 0 = 2 → 2·2 + 1 = 5 → 2·5 + 1 = 11 → 2·11 + 0 = **22**.

**Trap.** Reading the bits from the right (the value would be 13, for `01101`). The left-recursive grammar processes from the left.

### Problem 6 (2 marks, NAT)

```text
E → T # E₁   { E.v = T.v − E₁.v }
E → T        { E.v = T.v }
T → num      { T.v = num.val }
```

Value of `9 # 5 # 2`?

**Solution.** Step 1: `E → T # E₁` is **right recursive**: the E on the right holds everything after the first `#`. So `9 # 5 # 2` groups as `9 # (5 # 2)`. Step 2: `5 # 2` means 5 − 2 = 3; `9 # 3` means 9 − 3 = **6**.

**Trap.** Answering 2, from (9 − 5) − 2. Minus is left associative in arithmetic, but this grammar makes `#` right associative, and the grammar wins.

### Problem 7 (2 marks)

A top-down translation scheme (the infix-to-postfix translator after left-recursion removal):

```text
E → T R
R → + T { print('+') } R  |  - T { print('-') } R  |  ε
T → num { print(num.val) }
```

What does it print for `7 - 3 - 1 + 4`?

**Solution.** The actions sit in the *middle* of R's bodies, after T and before the next R. Walk the tree: E → T R prints 7 (from T), then R → `- T {print} R`: T prints 3, then the action prints `-`, then the inner R handles `- 1`: prints 1, then `-`; then `+ 4`: prints 4, then `+`; then R → ε.

Output: **`7 3 - 1 - 4 +`**. As a check, warm up on `9 - 5 + 2`: `9 5 - 2 +`.

**Trap.** Printing each operator when you *see* it (`7 - 3 ...`), as if the action came before T. The action comes after T in the body, so each operator appears after its right operand: that is what makes it postfix.

### Problem 8 (2 marks)

```text
S → a A B        { print("1") }
A → A b          { print("2") }
A → b            { print("3") }
B → c B          { print("4") }
B → d            { print("5") }
```

Output of a bottom-up parser on `a b b b c c d`?

**Solution.** Reductions in order. A is left recursive, so the first b is reduced alone (`A → b`: **3**), then each further b joins it (`A → A b`: **2**, **2**). B is right recursive, so nothing reduces until `d` (**5**), then the c's from the inside out (`B → c B`: **4**, **4**). Finally `a A B` → S (**1**). Output: **3225441**.

**Trap.** Printing the 4s before the 5. With right recursion the parser must shift every c and the d before it can reduce anything in B, so the innermost (the d) goes first.

### Problem 9 (2 marks, NAT)

```text
S → ( S₁ ) S₂   { S.d = max(S₁.d + 1, S₂.d) }
S → ε           { S.d = 0 }
```

Value of S.d for `( ( ) ( ( ) ) ) ( )`?

**Solution.** Read the rule: a pair of brackets adds one level to what is inside it (S₁), and the S₂ after it is a *sibling*, so it competes rather than adds. S.d is the **maximum nesting depth**. Count depth as you read: `(` 1, `(` 2, `)` 1, `(` 2, `(` **3**, `)` 2, `)` 1, `)` 0, `(` 1, `)` 0. The maximum is **3**.

**Trap.** Adding siblings (`S₁.d + 1 + S₂.d`), which counts something else. Change the rule to `S.d = S₁.d + 1 + S₂.d` and the same input gives 5: the number of bracket pairs.

### Problem 10 (2 marks, MSQ)

For a production `A → B C`, which of these rule sets make an L-attributed definition?

```text
(A)  B.i = A.i     C.i = B.s     A.s = C.s
(B)  C.i = A.i     B.i = C.s
(C)  A.s = B.s + C.s
(D)  B.i = A.s
```

**Solution.**

- (A) B.i from the head's inherited attribute, C.i from its left sibling, A.s synthesized: **L-attributed**.
- (B) B.i uses C, to its right: not L-attributed.
- (C) only synthesized attributes: S-attributed, and every S-attributed definition is **L-attributed**.
- (D) B.i uses A's *synthesized* attribute. A.s is computed from the children, possibly from B itself, so this can create a cycle; the L-attributed rule allows only the head's *inherited* attributes. Not L-attributed.

Answer **(A) and (C)**.

**Trap.** Leaving out (C) because "it has no inherited attributes". S-attributed is a special case of L-attributed.

### Problem 11 (1 mark)

Write the type expressions (Dragon Book notation) for `int *a[10];` and for a function `int *f(char x, char y);`.

**Solution.** Read C declarations from the name outwards, brackets before stars. `a` is an array of 10 elements, each a pointer to int: **array(10, pointer(integer))**. `f` is a function taking two chars and returning a pointer to int: **char × char → pointer(integer)**.

**Trap.** Writing pointer(array(10, integer)) for `a`. That is the type of `int (*a)[10]`, a single pointer to a whole array: the brackets in the declaration change the order.

**Check yourself**

<!-- q: idea=gate-sdt type=predict -->
1. Postfix SDT (`print` at the end of `E → E + T`, `T → T * F`, `F → num`). Output for `1 * 2 + 3 * 4`?

<details>
<summary>Answer</summary>

**`1 2 * 3 4 * +`**.

</details>

<!-- q: idea=gate-sdt type=predict -->
2. With Problem 1's SDT, evaluate `2 − 3 * 4 − 1`.

<details>
<summary>Answer</summary>

Group by the grammar: `(2 − 3) * (4 − 1)`; meanings: 2 × 3 = 6, 4 × 1 = 4, then 6 − 4 = **2**.

</details>

<!-- q: idea=gate-sdt type=decide -->
3. An SDD has only synthesized attributes and one rule that calls `print`. Is it S-attributed?

<details>
<summary>Answer</summary>

**Yes**: side effects are treated as computing a dummy synthesized attribute of the head.

</details>

<!-- q: idea=gate-sdt type=predict wrong="the grammar's recursion does not affect associativity" -->
4. With Problem 6's SDT, evaluate `20 # 6 # 4 # 1`. What would a left-recursive version, `E → E₁ # T`, give?

<details>
<summary>Answer</summary>

Right recursive: `20 # (6 # (4 # 1))` = 20 − (6 − 3) = 20 − 3 = **17**. Left recursive: ((20 − 6) − 4) − 1 = **9**. Same actions, same input, different grammar shape, different answer.

</details>

<!-- q: idea=gate-sdt type=predict -->
5. With Problem 8's scheme, what is printed for `a b c c c d`?

<details>
<summary>Answer</summary>

A → b (**3**), no more b's; then d (**5**), then three `B → c B` (**4**, **4**, **4**), then S (**1**): **354441**.

</details>

## 12.5 Solved: intermediate code and basic blocks

<!-- teaches: gate-icg = GATE intermediate-code pattern -->
The **GATE intermediate-code pattern** is a counting pattern: count the nodes of a DAG, the temporaries in three-address code, the quadruples or triples, the versions in SSA form, the basic blocks and edges of a flow graph; or compute one array address, or fill in the jumps of a boolean expression by backpatching. Every one of these has a mechanical procedure, and every one has a spot where "looks the same" and "is the same" part company.

### The method, once

- **DAG nodes**: build bottom-up with the value-number rule of §6.1: before creating a node `(op, left, right)`, look for one with the same operator and the *same child nodes*. Count leaves and interior nodes separately, then add. In a block, remember that assigning a variable moves its name to a new node (§8.2): the same text after a reassignment is a different value.
- **Basic blocks**: list the leaders (first instruction, every jump target, every instruction right after a jump), sort them, cut. A **basic block** runs from one leader up to the next (§8.1). For edges, ask of each block's last instruction: where can it jump, and can it fall through?
- **Addresses**: write the formula, then plug in. Row-major `A[i][j]` with n columns, element width w, lower bounds 0: base + (i × n + j) × w. With lower bounds l, subtract them from each index first.
- **Backpatching**: emit the code for each comparison as `if ... goto _` followed by `goto _`, and patch at each `&&` and `||` exactly as the rules of §6.6 say. Track the truelist and falselist after each reduction.

### Problem 1 (1 mark, NAT)

Minimum number of nodes in the DAG for `((a+a)+(a+a))+((a+a)+(a+a))`?

**Solution.** Build from the leaves: one leaf a; n1 = a + a (both children the same node); n2 = n1 + n1; n3 = n2 + n2. **4 nodes**.

**Trap.** Counting 2 for `a + a` (two leaves). There is one a, and a node may point to the same child twice.

### Problem 2 (2 marks, NAT)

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

Number of basic blocks and number of edges (without ENTRY/EXIT)?

**Solution.** Leaders: 1 (first); 3, 2, 13 (jump targets); 10, 12 (right after jumps). Sorted 1, 2, 3, 10, 12, 13: **6 blocks**. Edges: B1→B2, B2→B3, B3→B3 (jump), B3→B4 (fall through), B4→B2 (jump), B4→B5 (fall through), B5→B6, B6→B6: **8 edges** (10 with ENTRY → B1 and B6 → EXIT).

**Trap.** Forgetting that a *conditional* jump has two exits: it can jump, or fall through. Only an unconditional `goto` has one.

### Problem 3 (1 mark, NAT)

`x = (a + b) * (a + b) - c`. Minimum temporaries in three-address code that reuses common subexpressions and reuses temporaries once they are dead, with x not a temporary?

**Solution.** `t1 = a + b; t1 = t1 * t1; x = t1 - c`: **1 temporary**. After `t1 * t1` the old value of t1 is never needed again, so t1 can hold the product.

**Trap.** Answering 3 (one per operator). Read the question: "minimum" with reuse allowed asks how many values must be alive at once, not how many operators there are.

### Problem 4 (2 marks, NAT)

SSA of `x = a + b; y = x * c; x = y - a; z = x + y; x = z * 2`. Number of distinct variables (versions plus inputs)?

**Solution.** Give each assignment a fresh version: x1 = a + b; y1 = x1 * c; x2 = y1 − a; z1 = x2 + y1; x3 = z1 * 2. Versions: x1, y1, x2, z1, x3 (5). Inputs never assigned: a, b, c (3). **8**.

**Trap.** Forgetting the inputs, or numbering them (a1, b1...) and then counting them twice.

### Problem 5 (1 mark, NAT)

`int A[10][20]`, 4 bytes, row-major, base 2000, indices from 0. Address of A[4][5]?

**Solution.** Row-major: skip 4 full rows of 20 elements, then 5 more: 4 × 20 + 5 = 85 elements. 2000 + 85 × 4 = **2340**.

**Trap.** Multiplying the row index by the number of *rows* (10) instead of the row length (20).

### Problem 6 (1 mark, NAT)

How many quadruples and how many triples for `a = b * -c + b * -c` (no sharing)?

**Solution.** The three-address code has 6 instructions (§6.3): two `minus`, two `*`, one `+`, and the copy `a = t5`. **6 quadruples** and **6 triples**: the final copy is one quadruple (`=`, t5, , a) and one triple (`=`, a, (4)). With sharing of `b * -c`, it becomes 4 of each.

**Trap.** Leaving out the final assignment from the triple count: a triple has no result field, so the store into a still needs its own triple.

### Problem 7 (2 marks, NAT)

How many nodes does the DAG of this basic block have, counting leaves?

```text
t1 = a + b
t2 = t1 * c
t3 = a + b
t4 = t3 * c
a = t2 - t4
t5 = a + b
```

**Solution.** Build it, one line at a time:

| Line | Node used | New? | Names attached afterwards |
|---|---|---|---|
| t1 = a + b | n1 = + (a₀, b₀) | yes (leaves a₀, b₀ too) | n1: t1 |
| t2 = t1 * c | n2 = * (n1, c₀) | yes (leaf c₀) | n2: t2 |
| t3 = a + b | + (a₀, b₀) = n1 | **no** | n1: t1, t3 |
| t4 = t3 * c | * (n1, c₀) = n2 | **no** | n2: t2, t4 |
| a = t2 - t4 | n3 = − (n2, n2) | yes | n3: a (a leaves a₀) |
| t5 = a + b | n4 = + (n3, b₀) | yes | n4: t5 |

Leaves a₀, b₀, c₀ (3) and interior n1 to n4 (4): **7 nodes**.

**Trap.** Reusing n1 for `t5 = a + b`. The text is the same as line 1, but a now names n3, so the value is different. The DAG catches this only because step 3 of the construction detaches a from a₀.

### Problem 8 (1 mark, NAT)

DAG nodes for `a * (b + c) + (b + c) * a`, built with the value-number rule and no algebraic laws? And if the compiler also uses the fact that `*` is commutative?

**Solution.** Leaves a, b, c (3). `b + c` once (1). `a * (b + c)` is `* (a, n)` and `(b + c) * a` is `* (n, a)`: different child order, so two nodes (2). The top `+` (1). **7 nodes**. With commutativity, the compiler sorts the children before the lookup, the two products become one node, and the top `+` has the same child twice: **6 nodes**.

**Trap.** Answering 6 when the question says "no algebraic laws". The plain value-number rule compares children in order.

### Problem 9 (2 marks)

Generate jumping code with backpatching for `(a < b || c < d) && e < f`, starting at instruction 100. Give the code and the final truelist and falselist.

**Solution.** Each comparison emits two instructions: `if ... goto _` (on its truelist) and `goto _` (on its falselist).

```text
100: if a < b goto _       a<b:  T {100}  F {101}
101: goto _
102: if c < d goto _       c<d:  T {102}  F {103}
103: goto _
```

The brackets make `||` reduce first. Rule for `||`: patch B₁'s **false**list to the start of B₂ (102). So 101 becomes `goto 102`. Result: T {100, 102}, F {103}.

```text
104: if e < f goto _       e<f:  T {104}  F {105}
105: goto _
```

Now `&&`: patch B₁'s **true**list, {100, 102}, to the start of B₂ (104). Result: T = B₂'s truelist {104}; F = merge {103} and {105}.

```text
100: if a < b goto 104
101: goto 102
102: if c < d goto 104
103: goto _
104: if e < f goto _
105: goto _
```

**truelist = {104}, falselist = {103, 105}.**

**Trap.** Patching with the brackets ignored (`&&` first). Without the brackets the same comparisons give truelist {100, 104}; the grouping decides which lists get patched where.

### Problem 10 (2 marks, NAT)

`int A[5][6][7]`, 4 bytes per element, row-major, base 1000, indices from 0. Address of A[2][3][4]?

**Solution.** Row-major generalises by nesting: the offset in elements is ((i × 6) + j) × 7 + k. Here ((2 × 6) + 3) × 7 + 4 = 15 × 7 + 4 = 109 elements. 1000 + 109 × 4 = **1436**.

**Trap.** Multiplying i by 5 (its own bound) instead of by the sizes of the dimensions to its right (6 × 7). The first bound never appears in a row-major formula.

### Problem 11 (2 marks, NAT)

How many basic blocks, and how many flow-graph edges (without ENTRY/EXIT)?

```text
1) max = a0
2) i = 1
3) if i >= n goto 9
4) t1 = a[i]
5) if t1 <= max goto 7
6) max = t1
7) i = i + 1
8) goto 3
9) return max
```

**Solution.** Leaders: 1 (first); 9, 7, 3 (targets of the jumps at 3, 5, 8); 4, 6, 9 (right after those jumps). Sorted: 1, 3, 4, 6, 7, 9: **6 blocks**: B1 = {1, 2}, B2 = {3}, B3 = {4, 5}, B4 = {6}, B5 = {7, 8}, B6 = {9}.

Edges: B1 → B2 (fall through). B2 → B6 (jump), B2 → B3 (fall through). B3 → B5 (jump), B3 → B4 (fall through). B4 → B5 (fall through). B5 → B2 (the `goto 3`; no fall through after an unconditional jump). **7 edges**.

**Trap.** Adding an edge B5 → B6 because 9 follows 8 in the listing. Line 8 is an unconditional `goto`; control never falls out of it.

### Problem 12 (1 mark, NAT)

Convert to SSA form and count the φ-functions and the distinct names (versions only):

```text
x = 1
y = x + 2
if (y > 2) x = x + y; else y = y * 2;
w = x + y
```

**Solution.** Before the `if`: x1 = 1, y1 = x1 + 2. Then branch: x2 = x1 + y1. Else branch: y2 = y1 * 2. At the join, x is x2 on one path and x1 on the other; y is y1 on one path and y2 on the other. Both need a φ: x3 = φ(x2, x1), y3 = φ(y1, y2). Then w1 = x3 + y3. **2 φ-functions**; names x1, x2, x3, y1, y2, y3, w1: **7**.

**Trap.** Putting a φ only for the variable assigned in the `then` branch. Any variable assigned on *either* path needs a φ at the join, because the two paths bring different versions.

**Check yourself**

<!-- q: idea=gate-icg type=apply -->
1. DAG nodes for `a * b + a * b * c`?

<details>
<summary>Answer</summary>

a, b, c (3); `a * b` (1); `(a*b) * c` (1); `+` (1): **6**. (`a * b * c` is `(a*b)*c`, which reuses the `a*b` node.)

</details>

<!-- q: idea=gate-icg type=apply -->
2. Basic blocks in: `1) a = 0; 2) if a > 5 goto 6; 3) b = a; 4) a = a + 1; 5) goto 2; 6) c = a`?

<details>
<summary>Answer</summary>

Leaders: 1, 2 (target), 3 (after jump), 6 (target and after the goto). Blocks {1}, {2}, {3, 4, 5}, {6}: **4**.

</details>

<!-- q: idea=gate-icg type=apply -->
3. Column-major `float M[5][8]`, 4 bytes, base 100, from 0: address of M[2][3]?

<details>
<summary>Answer</summary>

100 + (3 × 5 + 2) × 4 = 100 + 68 = **168**.

</details>

<!-- q: idea=gate-icg type=apply -->
4. Backpatching, from 100: `a < b && c < d || e < f`. Which target is filled into instruction 101, and what are the final truelist and falselist?

<details>
<summary>Answer</summary>

`&&` reduces first: 100's true exit is patched to 102. Then `||` patches the `&&`'s falselist {101, 103} to 104, the start of `e < f`. So 101 becomes **`goto 104`**. Final **truelist {102, 104}**, **falselist {105}**.

</details>

<!-- q: idea=gate-icg type=apply -->
5. `short A[1..4][1..5][1..6]`, 2 bytes, row-major, base 500. Address of A[3][2][5]?

<details>
<summary>Answer</summary>

Subtract the lower bounds first: (2, 1, 4). Offset ((2 × 5) + 1) × 6 + 4 = 70 elements. 500 + 70 × 2 = **640**.

</details>

## 12.6 Solved: run time and parameter passing

<!-- teaches: gate-runtime = GATE run-time pattern -->
The **GATE run-time pattern**: run a small program under static scope and under dynamic scope, or under call by value, reference, value-result and name, and give what it prints; or count activations, stack depth and access links. These are the friendliest questions in the subject once you stop running the program in your head and start running it on paper, one memory cell at a time.

### The method, once

Draw a box for every variable that exists, global and local, and write its value inside. Then execute line by line, and for every name you meet ask the one question the rule needs:

- **Static scope**: which declaration encloses this line *in the text*? The answer never changes between calls.
- **Dynamic scope** (§7.3): walk back through the *calls* that are still active, newest first, and take the first one that declared the name.
- **Value**: the formal is a new box holding a copy. **Reference**: the formal is a second label on the actual's box. **Value-result**: a new box, copied back into the actual's box at return. **Name**: the formal is the actual's *text*, re-evaluated at every use.

Cross out a value when it changes and write the new one beside it. Most wrong answers in this section come from changing the wrong box, and a box diagram makes that visible. The hotel-room picture helps for counting: every call books a room, every return checks out, and the stack at any moment is the corridor of rooms still occupied.

### Problem 1 (2 marks)

```c
int x = 1;
void p() { x = x * 3; }
void q() { int x = 5; p(); print(x); }
main() { q(); print(x); }
```

Output under static and dynamic scope?

**Solution.** Boxes: global x = 1; q's x = 5 while q runs.

- **Static**: p is written at the top level, so its x is the global: global x becomes 3. q prints its own x: **5**; main prints the global: **3**. Output `5 3`.
- **Dynamic**: p was called by q, and q declared an x, so p's x is q's: q's x becomes 15. q prints **15**; main prints the untouched global: **1**. Output `15 1`.

**Trap.** Under dynamic scope, changing the global as well "because p has no x of its own". p borrows exactly one box: the most recent one.

### Problem 2 (2 marks)

```c
int i = 0, a[3] = {1, 2, 3};
void f(int x) { x = x + 10; i = i + 1; x = x + 100; }
main: f(a[i]);
```

Final a under value, reference, value-result, name.

**Solution.**
- Value: x is a copy; nothing in a changes: **{1, 2, 3}**.
- Reference: x is a second label on a[0] (i was 0 at the call): a[0] = 11, then 111: **{111, 2, 3}**.
- Value-result: x = 1, becomes 11, then 111; at return it is copied out to a[0] (the address worked out at the call): **{111, 2, 3}**.
- Name: every use of x means `a[i]`, evaluated now. `a[i] = a[i] + 10` with i = 0: a[0] = 11; then i = 1; `a[i] = a[i] + 100` with i = 1: a[1] = 102: **{11, 102, 3}**.

**Trap.** In call by name, evaluating `a[i]` once at the call. It is re-evaluated at each use, so the change to i in the middle moves x to a different element.

### Problem 3 (1 mark, NAT)

`int f(int n) { if (n <= 1) return 1; return f(n-1) + f(n-2); }`. Number of calls for f(5)?

**Solution.** Let C(n) be the number of calls made by f(n), itself included. C(0) = C(1) = 1; C(n) = 1 + C(n−1) + C(n−2). C(2) = 3, C(3) = 5, C(4) = 9, C(5) = **15**.

**Trap.** Answering with the *value* f(5) = 8, or with the stack depth. Calls are the nodes of the activation tree (§7.2).

### Problem 4 (1 mark, NAT)

A procedure at nesting depth 3 accesses a variable declared at depth 1. Access links followed?

**Solution.** Each access link climbs one level of textual nesting: 3 − 1 = **2**.

**Trap.** Answering 1 ("the variable is in the outer procedure"). There is a middle procedure at depth 2 to climb through.

### Problem 5 (2 marks)

```c
int x = 5;
void f(int a) { a = a + 1; x = x + 10; a = a * 2; }
main: f(x); print(x);
```

What is printed under value, reference, value-result and name?

**Solution.** The twist: f changes the global x directly *and* through its parameter.

- **Value**: a is a copy (5 → 6 → 12); only `x = x + 10` touches the global: **15**.
- **Reference**: a and x are one box. 5 → 6 → 16 → 32: **32**.
- **Value-result**: a is a copy: 5 → 6. The global goes 5 → 15. a goes 6 → 12. At return, a is copied out into x, overwriting the 15: **12**.
- **Name**: a means the text `x`, so every use of a is a use of x: the same as reference here: **32**.

**Trap.** Value-result and reference agree only when the callee touches the variable through the parameter alone. Here the global is touched by its own name too, and the copy-out wipes that change away.

### Problem 6 (2 marks)

```c
int x = 1, y = 2;
void A() { x = x + y; }
void B() { int x = 10; A(); print(x); }
void C() { int y = 20; B(); print(y); }
main() { C(); print(x); }
```

Output under static and under dynamic scope?

**Solution.** Boxes: globals x = 1, y = 2; C's y = 20; B's x = 10.

- **Static**: A is at the top level; both its names are the globals: global x = 1 + 2 = 3. B prints its own x, **10**; C prints its own y, **20**; main prints the global x, **3**. Output `10 20 3`.
- **Dynamic**: the active calls when A runs are main → C → B → A. For x, the newest declaration is B's; for y, B has none, so go one call further back: C's. B's x = 10 + 20 = 30. B prints **30**, C prints **20**, main prints the untouched global **1**. Output `30 20 1`.

**Trap.** Under dynamic scope, finding x and y in the *same* frame. Each name is looked up on its own; here they come from two different callers.

### Problem 7 (2 marks)

```c
void p(int n) { if (n > 0) { print(n); p(n - 1); p(n - 2); } }
```

For the call p(4): how many activations of p in total, what is printed, and what is the largest number of p's activation records on the stack at once?

**Solution.** Let T(n) be the activations made by p(n), itself included. For n ≤ 0 the call does nothing: T(0) = T(−1) = 1. Otherwise T(n) = 1 + T(n−1) + T(n−2): T(1) = 3, T(2) = 5, T(3) = 9, T(4) = **15**.

Printing happens in preorder of the activation tree (each call prints before its children): p(4) prints 4, then p(3) prints 3, p(2) prints 2, p(1) prints 1 (its children p(0) and p(−1) print nothing), back in p(2) the call p(0) prints nothing; back in p(3), p(1) prints 1; back in p(4), p(2) prints 2 and its p(1) prints 1. Output: **4 3 2 1 1 2 1**.

The deepest path is p(4) → p(3) → p(2) → p(1) → p(0): **5** records of p at once.

**Trap.** Not counting the calls that do nothing. p(0) and p(−1) still book a room and check out; they are leaves of the activation tree.

### Problem 8 (2 marks)

Nested procedures (static scope):

```text
procedure main            depth 1, declares x
    procedure A           depth 2, declares y
        procedure B       depth 3, uses x and y, calls C
    procedure C           depth 2, uses x
```

While B runs, how many access links does it follow to reach x, and to reach y? When B calls C, how many links does B follow to find the frame C's access link must point to? With a display, how many memory accesses does B need to find x?

**Solution.** By the rule of §7.4:

- x is declared at depth 1: 3 − 1 = **2 links** (B → A's frame → main's frame).
- y is declared at depth 2: 3 − 2 = **1 link** (B → A's frame).
- Calling C (depth n_q = 2) from B (depth n_p = 3): n_p − n_q + 1 = **2 links**, which lands on main's frame. Right: C is written inside main, so its access link must point at main.
- With a display: read d[1], **1 access**, whatever the depth.

**Trap.** Setting C's access link to B's frame (the caller). That is the control link. The access link follows the text: C's parent in the source is main.

### Problem 9 (2 marks)

```c
int i = 1;  int a[3] = {3, 2, 0};
void swap(int x, int y) { int t = x; x = y; y = t; }
main: swap(i, a[i]);
```

Final i and a under call by reference and under call by name?

**Solution.**

- **Reference**: x labels i, y labels a[1] (i was 1 at the call). t = 1; i = a[1] = 2; a[1] = t = 1. Result **i = 2, a = {3, 1, 0}**: a true swap.
- **Name**: x means `i`, y means `a[i]`, re-evaluated each time. `t = i`: t = 1. `i = a[i]`: i = a[1] = 2. `a[i] = t`: but i is now 2, so a[2] = 1. Result **i = 2, a = {3, 2, 1}**: a[1] was never touched, and a[2] was overwritten.

**Trap.** Assuming swap works under name. It is the textbook demonstration that it does not: the first assignment changes i, and that changes which element `a[i]` means.

### Problem 10 (2 marks, MSQ)

```c
int i = 0;  int a[2] = {10, 20};
void f(int x) { x = x + 1; i = 1; }
main: f(a[i]);
```

Which statements are true? (A) Under value-result with the copy-out address computed at the call, a = {11, 20}. (B) Under value-result with the copy-out address computed at return, a = {10, 11}. (C) Under call by name, a = {10, 21}. (D) Under call by reference, a = {11, 20}.

**Solution.**

- (A) x = 10 → 11; the address was a[0], fixed at the call: a[0] = 11. **True.**
- (B) At return i = 1, so the copy goes to a[1]: a = {10, 11}, and the 20 is lost. **True.**
- (C) Name: `a[i] = a[i] + 1` runs while i is still 0: a[0] = 11. The `i = 1` comes after the last use of x. a = {11, 20}. **False.**
- (D) x labels a[0]: a[0] = 11. **True.**

Answer **(A), (B) and (D)**.

**Trap.** Assuming that call by name always differs from reference. It differs only if something the actual depends on (here i) changes *before* a later use of the formal.

### Problem 11 (1 mark, MCQ)

Which language feature forces a compiler to keep some activation records on the heap instead of the stack? (A) recursion (B) nested procedures with access links (C) functions returned as values that use their creator's local variables (D) variable-sized local arrays

**Solution.** A stack frame is freed when its call returns. Recursion (A) needs many frames but all are freed in last-in, first-out order: the stack copes. Access links (B) point *down* the stack to frames still alive: fine. Variable-sized arrays (D) fit on the stack once the size is known at entry. Only (C), a function value (a closure) that outlives its creator and still reads the creator's locals, needs those locals to survive the return. **(C).** This is exactly where the hotel-room picture breaks: the guest checks out, but someone still has the key.

**Trap.** Choosing (A). Recursion is what static allocation cannot do; the stack does it naturally.

**Check yourself**

<!-- q: idea=gate-runtime type=predict -->
1. `int a = 2; void f(int x, int y) { x = x * 2; y = y + 3; }` called `f(a, a)`. Final a under reference and under value-result (copy out x, then y)?

<details>
<summary>Answer</summary>

Reference: a = 4, then 7: **7**. Value-result: x = 4, y = 5; copy x then y: **5**.

</details>

<!-- q: idea=gate-runtime type=predict -->
2. Maximum number of activation records of f on the stack during f(5) of Problem 3?

<details>
<summary>Answer</summary>

The deepest path is f(5) → f(4) → f(3) → f(2) → f(1): **5**.

</details>

<!-- q: idea=gate-runtime type=decide -->
3. Which field of an activation record does a dynamic-scope lookup follow, if done by deep access?

<details>
<summary>Answer</summary>

The **control link** (the caller chain), searching each frame for the name.

</details>

<!-- q: idea=gate-runtime type=apply -->
4. In Problem 7, how many activations does p(5) make, and what is the sum of the values it prints?

<details>
<summary>Answer</summary>

T(5) = 1 + T(4) + T(3) = 1 + 15 + 9 = **25** activations. p(5) prints 5, then everything p(4) prints (sum 14), then everything p(3) prints (3, 2, 1, 1: sum 7): 5 + 14 + 7 = **26**.

</details>

<!-- q: idea=gate-runtime type=predict wrong="value-result always equals reference" -->
5. In Problem 5, swap the first two lines of f: `x = x + 10; a = a + 1; a = a * 2;`. What does value-result print now, and what does reference print?

<details>
<summary>Answer</summary>

Value-result: a is a copy of 5 taken at the call; x becomes 15; a becomes 6, then 12; copy-out sets x = **12**. Reference: one box: 5 → 15 → 16 → **32**. The global's own change is still wiped out by the copy-out, whatever order the lines run in.

</details>

## 12.7 Solved: optimization and data flow

<!-- teaches: gate-dataflow = GATE data-flow pattern -->
The **GATE data-flow pattern**: give the live variables at a point, the definitions that reach a block, the expressions available at a block, the minimum number of registers, or the loops of a flow graph; or name an optimization from a before-and-after pair. The GATE 2027 syllabus names constant propagation, liveness and common subexpression elimination explicitly, so expect to meet them.

### The method, once

Before writing any equation, say two things out loud (habit 4 of this book): the **direction** and the **meet**.

| Question | Direction | Meet | Per block |
|---|---|---|---|
| live variables (§9.5) | backward | ∪ | IN = use ∪ (OUT − def) |
| reaching definitions (§9.4) | forward | ∪ | OUT = gen ∪ (IN − kill) |
| available expressions (§9.6) | forward | ∩ | OUT = e_gen ∪ (IN − e_kill) |

Then solve block by block in the direction of the flow. In a graph without loops one pass is enough, if you visit the blocks in the right order (forward problems top to bottom, backward ones bottom to top). With a loop, go round until nothing changes. For "minimum registers" in straight-line code, run live variable analysis backward line by line and take the largest live set (§8.5): no need to draw the interference graph.

The commonest mistake is a meet in the wrong direction: union where the question says "on every path", or intersection where it says "on some path". The second is not running the transfer function *inside* a block in the right order: in `x = x + 1`, x is used before it is killed, so it is live above the line.

### The flow graph for problems 1 to 3

```text
B1: x = 5; y = 3                     → B2
B2: z = x + y; if z > 10             → B3, B4
B3: x = z - 1                        → B5
B4: y = z + 1                        → B5
B5: w = x * y                        → EXIT      (only w live at EXIT)
```

### Problem 1 (2 marks)

Live variables at the exit of B2 and at the entry of B3?

**Solution.** Backward, union. Start at the bottom: OUT[B5] = {w}; B5 defines w and uses x, y: IN[B5] = {x, y}. B3 uses z and defines x: IN[B3] = {z} ∪ ({x, y} − {x}) = **{y, z}**. B4 uses z and defines y: IN[B4] = {z} ∪ ({x, y} − {y}) = {x, z}. OUT[B2] = IN[B3] ∪ IN[B4] = **{x, y, z}**.

**Trap.** Intersecting at the branch and getting {z}. x is live after B2 because the path through B4 will use it, and one path is enough.

### Problem 2 (2 marks)

Number definitions d1 `x = 5`, d2 `y = 3`, d3 `z = x + y`, d4 `x = z − 1`, d5 `y = z + 1`, d6 `w = x * y`. Which reach the entry of B5?

**Solution.** Forward, union. OUT[B1] = {d1, d2}; OUT[B2] = {d1, d2, d3}. B3 kills the other x definition: OUT[B3] = {d2, d3, d4}. B4 kills d2: OUT[B4] = {d1, d3, d5}. IN[B5] = OUT[B3] ∪ OUT[B4] = **{d1, d2, d3, d4, d5}**: five definitions.

**Trap.** Removing d1 because "B3 kills it". It is killed on one path only; on the path through B4 it survives, and reaching is a some-path question.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch12/check12.py on tools/df.py: OUT[B2] = {x, y, z}, IN[B3] = {y, z}, IN[B5] = {d1..d5}" h=1514682a -->

### Problem 3 (1 mark, MCQ)

Can constant propagation make `w` a constant?

**Solution.** At B5, x = 5 arrives via B4 and z − 1 arrives via B3; z = 5 + 3 = 8 is a constant, so z − 1 = 7. Meet of 5 and 7: not a constant (NAC). **No.**

Notice z = 8 *is* a constant, so the branch `z > 10` is always false. An optimizer that folds the branch first deletes B3, and then x = 5, y = 9, w = 45. The order in which optimizations run changes what each can find.

**Trap.** Answering yes "because every variable starts as a constant". Constant propagation meets the values from all incoming paths, and two different constants meet to NAC.

### Problem 4 (1 mark, NAT)

Minimum registers without spilling for: `a = 1; b = 10; c = 20; d = a + b; e = c + d; f = c + e; b = c + e; e = b + f; d = 5 + e; return d + f`?

**Solution.** Liveness backward, line by line (worked in §8.5). The largest live set is 3 (after `c = 20`: {a, b, c}; after `f = c + e`: {c, e, f}), so **3 registers**.

**Trap.** Counting the variables (6). Registers are needed for values alive *at the same time*.

### Problem 5 (1 mark, MCQ)

Name each transformation: (i) `x = 2 * 3.5` → `x = 7.0`; (ii) `while (i < n) { t = k * 8; ... }` → `t = k * 8` before the loop; (iii) `t = 4 * i` inside a loop → `t = t + 4`; (iv) delete `y = x` when y is never used.

**Solution.** (i) constant folding (§9.1); (ii) loop-invariant code motion, if k does not change in the loop (§9.2); (iii) strength reduction on an induction variable; (iv) dead code elimination.

**Trap.** Calling (iii) "constant folding" because a constant appears. A multiplication became an addition: that is strength reduction.

### Problem 6 (2 marks)

```text
B1: a = b + c;  d = b * c                       → B2
B2: e = a - d;  if e > 0                        → B3, B4
B3: b = e + 1                                   → B5
B4: f = a - d                                   → B5
B5: g = b + c;  h = a - d                       → B2, EXIT
```

Which expressions are available at the entry of B5? And at the entry of B2?

**Solution.** Forward, **intersection**. The expressions in play: b + c, b * c, a − d, e + 1. Kills: an assignment to b kills b + c and b * c; to a or d kills a − d; to e kills e + 1.

- OUT[B1]: b + c and b * c computed; then a and d are assigned, which kills a − d (not yet computed anyway): {b + c, b * c}.
- IN[B2] = OUT[B1] ∩ OUT[B5]. OUT[B5] is not known yet; start it at "everything" and go round. First pass: IN[B2] = {b + c, b * c}, OUT[B2] = {b + c, b * c, a − d}.
- OUT[B3]: e + 1 computed, then b assigned: b + c and b * c die: {a − d, e + 1}.
- OUT[B4]: nothing killed, a − d recomputed: {b + c, b * c, a − d}.
- IN[B5] = OUT[B3] ∩ OUT[B4] = **{a − d}**. OUT[B5] = {a − d, b + c} (B5 recomputes b + c).
- Second pass: IN[B2] = OUT[B1] ∩ OUT[B5] = {b + c, b * c} ∩ {a − d, b + c} = **{b + c}**. The rest settles: IN[B5] stays {a − d}, and a third pass changes nothing.

**Trap.** Using union at B5 and answering {a − d, b + c, b * c, e + 1}. An expression is available only if it was computed on *every* path and not killed since. b + c is killed on the path through B3; b * c is not available at B2 because the loop path through B3 and B5 kills it and never recomputes it.

### Problem 7 (2 marks)

```text
B1: i = 0;  s = 0                               → B2
B2: if i >= n                                   → B4 (true), B3 (false)
B3: t = i * 4;  s = s + t;  i = i + 1           → B2
B4: return s                                    → EXIT
```

Live variables at the entry of B2 and of B1? Is t ever live at a block boundary?

**Solution.** Backward, union. use and def per block: B1 use {}, def {i, s}. B2 use {i, n}. B3 use {i, s} (t is defined before it is used, so it is not in use), def {t, s, i}. B4 use {s}.

- IN[B4] = {s}.
- First visit to B3 needs IN[B2], unknown: start with ∅. IN[B3] = {i, s}.
- IN[B2] = {i, n} ∪ (IN[B3] ∪ IN[B4]) = {i, n, s}.
- Go round: OUT[B3] = IN[B2] = {i, n, s}; IN[B3] = {i, s} ∪ ({i, n, s} − {t, s, i}) = {i, n, s}. IN[B2] stays **{i, n, s}**. IN[B1] = {} ∪ ({i, n, s} − {i, s}) = **{n}**.

t is never live at a block boundary: it is born and used inside B3. That is exactly the kind of temporary a register allocator can give a register only within the block.

**Trap.** Leaving n out of IN[B3] after one pass. n is used in B2, and the loop carries that need back into B3: it must stay alive across the whole loop body.

### Problem 8 (2 marks)

Flow graph with entry 1 and edges 1→2, 2→3, 3→4, 4→3, 4→5, 5→2, 5→6, 3→6. Find the dominators of 6, the back edges, and the natural loop of each back edge.

**Solution.** Dominators by "which nodes must every path pass?" (§9.7). Every path to 3 passes 1, 2 (or comes back from 4, which itself came through 2 and 3). Node 6 is reached from 5 or from 3, and both paths pass 1, 2, 3: **dom(6) = {1, 2, 3, 6}**. Also dom(4) = {1, 2, 3, 4}, dom(5) = {1, 2, 3, 4, 5}.

An edge a → b is a back edge when b dominates a. 4 → 3: 3 dom 4, **back edge**. 5 → 2: 2 dom 5, **back edge**. No other edge goes to a dominator.

Natural loops: for 4 → 3, header 3 plus every node reaching 4 without passing 3: just 4: **{3, 4}**. For 5 → 2, header 2 plus nodes reaching 5 without passing 2: 4, 3: **{2, 3, 4, 5}**. The first loop nests inside the second.

**Trap.** Calling 3 → 6 or 5 → 6 a back edge because they "go down to the exit". Back edges go to a dominator, i.e. upward to a node you must already have passed.

### Problem 9 (2 marks, NAT)

```text
B1: a = 3;  b = 5;  if ...                      → B2, B3
B2: c = a + b;   a = 4                          → B4
B3: c = 11 - a;  a = b - 1                      → B4
B4: d = a * c
```

After constant propagation, is d a constant? If so, what?

**Solution.** Forward, meet per variable: equal constants stay, different ones become NAC.

- After B2: a = 4, b = 5, c = 3 + 5 = 8.
- After B3: a = 5 − 1 = 4, b = 5, c = 11 − 3 = 8.
- At B4: a = 4 meet 4 = **4**; c = 8 meet 8 = **8**. d = 4 × 8 = **32**.

**Trap.** Saying "two definitions of c reach B4, so c is not constant". That is a reaching-definitions thought. Constant propagation asks about *values*, and here both paths bring 8. Change B3's last line to `a = b - 2` and a becomes 4 meet 3 = NAC, so d is NAC.

### Problem 10 (1 mark, NAT)

With Sethi-Ullman numbering (§8.4), how many registers does `((a + b) * (c + d)) * ((e + f) * (g + h))` need? And `a + b * (c + d * (e + f))`?

**Solution.** Leaves 1; equal children give +1, unequal give the max.

- First: each sum has two leaves: 2. Each product of two sums: 2 and 2 → 3. Root: 3 and 3 → **4**.
- Second: `e + f`: 2. `d * (e + f)`: 1 and 2 → 2. `c + ...`: 1 and 2 → 2. `b * ...`: 2. `a + ...`: 1 and 2 → **2**.

**Trap.** Guessing from the depth of the tree. The deep, lopsided second tree needs only 2; the shallow, balanced first one needs 4. Balance, not depth, costs registers.

### Problem 11 (1 mark, NAT)

Only `a` is live at the end. Which assignments are dead?

```text
1) a = x + y
2) b = a * 2
3) c = x - y
4) a = b + 1
5) c = a * a
6) return a
```

**Solution.** Liveness backward: after 5, {a}; c is not in it, so **line 5 is dead**. Before 5: {a}. After 4: {a}, a is assigned and live: keep. Before 4: {b}. After 3: {b}; c is not in it: **line 3 is dead**. Lines 1 and 2 feed b, which feeds line 4: keep. **Lines 3 and 5.**

**Trap.** Keeping line 3 "because c is used later" (at line 5). Line 5 *redefines* c without reading it; the value from line 3 is overwritten before anyone looks at it.

### Problem 12 (2 marks, MSQ)

Which are true? (A) Live variable analysis is a backward problem. (B) Available expressions uses union at joins. (C) Reaching definitions can be used to find use-definition chains. (D) In an iterative solver for available expressions, every OUT except the entry's starts as the empty set.

**Solution.** (A) **True**: the answer depends on later uses. (B) False: "on every path" is intersection. (C) **True**: the definitions of x reaching a use of x are exactly the use's ud-chain. (D) False: for an intersection problem, start with "all expressions". Take B1: `x = b + c` followed by a loop block B2 that touches neither b nor c. The right answer is IN[B2] = {b + c}. Start OUT[B2] empty and the first pass gives IN[B2] = OUT[B1] ∩ ∅ = ∅; nothing in the loop ever recomputes b + c, so the empty set feeds itself round the back edge for ever.

Answer **(A) and (C)**.

**Trap.** (D) looks harmless, but it is the classic bug: initialising an ∩ problem like a ∪ problem gives answers that are too small.

**Check yourself**

<!-- q: idea=gate-dataflow type=apply -->
1. In the flow graph of Problems 1 to 3, live variables at the entry of B2?

<details>
<summary>Answer</summary>

IN[B2] = {x, y} ∪ ({x, y, z} − {z}) = **{x, y}**.

</details>

<!-- q: idea=gate-dataflow type=decide -->
2. Which data-flow problem uses intersection as its meet, and why?

<details>
<summary>Answer</summary>

**Available expressions**: an expression is available only if it was computed on **every** incoming path.

</details>

<!-- q: idea=gate-dataflow type=apply -->
3. Straight-line code, only z live at the end: `a = p + q; b = a * r; c = a - b; z = c * b`. Most variables live at once?

<details>
<summary>Answer</summary>

Before line 1: {p, q, r}; before 2: {a, r}; before 3: {a, b}; before 4: {c, b}. Maximum **3** (p, q, r).

</details>

<!-- q: idea=gate-dataflow type=apply -->
4. In Problem 6, which expressions are available at the entry of B4?

<details>
<summary>Answer</summary>

B4's only predecessor is B2: IN[B4] = OUT[B2] = **{a − d, b + c}**. So the `f = a - d` in B4 is a common subexpression: it can reuse e, computed in B2.

</details>

<!-- q: idea=gate-dataflow type=apply -->
5. Sethi-Ullman: registers for `(a + b) * (c - (d + e)) - f * g`?

<details>
<summary>Answer</summary>

`a + b`: 2. `d + e`: 2; `c - (d + e)`: 1 and 2 → 2. Their product: 2 and 2 → 3. `f * g`: 2. Root: 3 and 2 → **3**.

</details>

## 12.8 Practice: a timed GATE mock

Nineteen timed questions in the GATE style, 29 marks, 45 minutes: about the pace of the real paper. Score 1 or 2 marks as shown. Mark yourself the way recent GATE papers do (§12.1): no negative marking for NAT and MSQ questions, minus one-third of a mark for a wrong one-mark MCQ and minus two-thirds for a wrong two-mark MCQ; an MSQ earns its marks only if you picked exactly the right set. Write all your answers first, then open. Question 20 is not timed: do it afterwards, with the manual open.
<!-- checked: how=source date=2026-11-29 ref="iitk.ac.in/gate/question-paper-pattern.php (official GATE 2026 pattern page): same rules as §12.1" h=def1a0b3 -->

Most questions below use code or a grammar this chapter has not solved for you; one or two are old friends in disguise, as in the real paper. If you finish early, do not spend the spare minutes reopening questions you are sure of; spend them re-counting the lists in the NAT questions, which is where careless marks go.

**Revise this**

- Token counting, DFA sizes (§12.1).
- FIRST/FOLLOW, LL(1) cells (§12.2).
- LR state counts and the hierarchy (§12.3).
- SDT evaluation (§12.4).
- DAG, blocks, SSA, addresses (§12.5).
- Scope and parameter passing (§12.6).
- Liveness, reaching definitions, registers (§12.7).

<!-- q: idea=gate-lexing type=apply unseen="mock Q1 tokens" -->
**Q1 (1 mark, NAT).** Tokens in `if (a != b) { a -= b; }`.

<details>
<summary>Answer</summary>

`if | ( | a | != | b | ) | { | a | -= | b | ; | }`: **12**. Count the list, not the line: it is easy to drop one brace.

</details>

<!-- q: idea=gate-ll type=apply unseen="mock Q2 FOLLOW" -->
**Q2 (1 mark, MCQ).** `S → a S c | B`, `B → b B | ε`. FOLLOW(B) is (A) {c} (B) {$} (C) {c, $} (D) {b, c, $}.

<details>
<summary>Answer</summary>

B ends S's body, so FOLLOW(B) = FOLLOW(S) = {c, $}. **(C)**.

</details>

<!-- q: idea=gate-lr type=decide unseen="mock Q3 hierarchy" -->
**Q3 (1 mark, MCQ).** Which is true? (A) Every LALR(1) grammar is SLR(1). (B) CLR(1) never has more states than LALR(1). (C) An ambiguous grammar can be LALR(1). (D) Every SLR(1) grammar is LALR(1).

<details>
<summary>Answer</summary>

**(D)**. (A) reverses the inclusion, (B) reverses the state-count relation, (C) is impossible.

</details>

<!-- q: idea=gate-lr type=apply unseen="mock Q4 LR0 states" -->
**Q4 (2 marks, NAT).** LR(0) states (including I0) for `S → A A`, `A → a A | b`.

<details>
<summary>Answer</summary>

**7**.

</details>

<!-- q: idea=gate-sdt type=predict unseen="mock Q5 SDT" -->
**Q5 (2 marks, NAT).** `E → E₁ + T {E.v = E₁.v × T.v}`, `E → T`, `T → T₁ × F {T.v = T₁.v + F.v}`, `T → F`, `F → num`. Value of `2 + 3 × 4 + 1`?

<details>
<summary>Answer</summary>

× binds tighter (T level): `2 + (3 × 4) + 1` with meanings: 3 × 4 → 3 + 4 = 7; then `+` means multiply, left to right: 2 × 7 = 14, 14 × 1 = **14**.

</details>

<!-- q: idea=gate-icg type=apply unseen="mock Q6 DAG" -->
**Q6 (1 mark, NAT).** DAG nodes for `(x + y) * (x + y) + (x + y)`.

<details>
<summary>Answer</summary>

x, y, `x + y`, `*` (both children the same node), top `+`: **5**.

</details>

<!-- q: idea=gate-icg type=apply unseen="mock Q7 address" -->
**Q7 (1 mark, NAT).** `int A[1..10][1..15]`, 2 bytes, row-major, base 0. Address of A[3][4]?

<details>
<summary>Answer</summary>

((3 − 1) × 15 + (4 − 1)) × 2 = 33 × 2 = **66**.

</details>

<!-- q: idea=gate-runtime type=predict unseen="mock Q8 scoping" -->
**Q8 (2 marks, NAT).** `int n = 10; void f() { n = n + 1; } void g() { int n = 20; f(); print(n); }` main calls `g(); print(n);`. Sum of the two printed values under dynamic scope?

<details>
<summary>Answer</summary>

f changes g's n: 21 printed; main prints the global 10. Sum **31**. (Static: 20 + 11 = 31 as well: a coincidence worth noticing, since the printed pairs differ.)

</details>

<!-- q: idea=gate-runtime type=predict unseen="mock Q9 by name" -->
**Q9 (2 marks, NAT).** Call by name: `int i = 1, a[4] = {0, 1, 2, 3}; void f(int x) { i = i + 2; x = x * 10; }` called `f(a[i])`. Sum of the array afterwards?

<details>
<summary>Answer</summary>

`i = 3`; `a[i] = a[i] * 10` → a[3] = 30. Array {0, 1, 2, 30}: sum **33**.

</details>

<!-- q: idea=gate-dataflow type=apply unseen="mock Q10 liveness" -->
**Q10 (2 marks, NAT).** Straight-line, only r live at exit: `t1 = a * b; t2 = a + c; t3 = t1 - t2; t4 = t1 * t3; r = t4 + t2`. Minimum registers without spilling?

<details>
<summary>Answer</summary>

Before line 1: {a, b, c}; after 1: {a, c, t1}; after 2: {t1, t2}; after 3: {t1, t3, t2}; after 4: {t4, t2}; after 5: {r}. Maximum **3**.

</details>

<!-- q: idea=gate-dataflow type=decide unseen="mock Q11 optimization name" -->
**Q11 (1 mark, MCQ).** Replacing `x = y * 8` by `x = y << 3` is (A) constant folding (B) strength reduction (C) code motion (D) copy propagation.

<details>
<summary>Answer</summary>

**(B)**.

</details>

<!-- q: idea=gate-lexing type=apply unseen="mock tokens while" -->
**Q12 (1 mark, NAT).** Tokens in `while (*p++ != '\0') n += 2;`

<details>
<summary>Answer</summary>

`while | ( | * | p | ++ | != | '\0' | ) | n | += | 2 | ;`: **12**. `'\0'` is one character constant, however many characters it takes to write (§12.1).

</details>

<!-- q: idea=gate-lr type=decide unseen="mock LALR MSQ" -->
**Q13 (2 marks, MSQ).** Which of these grammars are LALR(1)? (A) `S → A a A b | B b B a`, `A → ε`, `B → ε` (B) `E → E + E | id` (C) `S → L = R | R`, `L → * R | id`, `R → L` (D) `S → a A d | b B d | a B e | b A e`, `A → c`, `B → c`

<details>
<summary>Answer</summary>

**(A) and (C).** (A) has an SLR reduce/reduce conflict, but its LR(1) lookaheads separate the two ε-reductions and no merging is needed. (B) is ambiguous (`id + id + id` has two trees), so it is in no LR class: its state after `E + E` fights shift against reduce on `+`. (C) is the standard LALR-but-not-SLR grammar. (D) is LR(1), but merging the two `c·` states makes a reduce/reduce conflict. (§12.3)

</details>

<!-- q: idea=gate-lexing type=apply unseen="mock DFA a2 b3" -->
**Q14 (1 mark, NAT).** Minimal DFA states for strings over {a, b} in which the number of a's is divisible by 2 and the number of b's is divisible by 3.

<details>
<summary>Answer</summary>

One state per pair (a's mod 2, b's mod 3): 2 × 3 = **6**, all distinguishable, only (0, 0) accepting (§12.1). Answering 5 (2 + 3) is the trap.

</details>

<!-- q: idea=gate-icg type=apply unseen="mock backpatch not" -->
**Q15 (2 marks, NAT).** Backpatching from instruction 100 for `!(a < b) || c < d`, with the rule `B → ! B₁ { B.truelist = B₁.falselist; B.falselist = B₁.truelist }`. Which target is written into instruction 100?

<details>
<summary>Answer</summary>

`a < b` emits 100 (`if a < b goto _`, truelist {100}) and 101 (`goto _`, falselist {101}). The `!` swaps them: truelist {101}, falselist {100}. Then `||` patches B₁'s falselist, now {100}, to the start of `c < d`, which is **102**. So 100 becomes `if a < b goto 102`: if a < b, then `!(a < b)` is false, so try the right side. Final truelist {101, 102}, falselist {103} (§12.5).

</details>

<!-- q: idea=gate-runtime type=predict unseen="mock value-result alias" -->
**Q16 (2 marks, NAT).** `int x = 2; void f(int a, int b) { a = a + b; b = b * 3; }`, called `f(x, x)`, then `print(x)`. Value printed under call by value-result, copying out a first, then b?

<details>
<summary>Answer</summary>

a = 2, b = 2 (copies). a = 4; b = 6. Copy out a: x = 4; then b: x = **6**. (By reference: x = 4, then 12. By value: 2.) (§12.6)

</details>

<!-- q: idea=gate-dataflow type=apply unseen="mock reaching loop" -->
**Q17 (2 marks, NAT).** Definitions: B1 has d1 `x = 1`, d2 `y = 2`; B2 has d3 `x = x + y`; B3 has d4 `y = x * 2`; B4 has d5 `x = 0`. Edges B1 → B2, B2 → B3, B2 → B4, B3 → B2, B4 → EXIT. How many definitions reach the entry of B2?

<details>
<summary>Answer</summary>

Forward, union. OUT[B1] = {d1, d2}. Going round the loop: OUT[B2] = {d3} ∪ (IN[B2] − {d1, d5}); OUT[B3] = {d4} ∪ (OUT[B2] − {d2}) = {d3, d4}. IN[B2] = OUT[B1] ∪ OUT[B3] = {d1, d2, d3, d4}: **4**. d3 reaches its own block's entry by going once round the loop (§12.7).

</details>

<!-- q: idea=gate-dataflow type=decide unseen="mock peephole MCQ" -->
**Q18 (1 mark, MCQ).** Which is **not** a peephole optimization? (A) deleting a load right after a store of the same register to the same place (B) replacing a jump to a jump with a single jump (C) moving a loop-invariant computation out of a loop (D) deleting `x = x + 0`

<details>
<summary>Answer</summary>

**(C).** A peephole looks at a few adjacent instructions; code motion needs the loop structure of the whole flow graph (§8.6, §9.2).

</details>

<!-- q: idea=gate-icg type=build unseen="mock blocks" -->
**Q19 (2 marks, NAT).** Number of basic blocks:

```text
1) s = 0
2) i = 1
3) if i > n goto 8
4) t = a[i]
5) s = s + t
6) i = i + 1
7) goto 3
8) print s
```

<!-- checklist: id=mock-score -->
- [ ] You answered all nineteen before opening any answer.
- [ ] You finished in 45 minutes.
- [ ] You scored at least 19 out of 29 marks, after negative marking.
- [ ] For each miss, you reread the section in the answer.

<details>
<summary>Answer</summary>

Leaders: 1, 3 (target), 4 (after jump), 8 (target, and after the goto). Blocks {1, 2}, {3}, {4–7}, {8}: **4**.

Marks: Q1 1, Q2 1, Q3 1, Q4 2, Q5 2, Q6 1, Q7 1, Q8 2, Q9 2, Q10 2, Q11 1, Q12 1, Q13 2, Q14 1, Q15 2, Q16 2, Q17 2, Q18 1, Q19 2 = 29. Under 19: for each miss, redo the Check yourself of the section named in its answer before trying the mock again.

</details>

<!-- q: idea=gate-lr type=apply unseen="Bison expect directive" look="the Bison manual, the section on the %expect declaration" -->
**Q20 (not timed, no marks).** §4.7 says YACC and Bison resolve an undeclared shift/reduce conflict by shifting, and report how many conflicts they resolved that way. Projects that keep the dangling-else conflict on purpose silence that warning. In the Bison manual, find the declaration that tells Bison how many shift/reduce conflicts to expect, and what Bison does if the grammar turns out to have a different number.

<details>
<summary>Answer</summary>

`%expect n`. With it, Bison stays quiet when the grammar has exactly n shift/reduce conflicts, and reports an **error** (not just a warning) if the number differs or if there is any reduce/reduce conflict. So the declaration is also a guard: add a rule that brings in one more conflict and the build fails instead of quietly shifting. The manual itself recommends against `%expect` except `%expect 0`, since the same *number* of conflicts does not mean the same conflicts; precedence declarations are the better fix where they apply.
<!-- checked: how=source date=2026-11-29 ref="gnu.org/software/bison/manual Expect-Decl.html (error if S/R count differs or any R/R) and Shift_002fReduce.html ('we don't recommend the use of %expect (except %expect 0!)'); also run on Bison 3.8.2: %expect 1 silent, %expect 0 and 2 exit 1, R/R with %expect 0 exit 1" h=063b546a -->

</details>
