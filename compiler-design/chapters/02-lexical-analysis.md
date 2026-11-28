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

In chapter 1 the first desk turned `position = initial + rate * 60` into seven tokens. That looked easy because the line was tidy. Real source code is not: it has comments, tabs, `>=` that must not be read as `>` then `=`, strings containing spaces, and `x+++++y` written by someone who wants to watch the world burn. This chapter is about the first phase, the word chopper, properly called the **lexical analyzer** (or lexer, or scanner), and exactly how it decides where one word ends and the next begins (Dragon Book 3.1).

The word chopper reads letters one at a time and cuts out words. Most of the time a space or a symbol tells it where to cut. The picture breaks in one place, and that place is the whole interest of this chapter: sometimes the chopper cannot know whether the word is finished until it has *peeked* at the next letter.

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

Keywords like `if` usually get one token each, because the parser needs to know exactly which keyword it is. Operators are often grouped (`relop`) with the attribute saying which one. The parser only ever looks at the token name; the attribute rides along for later desks.

### The running line, one cut at a time

Here is what the lexer holds at each moment while it chops `position = initial + rate * 60`. "Lexeme so far" is the characters it has collected since the last cut.

| It reads | Lexeme so far | What it decides | Token out | Notebook |
|---|---|---|---|---|
| `p` ... `n` | `position` | still letters: keep going | | |
| space | `position` | a space cannot be part of a name: cut | `<id,1>` | finds line 1 `position` |
| space, `=` | `=` | `=` alone, or the start of `==`? peek: next is a space | `<=>` | |
| `i` ... `l`, space | `initial` | cut at the space | `<id,2>` | finds line 2 `initial` |
| `+` | `+` | peek: a space, so not `++` or `+=` | `<+>` | |
| `r` ... `e`, space | `rate` | cut at the space | `<id,3>` | finds line 3 `rate` |
| `*` | `*` | peek: a space, so not `*=` | `<*>` | |
| `6`, `0`, end | `60` | digits end at the end of the line | `<number,60>` | |

Chapter 1 wrote the last token as just `<60>`; written in full it is `<number,60>`, a token name and a value. Notice three things. The spaces never become tokens; they only mark where to cut. Every single-character operator still needed a peek, because C has `==`, `++`, `+=` and `*=`. And the notebook gained nothing: the declaration `float position, initial, rate;` (§1.4) had already entered the three names, in order of first appearance, which is exactly why `rate` is `id 3`; here the lexer only looks each name up.

### Watch the peek matter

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

**Change one thing.** Type `count > = 10` with a space in the middle. Now the peek after `>` sees a space, so `>` is cut alone, and `=` becomes a separate assignment token: 13 tokens, `... <id,count> <relop,GT> <=> <number,10> ...`. The lexer is perfectly happy. The parser is not: "greater than, assign" makes no sense, and the error is reported there. So spaces usually do not matter (`total=total+1;` gives the same 6 tokens as `total = total + 1;`) but where a space splits what would have been one token, it changes the stream. The same is true of `int x` (3 tokens with the `;`) against `intx` (2: one identifier and the `;`).

### Why a separate desk at all?

Could the parser not just read characters? It could, but:

1. **Simpler design.** The parser's grammar would have to describe spaces and comments everywhere; with a lexer it never sees them.
2. **Speed.** Reading characters takes a large share of compile time, because every character is touched. A dedicated scanner with special buffering (later in this chapter) makes that fast (Dragon Book 3.1.1, 3.2.1).
3. **Portability.** Odd character sets or input devices are handled in one place.

What it costs is one more interface: the lexer and the parser must agree on the list of token names, and a change to the language (a new operator `**`, say) touches both desks.

### Where it goes wrong

The classic mistake is to confuse lexeme and token. In `total = total + 1`, there are two lexemes `total`, but they produce two tokens of the *same* token name `id` with the *same* attribute (both point to the one symbol-table entry for `total`). When an exam says "how many tokens", it means how many token occurrences, so both count.

The second mistake is to assume the lexer knows grammar. It does not. `if if if` is three perfectly good `if` tokens; the parser will object later. Likewise `fi (x)` gives an identifier `fi`, not a misspelt keyword: the lexer has no idea what you meant.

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

<!-- q: idea=token type=apply -->
3. Write the full token stream, with attributes, for `rate=rate*2;` if `rate` is already line 3 of the notebook. Does the notebook change?

<details>
<summary>Answer</summary>

`<id,3> <=> <id,3> <*> <number,2> <;>`: six tokens, no spaces needed because every cut is forced by a change from letters to a symbol. The notebook does not change: the lexer looks `rate` up, finds line 3, and hands back the same pointer twice.

</details>

## 2.2 Counting tokens like a GATE examiner

<!-- teaches: token-counting = maximal munch -->
"How many tokens are in the following C statement?" is one of the most reliable one-mark questions in GATE. It looks like a gift and it is, as long as you follow a fixed procedure instead of eyeballing. Examiners like it because it tests three ideas in one line: what a token is, what the lexer throws away, and how the chopper decides where to cut when two cuts are possible.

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

### Maximal munch, one character at a time

The rule "take the longest" sounds obvious until you watch it on a nasty input. Here is the chopper on `x+++++y`, with what it holds at each step:

| Step | Rest of input | Longest token that fits | Why not longer | Token out |
|---|---|---|---|---|
| 1 | `x+++++y` | `x` | `x+` is not a token | `x` |
| 2 | `+++++y` | `++` | `+++` is not a C operator | `++` |
| 3 | `+++y` | `++` | same again | `++` |
| 4 | `+y` | `+` | `+y` is not a token | `+` |
| 5 | `y` | `y` | end of input | `y` |

```text
x | ++ | ++ | + | y
```

**5 tokens.** Notice step 3. A human sees that `x++ ++` cannot work (you cannot increment the result of `x++`) and would like the chopper to cut `x++ + ++y` instead. The chopper never looks back and never asks the parser; it takes the longest piece and moves on. You can see the consequence in a real compiler. gcc 13.3 on `return x+++++y;` says:

```text
error: lvalue required as increment operand
```

The complaint does not come from the lexer. The lexer happily produced `x ++ ++ + y`; a later phase found that the second `++` has nothing it can increment.

**Change one thing.** Type `x++ + ++y`, with spaces. Now step 3 sees `+ ++y`: the space stops the chopper after one `+`, then `++` and `y` follow. Still 5 tokens, `x | ++ | + | ++ | y`, but a different 5, and gcc compiles this line without complaint. The count is the same; the cut points moved. When an exam asks only for the count, both give 5; when it asks which tokens, the spaces decide.

Similarly, `a = b+++c;` gives `a | = | b | ++ | + | c | ;`, which is **7 tokens**, read as `(b++) + c`.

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

### Worked example 3: comments and odd constants

```c
int /* comment */ x = 10; // hi
float f = 3.14e-2; char c = '\n';
```

First line: the comment vanishes, the `// hi` vanishes: `int | x | = | 10 | ;` is 5. Second line: `float | f | = | 3.14e-2 | ; | char | c | = | '\n' | ;` is 10. Total **15 tokens**.

### Worked example 4: comment marks that are not comments

Step 1 of the procedure says "delete comments". It does not say "delete everything that looks like a comment":

```c
printf("// %d /* */", x); // done
```

The `//` and `/* */` inside the quotes are just characters of a string literal; the chopper is inside a string when it meets them, and inside a string only a closing `"` ends the token. The `// done` after the `;` is a real comment. So:

```text
printf | ( | "// %d /* */" | , | x | ) | ;
```

**7 tokens.** The order matters: the chopper meets the `"` first, so the string wins. Delete comments before you find the strings and you chop the string in half, with nonsense left over.

### Worked example 5: a full exam-size program

Here is the size GATE and semester papers actually use. Do it with the procedure, one line of the program per line of your list:

```c
int main() {
    /* compute sum */
    int i, sum = 0;
    for (i = 0; i < 10; i++)
        sum += i;          // add
    printf("sum = %d\n", sum);
    return 0;
}
```

```text
int | main | ( | ) | {                                   5
(comment: nothing)                                      0
int | i | , | sum | = | 0 | ;                           7
for | ( | i | = | 0 | ; | i | < | 10 | ; | i | ++ | )  13
sum | += | i | ;                                        4
printf | ( | "sum = %d\n" | , | sum | ) | ;             7
return | 0 | ;                                          3
}                                                       1
```

5 + 0 + 7 + 13 + 4 + 7 + 3 + 1 = **40 tokens**. The places marks are lost: the two `;` inside the `for` header (they are tokens like any other `;`), `+=` and `++` (one each), the `\n` inside the string (part of the one string token, not a separate character), and the final `}`. Writing the list line by line also gives you a check: if your total is off, recount one line, not the whole program.

### Why the chopper is greedy

Why not let the lexer try both cuts of `x+++++y` and keep the one the parser likes? Because then the lexer would need the parser's opinion before it could hand over a single token, and the parser needs tokens before it can have an opinion. The two desks would wait on each other, and every ambiguous spot would mean trying, failing and going back. Greedy cutting needs no such conversation: one look at the next character, one decision, never undone. That keeps the lexer fast and simple, and it makes the token stream depend only on the text, so every compiler for the language chops the same way.

The price is the handful of cases where the greedy cut is not the one a human wanted, like `x+++++y` and the comment trap below. Language designers accept that, and programmers learn to put a space in.

### When it goes wrong

The mistake that really bites happens the other way round, when a comment starts where you did not mean one. You want to divide `b` by the value `p` points at:

```c
a = b/*p;
```

Maximal munch reads `/*` as one token-starter, the opening of a comment, and the rest of the file is swallowed until some later `*/`. If there is none, gcc 13.3 reports:

```text
error: unterminated comment
```

Writing `a = b / *p;` gives the 7 tokens you meant: `a | = | b | / | * | p | ;`. The lexer did nothing wrong; it was greedy, as always.

The other usual slips in exams:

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

<!-- q: idea=token-counting type=predict wrong="the lexer cuts where the program makes sense" -->
3. Count the tokens in `a = b---c;` and say how C will read the expression.

<details>
<summary>Answer</summary>

`a | = | b | -- | - | c | ;`: **7 tokens**. The chopper takes `--` first (longest), then only `-` is left before `c`. So it means `(b--) - c`, never `b - (--c)`, whatever the programmer hoped.

</details>

## 2.3 Regular expressions and regular definitions

<!-- teaches: regular-definition = regular expression, regular definition -->
To build a lexer, each pattern must be written precisely: "a letter followed by letters or digits" is fine for a person, useless for a program. You met **regular expressions** in automata theory: `|` for "or", juxtaposition for "followed by", `*` for "zero or more", plus parentheses. Shorthands: `r+` (one or more), `r?` (zero or one), `[a-z]` (any character in the range).

A real pattern for identifiers written as one regular expression is unreadable. So we give names to pieces and build up, like defining helper functions. That is a **regular definition** (Dragon Book 3.3.4):

```text
letter_  →  [A-Za-z_]
digit    →  [0-9]
id       →  letter_ ( letter_ | digit )*
digits   →  digit+
number   →  digits ( . digits )? ( E [+-]? digits )?
```

Each name may use only names defined above it, so there is no recursion. That is what keeps them regular: you could paste every name's definition into the line that uses it and get one (long) plain regular expression. Recursion, such as balanced parentheses, cannot be pasted away like that, and needs a grammar (chapter 3).

Test `id` on `rate`: `letter_` takes `r`, then the starred part takes `a`, `t`, `e` one at a time, each a `letter_`. Accepted. On `9x`: the first character must be a `letter_`, and `9` is a digit, so `id` does not match at all. That is why the exam answer for `int 9x;` in §1.1 blames the lexer.

Test `number` on `6.02E23`: `digits` matches `6`; `( . digits )?` matches `.02`; `( E [+-]? digits )?` matches `E23` with no sign. Accepted. On `6.`: after `6`, the `.` must be followed by digits, and it is not, so only `6` matches, and the `.` is left for the next token.

### One mistake

Writing `id → letter_ (letter_ | digit)` without the star: that accepts exactly two characters. `x1` passes, so a quick test looks fine; then `rate` fails, because after `ra` the pattern is used up and `te` is left over. The `*` is what lets identifiers be any length.

**Check yourself**

<!-- q: idea=regular-definition type=apply wrong="the exponent sign is required" -->
1. Which of these does `number` above accept as one whole token: `42`, `3.`, `1E-5`, `.5`, `2.5E`?

<details>
<summary>Answer</summary>

`42` yes. `3.` no (only `3` matches; the dot needs digits after it). `1E-5` yes (the sign is optional, and `-` is allowed). `.5` no (the pattern must start with digits). `2.5E` no (only `2.5` matches; `E` needs digits after it). C itself accepts `3.` and `.5`, so a real C lexer uses a more generous pattern.

</details>

<!-- q: idea=regular-definition type=fix -->
2. A student writes `hexnum → 0x digit+` to accept C hex constants such as `0x1F`. Which of `0x10`, `0x1F`, `0xff` does it accept, and what is the fix?

<details>
<summary>Answer</summary>

Only `0x10`: `digit` is `[0-9]`, so `F` and `f` stop the match. Fix: define `hexdigit → [0-9A-Fa-f]` and write `hexnum → 0 ( x | X ) hexdigit+`, which also accepts the capital `0X` that C allows.

</details>

## 2.4 From a regular expression to an NFA

You have patterns written as regular expressions. A machine cannot "run" a regular expression; it runs an automaton. So the lexer generator turns each pattern into a finite automaton. The first step builds an NFA, because building an NFA from a regular expression is completely mechanical: no cleverness, no guessing, just rules applied in order.

### Lego bricks: Thompson's construction

<!-- teaches: thompson-construction = Thompson's construction, epsilon transition -->
**Thompson's construction** (Dragon Book 3.7.4) builds the NFA the way you build with Lego: there is one brick for each basic piece, and one rule for gluing for each operator. Every brick has exactly one start state and one accepting state, so they always glue cleanly. The glue is the **ε-transition** (epsilon), a move the machine may take without reading any input.

1. **For ε**: start →ε→ accept.
2. **For a symbol `a`**: start →a→ accept.
3. **For `s | t`**: a new start with ε-arrows into the starts of N(s) and N(t); ε-arrows from both of their accepting states to a new accept. Two new states.
4. **For `st`**: glue N(s)'s accepting state to N(t)'s start; they become one state. No new states.
5. **For `s*`**: a new start and a new accept. ε from new start to N(s)'s start; ε from N(s)'s accept back to N(s)'s start (to repeat); ε from N(s)'s accept to the new accept; and ε from the new start straight to the new accept (to allow zero repetitions). Two new states.

The Lego picture breaks in one place: real bricks keep their shape, but rule 4 melts two bricks together, so the result has fewer states than the bricks you started with.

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch2rev/check.py: Fig. 2.4a NFA has 11 states, finger sets for abb and ba match, no-skip NFA = (a|b)+abb; numbering matches Dragon Book Fig. 3.34" h=67ff5f29 -->

### Running the NFA by hand

An NFA does not sit in one state. Put a finger on every state it could be in; each input symbol moves all the fingers at once, and after each move every finger slides along any ε-arrows it can, for free. Here is `abb`:

| Input so far | Fingers move on the symbol to | After sliding along ε, the fingers are on |
|---|---|---|
| (none) | | {0, 1, 2, 4, 7} |
| `a` | 2 →a→ 3, 7 →a→ 8: {3, 8} | {1, 2, 3, 4, 6, 7, 8} |
| `ab` | 4 →b→ 5, 8 →b→ 9: {5, 9} | {1, 2, 4, 5, 6, 7, 9} |
| `abb` | 4 →b→ 5, 9 →b→ 10: {5, 10} | {1, 2, 4, 5, 6, 7, 10} |

A finger is on 10, so `abb` is accepted. Read the first row carefully, because it is where most hand runs go wrong: before any input, the fingers already spread from 0 to 1 and 7, and from 1 to 2 and 4. Change the input to `ab` and you stop after the third row: no finger on 10, rejected. Every row is a set of states, and the next section builds the DFA from exactly these sets.

### Where it goes wrong: the missing skip arrow

The most common slip is forgetting the `0 → 7` ε-arrow for the star. Delete it and run `abb` again. Now the start fingers are only {0, 1, 2, 4}, without 7. On `a`, only 2 →a→ 3 moves; after sliding, the fingers are {1, 2, 3, 4, 6, 7}, and 8 is missing because 7 was not there to take the `a`. On `b` only 4 →b→ 5 moves, and 9 is never reached. `abb` is rejected. `aabb` is still accepted, because the first `a` goes round the loop and the second reaches 8. So the broken NFA quietly means `(a|b)+abb`: it demands at least one symbol before the `abb`. The symptom in a scanner is that the shortest legal word is refused while longer ones work. Check any star by asking "can I skip it entirely?"

### Counting states without drawing: a GATE numerical

Each symbol brick has 2 states, each `|` and each `*` adds 2, and each concatenation merges 2 states into 1. So:

states = 2 × (symbols) + 2 × (number of `|` and `*`) − (number of concatenations)

For `(a|b)*abb`: 5 symbols give 10, one `|` and one `*` give 4 more (14), three concatenations take 3 away: **11**, as drawn. For `a(a|b)*b`: 4 symbols give 8, one `|` and one `*` give 12, two concatenations give **10**. Both agree with a throwaway program that builds the NFA.

Some textbooks glue a concatenation with an ε-arrow instead of merging the states. Then nothing is subtracted: `(a|b)*abb` has 14 states and `a(a|b)*b` has 12. If an exam's figure shows ε-arrows between concatenated parts, count that way; otherwise use the Dragon Book's merge.

### Why build it this way?

You could draw a smaller NFA for `(a|b)*abb` by hand: state 0 loops on `a` and `b`, then 0 →a→ 1 →b→ 2 →b→ 3, four states and no ε at all (Dragon Book Fig. 3.24). Thompson's version has eleven. The point is that the hand version needed you to *understand* the pattern, and a lexer generator facing a hundred patterns cannot. Thompson's rules never need understanding: every operator is handled the same way wherever it appears, and because every brick has one way in and one way out, gluing can never go wrong. The price is size: many states and many ε-arrows, which the next two sections remove.

### Properties worth memorizing

- The NFA has **at most twice as many states** as the regular expression has symbols and operators, because each step adds at most two states.
- Exactly one start and one accepting state. The accepting state has no outgoing arrows.
- Each state has either one arrow on a real symbol, or at most two ε-arrows.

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

<!-- q: idea=thompson-construction type=apply -->
3. In the NFA of Figure 2.4a, run `ba`. Which states are the fingers on at the end, and is it accepted?

<details>
<summary>Answer</summary>

Start {0, 1, 2, 4, 7}. On `b`, only 4 →b→ 5; sliding gives {1, 2, 4, 5, 6, 7}. On `a`, 2 →a→ 3 and 7 →a→ 8; sliding gives {1, 2, 3, 4, 6, 7, 8}. No finger on 10: rejected. Notice it is the same set as after `a` alone: the NFA only cares how much of `abb` it has just seen.

</details>

## 2.5 From an NFA to a DFA

An NFA is easy to build but awkward to run: in state 0 of the NFA above, on input `a`, where are you? Possibly several places at once, plus wherever ε-arrows lead. You saw this in §2.4: running it by hand meant carrying a whole *set* of fingers. A DFA has exactly one next state for every input, so it runs in a simple loop: one table lookup per character, nothing to carry. The **subset construction** turns an NFA into a DFA whose states are *sets* of NFA states: the set of everywhere the NFA could be (Dragon Book 3.7.1). The finger sets from §2.4 were DFA states in disguise; the construction just finds all of them, once, ahead of time.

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

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch2rev/check.py: subset construction on Fig. 2.4a gives the same 5 sets and Dtran; babb, abab, bbabb, aabb, abba traces match" h=d9f87798 -->

### A second run, exam size

Exams often ask for the whole subset construction on a small pattern, so do one start to finish. Thompson's NFA for `a*b` has 5 states: 0 is the star's new start, 1 →a→ 2 is the `a` brick, 3 is the star's accept merged with the start of the `b` brick, and 3 →b→ 4, with 4 accepting. The ε-arrows are 0→1, 0→3 (skip), 2→1 (repeat) and 2→3.

- A = ε-closure({0}) = {0, 1, 3}.
- A on `a`: 1 →a→ 2, closure {1, 2, 3} = B. A on `b`: 3 →b→ 4, closure {4} = C, accepting.
- B on `a`: again {2}, so B. B on `b`: {4}, so C.
- C has no arrows at all. Every symbol from C leads nowhere: a dead state, if the question wants a complete DFA.

Three DFA states (four with the dead one), and only C accepts. Notice that A and B have the same row. Keep that in mind for the next section.

### What each DFA state remembers

Look at what sets each state apart. Every set contains 1, 2, 4 and 7, the "still inside `(a|b)*`" states, because the NFA can always be in the loop. The difference is the one extra state: B has 8 ("I have just seen `a`"), D has 9 ("I have just seen `ab`"), E has 10 ("I have just seen `abb`"). A and C have none of 8, 9, 10: they remember nothing useful. A is the start; C is where you land after a `b` that spoils everything. Hold on to that observation about A and C; §2.6 cashes it in.

### Change one thing: start from a smaller NFA

The DFA you get depends on the NFA you feed in. Take the 4-state hand NFA from §2.4: 0 →a→ 0, 0 →b→ 0, 0 →a→ 1, 1 →b→ 2, 2 →b→ 3, with 3 accepting. It has no ε-arrows, so every ε-closure is just the set itself, and the construction is quick:

| DFA state | NFA states | on a | on b |
|---|---|---|---|
| → A | {0} | B | A |
| B | {0,1} | B | C |
| C | {0,2} | B | D |
| * D | {0,3} | B | A |

Four states this time, not five, for the same language. Same meaning as before: B "just saw `a`", C "just saw `ab`", D "just saw `abb`". The subset construction is faithful, not clever: it keeps whatever redundancy the NFA had. Removing it is a separate step.

### Where it goes wrong: closing too early

The usual slip is forgetting the ε-closure *after* `move`. Do that and watch the damage. A is still {0, 1, 2, 4, 7} (you remembered the closure at the start). A on `a` gives move = {3, 8}, and without the closure B is just **{3, 8}**. B on `a`: neither 3 nor 8 has an `a`-arrow, so there is no move at all. B on `b`: 8 →b→ 9, so the next state is {9}, then on `b` again {10}.

| DFA state | NFA states | on a | on b |
|---|---|---|---|
| → A | {0,1,2,4,7} | {3,8} | {5} |
| {3,8} | {3,8} | (none) | {9} |
| {5} | {5} | (none) | (none) |
| {9} | {9} | (none) | {10} |
| * {10} | {10} | (none) | (none) |

This machine accepts `abb` and nothing else. `aabb`, `babb`, every longer word: rejected, because once a finger leaves the loop it can never get back, and getting back was exactly what the closure did. The symptom, in a scanner, is a pattern that works on the shortest test word and fails on everything real. The cure is mechanical: every `move` is followed by a closure, no exceptions.

Two smaller slips: forgetting that ε-closure includes the states you started with; and stopping early, before every DFA state has an entry for every symbol (or no arrow, which means a dead state).

### How big can it get, and why pay for it?

An NFA with n states can need up to 2ⁿ DFA states in the worst case (every subset). In practice, lexer NFAs blow up very little. The classic bad case is "the k-th symbol from the end is `a`", `(a|b)*a(a|b)^(k-1)`, which needs 2ᵏ DFA states: the machine must remember the last k symbols, and there are 2ᵏ possibilities. For k = 3 a 4-state NFA becomes an 8-state DFA, and no smaller DFA exists.

So why convert at all? Because the conversion is paid once, when the lexer is *generated*, and the running lexer then pays one table lookup per character of every program it ever reads. Simulating the NFA directly would mean carrying a set of fingers and computing a closure at every character, forever. A slower build in exchange for a fast loop is the right trade for a program that will read millions of characters.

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

<!-- q: idea=subset-construction type=apply -->
3. Run `abbab` and then `abbabb` on the 4-state DFA built from the hand NFA. Which is accepted?

<details>
<summary>Answer</summary>

`abbab`: A →a→ B →b→ C →b→ D →a→ B →b→ C. Ends in C, rejected. `abbabb`: one more `b`, C →b→ D, accepted. After reaching D the `a` sends the machine back to B, "just saw `a`", because a new `abb` could be starting.

</details>

## 2.6 Making the DFA as small as possible

<!-- teaches: dfa-minimization = DFA minimization, distinguishable states, partition refinement -->
Look at the table of §2.5 again: A and C have identical rows (B on a, C on b) and neither accepts. From either one, the future behaves the same for every input. They are twins, and keeping both wastes a state. You also saw that starting from a different NFA gave four states instead of five for the same language. So which count is "right"? **DFA minimization** answers that: it merges all twins, giving the unique smallest DFA for the language (Dragon Book 3.9.6). Whatever NFA you started from, minimization lands on the same machine.

Two states are **distinguishable** if some input string leads one to accept and the other not. Minimization merges every pair that is not distinguishable.

Think of each state as a person who will answer "accept" or "reject" to every possible future input. Two people who will give the same answer to every question are, for the machine's purposes, the same person. The picture breaks only in that you cannot ask them every question (there are infinitely many strings), so the method below finds the differences cleverly instead.

### The partition refinement method

0. Remove every state that cannot be reached from the start state. It can never affect any answer, but it can stop real twins from merging.
1. Split states into two groups: accepting and non-accepting.
2. Inside each group, look at where each state goes on each symbol, in terms of *groups* (not states). States that go to different groups on some symbol are distinguishable: split them.
3. Repeat step 2 until no group splits.
4. Each final group is one state of the minimal DFA.

Why does step 2 work? If two states go to different groups on `b`, then the string "`b` followed by whatever already tells those groups apart" tells the two states apart. Each round finds differences one symbol longer than the round before.

### Run it

Start: **{A, B, C, D}** (non-accepting) and **{E}** (accepting). All five are reachable from A, so step 0 removes nothing.

Round 1. For each state in {A, B, C, D}, which group does it reach on a, on b?

| State | on a → group | on b → group |
|---|---|---|
| A | B ∈ {ABCD} | C ∈ {ABCD} |
| B | B ∈ {ABCD} | D ∈ {ABCD} |
| C | B ∈ {ABCD} | C ∈ {ABCD} |
| D | B ∈ {ABCD} | **E ∈ {E}** |

D differs on b. New groups: **{A, B, C}**, **{D}**, **{E}**. The string that tells D apart from the others is just `b`: from D it accepts, from A, B and C it does not.

Round 2. In {A, B, C}: A on b → C (in {ABC}); B on b → D (in {D}); C on b → C (in {ABC}). B splits off: **{A, C}**, **{B}**, **{D}**, **{E}**. The telling string is now `bb`, one longer.

Round 3. In {A, C}: both go to B on a and to {A, C} on b. No split. Done.

Minimal DFA: **4 states**, with A and C merged:

| State | on a | on b |
|---|---|---|
| → {A,C} | B | {A,C} |
| B | B | D |
| D | B | E |
| * E | B | {A,C} |

Read it as a meaning: {A,C} is "the last characters do not start `abb`", B is "just saw `a`", D is "just saw `ab`", E is "just saw `abb`". That reading is a good habit: if you can name what each state remembers, you probably have the right count.

Now compare with the 4-state DFA that §2.5 built from the hand NFA: {0} behaves like {A,C}, {0,1} like B, {0,2} like D, {0,3} like E, with exactly the same arrows. Two different roads, one minimal machine. That is the "unique" in "unique smallest DFA", and it is why exam answers can be checked: there is only one right count.

### A GATE numerical: the unreachable state

A DFA over {0, 1} has five states, start q0, accepting {q2, q3, q4}:

| State | on 0 | on 1 |
|---|---|---|
| → q0 | q1 | q2 |
| q1 | q1 | q4 |
| * q2 | q1 | q2 |
| * q3 | q2 | q3 |
| * q4 | q1 | q4 |

How many states does the minimal DFA have?

**Step 0.** From q0 you reach q1 and q2; from those, q4. Nothing ever leads to q3: it is unreachable. Remove it.

**Step 1.** Non-accepting {q0, q1}, accepting {q2, q4}.

**Step 2.** In {q0, q1}: both go to q1 on 0 (group {q0, q1}) and to an accepting state on 1 (q2 or q4, both in {q2, q4}). No split. In {q2, q4}: both go to q1 on 0 and to themselves on 1, inside {q2, q4}. No split. Done.

**Answer: 2 states.** One means "the last symbol was 1" (accepting), the other "it was not". The language is "binary strings ending in 1", which a throwaway program confirmed for every string up to length 6.

Now make the usual mistake: skip step 0. Then q3 joins the accepting group, {q2, q3, q4}. In round 1, q3 on 0 goes to q2 (accepting), while q2 and q4 on 0 go to q1 (non-accepting). q3 splits off and never merges: the answer comes out as **3 states**, and it is wrong. A state nobody can visit made a twin look different. The exam options will include 3; that is exactly why.

### Dead states

If a DFA is partial (some state has no arrow for some symbol), first add a dead state that loops to itself and receives all missing arrows, then minimize. Exams that ask "number of states in the minimal DFA" usually count the dead state when the language needs one. For `a(a|b)*b`, the minimal complete DFA has 4 states, one of them dead (anything starting with `b` falls into it). Read the question's wording carefully; when unclear, count the dead state.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch2rev/check2.py (auto.py): a(a|b)*b subset DFA 4 states, partial; minimal complete DFA 4 states with dead state added" h=86594e92 -->

### Why bother?

A lexer's DFA is stored as a table with one row per state and one column per character (often 128 or 256 columns). Every state removed is a whole row saved, and a lexer for a real language has a great many states before minimization. The work happens once, when the lexer is generated; the saving is in every copy of the compiler. It also gives a clean test: two regular expressions describe the same language exactly when their minimal DFAs are the same machine.

**Check yourself**

<!-- q: idea=dfa-minimization type=apply -->
1. A DFA over {0, 1} has states P (start), Q, R, with R accepting. P →0→ Q, P →1→ P, Q →0→ R, Q →1→ P, R →0→ R, R →1→ P. Is it already minimal?

<details>
<summary>Answer</summary>

Yes. Groups {P, Q} and {R}. P on 0 → Q (group {P,Q}); Q on 0 → R (group {R}). They differ, so P and Q split. All three are distinct: 3 states, already minimal. P means "last symbol was not 0", Q "one 0", R "at least two 0s at the end", so it accepts strings ending in `00`.

</details>

<!-- q: idea=dfa-minimization type=apply wrong="the dead state is never counted" -->
2. Minimize the DFA for `a*b` from §2.5 (A, B, C, plus the dead state). How many states remain, and what does each remember?

<details>
<summary>Answer</summary>

Groups: accepting {C}, non-accepting {A, B, dead}. On `a`, A and B go to B (non-accepting group) and dead goes to dead (same group); on `b`, A and B go to C (accepting) but dead goes to dead (non-accepting). So dead splits off. A and B then agree on both symbols for good: they merge. **3 states**: "only `a`s so far" (start), "just read the `b`" (accepting), and dead. Leaving the dead state out gives 2, which is the answer only if the question asks for a partial DFA.

</details>

<!-- q: idea=dfa-minimization type=predict wrong="states with same accepting status are always merged" -->
3. Why can you not merge two non-accepting states just because both are non-accepting?

<details>
<summary>Answer</summary>

Because their futures may differ: from one of them a short input may lead to acceptance and from the other not. In the example, D and A are both non-accepting, but from D the input `b` accepts and from A it does not. The method splits on exactly that kind of difference.

</details>

## 2.7 Lex, input buffering and lexical errors

<!-- teaches: lex-tool = Lex, Flex -->
Nobody builds a real lexer by hand. **Lex** (and its free version **Flex**) takes a file of regular expressions with actions and generates the whole DFA in C, doing §2.4 to §2.6 for you (Dragon Book 3.5). A Lex file has three parts separated by `%%`:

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

Watch the two pointers on `x > 1`, after the space has been skipped. `lexemeBegin` and `forward` both point at `>`. `forward` steps on to the next character to see whether it is `=`. It is a space. So the token is `>` alone, and `forward` has gone one character too far: it steps back one (the Dragon Book calls this *retract*), the lexer hands over `<relop,GT>`, and `lexemeBegin` jumps to where `forward` now is. On `x >= 1` the peek finds `=`, nothing is retracted, and the token is `<relop,GE>`. This is the word chopper's peek from §2.1, made concrete: one pointer to remember where the word began, one to try the next letter.

Checking "am I at the end of a half?" on every character costs two tests. The trick is a **sentinel**: put a special `eof` character at the end of each half. Now the loop tests only "is this `eof`?", which is rare, and only then works out whether it is the end of a half (reload the other) or the true end of input.

<!-- teaches: lexical-error = lexical error -->
### Lexical errors

The lexer sees little context, so few errors are its to catch: an illegal character (`@` or `` ` `` in C; gcc accepts `$` in names as an extension), an unterminated string or comment, a malformed number like `3.14.15` depending on the language. Here is how gcc 13.3 reports two of them:

```text
error: stray '@' in program
error: missing terminating " character
```

Recovery is usually **panic mode**: delete characters until a valid token can start. Other options: delete one character, insert one, replace one, or swap two adjacent characters.

> **GATE trap.** `fi (a == b)` is not a lexical error: `fi` is a perfectly good identifier. The parser (or the semantic analyzer, when `fi` is not a declared function) reports it.

**Check yourself**

<!-- q: idea=lex-tool type=predict wrong="the first rule always wins" -->
1. Lex rules in this order: `{letter}+ → ID`, then `while → WHILE`. What token does `while` produce? What does `whiles` produce?

<details>
<summary>Answer</summary>

`while` produces `ID`: both rules match all 5 characters, and on a tie the first-listed rule wins. `whiles` produces `ID` too, but for a different reason: the ID rule matches 6 characters, longer than the keyword's 5. The fix is to list keyword rules before the identifier rule.

</details>

<!-- q: idea=input-buffering type=predict -->
2. On the input `a<=b`, does `forward` retract after the `<=` token? And after the `a`?

<details>
<summary>Answer</summary>

Not after `<=`: the peek after `<` found `=`, which belongs to the token, so nothing was read too far. After `a`, yes: `forward` had to read `<` to learn that the identifier had ended, and that `<` belongs to the next token, so it steps back one.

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

<!-- q: idea=dfa-minimization type=apply unseen="last-two-differ DFA" -->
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
