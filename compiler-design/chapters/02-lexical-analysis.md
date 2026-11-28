# Chapter 2: Lexical analysis: chopping text into tokens

<!-- contents -->
- [2.1 Tokens, lexemes and patterns](#21-tokens-lexemes-and-patterns)
- [2.2 Counting tokens like a GATE examiner](#22-counting-tokens-like-a-gate-examiner)
- [2.3 Regular expressions and regular definitions](#23-regular-expressions-and-regular-definitions)
- [2.4 From a regular expression to an NFA](#24-from-a-regular-expression-to-an-nfa)
- [2.5 From an NFA to a DFA](#25-from-an-nfa-to-a-dfa)
- [2.6 Making the DFA as small as possible](#26-making-the-dfa-as-small-as-possible)
- [2.7 Lex, input buffering and lexical errors](#27-lex-input-buffering-and-lexical-errors)
- [2.8 Practice: build a scanner by hand](#28-practice-build-a-scanner-by-hand)
<!-- /contents -->

## 2.1 Tokens, lexemes and patterns

In chapter 1 the first desk turned `position = initial + rate * 60` into seven tokens. That looked easy because the line was tidy. Real source code is not: it has comments, tabs, `>=` that must not be read as `>` then `=`, strings containing spaces, and `x+++++y` written by someone who wants to watch the world burn. This chapter is about the word chopper, the **lexical analyzer** (or lexer, or scanner), and exactly how it decides where one word ends and the next begins (Dragon Book 3.1).

### Three words that sound alike

Think of a library. Every book has a *category* on its spine label ("Fiction"), the *actual book* on the shelf ("Wings of Fire"), and the *rule* the librarian used to decide that this book belongs in that category. The lexer has the same three things.

<!-- teaches: token = token, token name, attribute value -->
- A **token** is a pair `<token-name, attribute-value>`. The token name is the category, such as `id`, `number`, `relop`, `if`. The attribute is extra information the parser or later phases will need, typically a pointer into the symbol table for an identifier, or the value of a number.

<!-- teaches: lexeme = lexeme -->
- A **lexeme** is the actual sequence of characters in the source that matched: `position`, `60`, `<=`.

<!-- teaches: pattern = pattern -->
- A **pattern** is the rule describing which lexemes belong to a token: "a letter followed by letters or digits" for `id`, "one or more digits" for `number`. Patterns are written as regular expressions (§2.3).

| Token name | Example lexemes | Pattern in words |
|---|---|---|
| `if` | `if` | the characters i, f |
| `relop` | `<`, `<=`, `==`, `!=`, `>`, `>=` | any of the six comparison operators |
| `id` | `pi`, `score`, `D2` | letter, then letters or digits |
| `number` | `3.14159`, `0`, `6.02e23` | any numeric constant |
| `literal` | `"core dumped"` | anything in double quotes |

Keywords like `if` usually get one token each, because the parser needs to know exactly which keyword it is. Operators are often grouped (`relop`) with the attribute saying which one.

### Watch the lexer work

Take this C line:

```c
if (count >= 10) total = total + 1;
```

The lexer starts at `i`. It reads `i`, `f`, then sees a space. `if` matches the pattern for keyword `if` and also the pattern for `id`. Rule: when the same lexeme matches a keyword and an identifier, **the keyword wins** (keywords are reserved). Token: `<if>`.

It skips the space. `(` is a token alone. Then `count`: reads `c o u n t`, sees a space, stops. Token `<id, pointer to count>`.

Then `>`. Here is the interesting moment: is it `>` or the start of `>=`? The lexer **looks ahead** one character, sees `=`, and takes both. Token `<relop, GE>`. This is the rule of **longest match** (also called maximal munch, §2.2): always take the longest prefix of the remaining input that matches some pattern.

Continuing gives:

```text
<if> <(> <id,count> <relop,GE> <number,10> <)> <id,total> <=> <id,total> <+> <number,1> <;>
```

Twelve tokens. The spaces produced nothing.

### Why a separate desk at all?

Could the parser not just read characters? It could, but:

1. **Simpler design.** The parser's grammar would have to describe spaces and comments everywhere; with a lexer it never sees them.
2. **Speed.** Reading characters is the slowest part of compiling, because every character is touched. A dedicated scanner with special buffering (§2.7) makes that fast.
3. **Portability.** Odd character sets or input devices are handled in one place.

### Where it goes wrong

The classic mistake is to confuse lexeme and token. In `total = total + 1`, there are two lexemes `total`, but they produce two tokens of the *same* token name `id` with the *same* attribute (both point to the one symbol-table entry for `total`). When an exam says "how many tokens", it means how many token occurrences, so both count.

The second mistake is to assume the lexer knows grammar. It does not. `if if if` is three perfectly good `if` tokens; the parser will object later.

**Check yourself**

<!-- q: idea=lexeme type=explain wrong="token and lexeme are the same thing" -->
1. In `x = x * x;`, how many lexemes, how many tokens, and how many distinct symbol-table entries are involved?

<details>
<summary>Answer</summary>

Six lexemes: `x`, `=`, `x`, `*`, `x`, `;`. Six tokens, one per lexeme. One symbol-table entry: all three `id` tokens point to the same entry for `x`. People who answer "four tokens" are counting distinct token names (`id`, `=`, `*`, `;`), which is not what "number of tokens" means.

</details>

<!-- q: idea=pattern type=predict wrong="the lexer stops at the first match" -->
2. The input is `a<=b`. Without the longest-match rule, what token stream could a lexer produce, and why would that be wrong?

<details>
<summary>Answer</summary>

It could cut `<` as a token and then `=` as an assignment: `<id,a> <relop,LT> <=> <id,b>`, which the parser would reject as nonsense. With longest match, the lexer sees that `<=` is a longer match than `<` and produces `<id,a> <relop,LE> <id,b>`.

</details>

## 2.2 Counting tokens like a GATE examiner

<!-- teaches: token-counting = maximal munch -->
"How many tokens are in the following C statement?" is one of the most reliable one-mark questions in GATE. It looks like a gift and it is, as long as you follow a fixed procedure instead of eyeballing.

### The procedure

1. **Delete** white space and comments (`/* ... */` and `// ...` to end of line). They produce no tokens.
2. **Read left to right**, always taking the **longest** possible token (maximal munch).
3. **Write each token** in a list, one per line or separated by bars. Then count the list.

What counts as one token:

- A keyword or identifier: `int`, `printf`, `main`, `x1`.
- A whole number constant, including a decimal point and exponent: `3.14e-2` is one token.
- A whole string literal, however long and whatever it contains: `"i = %d, &i = %x"` is one token. The `%d`, the spaces, the commas inside are not separate.
- A character constant: `'\n'` is one token.
- Each punctuation mark: `(`, `)`, `{`, `}`, `[`, `]`, `,`, `;`.
- Each operator, using the longest form: `++`, `--`, `->`, `<=`, `>=`, `==`, `!=`, `&&`, `||`, `+=`, `<<=` are single tokens.

### Worked example 1: the famous printf

```c
printf("i = %d, &i = %x", i, &i);
```

```text
printf | ( | "i = %d, &i = %x" | , | i | , | & | i | ) | ;
```

**10 tokens.** The trap is counting `%d`, `&i` and the commas inside the string. Inside quotes, nothing is a separate token.

### Worked example 2: a whole function header and body

```c
int main() { int a = 10, b = 20; if (a<=b) a++; return 0; }
```

```text
int | main | ( | ) | {
int | a | = | 10 | , | b | = | 20 | ;
if | ( | a | <= | b | ) | a | ++ | ;
return | 0 | ;
}
```

Count per line: 5 + 9 + 9 + 3 + 1 = **27 tokens**. Writing one line per statement makes the count hard to get wrong.

### Worked example 3: maximal munch gone wild

```c
x+++++y
```

The lexer takes the longest token each time: `x`, then `++` (longer than `+`), then `++` again, then `+`, then `y`.

```text
x | ++ | ++ | + | y
```

**5 tokens.** The lexer does not care that `x++ ++` is meaningless (you cannot increment the result of `x++`); that is the semantic analyzer's problem later. A human sees `x++ + ++y`, but the lexer is greedy, not clever.

<!-- risk: claim that C lexers apply maximal munch even when it leads to an invalid parse -->

Similarly, `a = b+++c;` gives `a | = | b | ++ | + | c | ;`, which is **7 tokens**, read as `(b++) + c`.

### Worked example 4: comments and odd constants

```c
int /* comment */ x = 10; // hi
float f = 3.14e-2; char c = '\n';
```

First line: the comment vanishes, the `// hi` vanishes: `int | x | = | 10 | ;` is 5. Second line: `float | f | = | 3.14e-2 | ; | char | c | = | '\n' | ;` is 10. Total **15 tokens**.

### When it goes wrong

- Counting quote marks as separate tokens: a string literal is one token including its quotes.
- Splitting `>=` or `->` into two.
- Forgetting the final `;` or the closing `}`.
- Counting a comment as a token. In GATE, comments and white space never count.
- Preprocessor lines such as `#include <stdio.h>`: the preprocessor removes them before the lexer runs, so exam questions avoid them or say they should be ignored. If a question really asks, follow its instruction.

**Check yourself**

<!-- q: idea=token-counting type=apply wrong="string contents are counted" -->
1. Count the tokens: `while(i<n){sum+=a[i++];}`

<details>
<summary>Answer</summary>

`while | ( | i | < | n | ) | { | sum | += | a | [ | i | ++ | ] | ; | }`: **16 tokens**. `+=` and `++` are one token each. The usual wrong answers are 18 (splitting both) or 15 (missing the `}`).

</details>

<!-- q: idea=token-counting type=apply -->
2. Count the tokens: `if (x >= 10) y = x->next;`

<details>
<summary>Answer</summary>

`if | ( | x | >= | 10 | ) | y | = | x | -> | next | ;`: **12 tokens**. Both `>=` and `->` are single tokens by longest match.

</details>

## 2.3 Regular expressions and regular definitions

<!-- teaches: regular-definition = regular expression, regular definition -->
To build a lexer, each pattern must be written precisely. You met **regular expressions** in automata theory: `|` for "or", juxtaposition for "followed by", `*` for "zero or more", plus parentheses. Shorthands: `r+` (one or more), `r?` (zero or one), `[a-z]` (any character in the range).

A real pattern for identifiers written as one regular expression is unreadable. So we give names to pieces and build up, like defining helper functions. That is a **regular definition** (Dragon Book 3.3.4):

```text
letter_  →  [A-Za-z_]
digit    →  [0-9]
id       →  letter_ ( letter_ | digit )*
digits   →  digit+
number   →  digits ( . digits )? ( E [+-]? digits )?
```

Each name may use only names defined above it, so there is no recursion. That is what keeps them regular. (Recursion such as balanced parentheses needs a grammar, chapter 3.)

Test `number` on `6.02E23`: `digits` matches `6`; `( . digits )?` matches `.02`; `( E [+-]? digits )?` matches `E23` with no sign. Accepted. On `6.`: after `6`, the `.` must be followed by digits, and it is not, so only `6` matches, and the `.` is left for the next token.

### One mistake

Writing `id → letter (letter | digit)` without the star: that accepts exactly two characters. The `*` is what lets identifiers be any length.

**Check yourself**

<!-- q: idea=regular-definition type=apply wrong="the exponent sign is required" -->
1. Which of these does `number` above accept as one whole token: `42`, `3.`, `1E-5`, `.5`, `2.5E`?

<details>
<summary>Answer</summary>

`42` yes. `3.` no (only `3` matches; the dot needs digits after it). `1E-5` yes (the sign is optional, and `-` is allowed). `.5` no (the pattern must start with digits). `2.5E` no (only `2.5` matches; `E` needs digits after it). C itself accepts `3.` and `.5`, so a real C lexer uses a more generous pattern.

</details>

## 2.4 From a regular expression to an NFA

You have patterns written as regular expressions. A machine cannot "run" a regular expression; it runs an automaton. So the lexer generator turns each pattern into a finite automaton. The first step builds an NFA, because building an NFA from a regular expression is completely mechanical.

### Lego bricks: Thompson's construction

<!-- teaches: thompson-construction = Thompson's construction, epsilon transition -->
**Thompson's construction** (Dragon Book 3.7.4) builds the NFA the way you build with Lego: there is one brick for each basic piece, and one rule for gluing for each operator. Every brick has exactly one start state and one accepting state, so they always glue cleanly. The glue is the **ε-transition** (epsilon), a move the machine may take without reading any input.

1. **For ε**: start →ε→ accept.
2. **For a symbol `a`**: start →a→ accept.
3. **For `s | t`**: a new start with ε-arrows into the starts of N(s) and N(t); ε-arrows from both of their accepting states to a new accept. Two new states.
4. **For `st`**: glue N(s)'s accepting state to N(t)'s start; they become one state. No new states.
5. **For `s*`**: a new start and a new accept. ε from new start to N(s)'s start; ε from N(s)'s accept back to N(s)'s start (to repeat); ε from N(s)'s accept to the new accept; and ε from the new start straight to the new accept (to allow zero repetitions). Two new states.

### Build `(a|b)*abb`, brick by brick

This is the Dragon Book's own example (Fig. 3.34), and you will meet it again in every exam.

- `a`: states 2 →a→ 3. `b`: states 4 →b→ 5.
- `a|b`: new start 1 with ε to 2 and to 4; ε from 3 and 5 to new accept 6.
- `(a|b)*`: new start 0 and new accept 7. ε: 0→1, 6→1 (repeat), 6→7, 0→7 (skip).
- then `a`: 7 →a→ 8. Then `b`: 8 →b→ 9. Then `b`: 9 →b→ 10. State 10 accepts.

```text
                    ┌─────── ε repeat ─────────┐
                    ▼                          │
start ──► (0) ─ε─► (1) ─ε─► (2) ─a─► (3) ─ε─► (6) ─ε─► (7) ─a─► (8) ─b─► (9) ─b─► ((10))
           │        │                          ▲        ▲
           │        └─ε─► (4) ─b─► (5) ─ε──────┘        │
           └───────────────── ε skip ───────────────────┘
```

*Figure 2.4a: Thompson NFA for (a|b)\*abb. ε-arrows: 0→1, 0→7, 1→2, 1→4, 3→6, 5→6, 6→1, 6→7. Symbol arrows: 2→3 on a, 4→5 on b, 7→8 on a, 8→9 on b, 9→10 on b. State 10 accepts.*

Eleven states, 0 to 10. Check by counting the bricks: 2 symbols in `a|b` give 4 states, `|` adds 2 (6), `*` adds 2 (8), then three single symbols glued by concatenation add 3 more states (11). The concatenation glue merges one state of each brick, which is why `abb` adds 3 states and not 6.

<!-- risk: hand-made Thompson state count 11 and numbering for (a|b)*abb; checked with a throwaway script (11 states) -->

### Properties worth memorizing

- The NFA has **at most twice as many states** as the regular expression has symbols and operators, because each step adds at most two states.
- Exactly one start and one accepting state. The accepting state has no outgoing arrows.
- Each state has either one arrow on a real symbol, or at most two ε-arrows.

### Where it goes wrong

The most common slip is forgetting the `0 → 7` ε-arrow for the star. Without it, the NFA cannot accept zero repetitions, so `(a|b)*abb` would wrongly reject `abb`. Check any star by asking "can I skip it entirely?"

**Check yourself**

<!-- q: idea=thompson-construction type=predict -->
1. Using Thompson's rules, how many states does the NFA for `a*b` have, and which state is accepting?

<details>
<summary>Answer</summary>

`a` is 2 states; `a*` adds 2, giving 4 (new start, the `a` brick's two, new accept). `b` is 2 states; concatenation merges `a*`'s accept with `b`'s start, so the total is 4 + 2 − 1 = **5 states**. The accepting state is the end of the `b` arrow.

</details>

<!-- q: idea=thompson-construction type=fix wrong="star needs only a back arrow" -->
2. A student's NFA for `(ab)*` has ε-arrows: new start → start of `ab`, end of `ab` → start of `ab`, end of `ab` → new accept. Which string does it wrongly reject?

<details>
<summary>Answer</summary>

The empty string. There is no ε-arrow from the new start straight to the new accept, so at least one `ab` is required: the NFA describes `(ab)+`, not `(ab)*`.

</details>

## 2.5 From an NFA to a DFA

An NFA is easy to build but awkward to run: in state 0 of the NFA above, on input `a`, where are you? Possibly several places at once, plus wherever ε-arrows lead. A DFA has exactly one next state for every input, so it runs in a simple loop. The **subset construction** turns an NFA into a DFA whose states are *sets* of NFA states: the set of everywhere the NFA could be (Dragon Book 3.7.1).

### The two operations

<!-- teaches: epsilon-closure = epsilon-closure -->
- **ε-closure(T)**: all NFA states reachable from states in T using ε-arrows alone, including T itself. Think "everywhere I can drift to for free".
- **move(T, a)**: all states reachable from T by one arrow labelled `a`.

<!-- teaches: subset-construction = subset construction, Dtran -->
The algorithm:

1. Start state A = ε-closure({NFA start}).
2. For each new DFA state T and each input symbol a: U = ε-closure(move(T, a)). If U is new, give it a letter. Record Dtran[T, a] = U.
3. Repeat until no new sets appear.
4. A DFA state is accepting if its set contains an NFA accepting state.

### Run it on `(a|b)*abb`

**A** = ε-closure({0}). From 0: ε to 1 and 7. From 1: ε to 2 and 4. So **A = {0, 1, 2, 4, 7}**.

**A on a**: which states in A have an `a`-arrow? 2 →a→ 3 and 7 →a→ 8. move = {3, 8}. ε-closure: from 3 to 6, from 6 to 1 and 7, from 1 to 2 and 4. **B = {1, 2, 3, 4, 6, 7, 8}**.

**A on b**: only 4 →b→ 5. ε-closure({5}) = {5, 6, 1, 7, 2, 4}. **C = {1, 2, 4, 5, 6, 7}**.

**B on a**: 2→3, 7→8: {3, 8} again, closure is B. **B on b**: 4→5 and 8→9: closure of {5, 9} is **D = {1, 2, 4, 5, 6, 7, 9}**.

**C on a**: {3, 8} → B. **C on b**: {5} → C.

**D on a**: B. **D on b**: 4→5, 9→10: closure of {5, 10} is **E = {1, 2, 4, 5, 6, 7, 10}**.

**E on a**: B. **E on b**: {5} → C.

| DFA state | NFA states | on a | on b |
|---|---|---|---|
| → A | {0,1,2,4,7} | B | C |
| B | {1,2,3,4,6,7,8} | B | D |
| C | {1,2,4,5,6,7} | B | C |
| D | {1,2,4,5,6,7,9} | B | E |
| * E | {1,2,4,5,6,7,10} | B | C |

Five DFA states; only E contains 10, so only E accepts. Run `babb`: A →b→ C →a→ B →b→ D →b→ E. Accepted. Run `abab`: A →a→ B →b→ D →a→ B →b→ D. Not accepting. Correct: it does not end in `abb`.

<!-- risk: hand subset construction for (a|b)*abb; confirmed with a throwaway script (5 states, same transitions) -->

### How big can it get?

An NFA with n states can need up to 2ⁿ DFA states in the worst case (every subset). In practice, lexer NFAs blow up very little. The classic bad case is "the k-th symbol from the end is `a`", `(a|b)*a(a|b)^(k-1)`, which needs 2ᵏ DFA states.

### Where it goes wrong

- Forgetting to take the ε-closure *after* `move`. Then B would be {3, 8}, and everything after is wrong.
- Forgetting that ε-closure includes the states you started with.
- Stopping early: keep going until every DFA state has an entry for every symbol (or no arrow, which means a dead state).

**Check yourself**

<!-- q: idea=epsilon-closure type=apply -->
1. In the NFA for `(a|b)*abb`, what is ε-closure({6})?

<details>
<summary>Answer</summary>

{6, 1, 7, 2, 4}: from 6 to 1 and 7; from 1 to 2 and 4. States 3, 5, 8 are reached only by real symbols, so they are not in it.

</details>

<!-- q: idea=subset-construction type=predict wrong="the DFA has one state per NFA state" -->
2. Starting at A, which DFA state does the input `bbabb` end in? Is it accepted?

<details>
<summary>Answer</summary>

A →b→ C →b→ C →a→ B →b→ D →b→ E. It ends in E, so it is accepted, which is right: `bbabb` ends in `abb`.

</details>

## 2.6 Making the DFA as small as possible

<!-- teaches: dfa-minimization = DFA minimization, distinguishable states, partition refinement -->
Look at the table again: A and C have identical rows (B on a, C on b) and neither accepts. From either one, the future behaves the same for every input. They are twins, and keeping both wastes a state. **DFA minimization** merges all such twins, giving the unique smallest DFA for the language (Dragon Book 3.9.6).

Two states are **distinguishable** if some input string leads one to accept and the other not. Minimization merges every pair that is not distinguishable.

### The partition refinement method

1. Split states into two groups: accepting and non-accepting.
2. Inside each group, look at where each state goes on each symbol, in terms of *groups* (not states). States that go to different groups on some symbol are distinguishable: split them.
3. Repeat step 2 until no group splits.
4. Each final group is one state of the minimal DFA.

### Run it

Start: **{A, B, C, D}** (non-accepting) and **{E}** (accepting).

Round 1. For each state in {A, B, C, D}, which group does it reach on a, on b?

| State | on a → group | on b → group |
|---|---|---|
| A | B ∈ {ABCD} | C ∈ {ABCD} |
| B | B ∈ {ABCD} | D ∈ {ABCD} |
| C | B ∈ {ABCD} | C ∈ {ABCD} |
| D | B ∈ {ABCD} | **E ∈ {E}** |

D differs on b. New groups: **{A, B, C}**, **{D}**, **{E}**.

Round 2. In {A, B, C}: A on b → C (in {ABC}); B on b → D (in {D}); C on b → C (in {ABC}). B splits off: **{A, C}**, **{B}**, **{D}**, **{E}**.

Round 3. In {A, C}: both go to B on a and to {A, C} on b. No split. Done.

Minimal DFA: **4 states**, with A and C merged:

| State | on a | on b |
|---|---|---|
| → {A,C} | B | {A,C} |
| B | B | D |
| D | B | E |
| * E | B | {A,C} |

Read it as a meaning: {A,C} is "the last characters do not start `abb`", B is "just saw `a`", D is "just saw `ab`", E is "just saw `abb`". That reading is a good habit: if you can name what each state remembers, you probably have the right count.

### Dead states

If a DFA is partial (some state has no arrow for some symbol), first add a dead state that loops to itself and receives all missing arrows, then minimize. Exams that ask "number of states in the minimal DFA" usually count the dead state when the language needs one. For `a(a|b)*b`, the minimal complete DFA has 4 states, one of them dead (anything starting with `b` falls into it). Read the question's wording carefully; when unclear, count the dead state.

<!-- risk: minimal DFA for a(a|b)*b has 4 states including a dead state; confirmed by throwaway script -->

**Check yourself**

<!-- q: idea=dfa-minimization type=apply -->
1. A DFA over {0, 1} has states P (start), Q, R, with R accepting. P →0→ Q, P →1→ P, Q →0→ R, Q →1→ P, R →0→ R, R →1→ P. Is it already minimal?

<details>
<summary>Answer</summary>

Yes. Groups {P, Q} and {R}. P on 0 → Q (group {P,Q}); Q on 0 → R (group {R}). They differ, so P and Q split. All three are distinct: 3 states, already minimal. P means "last symbol was not 0", Q "one 0", R "at least two 0s at the end", so it accepts strings ending in `00`.

</details>

<!-- q: idea=dfa-minimization type=predict wrong="states with same accepting status are always merged" -->
2. Why can you not merge two non-accepting states just because both are non-accepting?

<details>
<summary>Answer</summary>

Because their futures may differ: from one of them a short input may lead to acceptance and from the other not. In the example, D and A are both non-accepting, but from D the input `b` accepts and from A it does not. The method splits on exactly that kind of difference.

</details>

## 2.7 Lex, input buffering and lexical errors

<!-- teaches: lex-tool = Lex, Flex -->
Nobody builds a real lexer by hand. **Lex** (and its free version **Flex**) takes a file of regular expressions with actions and generates the whole DFA in C (Dragon Book 3.5). A Lex file has three parts separated by `%%`:

```text
%{ C declarations %}
digit   [0-9]
letter  [A-Za-z]
%%
if                         { return IF; }
{letter}({letter}|{digit})* { yylval = install_id(); return ID; }
{digit}+                   { yylval = install_num(); return NUMBER; }
[ \t\n]+                   { /* skip white space */ }
%%
C helper functions
```

Two rules settle every ambiguity: **longest match** first, then **first rule listed** when two patterns match the same longest lexeme. That is why `if` must come before the identifier rule: both match `if` with length 2, and the earlier rule wins. Put the identifier rule first and every `if` becomes an `ID`. Note `ifx` is still an identifier: the identifier rule matches 3 characters, longer than `if`.

<!-- teaches: input-buffering = buffer pair, sentinel, lexemeBegin, forward -->
### Input buffering

Reading one character at a time from disk would be slow, and the lexer sometimes must look ahead. So it uses a **buffer pair**: two halves of N characters (N is one disk block, say 4096), reloaded alternately. Two pointers: `lexemeBegin` marks the start of the current lexeme; `forward` scans ahead. When a token is found, `lexemeBegin` jumps to `forward`.

Checking "am I at the end of a half?" on every character costs two tests. The trick is a **sentinel**: put a special `eof` character at the end of each half. Now the loop tests only "is this `eof`?", which is rare, and only then works out whether it is the end of a half (reload the other) or the true end of input.

<!-- teaches: lexical-error = lexical error -->
### Lexical errors

The lexer sees little context, so few errors are its to catch: an illegal character (`@`, `$` in C), an unterminated string or comment, a malformed number like `3.14.15` depending on the language. Recovery is usually **panic mode**: delete characters until a valid token can start. Other options: delete one character, insert one, replace one, or swap two adjacent characters.

> **GATE trap.** `fi (a == b)` is not a lexical error: `fi` is a perfectly good identifier. The parser (or the semantic analyzer, when `fi` is not a declared function) reports it.

**Check yourself**

<!-- q: idea=lex-tool type=predict wrong="the first rule always wins" -->
1. Lex rules in this order: `{letter}+ → ID`, then `while → WHILE`. What token does `while` produce? What does `whiles` produce?

<details>
<summary>Answer</summary>

`while` produces `ID`: both rules match all 5 characters, and on a tie the first-listed rule wins. `whiles` produces `ID` too, but for a different reason: the ID rule matches 6 characters, longer than the keyword's 5. The fix is to list keyword rules before the identifier rule.

</details>

## 2.8 Practice: build a scanner by hand

You can now name tokens, lexemes and patterns, count tokens with maximal munch, write regular definitions, turn a regular expression into an NFA, the NFA into a DFA, and shrink the DFA. These tasks climb from a count to a complete scanner design.

**Revise this**

- Count tokens in a C statement: delete comments, longest match, list then count (§2.2).
- Write a regular definition for identifiers and numbers (§2.3).
- Build a Thompson NFA and count its states (§2.4).
- Compute ε-closures and run the subset construction to a full Dtran table (§2.5).
- Minimize a DFA by partition refinement, adding a dead state when needed (§2.6).
- Say which Lex rule wins: longest match, then first listed (§2.7).

<!-- q: idea=token-counting type=apply -->
**Task 1 (guided).** Count the tokens in `int max(int x, int y) { return x > y ? x : y; }`.

<details>
<summary>Answer</summary>

`int | max | ( | int | x | , | int | y | ) | { | return | x | > | y | ? | x | : | y | ; | }`: **20 tokens**. `?` and `:` are two separate tokens; the conditional operator is not one lexeme.

</details>

<!-- q: idea=subset-construction type=apply -->
**Task 2 (guided).** Using the Dtran table of §2.5, trace `aabb` and `abba`. Which is accepted?

<details>
<summary>Answer</summary>

`aabb`: A →a→ B →a→ B →b→ D →b→ E. Accepted. `abba`: A →a→ B →b→ D →b→ E →a→ B. Ends in B, rejected: it ends in `bba`, not `abb`.

</details>

<!-- q: idea=subset-construction type=apply unseen="second-last symbol is a" -->
**Task 3 (on your own).** For `(a|b)*a(a|b)` (strings whose second-last symbol is `a`), how many states does the minimal DFA have? Name what each remembers.

<details>
<summary>Answer</summary>

**4 states.** The machine must remember the last two symbols: `bb` (or start), `ba`, `ab`, `aa`. Accepting states are those where the second-last symbol was `a`: `ab` and `aa`. This is the k = 2 case of "k-th from the end is `a`", which needs 2ᵏ = 4 states. Thompson's NFA for it has 14 states, and the subset construction produces 5 before minimizing.

</details>

<!-- q: idea=dfa-minimization type=apply unseen="ends-in-01 DFA" -->
**Task 4 (on your own).** Minimize: states 1 (start) to 5 over {0,1}, accepting {3, 5}. 1 →0→ 2, 1 →1→ 4; 2 →0→ 2, 2 →1→ 3; 3 →0→ 2, 3 →1→ 4; 4 →0→ 5, 4 →1→ 4; 5 →0→ 2, 5 →1→ 3.

<details>
<summary>Answer</summary>

Start: {1, 2, 4} and {3, 5}.

Round 1, group {1,2,4}: 1 → (2: N, 4: N); 2 → (2: N, 3: A); 4 → (5: A, 4: N). All three differ: {1}, {2}, {4}. Group {3,5}: 3 → (2, 4); 5 → (2, 3). On 1, 3 goes to {4} and 5 goes to {3,5}: split.

Nothing merges: **5 states, already minimal**. Hand-built DFAs in exams are often already minimal; the method proves it, so do not assume a merge must happen.

</details>

<!-- q: idea=lex-tool type=decide -->
**Task 5 (on your own).** A Lex file lists `"="` → ASSIGN before `"=="` → EQ. Does the order matter for the input `a == b`? Explain.

<details>
<summary>Answer</summary>

No. Longest match is applied before rule order. On `==`, the EQ rule matches 2 characters and ASSIGN only 1, so EQ wins whatever the order. Rule order only breaks ties between matches of the same length.

</details>

<!-- q: idea=thompson-construction type=build unseen="identifier scanner" -->
**Task 6 (chapter project).** Design the scanner for `id → letter (letter | digit)*` over the two-symbol alphabet {L, D} (L stands for any letter, D for any digit): build the Thompson NFA, the subset DFA and the minimal DFA. You are done when every box on the checklist is yes.

<!-- checklist: id=id-scanner -->
- [ ] The NFA has exactly one start and one accepting state.
- [ ] The star part has an ε-arrow that skips it entirely.
- [ ] Every DFA state lists its set of NFA states.
- [ ] Every DFA state has a transition (or a dead state) on both L and D.
- [ ] The minimal DFA has 3 states, one of them dead.
- [ ] The string `D` is rejected and `LDL` is accepted.

<details>
<summary>Answer</summary>

NFA (Thompson): 0 →L→ 1 (the first letter). Then `(L|D)*` glued to 1: 1 →ε→ 2 and 1 →ε→ 8; 2 →ε→ 3, 2 →ε→ 5; 3 →L→ 4; 5 →D→ 6; 4 →ε→ 7, 6 →ε→ 7; 7 →ε→ 2, 7 →ε→ 8. Accepting: 8. That is 9 states.

Subset construction:
- A = ε-closure({0}) = {0}.
- A on L: {1} → closure {1, 2, 3, 5, 8} = B (accepting). A on D: nothing: dead.
- B on L: {4} → closure {4, 7, 2, 3, 5, 8} = C (accepting). B on D: {6} → closure {6, 7, 2, 3, 5, 8} = D (accepting).
- C on L → C, C on D → D, D on L → C, D on D → D.

Minimization (with dead state X): non-accepting {A, X}, accepting {B, C, D}. A on L → accepting, X on L → X: split. B, C, D all go to accepting states on both symbols: they merge. Minimal: **3 states**: start, "inside an identifier" (accepting, loops on L and D), and dead. `D` goes start → dead: rejected. `LDL` stays in the accepting state: accepted.

</details>
