# Chapter 1: What a compiler does, phase by phase

<!-- contents -->
- [1.1 One line's journey through a compiler](#11-one-lines-journey-through-a-compiler)
- [1.2 Compilers, interpreters and their helpers](#12-compilers-interpreters-and-their-helpers)
- [1.3 Front end, back end and passes](#13-front-end-back-end-and-passes)
- [1.4 The symbol table and errors in every phase](#14-the-symbol-table-and-errors-in-every-phase)
- [1.5 Bootstrapping and cross compilers](#15-bootstrapping-and-cross-compilers)
- [1.6 Practice: name the phase](#16-practice-name-the-phase)
<!-- /contents -->

## 1.1 One line's journey through a compiler

<!-- teaches: compiler = compiler -->
You type `gcc hello.c`, press Enter, and half a second later there is a file full of machine instructions that your CPU can run. Somewhere in that half second, a program read your C (text meant for humans) and wrote out bytes meant for silicon. That program is a **compiler**: it reads a program in one language, the **source program**, and translates it into an equivalent program in another language, the **target program**, reporting any errors it finds along the way (Dragon Book, section 1.1).

"Equivalent" is the important word. The compiler is not allowed to be creative. Whatever your source program would do, the target program must do exactly that, only faster to run and in a language the machine speaks.

### The translation office

Translating a whole program in one step is far too hard, so a compiler does it the way a large office translates a legal document: in a row of desks. Each desk does one small job, writes its result on a fresh sheet of paper, and passes it to the next desk. Nobody at desk 4 needs to know how desk 1 works; they only need to read the sheet desk 1 produced.

<!-- teaches: phase = phase -->
Each desk is called a **phase**. There are six classic phases, plus a shared notebook that every desk can read and write, the symbol table (§1.4):

<!-- fig: id=phases
title: The six phases, one desk each
kind: flow
round src: source text
box lex: lexical analyzer
box syn: syntax analyzer
box sem: semantic analyzer
box icg: intermediate code generator
box opt: code optimizer
box gen: code generator
round tgt: target code
store sym: symbol table
src -> lex: characters
lex -> syn: tokens
syn -> sem: syntax tree
sem -> icg: checked tree
icg -> opt: three-address code
opt -> gen: better code
gen -> tgt
hot: lex syn
-->
![Flow chart, top to bottom. source text leads to lexical analyzer (characters). lexical analyzer leads to syntax analyzer (tokens). syntax analyzer leads to semantic analyzer (syntax tree). semantic analyzer leads to intermediate code generator (checked tree). intermediate code generator leads to code optimizer (three-address code). code optimizer leads to code generator (better code). code generator leads to target code. symbol table stands alone. lexical analyzer and syntax analyzer are highlighted.](fig/01-what-a-compiler-does/phases.svg)

The picture is true as far as it goes. Where it stops being true: real compilers often merge several desks into one pass over the program (§1.3), and an optimizer may walk back and forth over the code many times.

### Follow one line through every desk

The Dragon Book follows one line through all six phases, and so will this book, all the way to machine code in chapter 8:

```text
position = initial + rate * 60
```

Assume `position`, `initial` and `rate` were declared as floating-point numbers.

**Desk 1: lexical analysis (the word chopper).** The lexer reads the line as a stream of characters, `p`, `o`, `s`, ... and chops it into meaningful words called tokens (chapter 2). Each token is a pair: what kind of thing it is, and an optional pointer to more information. Identifiers go into the symbol table, and the token points at their entry:

```text
<id,1>  <=>  <id,2>  <+>  <id,3>  <*>  <60>
```

Seven tokens. The spaces have vanished: the lexer throws away white space and comments. `position` became `<id,1>` because it is entry 1 in the symbol table.

**Desk 2: syntax analysis (the grammar teacher).** The parser checks that the tokens form a valid sentence of the language and builds a tree showing its structure (chapters 3 and 4). Because `*` binds tighter than `+`, the tree puts `rate * 60` lowest:

```text
        =
      /   \
  <id,1>    +
          /   \
      <id,2>    *
              /   \
          <id,3>   60
```

**Desk 3: semantic analysis (the meaning checker).** The tree is grammatically fine, but does it make sense? This desk checks types (chapter 5). It notices that `rate` is a float but `60` is an integer, and inserts a conversion so the multiplication is float times float:

```text
              *
            /   \
        <id,3>   inttofloat
                     |
                     60
```

**Desk 4: intermediate code generation.** The checked tree is flattened into simple instructions with at most one operator each, called three-address code (chapter 6). Temporaries `t1`, `t2`, ... hold the in-between results:

```text
t1 = inttofloat(60)
t2 = id3 * t1
t3 = id2 + t2
id1 = t3
```

**Desk 5: code optimization.** This desk makes the code better without changing what it does (chapter 9). Converting the constant 60 to 60.0 can be done once, now, instead of every time the program runs; and `t3` is only copied into `id1`, so it can go:

```text
t1 = id3 * 60.0
id1 = id2 + t1
```

**Desk 6: code generation.** Finally, real machine instructions, with registers chosen for each value (chapter 8). The `F` means "floating-point version"; `#` marks a constant:

```text
LDF  R2, id3
MULF R2, R2, #60.0
LDF  R1, id2
ADDF R1, R1, R2
STF  id1, R1
```

Read it aloud: load `rate` into R2, multiply it by 60.0, load `initial` into R1, add, store the answer in `position`. Exactly what the source line asked for.

### What to remember about the six desks

| Phase | Reads | Writes | Catches errors like |
|---|---|---|---|
| Lexical analysis | characters | tokens | `int 9x;` (bad identifier), illegal character `@` |
| Syntax analysis | tokens | parse/syntax tree | missing `;`, unbalanced `(` |
| Semantic analysis | syntax tree | annotated tree | type mismatch, undeclared variable |
| Intermediate code | annotated tree | three-address code | (none: input is already checked) |
| Optimization | intermediate code | better intermediate code | (none) |
| Code generation | intermediate code | target code | (none in theory; resource limits in practice) |

> **GATE radar.** "Which phase detects X?" appears again and again. Lexical: badly formed tokens. Syntax: wrong arrangement of correct tokens. Semantic: correct arrangement that means nothing (types, declarations, number of arguments).

**Check yourself**

<!-- q: idea=phase type=predict wrong="the lexer sees structure" -->
1. The line `x = a + * b;` reaches the compiler. Which phase reports the first error, and why not the one before it?

<details>
<summary>Answer</summary>

The syntax analyzer. Every token is a perfectly good token on its own: `x`, `=`, `a`, `+`, `*`, `b`, `;`. The lexer only checks that each word is well formed, so it is happy. It is the arrangement `+ *` that breaks the grammar, and arrangement is the parser's job. If you said "lexical", you were thinking of the line as wrong, which it is, but the lexer cannot see across tokens.

</details>

<!-- q: idea=phase type=apply -->
2. For `a = b * 2 + c`, with all three variables declared `float`, write the token stream and the unoptimized three-address code, in the style used above (`b` is id2, `c` is id3).

<details>
<summary>Answer</summary>

Tokens: `<id,1> <=> <id,2> <*> <2> <+> <id,3>` (seven tokens).

Three-address code:

```text
t1 = inttofloat(2)
t2 = id2 * t1
t3 = t2 + id3
id1 = t3
```

The multiplication comes first because `*` binds tighter than `+`. The integer 2 needs `inttofloat` because `b` is a float. The usual slip is writing `t2 = id3 + ...` first, reading left to right instead of following the tree.

</details>

## 1.2 Compilers, interpreters and their helpers

<!-- teaches: interpreter = interpreter -->
Python does not hand you an `.exe`. You run `python app.py` and it just goes. That is an **interpreter**: instead of producing a target program, it executes the source program's operations directly, statement by statement, on the input you give it.

| | Compiler | Interpreter |
|---|---|---|
| Output | a target program you run later | the program's results, now |
| Speed of the running program | usually much faster | usually slower |
| Error messages | often less direct (after translation) | usually better: it is executing the very statement |
| Examples | C, C++, Rust, Go | classic BASIC, shell scripts |

Java mixes the two: `javac` compiles to bytecode, then the Java virtual machine interprets the bytecode, and a just-in-time (JIT) compiler turns the hot parts into machine code while the program runs.

<!-- teaches: language-processing-system = preprocessor, assembler, linker, loader -->
### The helpers around the compiler

The compiler is one desk in a bigger building, the **language-processing system** (Dragon Book, Fig. 1.5):

```text
source program
   ↓  preprocessor     expands #include and #define macros
modified source
   ↓  compiler         translates to assembly
assembly program
   ↓  assembler        turns mnemonics into relocatable machine code
relocatable object file
   ↓  linker/loader    joins object files and libraries, fixes addresses, loads into memory
target machine code
```

- **Preprocessor**: pure text substitution. `#define MAX 10` means every `MAX` becomes `10` before the compiler even looks.
- **Assembler**: turns `ADD R1, R2` into bit patterns.
- **Linker**: resolves "this file calls `printf`, which lives in that library".
- **Loader**: places the program in memory and adjusts addresses so it can run.

> **GATE trap.** Macro expansion is done by the preprocessor, not the lexer. Linking is not a compiler phase. Questions like to sneak both in as options.

**Check yourself**

<!-- q: idea=language-processing-system type=decide wrong="the compiler resolves library calls" -->
1. You compile `main.c` that calls `sqrt` but forget `-lm`. The error says `undefined reference to 'sqrt'`. Which program in the chain complained, and why could the compiler not catch it?

<details>
<summary>Answer</summary>

The linker. The compiler only sees `main.c`; a declaration of `sqrt` from `math.h` is enough for it to produce an object file with a "call sqrt, address to be filled in later" hole. Only the linker, joining files and libraries, finds that nobody supplied `sqrt`. Blaming the compiler is the common slip, because gcc runs all the steps for you under one command.

</details>

## 1.3 Front end, back end and passes

<!-- teaches: front-end = front end, back end -->
Suppose you want compilers for 3 languages (C, Rust, Go) on 4 machines (x86, ARM, RISC-V, MIPS). Writing each pair from scratch is 3 × 4 = 12 compilers. Instead, split every compiler in the middle:

- The **front end** (analysis) understands the source language: lexer, parser, semantic analyzer, intermediate code generator. It depends on the source language, not on the machine.
- The **back end** (synthesis) produces code for one machine: code generator and machine-dependent optimization. It depends on the machine, not on the source language.

The two halves meet at the intermediate code. Now you need 3 front ends + 4 back ends = 7 pieces, not 12. This is exactly how GCC and LLVM are built.

<!-- teaches: pass = pass, single-pass compiler -->
### Phases versus passes

A **phase** is a logical job (one desk). A **pass** is one reading of the whole program from start to end, writing an output file. Several phases can share a pass: a parser can call the lexer each time it needs the next token, so lexing and parsing happen in the same pass.

- A **one-pass** compiler is fast and small but has trouble with anything used before it is declared (a `goto` to a label further down: it must leave a hole and patch it later, which chapter 6 calls backpatching).
- A **multi-pass** compiler uses more memory and time but each pass can see the results of the whole previous pass, which allows better optimization.

> **GATE radar.** "Lexical analysis and parsing are usually done in a single pass, the parser calling `getNextToken()`." The lexer is a subroutine of the parser.

**Check yourself**

<!-- q: idea=front-end type=apply wrong="every language-machine pair needs a full compiler" -->
1. A company supports 5 languages on 6 processors. How many front ends and back ends does it need with a shared intermediate code, and how many complete compilers without one?

<details>
<summary>Answer</summary>

With a shared intermediate code: 5 front ends + 6 back ends = 11 pieces. Without: 5 × 6 = 30 complete compilers. The saving is the whole point of the split. The trap is to answer 30 for both, forgetting that a front end does not care which machine it is compiling for.

</details>

## 1.4 The symbol table and errors in every phase

<!-- teaches: symbol-table = symbol table -->
When the parser meets `rate`, how does the code generator, three desks later, know that `rate` is a float stored at offset 16? Through the shared notebook. The **symbol table** is a data structure with one record per name in the program: its name, kind (variable, function, type), type, scope, storage location, and for functions the number and types of parameters (Dragon Book, section 2.7).

| Phase | What it does with the symbol table |
|---|---|
| Lexical | enters the identifier's name (or finds it) and puts a pointer in the token |
| Syntax | (mostly passes the pointer along) |
| Semantic | adds and reads types; checks declarations |
| Intermediate code | looks up types to choose operations like `inttofloat` |
| Code generation | reads addresses and sizes to emit loads and stores |

A symbol table must support fast insert and lookup, so it is usually a hash table. For nested scopes, it is a chain of tables, one per block: look in the innermost first, then the one around it, and so on outward.

<!-- teaches: error-phase = error recovery, panic mode -->
### Errors and recovery

A compiler that stops at the first error is annoying; you fix one, it finds the next, and so on twenty times. So each phase tries to **recover** and keep going:

- **Panic mode** (the most common): on an error, throw away input until a synchronizing token such as `;` or `}`, then carry on. Simple, never loops forever, may skip a lot.
- **Phrase-level**: make a small local fix, such as inserting a missing `;`.
- **Error productions**: add grammar rules for common mistakes, so the parser recognizes the mistake and gives a precise message.
- **Global correction**: find the fewest changes that make the program valid. Too costly in practice; a theory topic.

**Check yourself**

<!-- q: idea=error-phase type=predict -->
1. A parser in panic mode, with `;` as its synchronizing token, meets the error at `+ *` in `x = a + * b; y = 2;`. What does it skip, and does it see `y = 2;`?

<details>
<summary>Answer</summary>

It discards tokens from the error up to and including the next `;` (`* b ;`), then restarts at `y`. So yes, `y = 2;` is parsed normally and any error in it would also be reported. That is why panic mode is used: one bad statement does not hide the rest of the file.

</details>

## 1.5 Bootstrapping and cross compilers

<!-- teaches: bootstrapping = bootstrapping, T-diagram -->
The first C compiler had to be written in something. Today's GCC is written in C and C++. How do you compile a compiler written in the very language it compiles? This chicken-and-egg trick is **bootstrapping**.

A compiler has three languages: the source language S it reads, the target language T it writes, and the implementation language I it is written in. Exams draw it as a **T-diagram**, a T shape with S on the left arm, T on the right arm and I at the foot. Write it here as S –I→ T.

The classic bootstrap of a language L on machine M:

1. Write a tiny compiler for a small subset of L, in assembly: L₀ –M→ M. It runs on M.
2. Write the full compiler for L in L₀ itself: L –L₀→ M.
3. Compile step 2's source with step 1's compiler. The result is L –M→ M: a full L compiler that runs on M.
4. From now on, improve the compiler in L and compile it with itself.

The rule for joining two T's: when compiler A's source arm matches compiler B's implementation language, running B's source through A changes B's foot to A's target.

<!-- teaches: cross-compiler = cross compiler -->
A **cross compiler** runs on one machine but produces code for another: it runs on your x86 laptop and writes ARM code for a phone, or code for a microcontroller that is too small to run a compiler at all. In T-diagram terms: I (where it runs) differs from T (what it writes).

**Check yourself**

<!-- q: idea=bootstrapping type=apply wrong="the foot changes to the source language" -->
1. You have a compiler `C –x86→ x86` (a C compiler running on x86, writing x86). You write a new compiler `C –C→ ARM` in C. What do you get when you compile the new compiler's source with the old one, and what is it called?

<details>
<summary>Answer</summary>

`C –x86→ ARM`: a C compiler that runs on x86 and writes ARM code. Running it on x86 to produce code for ARM makes it a cross compiler. The foot (the language it is written in) changed from C to x86 because the old compiler turned its C source into x86; its arms (C in, ARM out) did not change, because the program still does the same job.

</details>

## 1.6 Practice: name the phase

You can now follow a line of code through all six desks, tell what each desk reads and writes, and place the preprocessor, assembler and linker around the compiler. This practice proves you can name the right phase for any error or job, and translate a new line by hand end to end.

**Revise this**

- Name the six phases in order with what each reads and writes (§1.1).
- Say which phase catches a given error: lexical, syntax or semantic (§1.1).
- Translate a one-line assignment into tokens and three-address code (§1.1).
- Place preprocessor, assembler, linker and loader around the compiler (§1.2).
- Count front ends and back ends for m languages on n machines (§1.3).
- Join two T-diagrams and name a cross compiler (§1.5).

<!-- q: idea=phase type=decide -->
**Task 1 (guided).** For each, name the phase that reports it: (a) `int 2abc;` (b) `if (x > ) y = 1;` (c) `int x; x = "hello";` (d) using variable `count` that was never declared (e) an `@` in the middle of a C expression.

<details>
<summary>Answer</summary>

(a) Lexical, if the lexer rejects a number glued to letters; many C lexers instead read `2` then `abc`, and then the parser complains. In exams the expected answer is lexical: "invalid identifier". (b) Syntax: `>` followed by `)` is a wrong arrangement. (c) Semantic: a type mismatch, the tokens and arrangement are fine. (d) Semantic: declaration checking uses the symbol table. (e) Lexical: `@` is not part of any C token.

</details>

<!-- q: idea=pass type=explain -->
**Task 2 (guided).** In one or two sentences each: what is the difference between a phase and a pass, and why does a one-pass compiler struggle with a forward `goto`?

<details>
<summary>Answer</summary>

A phase is a logical job; a pass is one full reading of the program. Several phases can run in one pass. A one-pass compiler meets `goto L` before it has seen `L`, so it does not know the address to jump to; it must emit the jump with a blank and fill it in when `L` appears (backpatching, §6.6).

</details>

<!-- q: idea=compiler type=apply unseen="float area line" -->
**Task 3 (on your own).** All variables are float: `area = pi * r * r + 1`. Give (a) the token stream with symbol-table indices in order of first appearance, (b) the syntax tree, (c) the three-address code after semantic analysis, (d) an optimized version.

<details>
<summary>Answer</summary>

(a) `<id,1> <=> <id,2> <*> <id,3> <*> <id,3> <+> <1>`: nine tokens; `r` is entry 3 both times.

(b) `*` is left-associative and binds tighter than `+`:

```text
            =
          /   \
     <id,1>     +
              /   \
             *     1
           /   \
          *    <id,3>
        /   \
   <id,2>  <id,3>
```

(c)
```text
t1 = id2 * id3
t2 = t1 * id3
t3 = inttofloat(1)
t4 = t2 + t3
id1 = t4
```

(d)
```text
t1 = id2 * id3
t2 = t1 * id3
id1 = t2 + 1.0
```
The conversion became a constant and the copy into `id1` disappeared. Grouping `pi * (r * r)` would change the order of floating-point operations, which an optimizer may not do without permission; that is a common wrong "optimization".

</details>

<!-- q: idea=cross-compiler type=decide -->
**Task 4 (on your own).** You are writing software for a washing-machine microcontroller with 8 KB of memory. Why can you not use a native compiler, and what do you use instead? Draw it as S –I→ T.

<details>
<summary>Answer</summary>

A compiler needs far more than 8 KB to run, so it cannot run on the microcontroller. Use a cross compiler running on a PC: `C –x86→ MCU`. It runs on x86 and writes the microcontroller's machine code, which is then copied onto the device.

</details>

<!-- q: idea=phase type=build unseen="role-play desk sheet" -->
**Task 5 (chapter case).** Take `total = price * qty - discount` (all floats except `qty`, which is an `int`). On one sheet, write what each of the six desks hands to the next. You are done when the checklist below is all yes.

<!-- checklist: id=six-desks -->
- [ ] The token stream has exactly 7 tokens and no white space.
- [ ] The syntax tree has `*` below `-`.
- [ ] Semantic analysis converts `qty`, not `price`, to float.
- [ ] Every three-address instruction has at most one operator on its right side.
- [ ] The optimized code has fewer instructions than the unoptimized code.
- [ ] The target code loads before it computes and ends with a store into `total`.

<details>
<summary>Answer</summary>

Tokens: `<id,1> <=> <id,2> <*> <id,3> <-> <id,4>` (7).

Tree: `=` with `total` on the left and `-` on the right; the `-` has `*` (of `price` and `qty`) on its left and `discount` on its right.

Semantic: `qty` is an int, so `inttofloat(qty)` is inserted under the `*`.

Three-address code:
```text
t1 = inttofloat(id3)
t2 = id2 * t1
t3 = t2 - id4
id1 = t3
```
Optimized:
```text
t1 = inttofloat(id3)
t2 = id2 * t1
id1 = t2 - id4
```
Target code:
```text
LD   R1, id3
ITOF R1, R1
LDF  R2, id2
MULF R2, R2, R1
LDF  R1, id4
SUBF R2, R2, R1
STF  id1, R2
```
Unlike the constant 60 in §1.1, `qty` is a variable, so its conversion cannot be done at compile time: it stays.

</details>
