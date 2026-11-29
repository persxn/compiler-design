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
- [2.9 Question bank](#29-question-bank)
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

This table uses C's operators, because the book's examples are C. The Dragon Book's diagrams (§2.3) are drawn for a Pascal-like language, where equality is `=` and not-equal is `<>`; C writes these as `==` and `!=`. Exam answers copied from the Dragon Book use the Pascal set; either is right if you say which.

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

### Who asks for the tokens: the parser calls the lexer

The table above makes the lexer look like a machine that chops the whole file into a list and then hands the list on. That is not how it works. The lexer does not run ahead on its own. It is a **subroutine of the parser**: each time the parser needs one more token, it calls a function, traditionally named `getNextToken()`, and the lexer does just enough work to return one token (Dragon Book 3.1, Fig. 3.1).

<!-- teaches: get-next-token = getNextToken, lexer-parser interface -->
Here is one call, in order, for the moment when the parser has just taken `+` from the running line and wants the next token:

1. The parser calls `getNextToken()`.
2. The lexer skips white space. Here it skips the one space after `+`.
3. It reads characters while they can still belong to one token: `r`, `a`, `t`, `e`. Then it reads one more, the space, and sees that the space cannot extend the name. That extra character is the **peek**: it is put back, so it will be the first character the next call sees.
4. The lexeme is `rate`, a name, so the lexer looks it up in the symbol table (the notebook of §1.4). It finds entry 3. If the name had been new, the lexer would have entered it and used the new entry's number.
5. It returns the pair `<id,3>`. The parser reads only the token name `id`; the attribute 3 travels along for the later desks.

The next call does the same for `*`: skip the space, read `*`, peek at the space (it is not `*=`), return `<*>`. The parser never sees a character, and the lexer never sees a grammar rule.

<!-- fig: id=lexer-parser
title: The parser asks, the lexer reads, the notebook remembers
kind: sequence
actor src: source
actor lex: lexer
actor par: parser
actor sym: symbol table
par -> lex: `getNextToken()`
lex -> src: read `rate` + 1 char
lex -> sym: look up `rate`
sym ..> lex: entry 3
lex ..> par: `<id,3>`
par -> lex: `getNextToken()`
lex -> src: read `*`, peek
lex ..> par: `<*>`
-->
![Sequence between source, lexer, parser and symbol table, in time order. parser sends getNextToken() to lexer. lexer sends read rate + 1 char to source. lexer sends look up rate to symbol table. symbol table replies to lexer: entry 3. lexer replies to parser: <id,3>. parser sends getNextToken() to lexer. lexer sends read *, peek to source. lexer replies to parser: <*>.](fig/02-lexical-analysis/lexer-parser.svg)

*Figure 2.1a: The lexer works on demand. Each getNextToken() call reads just enough characters for one token (plus one peek), looks identifiers up in the notebook, and hands back a pair. The parser never sees a character.*

Why on demand, and not a list made in advance? A list of every token in a large file would have to be stored somewhere before parsing could start. On demand, the lexer needs only the current token and a small buffer (§2.7), and the parser can start on line 1 while line 1000 has not been read yet. C adds a second reason. After `typedef int T;`, the line `T * x;` declares a pointer; without the typedef it multiplies two variables. A C lexer that hands `T` over as a type name must consult a symbol table that is up to date at the moment `T` is read, which only on-demand lexing gives. Mention this only if a question is about C.
<!-- checked: how=known date=2026-11-29 ref="C typedef names: the 'lexer hack' in C compilers; the lexer consults the symbol table the parser keeps up to date" h=43635b80 -->

Because it touches every character, the lexer is also given a few housekeeping jobs that have nothing to do with tokens:

- It **strips comments and white space**, so the parser never sees them.
- It **counts newlines**, so that an error message from any later desk can say "line 14". The lexer is the only desk that sees where the lines end.
- In some compilers it **expands macros** as it goes. In C, the preprocessor does that before the lexer runs (§1.2), so in an exam on C, macro expansion is not the lexer's job.

The Dragon Book splits the desk in two in its description: **scanning** is the simple part (deleting comments, squeezing runs of white space into one), and **lexical analysis proper** is the part that produces tokens. In an exam answer, one sentence on each is enough.

### Why a separate desk at all?

Could the parser not just read characters? It could, but:

1. **Simpler design.** The parser's grammar would have to describe spaces and comments everywhere; with a lexer it never sees them.
2. **Speed.** Reading characters takes a large share of compile time, because every character is touched. A dedicated scanner with special buffering (§2.7) makes that fast (Dragon Book 3.1.1, 3.2.1).
3. **Portability.** Odd character sets or input devices are handled in one place.
4. **A cheaper machine for the easy part.** Token patterns are regular (§2.3), so a finite automaton, which keeps no stack and does one table look-up per character, can recognise them. A parser needs a stack (chapter 3). Giving the easy part to the cheap machine keeps the expensive one small.

What it costs is one more interface: the lexer and the parser must agree on the list of token names, and a change to the language (a new operator `**`, say) touches both desks.

### Where it goes wrong

The classic mistake is to confuse lexeme and token. In `total = total + 1`, there are two lexemes `total`, but they produce two tokens of the *same* token name `id` with the *same* attribute (both point to the one symbol-table entry for `total`). When an exam says "how many tokens", it means how many token occurrences, so both count.

The second mistake is to assume the lexer knows grammar. It does not. `if if if` is three perfectly good `if` tokens; the parser will object later. A misspelt keyword is the same story (the `fi` trap of §2.7).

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

<!-- q: idea=get-next-token type=predict wrong="the lexer tokenizes the whole file first" -->
4. The parser has already received `<id,1>` and `<=>` for the running line. Describe its third `getNextToken()` call step by step: what is skipped, read, peeked at, looked up and returned? And where does the next call start?

<details>
<summary>Answer</summary>

Skipped: the space after `=`. Read: `i`, `n`, `i`, `t`, `i`, `a`, `l`, then the space as the peek; the space cannot extend a name, so it is put back. Looked up: `initial`, found at entry 2 (the declaration entered it), nothing inserted. Returned: `<id,2>`. The next call starts at that put-back space, skips it, and reads `+`. If you pictured the lexer producing all seven tokens before the parser starts, notice that nothing in this walk needed the rest of the line: the lexer only ever works one token ahead.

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
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on return x+++++y; (scratch/ch02/t1.c): t1.c:1:31: error: lvalue required as increment operand" h=54190041 -->

The complaint does not come from the lexer. The lexer happily produced `x ++ ++ + y`; a later phase found that the second `++` has nothing it can increment.

**Change one thing.** Type `x++ + ++y`, with spaces. Now step 3 sees `+ ++y`: the space stops the chopper after one `+`, then `++` and `y` follow. Still 5 tokens, `x | ++ | + | ++ | y`, but a different 5, and gcc compiles this line without complaint. The count is the same; the cut points moved. When an exam asks only for the count, both give 5; when it asks which tokens, the spaces decide.
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on return x++ + ++y; (scratch/ch02/t2.c): no diagnostics" h=34c5e772 -->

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
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on a = b/*p; with no later */ (scratch/ch02/t3.c): t3.c:1:32: error: unterminated comment" h=73c9ff8f -->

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
To build a lexer, each pattern must be written precisely: "a letter followed by letters or digits" is fine for a person, useless for a program. You met **regular expressions** in automata theory: `|` for "or", juxtaposition for "followed by", `*` for "zero or more", plus parentheses. Shorthands: `r+` (one or more), `r?` (zero or one), `[a-z]` (any character in the range). This section first fixes the exact words exams use for strings and languages, then shows how a pattern is written (regular definitions) and how it is *walked* by a lexer (transition diagrams), and ends with what no pattern can describe.

### Strings and languages: the words a 2-mark question uses

<!-- teaches: string-language = subsequence, Kleene closure -->
An **alphabet** is a finite set of symbols, such as {0, 1} or the ASCII characters. A **string** over it is a finite sequence of those symbols; its length is written |s|, and the **empty string** ε has length 0. A **language** is any set of strings over an alphabet: the set of all C identifiers is one, and so is {ε}, and so is the empty set ∅. Note that {ε} and ∅ are different: the first holds one string (the empty one), the second holds none.

Semester papers like to ask for the parts of one string. Take s = `banana`:

| Term | What you remove from s | Examples from `banana` | How many |
|---|---|---|---|
| prefix | zero or more symbols from the end | ε, `b`, `ban`, `banana` | 7 (lengths 0 to 6) |
| suffix | zero or more symbols from the start | ε, `a`, `nana`, `banana` | 7 |
| substring | a prefix and a suffix | `nan`, `ana`, `an` | 15 different non-empty ones |
| subsequence | any symbols, not necessarily next to each other | `baaa`, `bnn`, `nana` | 39 different non-empty ones |

A **proper** prefix, suffix or substring is one that is not s itself; the Dragon Book also leaves out ε, which gives `banana` 5 proper prefixes (6 if ε is allowed). Say which convention you use. The counts in the table come from a throwaway program; doing them by hand, people double-count the repeated `an` and `ana`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/tablefill.py banana block: 7 prefixes with ε and s, 5 proper (no ε, no s), 15 distinct non-empty substrings, 39 distinct non-empty subsequences" h=f0ae6a0b -->
<!-- checked: how=source date=2026-11-29 ref="en.wikipedia.org/wiki/Substring: a proper prefix is not equal to the string; some sources also require it to be non-empty" h=f0ae6a0b -->

Languages can be combined, and these operations are exactly what the regular-expression operators mean. Let L be the 52 letters and D the 10 digits:

| Operation | Written | Means | Example |
|---|---|---|---|
| union | L ∪ D | strings in either | the 62 one-character letters and digits |
| concatenation | LD | one from L, then one from D | 520 strings such as `a1`, `Z9` |
| Kleene closure | L* | zero or more strings of L, joined | ε, `x`, `rate`, every string of letters |
| positive closure | D+ | one or more, so DD* | `0`, `60`, `2026`, but not ε |

So L(L ∪ D)* is "a letter, then any mix of letters and digits": the identifiers. A regular expression is just a short way to write such a language: ε and each single symbol are regular expressions, and if r and s are, so are r|s (union), rs (concatenation) and r* (closure). Everything else is shorthand: r+ is rr*, r? is r|ε, `[a-c]` is a|b|c.

### Reading a regular expression: precedence

Without parentheses, `*` binds tightest, then concatenation, then `|`, and all three group from the left. So `a|bc*` means `a|(b(c*))`: the strings `a`, `b`, `bc`, `bcc`, and so on. It does not match `ac`: to get "a or b, followed by any number of c" you must write `(a|b)c*`. The same order as `-`, `*` and `^` in arithmetic: the closer to the symbol, the tighter.

<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v2.py: Python re.fullmatch('a|bc*') accepts bcc, a, bc and rejects abc, bcbc, ac; (a|b)c* accepts ac" h=fd905b05 -->

A few laws let you rewrite an expression without changing its language (Dragon Book Fig. 3.7). `|` is commutative and associative; concatenation is associative but not commutative (`ab` is not `ba`); concatenation distributes over `|`, so r(s|t) = rs|rt; ε is the identity for concatenation, εr = rε = r; and closure is idempotent, r** = r*, with r* = (r|ε)*. These are how you show, in an exam, that two expressions describe the same tokens.

### Regular definitions

A real pattern for identifiers written as one regular expression is unreadable. So we give names to pieces and build up, like defining helper functions. That is a **regular definition** (Dragon Book 3.3.4):

```text
letter_  →  [A-Za-z_]
digit    →  [0-9]
id       →  letter_ ( letter_ | digit )*
digits   →  digit+
number   →  digits ( . digits )? ( E [+-]? digits )?
```

Each name may use only names defined above it, so there is no recursion. That is what keeps them regular: you could paste every name's definition into the line that uses it and get one (long) plain regular expression. Recursion, such as balanced parentheses, cannot be pasted away like that, and needs a grammar (chapter 3).

Test `id` on `rate`: `letter_` takes `r`, then the starred part takes `a`, `t`, `e` one at a time, each a `letter_`. Accepted. On `9x`: `id` cannot start with the digit `9`, so maximal munch with these definitions alone cuts `9` (a `number`) and then `x` (an `id`): two good tokens, and the parser would be the one to complain. Real C lexers are greedier. They read `9x` as one *preprocessing number* (a digit followed by any run of letters, digits and dots) and then find that it is not a valid constant. gcc 13.3 on `int 9x;` says:

```text
error: invalid suffix "x" on integer constant
```
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on int 9x; (scratch/ch02/t5.c): t5.c:1:5: error: invalid suffix \"x\" on integer constant" h=fdd8167f -->

That message comes from the lexer, which is why §1.1's table puts the error for `int 9x;` at the lexer. The lesson for exams: the answer depends on the patterns. Say "with C's lexer" or "with these definitions" and the marks are safe.

Test `number` on `6.02E23`: `digits` matches `6`; `( . digits )?` matches `.02`; `( E [+-]? digits )?` matches `E23` with no sign. Accepted. On `6.`: after `6`, the `.` must be followed by digits, and it is not, so only `6` matches, and the `.` is left for the next token.

### Transition diagrams: a pattern you can walk

<!-- teaches: transition-diagram = transition diagram, retract -->
A regular definition says *which* lexemes match. A lexer also has to decide, character by character, *where* to stop. The Dragon Book's first step from pattern to program is a **transition diagram** (Dragon Book 3.4.1): a drawing of the word chopper's decisions.

- Each circle is a **state**: a summary of what has been read since `lexemeBegin`. One state is the start (the arrow from nowhere).
- Each arrow is labelled with the characters that may come next. `other` means "any character not on another arrow leaving this state".
- A double circle is an **accepting** state: a lexeme has been found, and the lexer returns a token.
- A `*` on an accepting state means the lexer has read **one character too many** to know the lexeme ended, so it must **retract**: move `forward` back one, so that character starts the next token.
- The diagrams are deterministic: no two arrows out of a state share a character.

Here are the four diagrams every exam asks for, numbered as in the Dragon Book so you can compare.

<!-- fsm: id=relop
title: relop (Dragon Book Fig. 3.13)
start: 0
accept: 2 3 4 5 7 8
node 2: 2\nLE
node 3: 3\nNE
node 4: 4 *\nLT
node 5: 5\nEQ
node 7: 7\nGE
node 8: 8 *\nGT
0 -> 1: <
1 -> 2: =
1 -> 3: >
1 -> 4: other
0 -> 5: =
0 -> 6: >
6 -> 7: =
6 -> 8: other
-->

![State diagram, left to right. Start state 0. Accepting: 2; LE, 3; NE, 4 *; LT, 5; EQ, 7; GE, 8 *; GT. 0 goes to 1 on <. 1 goes to 2 on =. 1 goes to 3 on >. 1 goes to 4 on other. 0 goes to 5 on =. 0 goes to 6 on >. 6 goes to 7 on =. 6 goes to 8 on other.](fig/02-lexical-analysis/relop.svg)

*Figure 2.3a: The transition diagram for relop, drawn as the Dragon Book draws it for a Pascal-like language (= is equality, <> is not-equal). A * on an accepting state means "one character too far: retract". Only LT and GT need it.*

Walk `<=`: 0 reads `<` and goes to 1; 1 reads `=` and goes to 2. State 2 accepts with no star: the `=` is part of the lexeme, nothing is retracted, the token is `<relop, LE>`. Walk `<x`: 0 →<→ 1, then 1 reads `x`, which is `other`, and goes to 4. The lexeme is `<`, but `forward` is already past the `x`. The star says retract one, so `x` is read again by the next call. Token `<relop, LT>`. That is the whole meaning of the star: the lexer could only learn that `<` was finished by reading the character after it.

<!-- fsm: id=id-keyword
title: id or keyword (Fig. 3.14)
start: 9
accept: 11
node 11: 11 *\ngetToken()
9 -> 10: letter
10 -> 10: letter, digit
10 -> 11: other
-->

![State diagram, left to right. Start state 9. Accepting: 11 *; getToken(). 9 goes to 10 on letter. 10 goes to itself on letter, digit. 10 goes to 11 on other.](fig/02-lexical-analysis/id-keyword.svg)

*Figure 2.3b: One diagram for identifiers and keywords. At state 11 the lexer has read one character too many, so it retracts. installID() then finds or enters the lexeme, and getToken() returns if for if and id for ifx, because reserved words were put in the notebook first.*

<!-- fsm: id=whitespace
title: white space (Fig. 3.17)
start: 22
accept: 24
node 24: 24 *\nno token
22 -> 23: delim
23 -> 23: delim
23 -> 24: other
-->

![State diagram, left to right. Start state 22. Accepting: 24 *; no token. 22 goes to 23 on delim. 23 goes to itself on delim. 23 goes to 24 on other.](fig/02-lexical-analysis/whitespace.svg)

*Figure 2.3c: White space is recognised like a token but nothing is returned. The lexer retracts and starts the next token at the character that ended the run.*

`delim` is a blank, a tab or a newline. At state 24 the lexer does not return to the parser: it resets `lexemeBegin` to the character after the white space and starts again from the start state. That is how "skip white space" in `getNextToken()` really happens.

<!-- fsm: id=number
title: Unsigned numbers
dir: TB
start: 12
accept: 19 20 21
node 19: 19 *
node 20: 20 *
node 21: 21 *
12 -> 13: digit
13 -> 13: digit
13 -> 14: .
13 -> 16: E
13 -> 20: other
14 -> 15: digit
15 -> 15: digit
15 -> 16: E
15 -> 21: other
16 -> 17: +, -
16 -> 18: digit
17 -> 18: digit
18 -> 18: digit
18 -> 19: other
-->

![State diagram, top to bottom. Start state 12. Accepting: 19 *, 20 *, 21 *. 12 goes to 13 on digit. 13 goes to itself on digit. 13 goes to 14 on .. 13 goes to 16 on E. 13 goes to 20 on other. 14 goes to 15 on digit. 15 goes to itself on digit. 15 goes to 16 on E. 15 goes to 21 on other. 16 goes to 17 on +, -. 16 goes to 18 on digit. 17 goes to 18 on digit. 18 goes to itself on digit. 18 goes to 19 on other.](fig/02-lexical-analysis/number.svg)

*Figure 2.3d: Unsigned numbers (Dragon Book Fig. 3.16). 6.02E+23 walks 12, 13, 14, 15, 15, 16, 17, 18, 18 and ends in 19 on the ;. 20 is an integer, 21 a fraction without an exponent.*

This one is the `number` definition above, drawn. Walk `6.02E+23;` one character at a time:

| Reads | From | To | Meaning of the new state |
|---|---|---|---|
| `6` | 12 | 13 | in the integer part |
| `.` | 13 | 14 | a point: digits must follow |
| `0` | 14 | 15 | in the fraction |
| `2` | 15 | 15 | still in the fraction |
| `E` | 15 | 16 | an exponent starts |
| `+` | 16 | 17 | a sign: a digit must follow |
| `2` | 17 | 18 | in the exponent |
| `3` | 18 | 18 | still in the exponent |
| `;` | 18 | 19 * | `other`: the number has ended; retract one |

The lexeme is `6.02E+23`, and the `;` will start the next token. Change one thing: `3.14)` leaves at 15 on `)` and ends in 21; `60 ` leaves at 13 on the blank and ends in 20. Three accepting states, because three different places can be the last character of a number.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/numdiag.py (Fig. 3.16): 6.02E+23; path 12 13 14 15 15 16 17 18 18 19 retract 1; 3.14) ends 21; 60 ends 20; 12E; fails at ; in 16; 7.; fails at ; in 14" h=df35175e -->

**When the diagram gets stuck.** Walk `12E;`: 12 →1→ 13 →2→ 13 →E→ 16, and then `;` has no arrow out of 16. No accepting state is reached, yet `12` was a perfectly good number two characters ago. A diagram can pass a good lexeme and then stall. The lexer must remember the last place where a token could have ended (after `12`, where an `other` would have led to 20), move `forward` back to it (retract two: the `;` and the `E`), and return `<number, 12>`. The next call reads `E` as an identifier. `7.;` stalls the same way at 14 and backs up to `7`. Lex does exactly this, for every pattern at once (§2.7).

### Keywords versus identifiers

<!-- teaches: reserved-word = reserved word -->
Figure 2.3b also recognises `if`, `while` and `return`: they are letters followed by letters. Something must decide that `if` is a keyword while `ifx` is an identifier. The Dragon Book gives two ways (Dragon Book 3.4.3).

**Way 1: put the reserved words in the notebook first.** Before reading any source, the lexer enters every keyword in the symbol table, each with a field saying which token it is (`if`, `while`, ...). Identifiers get the token name `id` when they are entered. At state 11, two functions run on the lexeme. `installID()` looks it up and, if it is not there, enters it as a new `id`; either way it returns the entry. `getToken()` reads that entry and returns its token name. Walk two lexemes:

| Lexeme | Found in the notebook? | `installID()` does | `getToken()` returns |
|---|---|---|---|
| `if` | yes, preloaded as keyword `if` | nothing new | `if` |
| `ifx` | no | enters `ifx` as an `id` | `id` |

Maximal munch matters here: the diagram reads all of `ifx` before anyone looks anything up, so `ifx` is never cut into `if` + `x`. Adding a keyword to the language means adding one row before the run, and the diagram never changes.

**Way 2: one diagram per keyword.** Draw `i →f→` then a test that the next character is **not** a letter or digit (otherwise `ifx` would match `if` and leave `x`), and give these diagrams priority over the `id` diagram when both match the same lexeme. No table look-up is needed to recognise a keyword, but there is one small diagram per keyword (C has more than thirty), and the priority rule must be built into the driver.

Most hand-written lexers use way 1. Lex achieves the effect of way 2 with its "first rule listed" tie-break (§2.7).

### From a diagram to code

A diagram turns into code mechanically: a variable `state`, a loop, and a `switch` with one `case` per state. A state with arrows reads a character with `nextChar()` and picks the next state; an accepting state returns its token, calling `retract()` first if it has a star. Here is Figure 2.3a as C (it was compiled with `gcc -std=c99 -Wall -Wextra`, with no warnings, and tested on all six operators):

<!-- code: id=get-relop mode=fragment -->
```c
int getRelop(void) {
    int state = 0; char c;
    while (1) {
        switch (state) {
        case 0: c = nextChar();
                if (c == '<') state = 1;
                else if (c == '=') state = 5;
                else if (c == '>') state = 6;
                else return fail();          /* not a relop: forward = lexemeBegin, try the next diagram */
                break;
        case 1: c = nextChar();
                if (c == '=') state = 2;
                else if (c == '>') state = 3;
                else state = 4;
                break;
        case 2: return LE;
        case 3: return NE;
        case 4: retract(); return LT;        /* the * state: one character too far */
        case 5: return EQ;
        case 6: c = nextChar();
                if (c == '=') state = 7; else state = 8;
                break;
        case 7: return GE;
        case 8: retract(); return GT;
        }
    }
}
```
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/relop.c with a test driver, gcc 13.3.0 -std=c99 -Wall -Wextra clean: <= LE fwd 2, <> NE 2, <x LT 1 (retracted), = EQ 1, >= GE 2, >1 GT 1 (retracted), ! FAIL fwd 0" h=bf671f02 -->

The test run gave: `<=` → LE with `forward` moved 2; `<x` → LT with `forward` moved 1 (it read 2, retracted 1); `>1` → GT, moved 1; `!` → fail, with `forward` back at 0.

`fail()` is the interesting function. A real lexer has many diagrams, and there are three ways to use them together (Dragon Book 3.4.4):

1. **One after another.** Try relop; if it calls `fail()`, reset `forward` to `lexemeBegin` and try the id diagram, then number, and so on. Order matters: a keyword diagram must be tried before the id diagram, or `if` comes out as `id`.
2. **All at once.** Feed each character to every diagram in parallel and take the **longest** lexeme any of them finds, breaking ties by a fixed order. This is maximal munch, done properly.
3. **Merged into one diagram.** Combine all the diagrams into a single machine that reads each character once. This is the fastest, and it is what a lexer generator builds from the patterns, using §2.4 to §2.6.

### What a lexer cannot do

A lexer is a finite automaton, so it has a fixed number of states and nothing else to remember with. That limits it in two ways.

**It cannot count without limit.** Balanced parentheses, and comments that nest like `/* a /* b */ c */`, need the machine to remember how deep it is. Suppose a DFA with k states read `(` zero times, once, twice, ... k times. That is k + 1 prefixes and only k states, so two of them, say i and j opening brackets with i ≠ j, end in the same state. Append i closing brackets: the first string is balanced and the second is not, yet the DFA is in the same state for both and must give the same answer. So no DFA recognises balanced brackets. Brackets are the parser's job (chapter 3), which has a stack.

C's comments do **not** nest: the first `*/` ends the comment. So one regular expression is enough:

```text
"/*" ( [^*] | \*+ [^*/] )* \*+ "/"
```

Read it in pieces: the opening `/*`; then any number of either a character that is not `*`, or a run of stars followed by something that is neither `*` nor `/`; then a final run of one or more stars and the closing `/`. The middle part is what stops the comment at the first `*/` and not a later one. A program compared this expression with a direct "starts with `/*`, ends with the first `*/`" check on every string of `/`, `*` and `a` up to length 10 (88,573 strings): no differences.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v2.py: Python re.fullmatch of /\*([^*]|\*+[^*/])*\*+/ against a reference matcher on all 88,573 strings over {/,*,a} up to length 10: 0 mismatches" h=0410718e -->

A language whose comments nest (Rust's `/* */` and Haskell's `{- -}` do) needs a counter that the actions of the lexer keep by hand: add one at each opener, subtract one at each closer, and leave the comment at zero. That works, but the counter is outside the automaton.
<!-- checked: how=known date=2026-11-29 ref="Rust Reference, Comments: block comments nest; Haskell 2010 report 2.3: nested comments {- -}" h=5a935647 -->

**It cannot see far ahead.** In old FORTRAN, blanks are ignored, so `DO 5 I = 1.25` is the assignment `DO5I = 1.25`, while `DO 5 I = 1,25` is a loop. The lexer cannot tell whether `DO` is a keyword until it reaches the `.` or the `,`, many characters later. In PL/I, keywords are not reserved, so `IF THEN THEN THEN = ELSE; ELSE ELSE = THEN;` is legal, and only context says which `THEN` is a keyword. Lex's lookahead operator `/` (§2.7) handles the first problem; the second is why modern languages reserve their keywords.
<!-- checked: how=known date=2026-11-29 ref="FORTRAN ignores blanks, so DO 5 I = 1.25 is an assignment to DO5I and DO 5 I = 1,25 a loop (Dragon Book 3.5.4 uses FORTRAN for the lookahead operator); PL/I keywords are not reserved" h=85f29497 -->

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

<!-- q: idea=transition-diagram type=predict -->
3. Walk `1.5E9 ` (with a blank after it) through Figure 2.3d. Which states, where does it stop, and what is retracted?

<details>
<summary>Answer</summary>

12 →1→ 13 →.→ 14 →5→ 15 →E→ 16 →9→ 18 →blank→ 19*. There is no sign, so 16 goes straight to 18 on the digit. State 19 has a star: the blank was read only to learn the exponent had ended, so it is retracted and the lexeme is `1.5E9`. If you went 16 → 17, you assumed the sign is required; the arrow 16 →digit→ 18 is the "no sign" road.

</details>

<!-- q: idea=transition-diagram type=fix wrong="a diagram always ends in an accepting state" -->
4. A classmate says: "on `12E;` the lexer reports an error, because Figure 2.3d gets stuck in state 16". What really happens?

<details>
<summary>Answer</summary>

The walk is 12 → 13 → 13 → 16, and `;` has no arrow out of 16, so the diagram is stuck. But a lexeme was already acceptable after `12`. The lexer remembers that last good point, retracts `forward` by two (the `;` and the `E`), and returns `<number, 12>`. The next call reads `E` as an identifier and then `;`. Whether the program is then legal is the parser's business. Getting stuck after a good prefix is not an error; getting stuck with no good prefix at all (an `@`, say) is.

</details>

<!-- q: idea=transition-diagram type=apply -->
5. Change it: redraw Figure 2.3a for C, where `==` is equality, `!=` is not-equal and `=` alone is assignment. Which states need a star?

<details>
<summary>Answer</summary>

From the start: `<` → state 1; then `=` → LE, `other` → LT*. `>` → state 4; then `=` → GE, `other` → GT*. `=` → state 7; then `=` → EQ, `other` → ASSIGN* (not a relop, but this diagram is where it is found). `!` → state 10; then `=` → NE, `other` → `!`* (logical not). Four starred states now: LT, GT, ASSIGN and `!`, because each of `<`, `>`, `=`, `!` can be followed by `=`. The Pascal `<>` arrow disappears. The trap: in real C, `<` can also be followed by `<` (the shift `<<`), so state 1 needs a `<` arrow too, or `a<<b` comes out as LT LT.

</details>

<!-- q: idea=reserved-word type=predict -->
6. Reserved words are preloaded in the notebook. What do `installID()` and `getToken()` do for `while`, and for `whilex`? Why does `whilex` never become `while` + `x`?

<details>
<summary>Answer</summary>

`while` is found, preloaded with token name `while`: nothing is inserted and the keyword token is returned. `whilex` is not found: it is entered as a new `id` and `id` is returned. It never splits because Figure 2.3b keeps reading while it sees letters and digits, so the whole 6-letter lexeme is collected before anyone looks it up. The look-up only classifies a lexeme; it never decides where the lexeme ends.

</details>

## 2.4 From a regular expression to an NFA

You have patterns written as regular expressions. A machine cannot "run" a regular expression; it runs an automaton. So a lexer generator (a tool such as Lex, §2.7) turns each pattern into a finite automaton. The first step builds an NFA, because building an NFA from a regular expression is completely mechanical: no cleverness, no guessing, just rules applied in order.

### Lego bricks: Thompson's construction

<!-- teaches: thompson-construction = Thompson's construction, epsilon transition -->
**Thompson's construction** (Dragon Book 3.7.4) builds the NFA the way you build with Lego: there is one brick for each basic piece, and one rule for gluing for each operator. Every brick has exactly one start state and one accepting state, so they always glue cleanly. The glue is the **ε-transition** (epsilon), a move the machine may take without reading any input.

1. **For ε**: start →ε→ accept.
2. **For a symbol `a`**: start →a→ accept.
3. **For `s | t`**: a new start with ε-arrows into the starts of N(s) and N(t); ε-arrows from both of their accepting states to a new accept. Two new states.
4. **For `st`**: glue N(s)'s accepting state to N(t)'s start; they become one state. No new states.
5. **For `s*`**: a new start and a new accept. ε from new start to N(s)'s start; ε from N(s)'s accept back to N(s)'s start (to repeat); ε from N(s)'s accept to the new accept; and ε from the new start straight to the new accept (to allow zero repetitions). Two new states.

<!-- fsm: id=thompson-rules-1
title: Rules 1-3: ε, a, s|t
accept: f1 f2 uf
node e0: i
node f1: f
node a0: i
node f2: f
node u0: i
node uf: f
node s0: s
node s1: s'
node t0: t
node t1: t'
e0 -> f1: ε
a0 -> f2: a
u0 -> s0: ε
u0 -> t0: ε
s0 ..> s1: N(s)
t0 ..> t1: N(t)
s1 -> uf: ε
t1 -> uf: ε
-->

![State diagram, left to right. Accepting: f, f, f. e0 goes to f1 on ε. a0 goes to f2 on a. u0 goes to s0 on ε. u0 goes to t0 on ε. s0 goes to s1 on N(s). t0 goes to t1 on N(t). s1 goes to uf on ε. t1 goes to uf on ε.](fig/02-lexical-analysis/thompson-rules-1.svg)

*Figure 2.4a: Thompson's first three bricks. i is each brick's start and f its accept. A dashed arrow stands for a whole machine N(s) from its start s to its accept s'.*

<!-- fsm: id=thompson-rules-2
title: Rules 4-5: st and s*
accept: f c2
node c0: s
node c1: s' = t
node c2: t'
node i: i
node f: f
node x0: s
node x1: s'
c0 ..> c1: N(s)
c1 ..> c2: N(t)
i -> x0: ε
x0 ..> x1: N(s)
x1 -> x0: ε repeat
x1 -> f: ε
i -> f: ε skip
-->

![State diagram, left to right. Accepting: f, t'. c0 goes to c1 on N(s). c1 goes to c2 on N(t). i goes to x0 on ε. x0 goes to x1 on N(s). x1 goes to x0 on ε repeat. x1 goes to f on ε. i goes to f on ε skip.](fig/02-lexical-analysis/thompson-rules-2.svg)

*Figure 2.4b: Concatenation melts N(s)'s accept into N(t)'s start (one state, s' = t). The star adds a new start and accept with four ε-arrows: in, repeat, out, and the skip that allows zero repetitions.*

Inside a finished brick, s' and t' are no longer accepting: only the outermost brick's f accepts. That is why every brick can be treated as a black box with one way in and one way out.

The Lego picture breaks in one place: real bricks keep their shape, but rule 4 melts two bricks together, so the result has fewer states than the bricks you started with.

### Build `(a|b)*abb`, brick by brick

This is the Dragon Book's own example (Fig. 3.34), and you will meet it again in every exam.

- `a`: states 2 →a→ 3. `b`: states 4 →b→ 5.
- `a|b`: new start 1 with ε to 2 and to 4; ε from 3 and 5 to new accept 6.
- `(a|b)*`: new start 0 and new accept 7. ε: 0→1, 6→1 (repeat), 6→7, 0→7 (skip).
- then `a`: 7 →a→ 8. Then `b`: 8 →b→ 9. Then `b`: 9 →b→ 10. State 10 accepts.

<!-- fsm: id=thompson-abb
title: Thompson NFA for (a|b)*abb
dir: TB
start: 0
accept: 10
0 -> 1: ε
0 -> 7: ε skip
1 -> 2: ε
1 -> 4: ε
2 -> 3: a
4 -> 5: b
3 -> 6: ε
5 -> 6: ε
6 -> 1: ε repeat
6 -> 7: ε
7 -> 8: a
8 -> 9: b
9 -> 10: b
-->

![State diagram, top to bottom. Start state 0. Accepting: 10. 0 goes to 1 on ε. 0 goes to 7 on ε skip. 1 goes to 2 on ε. 1 goes to 4 on ε. 2 goes to 3 on a. 4 goes to 5 on b. 3 goes to 6 on ε. 5 goes to 6 on ε. 6 goes to 1 on ε repeat. 6 goes to 7 on ε. 7 goes to 8 on a. 8 goes to 9 on b. 9 goes to 10 on b.](fig/02-lexical-analysis/thompson-abb.svg)

*Figure 2.4c: Thompson NFA for (a|b)\*abb. ε-arrows: 0→1, 0→7, 1→2, 1→4, 3→6, 5→6, 6→1, 6→7. Symbol arrows: 2→3 on a, 4→5 on b, 7→8 on a, 8→9 on b, 9→10 on b. State 10 accepts.*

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
3. In the NFA of Figure 2.4c, run `ba`. Which states are the fingers on at the end, and is it accepted?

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

<!-- fsm: id=subset-abb
title: Subset DFA for (a|b)*abb
start: A
accept: E
hot: A C
A -> B: a
A -> C: b
B -> B: a
B -> D: b
C -> B: a
C -> C: b
D -> B: a
D -> E: b
E -> B: a
E -> C: b
-->

![State diagram, left to right. Start state A. Accepting: E. A goes to B on a. A goes to C on b. B goes to itself on a. B goes to D on b. C goes to B on a. C goes to itself on b. D goes to B on a. D goes to E on b. E goes to B on a. E goes to C on b. A C are highlighted.](fig/02-lexical-analysis/subset-abb.svg)

*Figure 2.5a: The five-state DFA from the table. A and C (highlighted) have identical rows and neither accepts: keep that in mind for §2.6.*

Every arrow on `a` goes to B. That is not a coincidence: whatever came before, an `a` may be the start of a new `abb`, and B is the state "just saw `a`".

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

<!-- fsm: id=no-closure
title: Forgetting the closure: a road with no way back
start: A
accept: {10}
shade: {5}
node A: A
A -> {3,8}: a
A -> {5}: b
{3,8} -> {9}: b
{9} -> {10}: b
-->

![State diagram, left to right. Start state A. Accepting: {10}. A goes to {3,8} on a. A goes to {5} on b. {3,8} goes to {9} on b. {9} goes to {10} on b. {5} is greyed out.](fig/02-lexical-analysis/no-closure.svg)

*Figure 2.5b: The broken machine as a picture. Every arrow leads away from A and none comes back, so the only accepted string is the one straight road a, b, b. The grey state {5} has no arrows out at all.*

This machine accepts `abb` and nothing else. `aabb`, `babb`, every longer word: rejected, because once a finger leaves the loop it can never get back, and getting back was exactly what the closure did. The symptom, in a scanner, is a pattern that works on the shortest test word and fails on everything real. The cure is mechanical: every `move` is followed by a closure, no exceptions.

Two smaller slips: forgetting that ε-closure includes the states you started with; and stopping early, before every DFA state has an entry for every symbol (or no arrow, which means a dead state).

### How big can it get, and why pay for it?

An NFA with n states can need up to 2ⁿ DFA states in the worst case (every subset). In practice, lexer NFAs blow up very little. The classic bad case is "the k-th symbol from the end is `a`", `(a|b)*a(a|b)^(k-1)`, which needs 2ᵏ DFA states: the machine must remember the last k symbols, and there are 2ᵏ possibilities. For k = 3 a 4-state NFA becomes an 8-state DFA, and no smaller DFA exists. Here it is, with each state named by the NFA states it holds and by the last three symbols it remembers:

<!-- fsm: id=third-from-end
title: Third symbol from the end is a (k = 3)
dir: TB
start: 0
accept: 0123 023 013 03
node 0: 0\nbbb
node 01: 01\nbba
node 02: 02\nbab
node 012: 012\nbaa
node 03: 03\nabb
node 013: 013\naba
node 023: 023\naab
node 0123: 0123\naaa
0 -> 01: a
0 -> 0: b
01 -> 012: a
01 -> 02: b
012 -> 0123: a
012 -> 023: b
02 -> 013: a
02 -> 03: b
0123 -> 0123: a
0123 -> 023: b
023 -> 013: a
023 -> 03: b
013 -> 012: a
013 -> 02: b
03 -> 01: a
03 -> 0: b
-->

![State diagram, top to bottom. Start state 0; bbb. Accepting: 0123; aaa, 023; aab, 013; aba, 03; abb. 0 goes to 01 on a. 0 goes to itself on b. 01 goes to 012 on a. 01 goes to 02 on b. 012 goes to 0123 on a. 012 goes to 023 on b. 02 goes to 013 on a. 02 goes to 03 on b. 0123 goes to itself on a. 0123 goes to 023 on b. 023 goes to 013 on a. 023 goes to 03 on b. 013 goes to 012 on a. 013 goes to 02 on b. 03 goes to 01 on a. 03 goes to 0 on b.](fig/02-lexical-analysis/third-from-end.svg)

*Figure 2.5c: The subset DFA for (a|b)\*a(a|b)(a|b), built from the 4-state NFA 0 →a,b→ 0, 0 →a→ 1 →a,b→ 2 →a,b→ 3. NFA state 1 in a set means "the last symbol was a", 2 "the second-last was a", 3 "the third-last was a". The four states holding 3 accept. Each arrow shifts the window: from aba, reading b gives bab. State 0 is also the start, before three symbols have been read.*

The figure shows why nothing can be merged: two different windows differ in some position, and enough further symbols will push that position into third-from-last place, where one state accepts and the other does not.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v2.py and run2.py: k=3 hand NFA subset DFA 8 states, minimal 8; transitions as drawn" h=fc9ec581 -->

### Running the NFA without converting it

<!-- teaches: nfa-simulation = NFA simulation, lazy DFA -->
You have already run an NFA directly: the finger table of §2.4 *was* the algorithm. Written as code it is five lines (Dragon Book Algorithm 3.22), with S the set of fingers, s0 the start state and F the accepting states:

```text
S = ε-closure({s0});
c = nextChar();
while (c != eof) { S = ε-closure(move(S, c)); c = nextChar(); }
if (S ∩ F != ∅) return "yes"; else return "no";
```

Each pass of the loop is one row of the finger table. How much does one row cost? A Thompson NFA has at most two arrows out of each state, so `move` looks at each finger once, and the closure is a depth-first search that marks each state the first time it is pushed (an "already on" flag per state), so no state is handled twice. One character therefore costs time proportional to the number of NFA states, n. A string of length m costs O(n × m), and the memory is the NFA itself plus two sets.

The DFA does the same job with one table look-up per character: O(m). It pays at build time instead (Dragon Book Fig. 3.66), measured in the length of the regular expression |r|, which is about the number of NFA states:

| Approach | Build once | Per string x |
|---|---|---|
| simulate the NFA | O(\|r\|) | O(\|r\| × \|x\|) |
| build the DFA, typical case | O(\|r\|³) | O(\|x\|) |
| build the DFA, worst case | O(\|r\|² 2^\|r\|) | O(\|x\|) |

There is a middle road, the **lazy DFA**: simulate the NFA, but each time a new set S appears, remember it as a DFA state together with its transition. Only the sets the input actually visits are ever built, and a set that comes back costs one look-up. Tools like `grep` work this way, because a pattern typed once and used on one file does not repay a full build.
<!-- checked: how=known date=2026-11-29 ref="Dragon Book 3.7.3 (Algorithm 3.22, alreadyOn array, O(k(n+m))), 3.7.5 and Fig. 3.66 (NFA O(|r|)/O(|r|·|x|), DFA typical O(|r|^3), worst O(|r|^2 2^|r|), O(|x|)); lazy transition evaluation" h=99ed3231 -->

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

<!-- q: idea=nfa-simulation type=decide -->
4. Decide. A one-off `grep`-style search runs a 40-state NFA over a 2 KB file. A compiler's lexer runs a 40-state NFA over millions of lines a day. For each: simulate the NFA, or build the DFA?

<details>
<summary>Answer</summary>

The one-off search should simulate (or build the DFA lazily): about 40 steps of work per character over 2,000 characters is nothing, while a full DFA could in the worst case need up to 2⁴⁰ states and would be thrown away after one use. The lexer should build the DFA once: the build cost is paid when the lexer is generated, and every one of the millions of characters then costs one table look-up instead of a 40-state set update. If you chose the DFA for both, you counted only the running cost; the rule is to compare the build cost with how often the automaton will be used.

</details>

## 2.6 Making the DFA as small as possible

<!-- teaches: dfa-minimization = DFA minimization, distinguishable states, partition refinement -->
Look at the table of §2.5 again: A and C have identical rows (B on a, C on b) and neither accepts. From either one, the future behaves the same for every input. They are twins, and keeping both wastes a state. You also saw that starting from a different NFA gave four states instead of five for the same language. So which count is "right"? **DFA minimization** answers that: it merges all twins, giving the unique smallest DFA for the language (Dragon Book 3.9.6). Whatever NFA you started from, minimization lands on the same machine.

Two states are **distinguishable** if some input string leads one to accept and the other not. Minimization merges every pair that is not distinguishable.

Think of each state as a person who will answer "accept" or "reject" to every possible future input. Two people who will give the same answer to every question are, for the machine's purposes, the same person. The picture breaks only in that you cannot ask them every question (there are infinitely many strings), so the method below finds the differences cleverly instead.

### The partition refinement method

0. Remove every state that cannot be reached from the start state. It can never affect any answer, but if you keep it, it can survive as an extra state of its own and inflate the count.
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

<!-- fsm: id=min-abb
title: Minimal DFA for (a|b)*abb
start: AC
accept: E
AC -> AC: b
AC -> B: a
B -> B: a
B -> D: b
D -> B: a
D -> E: b
E -> B: a
E -> AC: b
-->

![State diagram, left to right. Start state AC. Accepting: E. AC goes to itself on b. AC goes to B on a. B goes to itself on a. B goes to D on b. D goes to B on a. D goes to E on b. E goes to B on a. E goes to AC on b.](fig/02-lexical-analysis/min-abb.svg)

*Figure 2.6a: After A and C merge: four states, each naming how much of abb has just been seen (AC nothing, B "a", D "ab", E "abb").*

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

Now make the usual mistake: skip step 0. Then q3 joins the accepting group, {q2, q3, q4}. In round 1, q3 on 0 goes to q2 (accepting), while q2 and q4 on 0 go to q1 (non-accepting). q3 splits off and, being different from everything reachable, stays: the answer comes out as **3 states**, and it is wrong. The extra state is q3 itself, a state no input can ever reach. Notice what did *not* happen: q2 and q4 still merged. Telling two reachable states apart uses only strings read from them, and those strings only ever visit reachable states, so an unreachable state can never split two real twins. It can only add itself to the count. The exam options will include 3; that is exactly why.

### A second method: the pair table

<!-- teaches: table-filling = table-filling method -->
Many semester papers (and most automata courses) minimize with a table of **pairs** instead of groups. It is the same idea seen from the other side: partition refinement keeps groups together until they must split; the **table-filling method** marks pairs as different until no more marks can be made (Dragon Book 3.9.6 describes the groups; the pair table is the usual alternative).

1. Draw a triangle with one cell for each pair of states.
2. **Round 0.** Mark every pair with one accepting and one non-accepting state: the empty string tells them apart.
3. **Each later round.** For each unmarked pair (p, q) and each symbol x, look at the pair (p on x, q on x). If that pair is already marked, mark (p, q): x followed by whatever told those two apart tells p and q apart.
4. Stop when a round marks nothing. Unmarked pairs are equivalent; merge them.

Run it on the A to E DFA of §2.5 (with the same transitions as Figure 2.5a). Each cell says the round in which the pair was marked; `=` means never marked:

|   | A | B | C | D |
|---|---|---|---|---|
| **B** | 2 | | | |
| **C** | = | 2 | | |
| **D** | 1 | 1 | 1 | |
| **E** | 0 | 0 | 0 | 0 |

- Round 0 marks AE, BE, CE, DE: E accepts and the others do not.
- Round 1 marks AD (on `b`, A goes to C and D goes to E, and CE is marked), BD (on `b`: D and E) and CD (on `b`: C and E). On `a` every state goes to B, so `a` never tells anything apart here.
- Round 2 marks AB (on `b`: C and D, marked in round 1) and BC (on `b`: D and C).
- Round 3 marks nothing. AC was never marked: on `a` both go to B, on `b` both go to C. Merge A and C: 4 states, the same answer as the groups gave.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/tablefill.py on the A-E subset DFA (upd/v1.py): round 0 AE BE CE DE; round 1 AD BD CD; round 2 AB BC; AC never marked" h=9fb19fe9 -->

The round a pair is marked in is the length of the shortest string that tells it apart: D and A differ already on `b` (round 1), A and B only on `bb` (round 2). That is the same "one symbol longer each round" you saw with the groups.

Why is the result *the* minimum, and why is it unique? Think of every input string that leads from the start to some state. Two strings x and y have **the same future** if, for every continuation z, xz and yz are both accepted or both rejected. "Same future" splits all strings into classes, and each class needs exactly one state: two strings in one class may share a state, two in different classes may not. The minimal DFA has one state per class, and nothing else, so any two minimal DFAs for a language are the same machine with different names. This is the **Myhill–Nerode theorem**, the proof behind the "unique" you saw above.

### Dead states

If a DFA is partial (some state has no arrow for some symbol), first add a dead state that loops to itself and receives all missing arrows, then minimize. Exams that ask "number of states in the minimal DFA" usually count the dead state when the language needs one. For `a(a|b)*b`, the minimal complete DFA has 4 states, one of them dead (anything starting with `b` falls into it). Read the question's wording carefully; when unclear, count the dead state.

<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch2rev/check2.py (auto.py): a(a|b)*b subset DFA 4 states, partial; minimal complete DFA 4 states with dead state added" h=86594e92 -->

<!-- fsm: id=dead-state
title: a(a|b)*b, complete
start: S
accept: Y
shade: X
node S: start
node A: a…a
node Y: a…b
node X: dead
S -> A: a
S -> X: b
A -> A: a
A -> Y: b
Y -> A: a
Y -> Y: b
X -> X: a, b
-->

![State diagram, left to right. Start state start. Accepting: a…b. S goes to A on a. S goes to X on b. A goes to itself on a. A goes to Y on b. Y goes to A on a. Y goes to itself on b. X goes to itself on a, b. X is greyed out.](fig/02-lexical-analysis/dead-state.svg)

*Figure 2.6b: The minimal complete DFA for a(a|b)\*b has 4 states. The grey dead state catches every string starting with b and loops forever. Leave it out and the count is 3.*

### Why bother?

A lexer's DFA is stored as a table with one row per state and one column per character (often 128 or 256 columns). Every state removed is a whole row saved, and a lexer for a real language has a great many states before minimization. The work happens once, when the lexer is generated; the saving is in every copy of the compiler. It also gives a clean test: two regular expressions describe the same language exactly when their minimal DFAs are the same machine.

### A shortcut: straight from the regular expression to a DFA

<!-- teaches: followpos = nullable, firstpos, followpos -->
The road so far has three stops: Thompson NFA, subset DFA, minimal DFA. For `(a|b)*abb` it built 11 NFA states, then 5 DFA states, then threw one away. There is a road that skips the NFA altogether and, on this expression, lands on the 4-state machine at once (Dragon Book 3.9.1 to 3.9.5). Semester papers ask for it by name: "construct a DFA directly from the regular expression using followpos".

**The idea.** Look at the 11 states of Figure 2.4c. Only five of them have an arrow on a real symbol: 2 (on `a`), 4 (on `b`), 7 (on `a`), 8 (on `b`) and 9 (on `b`). Every other state is ε-glue. A finger on a glue state matters only because it can slide to one of the five. So describe where the machine is by the *symbols in the expression* that could match the next character, and the glue disappears. Each symbol occurrence in the expression gets a number, its **position**. A DFA state will be a set of positions: "the next character could be matched by any of these".

**Step 1: augment and number.** Add an end marker: `(a|b)*abb#`. The `#` is a pretend symbol that no input contains; reaching it means the expression could end here, so a DFA state is accepting exactly when it contains the position of `#`. Then number the symbols left to right:

```text
( a | b ) *  a   b   b   #
  1   2      3   4   5   6
```

**Step 2: the tree.** Draw the expression as a syntax tree (§6.1 builds the same kind of tree for whole programs): one leaf per position, a node for each `|`, `*` and concatenation (written `·`). Concatenation groups from the left, so the root is `(…abb) · #6`.

**Step 3: three facts about every node.** For each node n, compute bottom-up:

- **nullable(n)**: can the subexpression at n match the empty string?
- **firstpos(n)**: the positions that can match the *first* symbol of a string generated at n.
- **lastpos(n)**: the positions that can match the *last* symbol.

| Node n | nullable(n) | firstpos(n) | lastpos(n) |
|---|---|---|---|
| leaf ε | true | ∅ | ∅ |
| leaf with position i | false | {i} | {i} |
| c1 \| c2 | nullable(c1) or nullable(c2) | firstpos(c1) ∪ firstpos(c2) | lastpos(c1) ∪ lastpos(c2) |
| c1 · c2 | nullable(c1) and nullable(c2) | if nullable(c1): firstpos(c1) ∪ firstpos(c2), else firstpos(c1) | if nullable(c2): lastpos(c1) ∪ lastpos(c2), else lastpos(c2) |
| c1* | true | firstpos(c1) | lastpos(c1) |

Read the concatenation row slowly, because it is where the marks are: a string of c1·c2 starts inside c1, unless c1 can be empty, in which case it may start inside c2 as well. The same in mirror for the end.

<!-- fsm: id=followpos-tree
title: (a|b)*abb#: firstpos, node, lastpos
dir: TB
shape: box
node c4: {1,2,3} · {6}
node c3: {1,2,3} · {5}
node h: {6} #6 {6}
node c2: {1,2,3} · {4}
node b5: {5} b5 {5}
node c1: {1,2,3} · {3}
node b4: {4} b4 {4}
node st: {1,2} * {1,2}
node a3: {3} a3 {3}
node or: {1,2} | {1,2}
node a1: {1} a1 {1}
node b2: {2} b2 {2}
c4 -> c3
c4 -> h
c3 -> c2
c3 -> b5
c2 -> c1
c2 -> b4
c1 -> st
c1 -> a3
st -> or
or -> a1
or -> b2
-->

![State diagram, top to bottom. c4 holds {1,2,3} · {6}. c3 holds {1,2,3} · {5}. h holds {6} #6 {6}. c2 holds {1,2,3} · {4}. b5 holds {5} b5 {5}. c1 holds {1,2,3} · {3}. b4 holds {4} b4 {4}. st holds {1,2} * {1,2}. a3 holds {3} a3 {3}. or holds {1,2} | {1,2}. a1 holds {1} a1 {1}. b2 holds {2} b2 {2}. c4 goes to c3. c4 goes to h. c3 goes to c2. c3 goes to b5. c2 goes to c1. c2 goes to b4. c1 goes to st. c1 goes to a3. st goes to or. or goes to a1. or goes to b2.](fig/02-lexical-analysis/followpos-tree.svg)

*Figure 2.6c: The tree of the augmented expression (a|b)\*abb#. Each leaf carries its position; each node shows firstpos on the left and lastpos on the right. Only the * node is nullable.*

Check one node by the rules. The lowest `·` joins `(a|b)*` and `a3`. Its left child is a star, so it is nullable, so firstpos is {1,2} ∪ {3} = {1,2,3}: a string of `(a|b)*a` can start with any of the three. Its right child `a3` is not nullable, so lastpos is just {3}: the string must end with that `a`. Every higher `·` has a non-nullable left child, so firstpos stays {1,2,3} all the way up.

**Step 4: followpos.** followpos(i) is the set of positions that can come right after position i in some string. Only two kinds of node put one position after another:

1. **A concatenation c1 · c2**: for every i in lastpos(c1), add all of firstpos(c2) to followpos(i). Whatever ends the left part can be followed by whatever starts the right part.
2. **A star c1\***: for every i in lastpos(c1), add all of firstpos(c1) to followpos(i). The end of one repetition can be followed by the start of the next.

Apply them to the tree, one node at a time:

| Node | Rule | Adds |
|---|---|---|
| `*` | lastpos {1,2}, firstpos {1,2} | 1 → {1,2}, 2 → {1,2} |
| `(a\|b)* · a3` | lastpos(left) {1,2}, firstpos(right) {3} | 1 → {3}, 2 → {3} |
| `… · b4` | lastpos(left) {3}, firstpos(right) {4} | 3 → {4} |
| `… · b5` | {4} then {5} | 4 → {5} |
| `… · #6` | {5} then {6} | 5 → {6} |

| Position | Symbol | followpos |
|---|---|---|
| 1 | a | {1, 2, 3} |
| 2 | b | {1, 2, 3} |
| 3 | a | {4} |
| 4 | b | {5} |
| 5 | b | {6} |
| 6 | # | ∅ |

**Step 5: build the DFA.** This is the subset construction again, with positions instead of NFA states and followpos instead of ε-closure-of-move:

1. The start state is firstpos(root) = {1, 2, 3}.
2. For a state S and a symbol x: take every position p in S whose symbol is x, and union their followpos sets. That is the next state.
3. A state is accepting if it contains the position of `#` (here 6).

| State | Positions | on a: positions 1, 3 | on b: positions 2, 4, 5 |
|---|---|---|---|
| → P | {1,2,3} | fp(1) ∪ fp(3) = {1,2,3,4} = Q | fp(2) = {1,2,3} = P |
| Q | {1,2,3,4} | fp(1) ∪ fp(3) = Q | fp(2) ∪ fp(4) = {1,2,3,5} = R |
| R | {1,2,3,5} | Q | fp(2) ∪ fp(5) = {1,2,3,6} = S |
| * S | {1,2,3,6} | Q | fp(2) = P |
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/direct.py '(a|b)*abb': nullable/firstpos/lastpos per node, followpos 1:{1,2,3} 2:{1,2,3} 3:{4} 4:{5} 5:{6} 6:{}, DFA {123} {1234} {1235} {1236}*" h=15e3ab0a -->

<!-- fsm: id=direct-abb
title: Direct DFA for (a|b)*abb
start: 123
accept: 1236
123 -> 123: b
123 -> 1234: a
1234 -> 1234: a
1234 -> 1235: b
1235 -> 1234: a
1235 -> 1236: b
1236 -> 1234: a
1236 -> 123: b
-->

![State diagram, left to right. Start state 123. Accepting: 1236. 123 goes to itself on b. 123 goes to 1234 on a. 1234 goes to itself on a. 1234 goes to 1235 on b. 1235 goes to 1234 on a. 1235 goes to 1236 on b. 1236 goes to 1234 on a. 1236 goes to 123 on b.](fig/02-lexical-analysis/direct-abb.svg)

*Figure 2.6d: The DFA built from followpos. States are sets of positions; 1236 accepts because it holds #'s position 6. Four states, the same machine as Figure 2.6a, reached without any NFA.*

Compare it with Figure 2.6a: {1,2,3} is {A,C} ("nothing useful seen"), {1,2,3,4} is B, {1,2,3,5} is D, {1,2,3,6} is E. The positions even say what each state remembers: 4 in the set means "the next `b` would be the first `b` of `abb`", so the machine has just seen `a`.

**It is not always minimal.** Here the direct method gave the minimal DFA, but that was luck of the expression. For `ab*|ab` (positions a1 b2 a3 b4, # at 5) it gives {1,3} →a→ {2,4,5} →b→ {2,5} →b→ {2,5}: three states plus a dead state. Both {2,4,5} and {2,5} accept and both go to {2,5} on `b`, so they are twins, and the minimal DFA has two states plus the dead one. If a question asks for the *minimal* DFA, minimize after the direct method too.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/direct.py 'ab*|ab' and dmin.py: direct 3 states + dead; minimal complete 3 (2 + dead)" h=8f26055d -->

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

<!-- q: idea=table-filling type=apply -->
4. Minimize the complete `a*b` DFA (A start, B, C accepting, dead X; A and B go to B on `a` and to C on `b`; C and X go to X on both) with the pair table this time. Which pairs are marked in which round?

<details>
<summary>Answer</summary>

Round 0 marks AC, BC and CX (C accepts, the others do not). Round 1 marks AX and BX: on `b`, A and B go to C while X goes to X, and CX is marked. Round 2 marks nothing. AB is never marked (on `a` both go to B, on `b` both to C): merge them, **3 states**, the same as Check yourself 2 found with groups. If you marked AX in round 0, you treated the dead state as accepting; it is the most non-accepting state there is.

</details>

<!-- q: idea=followpos type=apply -->
5. By the direct method, compute followpos for `ab*(a|b)` and build the DFA. How many states (say whether you count a dead state), and which accept?

<details>
<summary>Answer</summary>

Augmented `ab*(a|b)#`, positions a1 b2 a3 b4 #5. The key node is the concatenation `ab* · (a|b)`: its left part can end with position 1 *or* 2, because `b*` is nullable, so lastpos(left) = {1, 2}, and both get firstpos(a|b) = {3, 4}. followpos: 1 → {2,3,4}, 2 → {2,3,4} (the star adds 2 after 2), 3 → {5}, 4 → {5}, 5 → ∅. DFA: start {1}; on `a` → {2,3,4}; on `b` nothing. {2,3,4} on `a` (position 3) → {5}*, on `b` (positions 2 and 4) → {2,3,4,5}*. {5} has no moves. {2,3,4,5} on `a` → {5}, on `b` → itself. **4 states**, two accepting ({5} and {2,3,4,5}), plus a dead state for a complete DFA: 5, which is also the minimal complete count. The usual slip is lastpos(ab*) = {2} only: then followpos(1) loses 3 and 4, and the DFA wrongly rejects `aa` and `ab`.

</details>

## 2.7 Lex, input buffering and lexical errors

<!-- teaches: lex-tool = Lex, yytext, yylval -->
You now know every step from a pattern to a fast machine: transition diagrams (§2.3), Thompson's NFA (§2.4), the subset DFA (§2.5), minimization (§2.6). Doing all of that by hand for a hundred token patterns is a week of error-prone work, so it is usually done by a program. Many lexers are generated by **Lex** or its free version **Flex** (Dragon Book 3.5). Some production compilers, GCC and Clang among them, write theirs by hand instead, for speed and for better error messages, using exactly the transition diagrams of §2.3. Either way the machine inside is the same.
<!-- checked: how=known date=2026-11-29 ref="GCC's lexer is hand-written in libcpp/lex.cc; Clang's in clang/lib/Lex/Lexer.cpp" h=365b0ddf -->

This section opens the generated lexer up: what goes in, what comes out, how it finds the longest match, how it reads characters fast, and what it does when the input is wrong.

### From a Lex file to a running lexer

You write a file, conventionally `lex.l`. The Lex compiler turns it into a C file, `lex.yy.c`, which contains a function `yylex()`, the DFA's transition table and a small driver loop. A C compiler turns that into an object file you link with the parser. At run time the parser calls `yylex()` each time it wants a token: `yylex()` *is* the `getNextToken()` of §2.1.

<!-- fig: id=lex-pipeline
title: From a Lex file to a running lexer
kind: flow
store spec: `lex.l`
box lexc: Lex compiler
store c: `lex.yy.c`
box cc: C compiler
box aout: `a.out`
round inp: input text
round out: tokens
spec -> lexc
lexc -> c
c -> cc
cc -> aout
inp -> aout
aout -> out
-->
![Flow chart, top to bottom. lex.l leads to Lex compiler. input text leads to a.out. Lex compiler leads to lex.yy.c. lex.yy.c leads to C compiler. C compiler leads to a.out. a.out leads to tokens.](fig/02-lexical-analysis/lex-pipeline.svg)

*Figure 2.7a: The Lex compiler turns lex.l into a C file whose yylex() holds the DFA table and a driver loop. Compiled, it reads characters and returns one token per call.*

A Lex file has three sections, separated by lines holding only `%%`:

```text
%{
#include "y.tab.h"      /* token codes IF, ID, NUMBER, shared with the parser */
int install_id(void);   /* enter yytext in the symbol table, return its entry */
int install_num(void);  /* enter the constant, return its entry */
%}
delim    [ \t\n]
ws       {delim}+
letter   [A-Za-z]
digit    [0-9]
id       {letter}({letter}|{digit})*
number   {digit}+
%%
{ws}      { /* no action and no return: white space is skipped */ }
if        { return IF; }
{id}      { yylval = install_id(); return ID; }
{number}  { yylval = install_num(); return NUMBER; }
%%
int install_id(void)  { /* look up the yyleng characters at yytext; insert if new */ }
int install_num(void) { /* enter the constant in a table of constants */ }
```
<!-- checked: how=source date=2026-11-29 ref="flex manual, Format of the Input File (web.mit.edu/gnu/doc/html/flex_2.html): %{ and %} must appear unindented on lines by themselves; three sections separated by %%" h=aa4238cf -->

1. **Declarations.** Everything between `%{` and `%}` is copied into `lex.yy.c` unchanged: includes, variables, prototypes. Each of `%{` and `%}` must stand alone on its own line, at the start of the line. After them come **regular definitions** (§2.3) in the form `name  pattern`; a later pattern uses a name by writing `{name}`.
2. **Translation rules.** One rule per line: a pattern, then an action in braces. The action is C code that runs when that pattern matches. A `return` hands a token code back to whoever called `yylex()`; an action with no `return` (the white-space rule) makes `yylex()` simply carry on with the next lexeme.
3. **Auxiliary functions.** C functions the actions call, copied to the end of `lex.yy.c`.

Inside an action, Lex gives you a few names:

| Name | What it is |
|---|---|
| `yylex()` | the generated scanner; each call returns one token code (0 at end of input) |
| `yytext` | the characters of the lexeme just matched, ended by `\0` |
| `yyleng` | the number of characters in it |
| `yylval` | a global variable for the token's attribute; the parser reads it after `yylex()` returns |
| `yywrap()` | called when the input runs out: return 1 to stop, or 0 after arranging more input |

This is how the pair `<token-name, attribute>` of §2.1 really travels. The token name is the *return value* of `yylex()`; the attribute goes through the side door, `yylval`. Token codes such as `IF` and `ID` come from `y.tab.h`, the header that the parser generator writes: Bison 3.8.2 numbers them from 258 (lower codes are kept for single-character tokens such as `'+'` and for Bison's own end and error tokens) and declares `extern YYSTYPE yylval;` there, so the lexer and the parser agree on both. And the parser that Bison generates contains the line `yychar = yylex ();`: the parser calls, the lexer answers.
<!-- checked: how=run date=2026-11-29 ref="bison 3.8.2 -y -d on a 3-token grammar: y.tab.h has IF = 258, ID = 259, extern YYSTYPE yylval; y.tab.c has yychar = yylex ();" h=37e139be -->

Lex's patterns use a few more operators than §2.3's, because they must say "this exact character" as well as "any of these":

| Lex writes | Matches |
|---|---|
| `.` | any character except newline |
| `[abc]`, `[a-z]` | one character from the class |
| `[^*]` | one character *not* in the class (here: not a star) |
| `"/*"` | the characters exactly as written, operators included |
| `\*` | the single character `*` (the backslash removes the operator meaning) |
| `{digit}` | the regular definition named `digit` |
| `r{2,5}` | 2 to 5 copies of r |
| `^r`, `r$` | r at the start, or at the end, of a line |
| `r/s` | r, but only when followed by s (below) |

**Which rule wins.** Two rules settle every ambiguity: **longest match** first, then **first rule listed** when two patterns match the same longest lexeme. That is why `if` must come before the identifier rule: both match `if` with length 2, and the earlier rule wins. Put the identifier rule first and every `if` becomes an `ID`. Note `ifx` is still an identifier: the identifier rule matches 3 characters, longer than `if`.

### How Lex finds the longest match

<!-- teaches: lex-dfa = combined NFA -->
Lex does not try each rule in turn. It builds **one** automaton for all the rules at once (the "merged into one diagram" road of §2.3), in three steps (Dragon Book 3.8):

1. Build an NFA for each pattern (§2.4).
2. Add a new start state with an ε-arrow to the start of each pattern's NFA. Each accepting state remembers **which rule** it belongs to.
3. Turn the combined NFA into one DFA by the subset construction (§2.5), and pack its transition table into `lex.yy.c`.
<!-- checked: how=reworded date=2026-11-29 ref="Dragon Book 3.8: Lex combines the patterns' NFAs and converts to a DFA; whether flex also minimizes fully could not be confirmed, so the text no longer says it does" h=2b976a4c -->

Here is the Dragon Book's own small example, with three rules listed in this order: `a`, `abb`, `a*b+`.

<!-- fsm: id=lex-nfa
title: Combined NFA for a, abb, a*b+
start: 0
accept: 2 6 8
node 2: 2\na
node 6: 6\nabb
node 8: 8\na*b+
0 -> 1: ε
0 -> 3: ε
0 -> 7: ε
1 -> 2: a
3 -> 4: a
4 -> 5: b
5 -> 6: b
7 -> 7: a
7 -> 8: b
8 -> 8: b
-->

![State diagram, left to right. Start state 0. Accepting: 2; a, 6; abb, 8; a*b+. 0 goes to 1 on ε. 0 goes to 3 on ε. 0 goes to 7 on ε. 1 goes to 2 on a. 3 goes to 4 on a. 4 goes to 5 on b. 5 goes to 6 on b. 7 goes to itself on a. 7 goes to 8 on b. 8 goes to itself on b.](fig/02-lexical-analysis/lex-nfa.svg)

*Figure 2.7b: Lex joins one NFA per pattern under a new start state (Dragon Book Fig. 3.52). Each accepting state remembers which pattern it ends.*

<!-- fsm: id=lex-dfa
title: Its DFA: each accepting state names one pattern
start: 0137
accept: 247 8 58 68
node 0137: 0137
node 247: 247\na
node 8: 8\na*b+
node 7: 7
node 58: 58\na*b+
node 68: 68\nabb
0137 -> 247: a
0137 -> 8: b
247 -> 7: a
247 -> 58: b
7 -> 7: a
7 -> 8: b
8 -> 8: b
58 -> 68: b
68 -> 8: b
-->

![State diagram, left to right. Start state 0137. Accepting: 247; a, 8; a*b+, 58; a*b+, 68; abb. 0137 goes to 247 on a. 0137 goes to 8 on b. 247 goes to 7 on a. 247 goes to 58 on b. 7 goes to itself on a. 7 goes to 8 on b. 8 goes to itself on b. 58 goes to 68 on b. 68 goes to 8 on b.](fig/02-lexical-analysis/lex-dfa.svg)

*Figure 2.7c: The subset construction applied to Figure 2.7b. State 68 contains the ends of both abb and a\*b+, and announces abb because that rule is listed first. On aaba the DFA goes 0137, 247, 7, 8 and then has no move on a: it backs up to the last accepting state (8, after aab), announces a\*b+, and restarts at the final a.*

Two details make the DFA behave like the two rules:

- **First listed.** A DFA state is a set of NFA states, so it can contain the accepting states of several rules. State {6, 8} contains 6 (end of `abb`) and 8 (end of `a*b+`): the lexeme `abb` matches both. The DFA state is labelled with the rule listed **first**, `abb`. That label is the "first rule listed" tie-break, decided once at generation time.
- **Longest match.** The driver does not stop at the first accepting state. It keeps reading while the DFA has a move, remembering the **last accepting state** it passed and where `forward` was then. When the DFA has no move (or the input ends), it moves `forward` back to that remembered place, announces that state's rule, and starts the next token there.

Walk `aaba`:

| Reads | DFA state | Accepting? | Remembered |
|---|---|---|---|
| (start) | {0,1,3,7} | no | nothing |
| `a` | {2,4,7} | yes, rule `a` | `a`, rule `a` |
| `a` | {7} | no | still `a` |
| `b` | {8} | yes, rule `a*b+` | `aab`, rule `a*b+` |
| `a` | no move | | |

No move on the last `a`, so the driver backs up to the remembered point: the lexeme is `aab`, rule `a*b+`, and `forward` returns to the last `a`. The next token starts there: {0,1,3,7} →a→ {2,4,7}, then the input ends; the last accepting state is {2,4,7}, so the lexeme `a` goes to rule `a`. Output: `aab` (rule `a*b+`), then `a` (rule `a`). Change one thing, the input `abb`: the walk is {0,1,3,7}, {2,4,7}, {5,8}, {6,8}, and the end of input finds the driver in {6,8}: one lexeme `abb`, announced as rule `abb`, not `a*b+`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v2.py (combined NFA of Fig. 3.52, subset + last-accepting driver) and lexsim.py: aaba -> aab (a*b+), a (a); abb -> abb (abb); DFA states 0137 247 8 7 58 68" h=941bb2a9 -->

This is the same "back up to the last good point" that rescued `12E;` in §2.3, done for every rule at once.

### Looking further ahead: the `/` operator

Sometimes a lexeme can be recognised only by looking at what comes **after** it, beyond the lexeme itself. That is FORTRAN's `DO` problem from §2.3: in `DO 5 I = 1,25` the letters `DO` are a keyword, but in `DO 5 I = 1.25` they are the start of the variable `DO5I`. Lex's *lookahead operator* handles this. The pattern `r/s` matches r only when the text after it matches s, and only r goes into `yytext`: the characters matched by s stay in the input for the next token. With blanks removed:

```text
DO/({letter}|{digit})*=({letter}|{digit})*,
```

This rule returns the keyword `DO` only when an `=` and then a comma follow (`DO5I=1,25`); for `DO5I=1.25` there is no comma, so the identifier rule takes `DO5I`. Inside the driver, `/` is one more remembered position: the place where r ended, to which `forward` is moved back when the whole r followed by s has matched.
<!-- checked: how=known date=2026-11-29 ref="Dragon Book 3.5.4 lookahead operator r1/r2 (FORTRAN IF/DO examples); flex manual: trailing context r/s, s is not part of yytext" h=8b342f40 -->

### Input buffering: reading fast without losing the lexeme

<!-- teaches: input-buffering = buffer pair, sentinel -->
The lexer touches every character of the program, so how it fetches characters decides much of its speed. Asking the operating system for one character at a time would cost a system call per character. So the lexer reads a large block (N characters, typically one disk block, say 4096) into memory at once, and two pointers walk over it:

- `lexemeBegin` marks the start of the current lexeme;
- `forward` scans ahead until a token is found.

When a token is found, the lexeme is the text from `lexemeBegin` up to `forward`, and `lexemeBegin` jumps to `forward` for the next one.

Watch the two pointers on `x > 1`, after the space has been skipped. `lexemeBegin` and `forward` both point at `>`. `forward` steps on to the next character to see whether it is `=`. It is a space. So the token is `>` alone, and `forward` has gone one character too far: it steps back one (the *retract* of §2.3's starred states), the lexer hands over `<relop,GT>`, and `lexemeBegin` jumps to where `forward` now is. On `x >= 1` the peek finds `=`, nothing is retracted, and the token is `<relop,GE>`. This is the word chopper's peek from §2.1, made concrete: one pointer to remember where the word began, one to try the next letter.

**Why two halves.** One block is not enough. Suppose the block ends in the middle of a lexeme: the running line's `rate` has `r`, `a`, `t` at the end of the block and `e` not yet read. If the lexer reloads the block, the new characters overwrite the `r`, `a`, `t` that `lexemeBegin` still points at, and the lexeme is lost. So the buffer has **two halves** of N characters each, reloaded **alternately**: when `forward` runs off the end of one half, the *other* half is refilled, and the half that holds the start of the lexeme is left alone.

<!-- fig: id=buffer-pair
title: rate crosses the boundary between the two halves
kind: memory
frame p: pointers
vars: lexemeBegin=r forward=eof
frame h1: first half (N = 5)
row a: + ␣ r a t eof | hot=2 shade=5
frame h2: second half, reloaded
row b: e ␣ * ␣ 6 eof | shade=5
ptr lexemeBegin -> a[2]
ptr forward -> a[5]
-->
![Memory. pointers. It holds lexemeBegin and forward. lexemeBegin holds r and points to a\[2\]. forward holds eof and points to a\[5\]. first half (N = 5). It holds a. a holds +, ␣, r, a, t and eof. a\[2\] is highlighted. a\[5\] is greyed out. second half, reloaded. It holds b. b holds e, ␣, *, ␣, 6 and eof. b\[5\] is greyed out.](fig/02-lexical-analysis/buffer-pair.svg)

*Figure 2.7d: Halves of N = 5 characters, each ending in a sentinel eof (grey). forward has read r, a, t and now meets the sentinel. The lexer reloads the second half and forward jumps to its first cell, so rate is found whole even though its e lives in the other half. lexemeBegin must not be overwritten, so a lexeme plus its lookahead can never be longer than N.*

The figure uses N = 5 so it fits on the page; real halves are thousands of characters. Read it as a moment in time: the lexer is in the middle of `rate`. `forward` reaches the end of the first half, the second half is loaded with `e ␣ * ␣ 6`, and `forward` continues at its first cell, `e`. The `r`, `a`, `t` are still in the first half, so the lexeme `rate` can be copied out whole. The price of this design is a limit: if a lexeme plus the characters looked at beyond it were longer than N, `forward` would wrap round into the half where the lexeme began and overwrite it. With N in the thousands that only matters for absurdly long names or strings, and real lexers copy such lexemes out as they go.

**Two tests per character.** Without help, every step of `forward` needs two questions:

```text
if (forward is at end of first half) {
    reload second half;
    forward = beginning of second half;
}
else if (forward is at end of second half) {
    reload first half;
    forward = beginning of first half;
}
else forward++;
/* then: which character is it? (the switch of the diagram) */
```

The first question ("at the end of a half?") is asked for every character, and the answer is almost always no. The second ("which character?") is the real work.

**The sentinel.** Put one extra cell at the end of each half holding a special character, `eof`, that cannot appear in a program. Now the lexer asks only the second question, because the end of a half *shows up as a character* (Dragon Book Fig. 3.5):

```text
switch (*forward++) {
case eof:
    if (forward is at end of first half) {
        reload second half;
        forward = beginning of second half;
    }
    else if (forward is at end of second half) {
        reload first half;
        forward = beginning of first half;
    }
    else /* eof within a half marks the end of input */
        terminate lexical analysis;
    break;
/* cases for the other characters */
}
```

For an ordinary character such as `r`, the `switch` goes straight to its case: one test. Only when the character is `eof` does the lexer work out where it is. There are three possibilities, and they are the three branches: the end of the first half (reload the second), the end of the second half (reload the first), or an `eof` in the *middle* of a half. The last one can only be the real end of the input: when the file runs out, the loader puts an `eof` right after the last character, wherever that falls. So one special character does both jobs, "end of this half" and "end of the file", and the position tells them apart.

### Lexical errors

<!-- teaches: lexical-error = lexical error -->
The lexer sees one lexeme at a time and nothing of the grammar, so few errors are its to catch. It catches a lexeme that no pattern matches at all, or that starts to match and then cannot be finished:

- an illegal character (`@` or `` ` `` in C; gcc accepts `$` in names as an extension);
- an unterminated string or comment;
- a malformed constant, depending on the language: in C, `3.14.15` and `9x` (§2.3).

Here is how gcc 13.3 reports three of them:

```text
error: stray '@' in program
error: missing terminating " character
error: too many decimal points in number
```
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on int a = 5 @ 3; / char *s = \"abc; (scratch/ch02/t4.c) and double d = 3.14.15; (t6.c): stray '@' in program; missing terminating \" character (also printed first as a warning); too many decimal points in number" h=3d883da2 -->

For the unterminated string gcc also prints the same text once as a `warning:` before the `error:` line; the lines above are trimmed to the errors.

**Recovery.** After reporting, the lexer must go on, so that one bad character does not end the whole compilation. The simplest strategy is **panic mode** (§1.4): delete characters from the input until one of them can start a token. Take `x = 2 @ y;`. The lexer returns `x`, `=` and `2`; then `@` starts no token, so it is reported and deleted, and lexing goes on with `y` and `;`. The parser receives `x = 2 y ;`, which is not a statement, so a second error follows from the parser. gcc 13.3 prints exactly this pair:

```text
error: stray '@' in program
error: expected ';' before 'y'
```
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on void f(void){ int x,y; x = 2 @ y; } (scratch/ch02/upd/at.c): stray '@' in program; expected ';' before 'y'" h=b1a05cb3 -->

That second message is not a bug in the compiler. It is the cost of carrying on: recovery lets the compiler report many errors in one run, at the price of follow-on errors caused by the first.

Other strategies repair the input with one small edit, each with an example of when it helps:

| Edit | Broken input | Repaired |
|---|---|---|
| delete one character | `x = 2 @ y` | `x = 2 y` (then the parser complains) |
| insert one character | `"abc;` | `"abc";` (insert the missing quote) |
| replace one character | `x = 1O;` (letter O) | `x = 10;` |
| swap two neighbours | `retrun` | `return` |

Trying every such edit until the input lexes is the idea behind **minimum-distance** correction: find the fewest edits that turn the program into a valid one. It is too costly to do in general, and a guess can make things worse, so real lexers report and use panic mode.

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

<!-- q: idea=lex-tool type=predict -->
3. The rule `{id} { yylval = install_id(); return ID; }` has just matched in `count>=10`. What are `yytext` and `yyleng`, where is `forward`, and what does the next call to `yylex()` return?

<details>
<summary>Answer</summary>

`yytext` is `count` and `yyleng` is 5. `forward` had to read the `>` to know the identifier had ended, and was moved back, so the next call starts at `>`. It returns the code for `>=`, one token by longest match (the rule for `>` alone matches only 1 character). The parser gets `ID` as the return value and the symbol-table entry in `yylval`.

</details>

<!-- q: idea=lex-dfa type=predict -->
4. Using Figure 2.7c (rules `a`, `abb`, `a*b+` in that order), which lexemes and rules come out of `abba`?

<details>
<summary>Answer</summary>

{0,1,3,7} →a→ {2,4,7} →b→ {5,8} →b→ {6,8} →a→ no move. The last accepting state was {6,8}, after `abb`, labelled with rule `abb` because it is listed before `a*b+` (both end there). Restart at the final `a`: {0,1,3,7} →a→ {2,4,7}, end of input, rule `a`. Output: `abb` (rule `abb`), `a` (rule `a`). If you answered `a*b+` for the first lexeme, you applied longest match correctly but forgot the tie-break: both rules match exactly `abb`.

</details>

<!-- q: idea=lexical-error type=predict -->
5. In `y = 3 # 4;` the lexer uses panic mode. What token stream does the parser receive, and who reports the second error?

<details>
<summary>Answer</summary>

The lexer returns `y`, `=`, `3`; `#` starts no token in the middle of a C statement, so it is reported and deleted; then `4` and `;`. The parser receives `y = 3 4 ;` and reports a syntax error at the `4`, because two numbers cannot stand next to each other. The second error is the parser's, and it exists only because the lexer carried on. (gcc words them as `stray '#' in program` and `expected ';' before numeric constant`.)
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on void f(void){ int y; y = 3 # 4; } (scratch/ch02/upd/hash.c): stray '#' in program; expected ';' before numeric constant" h=854c0835 -->

</details>

<!-- q: idea=input-buffering type=explain wrong="sentinels remove the end-of-buffer check" -->
6. A classmate says: "with sentinels, the lexer never checks for the end of a half any more". Explain in two or three sentences what is right and wrong about that.

<details>
<summary>Answer</summary>

Wrong: the check still exists, inside `case eof:`, where the lexer asks whether it is at the end of the first half, the end of the second half, or the true end of input. Right in spirit: that check now runs only when the character read *is* `eof`, which is rare, so an ordinary character costs one test (the `switch`) instead of two. The sentinel does not remove the work; it moves it to the one character that needs it.

</details>

## 2.8 Practice: build a scanner by hand

You can now name tokens, lexemes and patterns, count tokens with maximal munch, write regular definitions and transition diagrams, turn a regular expression into an NFA, the NFA into a DFA, and shrink the DFA, or go straight from the expression to a DFA. These tasks climb from a count to a complete scanner design. Exam-format questions on the whole chapter (GATE MCQ, MSQ and NAT, and semester short and long answers) are in §2.9.

**Revise this**

- Count tokens in a C statement: delete comments, longest match, list then count (§2.2).
- Write a regular definition for identifiers and numbers; draw and walk the relop, id and number diagrams, retracting on a starred state (§2.3).
- Keywords against identifiers: preload the notebook, or one diagram per keyword (§2.3).
- Build a Thompson NFA and count its states (§2.4).
- Compute ε-closures and run the subset construction to a full Dtran table (§2.5).
- Simulate an NFA, and compare its cost with the DFA's (§2.5).
- Minimize a DFA by partition refinement or the pair table, adding a dead state when needed; build a DFA directly with followpos (§2.6).
- Say which Lex rule wins: longest match, then first listed, and how the combined DFA backs up to the last accepting state (§2.7).
- Write the sentinel code and say why the buffer has two halves (§2.7).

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

Round 1, group {1,2,4}: 1 → (2: N, 4: N); 2 → (2: N, 3: A); 4 → (5: A, 4: N). All three differ: {1}, {2}, {4}. Group {3,5}: 3 → (2, 4); 5 → (2, 3). On 1, 3 goes to 4 (non-accepting) and 5 goes to 3 (accepting): split.

Nothing merges: **5 states, already minimal**. Hand-built DFAs in exams are often already minimal; the method proves it, so do not assume a merge must happen.

</details>

<!-- q: idea=lex-tool type=decide -->
**Task 5 (on your own).** A Lex file lists `"="` → ASSIGN before `"=="` → EQ. Does the order matter for the input `a == b`? Explain.

<details>
<summary>Answer</summary>

No. Longest match is applied before rule order. On `==`, the EQ rule matches 2 characters and ASSIGN only 1, so EQ wins whatever the order. Rule order only breaks ties between matches of the same length.

</details>

<!-- q: idea=thompson-construction type=build unseen="identifier scanner" -->
**Task 6 (chapter project).** Design a small scanner over the alphabet {L, D, W}, where L stands for any letter, D for any digit and W for a blank.

(a) For `id → L (L | D)*` alone, build the Thompson NFA, the subset DFA and the minimal DFA.

(b) Now make it a scanner for three tokens: `id` as in (a), `number → D D*` and `ws → W W*`. Join the three Thompson NFAs under one new start state, as Lex does (§2.7), build the combined DFA, label each accepting state with its token, and minimize it. Then scan `LDWDDWL` (that is, `LD DD L`) by longest match.

You are done when every box on the checklist is yes.

<!-- checklist: id=id-scanner -->
- [ ] The NFA has exactly one start and one accepting state.
- [ ] The star part has an ε-arrow that skips it entirely.
- [ ] Every DFA state lists its set of NFA states.
- [ ] Every DFA state has a transition (or a dead state) on both L and D.
- [ ] The minimal DFA has 3 states, one of them dead.
- [ ] The string `D` is rejected and `LDL` is accepted.
- [ ] In (b), each accepting state of the combined DFA names exactly one token.
- [ ] In (b), `LD DD L` gives id, number, id, with the two blanks as ws tokens the scanner drops.

<details>
<summary>Answer</summary>

NFA (Thompson): 0 →L→ 1 (the first letter). Then `(L|D)*` glued to 1: 1 →ε→ 2 and 1 →ε→ 8; 2 →ε→ 3, 2 →ε→ 5; 3 →L→ 4; 5 →D→ 6; 4 →ε→ 7, 6 →ε→ 7; 7 →ε→ 2, 7 →ε→ 8. Accepting: 8. That is 9 states.

Subset construction (the DFA states are named P, Q, R, S, so that none is confused with the symbol D):
- P = ε-closure({0}) = {0}.
- P on L: {1} → closure {1, 2, 3, 5, 8} = Q (accepting). P on D: nothing: dead.
- Q on L: {4} → closure {4, 7, 2, 3, 5, 8} = R (accepting). Q on D: {6} → closure {6, 7, 2, 3, 5, 8} = S (accepting).
- R on L → R, R on D → S, S on L → R, S on D → S.

Minimization (with dead state X): non-accepting {P, X}, accepting {Q, R, S}. P on L → accepting, X on L → X: split. Q, R, S all go to accepting states on both symbols: they merge. Minimal: **3 states**: start, "inside an identifier" (accepting, loops on L and D), and dead. `D` goes start → dead: rejected. `LDL` stays in the accepting state: accepted.

**(b)** The combined NFA has a new start 0 with ε-arrows to three machines: the id NFA of (a) renumbered 1 to 9 (accepting 9), `D D*` as states 10 to 14 (10 →D→ 11, then the star: 11 →ε→ 12, 11 →ε→ 14, 12 →D→ 13, 13 →ε→ 12, 13 →ε→ 14; accepting 14), and `W W*` the same way as 15 to 19 (accepting 19). That is 1 + 9 + 5 + 5 = **20 states**.

The subset construction gives **8 DFA states**:

| DFA state | NFA states | Token | on L | on D | on W |
|---|---|---|---|---|---|
| → start | {0,1,10,15} | none | id1 | num1 | ws1 |
| id1 | {2,3,4,6,9} | id | id2 | id3 | |
| num1 | {11,12,14} | number | | num2 | |
| ws1 | {16,17,19} | ws | | | ws2 |
| id2 | {3,4,5,6,8,9} | id | id2 | id3 | |
| id3 | {3,4,6,7,8,9} | id | id2 | id3 | |
| num2 | {12,13,14} | number | | num2 | |
| ws2 | {17,18,19} | ws | | | ws2 |

Minimization changes in one way: the first partition is by **label**, not just accepting or not. States announcing different tokens must never merge, even though both accept. So start with {start, dead}, {id1, id2, id3}, {num1, num2}, {ws1, ws2}. Start and dead split (start has moves, dead has none), and nothing else splits: **5 states**: start, id, number, ws, dead.

Scan `LDWDDWL`: from start, L, D stay in id; W has no move from id, so back up: `LD` is an id. Then W, and D has no move from ws: `W` is ws, dropped. Then D, D in number, W no move: `DD` is a number. Then `W` (ws, dropped) and `L` (id, at the end of input). Tokens: id, number, id.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v2.py: combined NFA 20 states, subset 8 states with labels as tabled, label-respecting minimization 5 (start, dead, id, number, ws); scan LDWDDWL -> id(LD) ws number(DD) ws id(L)" h=e41ab524 -->

</details>

<!-- q: idea=lex-tool type=recall look="the flex manual, section How the Input Is Matched" unseen="flex default rule" -->
**Task 7 (find it yourself).** This chapter never says what a Lex-generated scanner does with a character that no rule matches, for example `@` in a file whose rules never mention `@`. Find the answer in the flex manual (the section on how the input is matched), not in this book. Say what happens to the character and where it goes.

<details>
<summary>Answer</summary>

The flex manual, section "How the Input is Matched", says that if no match is found, the **default rule** runs: the next character in the input is taken as matched and copied to the standard output. So the unmatched `@` is copied to the output, just as the action `ECHO` would copy it, and scanning continues with the next character. Nothing is reported as an error, which surprises people: a scanner with a missing rule quietly prints stray characters among its output. Real specifications add a last rule `.` that reports an error, so that every character matches something.
<!-- checked: how=source date=2026-11-29 ref="flex manual, How the Input is Matched (web.mit.edu/gnu/doc/html/flex_2.html): if no match is found, the default rule is executed: the next character is considered matched and copied to the standard output" h=b85a1440 -->

</details>

## 2.9 Question bank

This bank is for the week before the exam. The problems are new: no expression, piece of code or input string in a numerical item below appears earlier in the chapter, so you cannot answer from memory of a worked example. The essay items ask for the standard diagrams and algorithms, as real papers do. The GATE items follow the three GATE formats (MCQ, MSQ, NAT); §12.1 explains how each is marked, so read that first if you have not. The semester items come in two sizes: short answers worth 2 to 5 marks, and long answers worth 10, each with the skeleton to write first and a full model answer.

Each question shows its format, marks, difficulty (★ quick, ★★ standard, ★★★ the kind that separates the top of the class) and the section it tests. Every answer gives the result, the method and the trap: the wrong answer an examiner hopes you will choose, and why it is tempting. Every number here was computed by a program, not by hand. Write your answer before you open one.

### GATE-style: MCQ (one correct option)

<!-- q: idea=reserved-word type=decide -->
**Q1** (MCQ, 1 mark, ★, §2.1, §2.3) In a C compiler, the fact that `while` is a keyword and not an identifier is established during:

- (A) parsing
- (B) lexical analysis
- (C) semantic analysis
- (D) code generation

<details>
<summary>Answer</summary>

**(B).** The lexer decides the token name when it cuts the lexeme, either because `while` was preloaded in the symbol table as a reserved word or because a keyword rule is listed before the identifier rule (§2.3). Trap (A): the parser *uses* the keyword token, but it never sees characters, so it cannot be the one that recognises them.

</details>

<!-- q: idea=regular-definition type=decide -->
**Q2** (MCQ, 1 mark, ★, §2.3) The lexical structure of a programming language such as Java can be recognised by a machine that is, for that job, both necessary and sufficient. That machine is a:

- (A) finite automaton
- (B) deterministic pushdown automaton
- (C) non-deterministic pushdown automaton
- (D) Turing machine

<details>
<summary>Answer</summary>

**(A).** Token patterns are regular expressions, and every regular language is recognised by a finite automaton, which needs no stack. Trap (B): a deterministic pushdown automaton is what the *parser* needs for the grammar; it is sufficient for tokens too, but not necessary.

</details>

<!-- q: idea=regular-definition type=explain wrong="the lexer checks matching brackets" -->
**Q3** (MCQ, 1 mark, ★★, §2.3) Consider two statements. I: token patterns are specified by regular expressions and recognised by finite automata. II: the lexer checks that every `(` has a matching `)`. Which is correct?

- (A) I only
- (B) II only
- (C) both
- (D) neither

<details>
<summary>Answer</summary>

**(A).** Balanced brackets are not regular: a DFA with k states cannot tell k + 1 different depths apart (§2.3), so the lexer just returns each `(` and `)` as a token and the parser, which has a stack, matches them. Trap (C): the lexer *sees* every bracket, which makes it feel responsible for them.

</details>

<!-- q: idea=token-counting type=apply unseen="z = x---y+++w;" -->
**Q4** (MCQ, 1 mark, ★★, §2.2) How many tokens are in `z = x---y+++w;`?

- (A) 8
- (B) 9
- (C) 10
- (D) 12

<details>
<summary>Answer</summary>

**(C) 10**: `z | = | x | -- | - | y | ++ | + | w | ;`. Maximal munch takes `--` first, leaving one `-`; then `++` first, leaving one `+`. Trap (D): 12 comes from splitting `--` and `++` into single characters.

</details>

<!-- q: idea=token-counting type=predict wrong="// is always a comment" unseen="C89 against C99 comments" -->
**Q5** (MCQ, 2 marks, ★★★, §2.2) A C99 (or later) compiler reads `int a=b//*c*/d` and, on the next line, `;`. How many tokens does its lexer produce?

- (A) 5
- (B) 6
- (C) 7
- (D) 8

<details>
<summary>Answer</summary>

**(A) 5**: `int | a | = | b | ;`. Since C99, `//` starts a comment that runs to the end of the line, so `//*c*/d` is all comment, and only the `;` on the next line survives. Trap (B): under C89 there is no `//` comment, so the chopper sees `/` then the comment `/*c*/`, giving `int a = b / d ;`, 6 tokens. Running `gcc -E` on the two lines with `-std=c89` prints `int a=b/ d`, and with `-std=c99` prints `int a=b`.
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -E -std=c89 vs -std=c99 on scratch/ch02/m5.c: c89 gives int a=b/ d ; c99 gives int a=b ;" h=24f4e826 -->

</details>

<!-- q: idea=thompson-construction type=apply unseen="(a|b)*(ab|ba)" -->
**Q6** (MCQ, 2 marks, ★★, §2.4) How many states does the Thompson NFA for `(a|b)*(ab|ba)` have, with concatenation merging two states into one as in §2.4?

- (A) 14
- (B) 15
- (C) 16
- (D) 18

<details>
<summary>Answer</summary>

**(B) 15.** Use the formula: 6 symbols give 12 states; two `|` and one `*` add 2 each, 6 more (18); three concatenations (`(a|b)*` with `(ab|ba)`, `a` with `b`, `b` with `a`) take away 3: 15. Trap (D): 18 is the count when concatenation is glued with an ε-arrow instead of merging, so nothing is subtracted.

</details>

<!-- q: idea=epsilon-closure type=apply unseen="(a|bc)*d NFA" -->
**Q7** (MCQ, 1 mark, ★★, §2.5) The Thompson NFA for `(a|bc)*d` has states 0 to 9. Its ε-arrows are 0→1, 0→8, 1→2, 1→4, 3→7, 6→7, 7→1, 7→8, and its symbol arrows are 2 –a→ 3, 4 –b→ 5, 5 –c→ 6, 8 –d→ 9. What is ε-closure({6})?

- (A) {6, 7}
- (B) {6, 7, 8}
- (C) {1, 2, 4, 6, 7, 8}
- (D) {1, 2, 4, 6, 7, 8, 9}

<details>
<summary>Answer</summary>

**(C).** Start with 6 itself. 6 →ε→ 7. From 7, ε to 1 (repeat) and 8 (leave the star). From 1, ε to 2 and 4. States 2, 4 and 8 have only symbol arrows out. Trap (D): 9 is reached from 8 only by reading a `d`, and a closure never reads input. Trap (B): stopping at the first level of ε-arrows.

</details>

<!-- q: idea=subset-construction type=apply wrong="the DFA has one state per NFA state" -->
**Q8** (MCQ, 1 mark, ★★, §2.5) An NFA has 6 states. At most how many states can the subset construction produce, counting the empty set as the dead state?

- (A) 6
- (B) 12
- (C) 36
- (D) 64

<details>
<summary>Answer</summary>

**(D) 64 = 2⁶.** Each DFA state is a subset of the 6 NFA states, and a set of 6 things has 2⁶ subsets, the empty one included. Trap (A): one DFA state per NFA state is the size you hope for, not the bound.

</details>

<!-- q: idea=dfa-minimization type=apply unseen="five-state DFA, accepting B and D" -->
**Q9** (MCQ, 2 marks, ★★, §2.6) A DFA over {0, 1} has start A and accepting states B and D: A 0→B 1→B; B 0→D 1→E; C 0→B 1→C; D 0→D 1→C; E 0→B 1→C. Which pair of states is equivalent?

- (A) A and C
- (B) B and D
- (C) B and E
- (D) D and E

<details>
<summary>Answer</summary>

**(B).** All five states are reachable. Round 0 marks every accepting/non-accepting pair, which rules out (C) and (D). For A and C: on 1, A goes to B (accepting) and C goes to C (not): marked, so (A) is out. B and D: on 0 both go to D, on 1 they go to E and C, and C and E turn out equivalent too (on 0 both go to B, on 1 both to C), so B and D are never marked. The pair table run by a program agrees: only BD and CE stay unmarked. Trap (A): A and C look alike because neither accepts and both have a 1-arrow that seems to loop; check where each 1 actually goes.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/tablefill.py M9 DFA: BD and CE equivalent, all other pairs marked (AC and AE in round 1 on input 1)" h=ca96a021 -->

</details>

<!-- q: idea=lex-tool type=predict unseen="x<<<=y" -->
**Q10** (MCQ, 2 marks, ★★, §2.7) A Lex file lists these rules in order: `"<"` LT, `"<="` LE, `"<<"` SHL, `"<<="` SHLEQ, `[a-z]+` ID, `" "` (skip). What token sequence does the input `x<<<=y` produce?

- (A) ID SHL LE ID
- (B) ID LT SHLEQ ID
- (C) ID LT LT LE ID
- (D) ID SHLEQ LT ID

<details>
<summary>Answer</summary>

**(A).** After `x`, the rest is `<<<=y`. The longest rule that matches a prefix is `<<` (length 2); `<<=` would need `=` as the third character, but the third is `<`. Then the rest `<=y` gives `<=`, then `y`. Trap (B): `<` then `<<=` is a split a human might prefer, but Lex never gives up length now to gain it later: it takes the longest match at the current position and moves on.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/lexsim.py: x<<<=y -> ID SHL LE ID" h=256515fe -->

</details>

<!-- q: idea=lex-dfa type=predict wrong="shortest match first" unseen="T1 T2 T3 patterns" -->
**Q11** (MCQ, 2 marks, ★★★, §2.7) A lexer has three patterns over {a, b}: T1 = `a*b`, T2 = `(ab)*a`, T3 = `b(a|b)b`. It always takes the longest prefix that matches some pattern, breaking ties by the first-listed pattern. What is its output for `abababb`?

- (A) T2 T1 T1
- (B) T1 T1 T3
- (C) T1 T2 T3
- (D) T2 T3

<details>
<summary>Answer</summary>

**(A).** At the start, T1 can match `ab` (length 2), T2 can match `a`, `aba` or `ababa` (length 5), and T3 cannot start with `a`. Longest wins: `ababa` by T2. The rest is `bb`: T1 matches `b` (length 1); T3 would need three characters. So `b` by T1, then the last `b` by T1. Trap (B): cutting `ab` with T1 first is "first match" thinking; the lexer compares every pattern's longest match before cutting.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/lexsim.py: abababb -> T2 ababa, T1 b, T1 b" h=18fe1fc8 -->

</details>

<!-- q: idea=input-buffering type=explain wrong="sentinels let lexemes be longer than a half" -->
**Q12** (MCQ, 1 mark, ★, §2.7) In the buffer-pair scheme, sentinels:

- (A) allow lexemes longer than the buffer
- (B) reduce the work per character to one test in the common case
- (C) remove the need for the `forward` pointer
- (D) detect lexical errors

<details>
<summary>Answer</summary>

**(B).** The `eof` at the end of each half turns "am I at the end of a half?" into "is this character `eof`?", which the `switch` on the character already asks. Trap (A): the limit "lexeme plus lookahead at most N" is untouched; sentinels change the cost of a test, not the size of the buffer.

</details>

<!-- q: idea=nfa-simulation type=explain -->
**Q13** (MCQ, 1 mark, ★★, §2.5) Recognising a string of length m with an n-state NFA by simulation, and with the equivalent DFA already built, takes time:

- (A) O(m) and O(m)
- (B) O(n·m) and O(m)
- (C) O(m) and O(n·m)
- (D) O(2ⁿ·m) and O(m)

<details>
<summary>Answer</summary>

**(B).** Simulation updates a set of up to n states for every character; the DFA makes one table look-up per character. Trap (D): 2ⁿ is the worst-case *number of DFA states*, a cost paid once when the DFA is built, not a cost per character.

</details>

### GATE-style: MSQ (one or more correct options)

<!-- q: idea=lexeme type=decide -->
**Q14** (MSQ, 1 mark, ★★, §2.1) Which of these are true?

- (A) In `t = t + 1;` the two lexemes `t` give two tokens with the same attribute.
- (B) White space produces a token in C.
- (C) The lexer may enter an identifier into the symbol table.
- (D) The lexer reports `fi (x)` as a misspelt keyword.

<details>
<summary>Answer</summary>

**(A) and (C).** Both `t`s become `<id, entry of t>`: two token occurrences, one attribute. The lexer installs new names as it meets them (§2.1, `installID()` in §2.3). (B) is false: white space only separates tokens. (D) is false: `fi` is a valid identifier, and the lexer has no idea what you meant. Trap: ticking (D) because the error *is* real; it is just found later.

</details>

<!-- q: idea=regular-definition type=apply unseen="0.5E+10 and 1.2.3" -->
**Q15** (MSQ, 1 mark, ★★, §2.3) With `number → digits ( . digits )? ( E [+-]? digits )?`, which strings are matched **as one whole token**?

- (A) `0.5E+10`
- (B) `12E`
- (C) `7`
- (D) `1.2.3`

<details>
<summary>Answer</summary>

**(A) and (C).** (A) is digits `0`, fraction `.5`, exponent `E+10`. (C) is just digits. (B): only `12` matches; `E` must be followed by digits. (D): only `1.2` matches; the second `.` has nothing to attach to. Trap: ticking (B) because a diagram walks into state 16 on `E`; walking in is not accepting (§2.3, `12E;`).
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v3.py: re.fullmatch of the number definition: 0.5E+10 yes, 12E no, 7 yes, 1.2.3 no" h=f4990421 -->

</details>

<!-- q: idea=dfa-minimization type=explain wrong="the direct method gives the minimal DFA" -->
**Q16** (MSQ, 2 marks, ★★★, §2.6) Which of these are true?

- (A) The minimal DFA of a regular language is unique up to renaming its states.
- (B) The direct (followpos) method always produces the minimal DFA.
- (C) An unreachable state can never make two reachable states distinguishable.
- (D) Two non-accepting states with identical rows in the transition table are equivalent.

<details>
<summary>Answer</summary>

**(A), (C) and (D).** (A) is the Myhill–Nerode result (§2.6). (C): telling two reachable states apart uses strings read from them, and those only visit reachable states; an unreachable state can only add itself to the count. (D): identical rows and the same acceptance mean every string leads both to the same state. (B) is false: for `ab*|ab` the direct method builds 3 states plus a dead state, while the minimal DFA has 2 plus the dead state. Trap: ticking (B) because the method worked perfectly on `(a|b)*abb`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/dmin.py ab*|ab: direct 3 + dead, minimal complete 3; run3.py: 20,000 random DFAs, unreachable states never changed the grouping of reachable states" h=c593daf6 -->

</details>

<!-- q: idea=lex-tool type=recall -->
**Q17** (MSQ, 1 mark, ★★, §2.7) About Lex, which hold?

- (A) `yytext` holds the lexeme just matched.
- (B) `yyleng` is its length.
- (C) In `r/s`, the text matched by s becomes part of `yytext`.
- (D) When two rules match the same longest lexeme, the last-listed rule wins.

<details>
<summary>Answer</summary>

**(A) and (B).** (C) is false: s is trailing context, checked and then left in the input for the next token. (D) is false: the first-listed rule wins. Trap: (C), because the matcher did read s, so it feels as if s was "matched".

</details>

<!-- q: idea=lexical-error type=decide unseen="gcc lexer errors" -->
**Q18** (MSQ, 2 marks, ★★, §2.7) For which of these lines does gcc report an error **from its lexer**?

- (A) `x = y # z;`
- (B) `c = 'x;`
- (C) `int while = 3;`
- (D) `y = 3.4.5;`

<details>
<summary>Answer</summary>

**(A), (B) and (D).** gcc 13.3 says `stray '#' in program` for (A), `missing terminating ' character` for (B) and `too many decimal points in number` for (D): each is a lexeme no pattern accepts. (C) is a syntax error: `while` is a perfectly good keyword token in the wrong place, and gcc says `expected identifier or '(' before 'while'`. Trap: ticking (C) because "a keyword used as a name" sounds like a word problem; the word is fine, its position is not.
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -c on scratch/ch02/s5a.c to s5d.c: stray '#' in program; missing terminating ' character; expected identifier or '(' before 'while'; too many decimal points in number" h=0e8eafbd -->

</details>

### GATE-style: NAT (type the number)

<!-- q: idea=token-counting type=apply unseen="for loop with char constant" -->
**Q19** (NAT, 1 mark, ★★, §2.2) How many tokens are in `for (int k = n-1; k >= 0; k--) s[k] = '\0';`?

<details>
<summary>Answer</summary>

**23**: `for | ( | int | k | = | n | - | 1 | ; | k | >= | 0 | ; | k | -- | ) | s | [ | k | ] | = | '\0' | ;`. Method: one token per item in the list, then count the list. Trap: splitting `'\0'` into quote, backslash, zero, quote; a character constant is one token.

</details>

<!-- q: idea=token-counting type=apply wrong="anything between /* and */ is a comment" unseen="swap with comment marks in a string" -->
**Q20** (NAT, 2 marks, ★★★, §2.2) How many tokens are in these two lines?

```c
/* swap */ t = *p; *p = *q; *q = t; // done
puts("a /* b */ c"); x = y/ *z;
```

<details>
<summary>Answer</summary>

**28**: 16 on the first line (`t = * p ;` is 5, then `* p = * q ;` is 6, then `* q = t ;` is 5) and 12 on the second (`puts ( "a /* b */ c" ) ;` is 5, `x = y / * z ;` is 7). Two traps: the `/* b */` inside the string is part of the string, and `/ *z` with a space between is divide and dereference, not the start of a comment.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/ctok.py via bank.py: 28 tokens" h=8c838034 -->

</details>

<!-- q: idea=token-counting type=apply unseen="dense if-else line" -->
**Q21** (NAT, 1 mark, ★★, §2.2) How many tokens are in `if(a!=b&&c<=d)e<<=2;else f->g[3]=~h;`?

<details>
<summary>Answer</summary>

**25**: `if ( a != b && c <= d ) e <<= 2 ; else f -> g [ 3 ] = ~ h ;`. `!=`, `&&`, `<=`, `<<=` and `->` are one token each by longest match. Trap: 31, from splitting all five (`<<=` into three).

</details>

<!-- q: idea=thompson-construction type=apply unseen="(a*|b*)c" -->
**Q22** (NAT, 1 mark, ★★, §2.4) How many states does the Thompson NFA for `(a*|b*)c` have (concatenation merges states)?

<details>
<summary>Answer</summary>

**11.** 3 symbols give 6 states; two `*` and one `|` add 6 (12); one concatenation takes 1 away. Trap: 12, the ε-glue convention, or forgetting that each star adds its own two states.

</details>

<!-- q: idea=subset-construction type=apply unseen="(a|b)*(aa|bb)" -->
**Q23** (NAT, 2 marks, ★★★, §2.5) How many DFA states does the subset construction produce from the Thompson NFA of `(a|b)*(aa|bb)`? (No dead state is needed.)

<details>
<summary>Answer</summary>

**5.** The NFA has 15 states. The sets are A (start), B "just saw a", C "just saw b", D "saw aa" (accepting) and E "saw bb" (accepting); every state has both arrows, so no dead state. Minimization also leaves 5: D and E both accept, but D on `b` goes to C while E on `b` goes to E. Trap: 4, from merging the two accepting states because "both mean a double letter"; they differ in what one more letter does.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/bank2.py (a|b)*(aa|bb): NFA 15, subset A-E, minimization splits D and E: 5" h=b167016f -->

</details>

<!-- q: idea=dfa-minimization type=apply wrong="unreachable states do no harm" unseen="six-state DFA with F unreachable" -->
**Q24** (NAT, 2 marks, ★★, §2.6) A DFA over {0, 1} has start A and accepting states A, C and E: A 0→C 1→B; B 0→D 1→C; C 0→B 1→E; D 0→D 1→C; E 0→D 1→C; F 0→B 1→A. How many states does the minimal DFA have?

<details>
<summary>Answer</summary>

**3.** Step 0: nothing leads to F, so remove it. Then {A, C, E} against {B, D}. A on 0 goes to C (accepting) while C and E on 0 go to B and D (not): A splits off. C and E agree: on 0 both go to a non-accepting state (B and D), on 1 both go to an accepting one (E and C). B and D have identical rows (0 → D, 1 → C). Final: {A}, {C, E}, {B, D}. Trap: 4, from keeping F, which survives as a state of its own.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/tablefill.py N6: with step 0 [A] [C,E] [B,D]; without, F survives alone (4)" h=76201583 -->

</details>

<!-- q: idea=followpos type=apply unseen="a*b*a direct" -->
**Q25** (NAT, 2 marks, ★★★, §2.6) How many DFA states does the direct (followpos) method build for `a*b*a`, not counting a dead state?

<details>
<summary>Answer</summary>

**4.** Positions a1 b2 a3 #4. followpos: 1 → {1,2,3}, 2 → {2,3}, 3 → {4}. States: {1,2,3} (start), {1,2,3,4} (accepting: on `a` from the start, positions 1 and 3), {2,3} (on `b`), {4} (accepting: `a` from {2,3}). Trap: forgetting that `a*` and `b*` are both nullable, so firstpos of the root already contains 3, and a single `a` is accepted.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/direct.py a*b*a: followpos 1:{1,2,3} 2:{2,3} 3:{4}; states {123} {1234}* {23} {4}*" h=99875342 -->

</details>

<!-- q: idea=lex-tool type=predict unseen="if if2 2if ifif" -->
**Q26** (NAT, 1 mark, ★★, §2.7) Lex rules in order: `if` → IF; `[a-z][a-z0-9]*` → ID; `[0-9]+` → NUM; `" "+` → (skip). How many tokens are returned to the parser for `if if2 2if ifif`?

<details>
<summary>Answer</summary>

**5**: IF, ID (`if2`), NUM (`2`), IF, ID (`ifif`). `2if` is two tokens: `2` by NUM, and then `if`, which both IF and ID match with length 2, so the first-listed IF wins. `ifif` is one ID by longest match. Trap: 6 or 7, from counting the skipped blanks or cutting `ifif` into two keywords.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/lexsim.py: if if2 2if ifif -> IF ID(if2) NUM(2) IF ID(ifif) plus WS" h=3a100be9 -->

</details>

### Semester: short answers

<!-- q: idea=transition-diagram type=explain -->
**Q27** (4 marks, ★★, §2.3) Draw the transition diagram for relational operators and explain the `*` on some of its states. Write the code for one starred state.

<details>
<summary>Answer</summary>

Draw Figure 2.3a: start 0; `<` to 1, then `=` to 2 (LE), `>` to 3 (NE), `other` to 4* (LT); `=` to 5 (EQ); `>` to 6, then `=` to 7 (GE), `other` to 8* (GT). The `*` means the lexer had to read one character beyond the lexeme to know it had ended, so it must retract `forward` by one before returning; that character begins the next token. Only LT and GT carry it, because LE, NE, EQ and GE end on a character that belongs to the lexeme. Code for state 8: `case 8: retract(); return GT;`.

Marks are usually lost for drawing a star on LE or GE, or for not saying *why* the retraction is needed.

</details>

<!-- q: idea=reserved-word type=explain -->
**Q28** (4 marks, ★★, §2.3) How does a lexer distinguish keywords from identifiers? Give two methods and one advantage of each.

<details>
<summary>Answer</summary>

**Method 1: reserved words in the symbol table.** Before scanning, enter every keyword with its token name. One diagram (letter, then letters and digits) recognises both; at its accepting state, `installID()` finds or enters the lexeme and `getToken()` returns the stored token name: `if` for `if`, `id` for `ifx`. Advantage: one small diagram, and adding a keyword is adding one row of data.

**Method 2: a diagram per keyword.** For `if`: i, f, then a check that the next character is not a letter or digit, so that `ifx` does not match. The keyword diagrams get priority over the identifier diagram on equal lexemes. Advantage: no table look-up to recognise a keyword. Cost: many more states.

Lex gets the effect of method 2 by listing keyword rules before the identifier rule.

</details>

<!-- q: idea=lexical-error type=explain -->
**Q29** (4 marks, ★★, §2.7) Explain lexical error recovery. What is panic mode? Give an example of each single-character repair.

<details>
<summary>Answer</summary>

A lexical error is a prefix of the remaining input that no pattern can match: an illegal character, an unterminated string or comment, a malformed constant. After reporting it, the lexer recovers so compilation can go on and report later errors. **Panic mode** deletes characters until one can start a token: in `x = 2 @ y;` the `@` is deleted and the parser receives `x = 2 y ;`, which then causes a follow-on syntax error. Single-character repairs: **delete** one (`@`); **insert** one (`"abc;` → `"abc";`); **replace** one (`1O` with a letter O → `10`); **transpose** two neighbours (`retrun` → `return`). **Minimum-distance** correction looks for the fewest such edits that make the whole program valid; it is too costly in general, so compilers mostly use panic mode.

</details>

<!-- q: idea=lex-tool type=explain -->
**Q30** (3 marks, ★★, §2.7, §2.3) What is the lookahead operator `/` in Lex? Why did FORTRAN need it?

<details>
<summary>Answer</summary>

`r/s` matches r only when it is followed by s; only r goes into `yytext`, and the characters matched by s stay in the input. FORTRAN ignores blanks, so `DO5I=1.25` assigns to a variable `DO5I` while `DO5I=1,25` starts a loop: whether `DO` is a keyword depends on the comma much later. The rule `DO/({letter}|{digit})*=({letter}|{digit})*,` returns the keyword `DO` only when the comma is there.

</details>

<!-- q: idea=nfa-simulation type=decide -->
**Q31** (4 marks, ★★, §2.5) Compare simulating an NFA with running the equivalent DFA, in build time and time per string. When should a tool choose each?

<details>
<summary>Answer</summary>

| | Build once | Per string x |
|---|---|---|
| NFA simulation | O(\|r\|) | O(\|r\| × \|x\|) |
| DFA, typical | O(\|r\|³) | O(\|x\|) |
| DFA, worst | O(\|r\|² 2^\|r\|) | O(\|x\|) |

Simulation keeps a set of states and updates it per character: cheap to start, slower to run. The DFA is costly to build (worst case exponential, from the subset construction) but then costs one look-up per character. A lexer generator builds the DFA, because the lexer runs over millions of characters. A one-off search (an editor's find, a `grep` run) simulates, or builds DFA states lazily, only those the input visits.

</details>

<!-- q: idea=lex-tool type=recall -->
**Q32** (3 marks, ★, §2.7) What are `yylex()`, `yytext`, `yyleng`, `yylval` and `yywrap()`?

<details>
<summary>Answer</summary>

`yylex()` is the generated scanner: each call returns one token code to the parser (0 at the end of input). `yytext` holds the lexeme just matched and `yyleng` its length. `yylval` is the global through which the token's attribute travels to the parser (the parser generator declares it in `y.tab.h`). `yywrap()` is called when the input ends: it returns 1 to stop or 0 if it has arranged more input.

</details>

<!-- q: idea=regular-definition type=explain unseen="nested comments" -->
**Q33** (5 marks, ★★★, §2.3) Why can a lexer's DFA not recognise nested comments `/* /* */ */` or balanced parentheses? How do real tools cope? Give a regular expression for C comments, which do not nest.

<details>
<summary>Answer</summary>

To accept nesting, a machine must remember the current depth, which has no upper bound. A DFA with k states reading 0, 1, ..., k opening brackets sees k + 1 prefixes with only k states, so two different depths i ≠ j end in the same state; adding i closing brackets makes one string balanced and the other not, yet the DFA must answer the same for both. So no DFA works. Real tools cope in two ways: brackets are left to the parser, which has a stack; nested comments are handled by a counter in the lexer's actions (increment at each opener, decrement at each closer, leave the comment at zero), which works but is no longer a pure DFA. C comments end at the first `*/`, so a regular expression suffices: `"/*" ( [^*] | \*+ [^*/] )* \*+ "/"`. It was checked against a direct matcher on all 88,573 strings of `/`, `*`, `a` up to length 10.

</details>

<!-- q: idea=table-filling type=apply unseen="five-state DFA, accepting E" -->
**Q34** (5 marks, ★★, §2.6) Using the table-filling method, minimise this DFA over {0, 1}: start A, accepting {E}; A 0→A 1→C; B 0→C 1→B; C 0→E 1→B; D 0→E 1→B; E 0→C 1→D.

<details>
<summary>Answer</summary>

All five states are reachable (A → C → E → D, C → B). Round 0 marks AE, BE, CE, DE. Round 1, using symbol 0: AC (A and E), AD (A and E), BC (C and E), BD (C and E). Round 2: AB (on 0, A and C, marked in round 1). Round 3 marks nothing. **CD** is never marked: on 0 both go to E, on 1 both go to B. Merge them: **4 states**, A, B, {C, D}, E. Partition refinement agrees: {A,B,C,D}{E} → {A,B}{C,D}{E} → {A}{B}{C,D}{E}.

| | A | B | C | D |
|---|---|---|---|---|
| **B** | 2 | | | |
| **C** | 1 | 1 | | |
| **D** | 1 | 1 | = | |
| **E** | 0 | 0 | 0 | 0 |

Here each round uses only the marks made in earlier rounds; if you mark as you go, AB may already be marked in round 1, and the final table is the same. Trap: merging A and B because neither accepts and each has a self-loop; on 0, A stays at A while B goes to C, and A and C are already different.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v1.py (tablefill on the SA8 DFA): round 0 AE BE CE DE; round 1 AC AD BC BD; round 2 AB; CD equivalent; partition rounds [E][ABCD] -> [AB][CD] -> [A][B][CD]" h=8b37d386 -->

</details>

### Semester: long answers

<!-- q: idea=followpos type=apply unseen="(a|b)*b(a|ε)" -->
**Q35** (10 marks, ★★★, §2.6) Construct a DFA directly from the regular expression `(a|b)*b(a|ε)` using the tree of the augmented expression and followpos. Show nullable, firstpos and lastpos at every node.

<details>
<summary>Answer</summary>

**Skeleton.** Augment with `#` → number the positions → the tree → rules table → value at each node → followpos table → DFA construction → transition table and diagram → check two strings.

**Model answer.**

1. Augmented expression `(a|b)*b(a|ε)#`. Positions: a1 b2 b3 a4 #5. (ε is a leaf but gets no position.)
2. The tree (as in Figure 2.6c): root `·` with right child #5; its left child `·` joins `(a|b)*b` with `(a|ε)`; that left part is `·` of `(a|b)*` and b3.
3. Rules (§2.6): leaf ε nullable, ∅, ∅; position leaf {i}, {i}; `|` unions; `*` nullable, copies its child; `·` firstpos(c1) ∪ firstpos(c2) only if c1 nullable, lastpos(c1) ∪ lastpos(c2) only if c2 nullable.
4. Values, bottom-up:

| Node | nullable | firstpos | lastpos |
|---|---|---|---|
| a1 | no | {1} | {1} |
| b2 | no | {2} | {2} |
| a1 \| b2 | no | {1,2} | {1,2} |
| (a\|b)* | **yes** | {1,2} | {1,2} |
| b3 | no | {3} | {3} |
| (a\|b)* · b3 | no | {1,2,3} | {3} |
| a4 | no | {4} | {4} |
| ε | yes | ∅ | ∅ |
| a4 \| ε | **yes** | {4} | {4} |
| (…b) · (a\|ε) | no | {1,2,3} | **{3,4}** |
| #5 | no | {5} | {5} |
| root | no | {1,2,3} | {5} |

5. followpos. Star: lastpos {1,2} gets firstpos {1,2}. `(a|b)* · b3`: 1, 2 get {3}. `(…b) · (a|ε)`: 3 gets {4}. Root: lastpos of the left part is {3,4}, so 3 and 4 get {5}.

| Position | 1 (a) | 2 (b) | 3 (b) | 4 (a) | 5 (#) |
|---|---|---|---|---|---|
| followpos | {1,2,3} | {1,2,3} | **{4,5}** | {5} | ∅ |

6. DFA. Start A = firstpos(root) = {1,2,3}.
   - A on a (position 1): {1,2,3} = A. A on b (positions 2, 3): {1,2,3} ∪ {4,5} = {1,2,3,4,5} = B, accepting (holds 5).
   - B on a (positions 1, 4): {1,2,3} ∪ {5} = {1,2,3,5} = C, accepting. B on b (2, 3): B.
   - C on a (1): A. C on b (2, 3): B.

| State | Positions | a | b |
|---|---|---|---|
| → A | {1,2,3} | A | B |
| * B | {1,2,3,4,5} | C | B |
| * C | {1,2,3,5} | A | B |

7. Three states, and they are already minimal (B and C both accept but differ on `a`). The language is "strings ending in `b` or `ba`". Check: `ab` goes A → A → B, accepted; `abaa` goes A → A → B → C → A, rejected.

The mark-winning step is 5: followpos(3) contains 5 *because* `(a|ε)` is nullable, so a string may end right after b3.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/direct.py '(a|b)*b(a|ε)': node values as tabled, followpos 1:{1,2,3} 2:{1,2,3} 3:{4,5} 4:{5}, DFA {123} {12345}* {1235}*" h=e9d83fd7 -->

</details>

<!-- q: idea=lex-tool type=build unseen="mini-language Lex spec" -->
**Q36** (10 marks, ★★, §2.7) Write a Lex program for a small language with keywords `if` and `else`, identifiers, unsigned integers, the relational operators `<`, `<=`, `==`, `!=`, `>`, `>=`, and white space to be skipped. Explain its three sections, the variables it uses, how Lex resolves conflicts, and how it becomes a running lexer. Give the token stream for `if x1<=10 else y`.

<!-- checklist: id=lex-spec -->
- [ ] `%{` and `%}` stand on lines of their own.
- [ ] The keyword rules come before the identifier rule.
- [ ] The white-space action returns nothing.
- [ ] Every token rule returns a code, and sets `yylval` where the token has an attribute.
- [ ] You can say why `<=` wins over `<` whatever their order.
- [ ] Your stream for `if x1<=10 else y` is IF, ID, RELOP, NUM, ELSE, ID.

<details>
<summary>Answer</summary>

**Skeleton.** The pipeline (Figure 2.7a) → the three sections → the specification → conflict rules → `yytext`, `yyleng`, `yylval` → the token stream.

**Model answer.**

*How it runs.* The Lex compiler turns `lex.l` into `lex.yy.c`, which holds `yylex()`, the transition table of one DFA built from all the patterns, and a driver. A C compiler turns that into object code linked with the parser, which calls `yylex()` each time it needs a token.

*The specification* (flex is not installed on the machine that checked this book, so it is shown, not run):

```text
%{
#include "y.tab.h"     /* IF, ELSE, ID, NUM, RELOP, LT ... shared with the parser */
int install_id(void);  /* look yytext up in the symbol table, insert if new */
int install_num(void);
%}
delim   [ \t\n]
ws      {delim}+
letter  [A-Za-z]
digit   [0-9]
id      {letter}({letter}|{digit})*
number  {digit}+
%%
{ws}      { /* no action and no return */ }
if        { return IF; }
else      { return ELSE; }
{id}      { yylval = install_id(); return ID; }
{number}  { yylval = install_num(); return NUM; }
"<"       { yylval = LT; return RELOP; }
"<="      { yylval = LE; return RELOP; }
"=="      { yylval = EQ; return RELOP; }
"!="      { yylval = NE; return RELOP; }
">"       { yylval = GT; return RELOP; }
">="      { yylval = GE; return RELOP; }
%%
int install_id(void)  { /* uses yytext and yyleng */ }
int install_num(void) { /* enters the constant */ }
```

*The three sections.* Declarations: C code between `%{` and `%}` copied as-is, then regular definitions. Translation rules: pattern and action; a `return` gives the parser a token code. Auxiliary functions: C helpers copied to the end.

*Variables.* `yytext` is the lexeme matched, `yyleng` its length, `yylval` carries the attribute (the symbol-table entry for an id, the operator for a relop) to the parser.

*Conflicts.* Longest match first: on `<=`, the `"<="` rule matches 2 characters and `"<"` only 1, so LE wins whatever the order. Then first listed: `if` matches both the `if` rule and `{id}` with length 2, so `if` must be listed before `{id}`; `ifx` is still an ID, being longer.

*Output.* `if x1<=10 else y` gives IF, ID (`x1`), RELOP (LE), NUM (`10`), ELSE, ID (`y`). And `ifx==else2 !=9` gives ID, RELOP (EQ), ID, RELOP (NE), NUM.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v3.py (lexsim longest match + first rule on these patterns): if x1<=10 else y -> IF ID LE NUM ELSE ID; ifx==else2 !=9 -> ID EQ ID NE NUM" h=f607c2e9 -->

</details>

<!-- q: idea=transition-diagram type=explain -->
**Q37** (10 marks, ★★, §2.3) Explain transition diagrams. Draw those for relational operators, identifiers and keywords, and unsigned numbers. Show how one is turned into code and how a lexer combines several diagrams. Trace the number `2.5E-3` followed by a blank.

<details>
<summary>Answer</summary>

**Skeleton.** What a diagram is (states, edges, start, accepting, `*`, `other`) → the three diagrams → the trace → `getRelop()` code → keyword handling → the three ways to combine.

**Model answer.**

*What it is.* A transition diagram is a flowchart of the lexer's decisions while it reads one lexeme. States (circles) summarise what has been read since `lexemeBegin`; edges are labelled with the characters that may come next, `other` meaning any character not on another edge; the start state has an arrow from nowhere; an accepting state (double circle) returns a token; a `*` on it means one character too many was read, so `forward` is retracted by one. The diagrams are deterministic.

*Diagrams* (draw them as Figures 2.3a, 2.3b, 2.3d):
- relop: 0 –<→ 1; 1 –=→ 2 (LE), 1 –>→ 3 (NE), 1 –other→ 4* (LT); 0 –=→ 5 (EQ); 0 –>→ 6; 6 –=→ 7 (GE), 6 –other→ 8* (GT).
- id/keyword: 9 –letter→ 10; 10 –letter, digit→ 10; 10 –other→ 11*, action `return(getToken(), installID())`.
- unsigned number: 12 –digit→ 13; 13 –digit→ 13; 13 –.→ 14; 14 –digit→ 15; 15 –digit→ 15; 13 and 15 –E→ 16; 16 –+,-→ 17; 16 and 17 –digit→ 18; 18 –digit→ 18; and `other` from 13, 15, 18 to the starred accepting states 20, 21, 19.

*Trace of `2.5E-3` and a blank.* 12 →2→ 13 →.→ 14 →5→ 15 →E→ 16 →-→ 17 →3→ 18 →blank→ 19*. Retract one; the lexeme is `2.5E-3`.

*Code.* Each state becomes a `case` of a `switch` inside a loop: read with `nextChar()`, choose the next state, or return; starred states call `retract()` first; a start state with no matching edge calls `fail()`, which resets `forward` to `lexemeBegin` (the `getRelop()` of §2.3).

*Keywords.* Preload reserved words in the symbol table so that `getToken()` returns `if` for `if` and `id` for `ifx`; or give each keyword its own diagram with priority over id.

*Combining.* (1) Try the diagrams one after another, `fail()` moving on to the next; keywords first. (2) Run them in parallel and take the longest lexeme. (3) Merge them into one diagram, which is what Lex does, building one DFA from all the patterns. Also mention the stall: on `12E;` the number diagram is stuck in 16, and the lexer backs up to the last accepting point and returns `12`.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/upd/v4.py (numdiag Fig. 3.16): 2.5E-3 + blank -> 12 13 14 15 16 17 18 19, retract 1" h=1d31ce72 -->

</details>

<!-- q: idea=subset-construction type=apply unseen="(ab|ba)*a" -->
**Q38** (10 marks, ★★★, §2.4 to §2.6) Convert `(ab|ba)*a` to an NFA by Thompson's construction, then to a DFA by the subset construction, and minimise it as a complete DFA.

<details>
<summary>Answer</summary>

**Skeleton.** The NFA with numbered states → ε-closures and moves → the subset table → add the dead state → partition rounds → the minimal table → test strings.

**Model answer.**

1. Thompson NFA, 11 states (by the formula: 5 symbols give 10; one `|` and one `*` add 4, giving 14; three concatenations take 3 away: 11). ε-arrows: 0→1, 0→9, 1→2, 1→5, 4→8, 7→8, 8→1, 8→9. Symbol arrows: 2 –a→ 3, 3 –b→ 4, 5 –b→ 6, 6 –a→ 7, 9 –a→ 10. Start 0, accept 10.
2. Subset construction:
   - A = ε-closure({0}) = {0,1,2,5,9}. On a: move {3,10}, closure {3,10} = B (accepting). On b: {6} = C.
   - B on a: nothing. B on b: {4}, closure {1,2,4,5,8,9} = D.
   - C on a: {7}, closure {1,2,5,7,8,9} = E. C on b: nothing.
   - D on a: {3,10} = B. D on b: {6} = C.
   - E on a: B. E on b: C.
3. Five states; B and C have missing moves, so add a dead state X that loops on both symbols.

| State | NFA states | a | b |
|---|---|---|---|
| → A | {0,1,2,5,9} | B | C |
| * B | {3,10} | X | D |
| C | {6} | E | X |
| D | {1,2,4,5,8,9} | B | C |
| E | {1,2,5,7,8,9} | B | C |
| X | ∅ | X | X |

4. Partition: Π0 = {B} {A, C, D, E, X}. On a, A, D, E go to B (accepting) while C goes to E and X to X (not): Π1 = {B} {A, D, E} {C, X}. On a, C goes to E (in {A, D, E}) and X to X: Π2 = {B} {A, D, E} {C} {X}. No more splits.
5. **4 states**:

| State | a | b |
|---|---|---|
| → [ADE] | B | C |
| * B | X | [ADE] |
| C | [ADE] | X |
| X (dead) | X | X |

6. Check: `aba` goes [ADE] → B → [ADE] → B, accepted; `abb` goes [ADE] → B → [ADE] → C, rejected; `baa` goes [ADE] → C → [ADE] → B, accepted.
<!-- checked: how=run date=2026-11-29 ref="scratch/ch02/bank2.py (ab|ba)*a: NFA 11 states and edges as listed, subset A-E, rounds [B][ACDEX] -> [B][ADE][CX] -> [B][ADE][C][X]; agrees with Python re up to length 8" h=90d9f549 -->

</details>
