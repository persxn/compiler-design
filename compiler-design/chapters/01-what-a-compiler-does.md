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
You type `gcc hello.c`, press Enter, and half a second later there is a file full of machine instructions that your CPU can run. Somewhere in that half second, a program read your C (text meant for humans) and wrote out bytes meant for silicon. That program is a **compiler**: it reads a program in one language, the **source program**, and translates it into an equivalent program in another language, the **target program**, reporting any errors it finds along the way (Dragon Book 1.1).

"Equivalent" is the important word. The compiler is not allowed to be creative. Whatever your source program would do, the target program must do exactly that, only faster to run and in a language the machine speaks. A translator who turns "the meeting is at 3" into "the meeting is at 4" because 4 sounded nicer gets fired. So does a compiler.

### The translation office

Translating a whole program in one step is far too hard, so a compiler does it the way a large office translates a legal document: in a row of desks. Each desk does one small job, writes its result on a fresh sheet of paper, and passes it to the next desk. Nobody at desk 4 needs to know how desk 1 works; they only need to read the sheet desk 1 produced.

<!-- teaches: phase = phase -->
Each desk is called a **phase**. There are six classic phases, plus a shared notebook that every desk can read and write, the symbol table (§1.4). For now, think of the notebook as a list of every name in the program with what is known about it.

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
store sym: shared notebook
src -> lex: characters
lex -> syn: tokens
syn -> sem: tree
sem -> icg: checked tree
icg -> opt: simple instructions
opt -> gen: better instructions
gen -> tgt
hot: lex syn
-->
![Flow chart, top to bottom. source text leads to lexical analyzer (characters). lexical analyzer leads to syntax analyzer (tokens). syntax analyzer leads to semantic analyzer (tree). semantic analyzer leads to intermediate code generator (checked tree). intermediate code generator leads to code optimizer (simple instructions). code optimizer leads to code generator (better instructions). code generator leads to target code. shared notebook stands alone. lexical analyzer and syntax analyzer are highlighted.](fig/01-what-a-compiler-does/phases.svg)

The picture is true as far as it goes. It stops being true in two places. Real compilers often merge several desks into one walk over the program, so the "sheets of paper" may never exist as whole files. And the optimizer is not a one-way desk: it may walk back and forth over the code many times before it is happy.

### What the office has at the start

The Dragon Book follows one line through all six phases, and so will this book, all the way to machine code in chapter 8:

```text
position = initial + rate * 60
```

Assume `position`, `initial` and `rate` were declared earlier as floating-point numbers. Before the first desk starts, the office has exactly two things: a row of 30 characters (letters, spaces, `=`, `+`, `*`, two digits) and a notebook that already knows the three names are floats, because the declaration came first. Nothing else. No desk knows yet that `*` must happen before `+`, or that `60` is a whole number while `rate` is not. Watch each fact get discovered by the desk whose job it is.

### Desk 1: the word chopper

The lexical analyzer (the lexer) reads the line as a stream of characters, `p`, `o`, `s`, ... and chops it into meaningful words called tokens (chapter 2). Each token is a pair: what kind of thing it is, and an optional pointer to more information. Every name gets a numbered line in the notebook, and its token points at that line:

```text
<id,1>  <=>  <id,2>  <+>  <id,3>  <*>  <60>
```

| Notebook line | Name | Type |
|---|---|---|
| 1 | `position` | float |
| 2 | `initial` | float |
| 3 | `rate` | float |

Seven tokens from 30 characters. The spaces have vanished: the lexer throws away white space and comments. `position` became `<id,1>` because it is line 1 of the notebook. From here on, no desk ever looks at the letters `p-o-s-i-t-i-o-n` again; they just say "id 1".

### Desk 2: the grammar teacher

The syntax analyzer (the parser) checks that the tokens form a valid sentence of the language and builds a tree showing its structure (chapters 3 and 4). Because `*` binds tighter than `+`, the tree puts `rate * 60` lowest:

<!-- fig: id=line-tree
title: The tree the parser builds for the running line
kind: tree
box asg: =
box p: <id,1>
box plus: +
box i: <id,2>
box times: *
box r: <id,3>
box n: 60
asg -> p
asg -> plus
plus -> i
plus -> times
times -> r
times -> n
hot: times
-->
![Tree, top to bottom. = leads to <id,1>. = leads to +. + leads to <id,2>. + leads to *. * leads to <id,3>. * leads to 60. * is highlighted.](fig/01-what-a-compiler-does/line-tree.svg)

Read the tree from the bottom up: the lowest operator happens first. `rate * 60` is worked out, then added to `initial`, then the answer goes into `position`. The tree is the parser's whole output. Notice what the parser added: the *order* of the work. The token stream did not say it; the tree does.

### Desk 3: the meaning checker

The tree is grammatically fine, but does it make sense? This desk checks types (chapter 5), using the notebook. It notices that `rate` (line 3, float) is being multiplied by `60`, which is a whole number. A float times an integer is not an instruction most machines have, so the desk inserts a conversion, and the multiplication becomes float times float:

```text
              *
            /   \
        <id,3>   inttofloat
                     |
                     60
```

If `rate` had never been declared, this is the desk that would complain, because it is the first desk that asks "what *is* this name?".

### Desk 4: simple instructions

The checked tree is flattened into a list of tiny instructions, each with at most one operator, called three-address code (§6.2). Temporaries `t1`, `t2`, ... are scratch boxes that hold in-between results:

```text
t1 = inttofloat(60)
t2 = id3 * t1
t3 = id2 + t2
id1 = t3
```

The order is not left to right along the source line. It is bottom-up along the tree: the conversion first (it is lowest), then the `*`, then the `+`, then the copy into `position`. The writer at this desk walks the tree, not the text.

**The mistake everyone makes once.** Read the line left to right and you will want to write `t1 = id2 + id3` first. Try it with numbers: `initial` is 10 and `rate` is 2. The right code computes 2 × 60 = 120, then 10 + 120 = 130. The left-to-right code computes 10 + 2 = 12, then 12 × 60 = 720. Same tokens, same operators, a different program. In an exam this costs the whole question; in a real compiler it would be a bug that every test catches at once. Cure: draw the tree first, then write one instruction per operator node, deepest first.

### Desk 5: the editor

This desk makes the code better without changing what it does (chapter 9). Converting the constant 60 to 60.0 can be done once, now, instead of every time the program runs; and `t3` is only copied into `id1`, so the copy can go:

```text
t1 = id3 * 60.0
id1 = id2 + t1
```

Four instructions became two. The answer is still 130 for our numbers; the editor is held to the same "equivalent" rule as the whole office.

### Desk 6: the machine's own words

Finally, real machine instructions, with registers chosen for each value (chapter 8). The `F` means "floating-point version"; `#` marks a constant:

```text
LDF  R2, id3
MULF R2, R2, #60.0
LDF  R1, id2
ADDF R1, R1, R2
STF  id1, R1
```

Here is what the machine holds after each instruction, with `initial` = 10 and `rate` = 2:

| After | R1 | R2 | `position` |
|---|---|---|---|
| `LDF R2, id3` | | 2.0 | (old value) |
| `MULF R2, R2, #60.0` | | 120.0 | (old value) |
| `LDF R1, id2` | 10.0 | 120.0 | (old value) |
| `ADDF R1, R1, R2` | 130.0 | 120.0 | (old value) |
| `STF id1, R1` | 130.0 | 120.0 | 130.0 |

Exactly what the source line asked for, and `position` is touched only once, at the very end.

### Change one thing: add brackets

Now feed the office `position = (initial + rate) * 60`. Desk 1 hands over nine tokens this time, because `(` and `)` are tokens too:

```text
<id,1>  <=>  <(>  <id,2>  <+>  <id,3>  <)>  <*>  <60>
```

Desk 2 uses the brackets to build a different tree: now `+` is lowest and `*` sits above it. Then the brackets are thrown away; the tree's shape already says "add first", so they have done their job. Desk 3 still converts 60. Desk 4 walks the new tree, deepest first:

```text
t1 = id2 + id3
t2 = inttofloat(60)
t3 = t1 * t2
id1 = t3
```

With our numbers `position` gets 720. Look back at "the mistake everyone makes once": the wrong code for the first line is the *right* code for this one. Two extra tokens moved one operator in the tree, and that changed every desk after desk 2.

### Why build an office at all?

You could write one giant program that reads characters and prints machine code. People did, early on, and those compilers were hard to change and harder to trust. Splitting the work gives each desk one small job that can be tested alone: you can check the lexer by feeding it text and reading the tokens, without any machine code in sight. It also means one desk can be replaced without touching the others, which section 1.3 turns into a big saving.

The price is paperwork. The same line was rewritten five times (tokens, tree, checked tree, instructions, better instructions) before the machine code came out, and every version takes memory and time. Real compilers cut that cost by merging desks into passes, as you will see two sections on.

### What to remember about the six desks

| Phase | Reads | Writes | Catches errors like |
|---|---|---|---|
| Lexical analysis | characters | tokens | `int 9x;` (bad identifier), illegal character `@` |
| Syntax analysis | tokens | tree | missing `;`, unbalanced `(` |
| Semantic analysis | tree | checked tree | type mismatch, undeclared variable |
| Intermediate code | checked tree | simple instructions | (none: input is already checked) |
| Optimization | simple instructions | better instructions | (none) |
| Code generation | instructions | target code | (none in theory; resource limits in practice) |

> **GATE radar.** "Which phase detects X?" appears again and again. Lexical: badly formed words. Syntax: wrong arrangement of correct words. Semantic: correct arrangement that means nothing (types, declarations, number of arguments).

**Check yourself**

<!-- q: idea=phase type=predict wrong="the lexer sees structure" -->
1. The line `x = a + / b;` reaches the compiler. Which phase reports the first error, and why not the one before it?

<details>
<summary>Answer</summary>

The syntax analyzer. Every token is a perfectly good token on its own: `x`, `=`, `a`, `+`, `/`, `b`, `;`. The lexer only checks that each word is well formed, so it is happy. It is the arrangement `+ /` that breaks the grammar (gcc says "expected expression before '/' token"), and arrangement is the parser's job. If you said "lexical", you were thinking of the line as wrong, which it is, but the lexer cannot see across tokens.

</details>

<!-- q: idea=phase type=apply -->
2. For `a = b * 2 + c`, with all three variables declared `float`, write the token stream and the unoptimized simple instructions, in the style used above (`b` is id2, `c` is id3).

<details>
<summary>Answer</summary>

Tokens: `<id,1> <=> <id,2> <*> <2> <+> <id,3>` (seven tokens).

Simple instructions:

```text
t1 = inttofloat(2)
t2 = id2 * t1
t3 = t2 + id3
id1 = t3
```

The multiplication comes first because `*` binds tighter than `+`. The integer 2 needs `inttofloat` because `b` is a float. Here left to right happens to give the right order, so the usual slip is a different one: forgetting the conversion, or converting `c` (which is already a float) instead of `2`.

</details>

<!-- q: idea=compiler type=predict wrong="every desk changes when the source changes" -->
3. The running line is written as `position = initial + rate * 60.0` instead. Which desks hand over something different from before, and what is different?

<details>
<summary>Answer</summary>

Desk 1 still makes seven tokens, but the last one is the float constant `60.0`. Desk 2 builds the same tree shape. Desk 3 now has float times float, so it inserts no `inttofloat`. Desk 4 writes `t1 = id3 * 60.0`, `t2 = id2 + t1`, `id1 = t2`: one instruction fewer. Desk 5 only removes the copy, and ends with the same two instructions as before, so desk 6 writes the same machine code. The lesson: a change at one desk can disappear by the time it reaches a later one.

</details>

## 1.2 Compilers, interpreters and their helpers

<!-- teaches: interpreter = interpreter -->
Python does not hand you an `.exe`. You run `python app.py` and it just goes. That is an **interpreter**: instead of producing a target program, it executes the source program's operations directly, statement by statement, on the input you give it. In the office picture, a compiler hands you a translated book to read later; an interpreter is a live translator standing next to you, translating each sentence as it is spoken.

| | Compiler | Interpreter |
|---|---|---|
| Output | a target program you run later | the program's results, now |
| Speed of the running program | usually much faster | usually slower |
| Error messages | often less direct (after translation) | usually better: it is executing the very statement |
| Examples | C, C++, Rust, Go | classic BASIC, shell scripts |

The live translator is slower because it re-reads and re-understands each statement every time it runs, even inside a loop that runs a million times. The compiler does that understanding once. Java mixes the two: `javac` compiles to bytecode, then the Java virtual machine interprets the bytecode, and a just-in-time (JIT) compiler turns the hot parts into machine code while the program runs.

<!-- teaches: language-processing-system = preprocessor, assembler, linker, loader -->
### The helpers around the compiler

The compiler is one room in a bigger building, the **language-processing system** (Dragon Book, Fig. 1.5):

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

You can watch every room with gcc, which normally runs them all for you under one command. Put the running line in a file `area.c`, with the 60 hidden behind a macro:

<!-- code: id=area-c mode=fragment -->
```c
#define RATE 60
float position, initial = 10, rate = 2;
int main(void) { position = initial + rate * RATE; return 0; }
```

Then stop gcc after each room:

<!-- code: id=gcc-steps mode=fragment -->
```text
gcc -E area.c -o area.i     # preprocessor only
gcc -S area.i -o area.s     # compiler: assembly text
gcc -c area.s -o area.o     # assembler: object file
gcc area.o -o area          # linker: a program you can run
```

The last lines of `area.i` show what the compiler really receives:

```text
float position, initial = 10, rate = 2;
int main(void) { position = initial + rate * 60; return 0; }
```

`RATE` is gone, replaced by `60`, and the `#define` line itself has vanished. The compiler never sees the macro at all. (Checked with gcc 13.3 on Linux.)

- **Preprocessor**: pure text substitution. It does not know C; it would happily paste `60` into a comment or a string if told to.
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

<!-- q: idea=language-processing-system type=predict wrong="the lexer sees macro names" -->
2. In `area.c`, change the macro to `#define RATE 6 * 10`. How many tokens does the lexer now make from the assignment line, and why does the macro name not appear among them?

<details>
<summary>Answer</summary>

The preprocessor pastes the text `6 * 10` where `RATE` was, so the compiler receives `position = initial + rate * 6 * 10;`. The assignment is now `position = initial + rate * 6 * 10` (9 tokens) plus the `;`, 10 in all. `RATE` never reaches the lexer: the preprocessor finished its work before the first desk opened.

</details>

## 1.3 Front end, back end and passes

<!-- teaches: front-end = front end, back end -->
Suppose you want compilers for 3 languages (C, Rust, Go) on 4 machines (x86, ARM, RISC-V, MIPS). Writing each pair from scratch is 3 × 4 = 12 compilers, most of them repeating work the others already did. Instead, cut every compiler in the middle:

- The **front end** (analysis) understands the source language: lexer, parser, semantic analyzer, intermediate code generator. It depends on the source language, not on the machine.
- The **back end** (synthesis) produces code for one machine: code generator and machine-dependent optimization. It depends on the machine, not on the source language.

The two halves meet at the simple instructions of §1.1. Look at the running line again. The four instructions `t1 = inttofloat(60)`, `t2 = id3 * t1`, `t3 = id2 + t2`, `id1 = t3` say nothing about C and nothing about x86. A C front end produces them from the C line, and a Go front end would produce the same four from Go's version. An x86 back end turns them into x86 instructions, an ARM back end into ARM ones. Neither back end ever learns which language the line came from. This shared in-between form is called the intermediate representation (IR); §6.1 says exactly what it is.

So you need 3 front ends + 4 back ends = 7 pieces, not 12. Change one thing: the company adds a fifth machine. Without the split that is 3 new compilers; with it, 1 new back end, and all three languages run on the new machine the day it is done. This is exactly how GCC and LLVM are built.

<!-- teaches: pass = pass, single-pass compiler -->
### Phases versus passes

A **phase** is a logical job (one desk). A **pass** is one reading of the whole program from start to end, writing an output file. Several phases can share a pass: a parser can call the lexer each time it needs the next token, so lexing and parsing happen in the same pass, and the token stream is never written down as a whole. In the office picture, desk 2 simply shouts "next word!" to desk 1 and waits.

- A **one-pass** compiler is fast and small but has trouble with anything used before it is declared.
- A **multi-pass** compiler uses more memory and time but each pass can see the results of the whole previous pass, which allows better optimization.

Here is the one-pass trouble, step by step. The compiler is writing machine code as it reads, and meets this:

```c
    goto done;      /* line 1 */
    x = x + 1;      /* line 2 */
done:
    y = 0;          /* line 4 */
```

At line 1 it must write "jump to `done`", but `done` has not been seen, so its address is unknown. It writes the jump with a blank address and notes "blank at line 1 waits for `done`". At line 4 it learns the address, goes back and fills the blank: backpatching, in chapter 6. A two-pass compiler avoids it: the first pass records where every label is, the second writes the jumps.

**The usual mix-up** is to think the number of passes equals the number of phases. A compiler with six phases may be one pass (all desks work together, line by line) or four passes; the phases say what is done, the passes say how many times the program is read.

> **GATE radar.** "Lexical analysis and parsing are usually done in a single pass, the parser calling `getNextToken()`." The lexer is a subroutine of the parser.

**Check yourself**

<!-- q: idea=front-end type=apply wrong="every language-machine pair needs a full compiler" -->
1. A company supports 5 languages on 6 processors. How many front ends and back ends does it need with a shared intermediate code, and how many complete compilers without one?

<details>
<summary>Answer</summary>

With a shared intermediate code: 5 front ends + 6 back ends = 11 pieces. Without: 5 × 6 = 30 complete compilers. The saving is the whole point of the split. The trap is to answer 30 for both, forgetting that a front end does not care which machine it is compiling for.

</details>

<!-- q: idea=pass type=decide wrong="phases and passes are the same count" -->
2. A compiler has six phases. Its lexer is called by the parser, and the semantic checks and intermediate code are done while parsing; the optimizer then reads the whole program once, and the code generator reads the optimized code once. How many passes is that?

<details>
<summary>Answer</summary>

Three. Pass 1: lexer, parser, semantic analyzer and intermediate code generator, working together in one reading of the source. Pass 2: the optimizer. Pass 3: the code generator. Six phases, three passes.

</details>

## 1.4 The symbol table and errors in every phase

<!-- teaches: symbol-table = symbol table -->
When the parser meets `rate`, how does the code generator, four desks later, know that `rate` is a float stored at offset 8? Through the shared notebook. The **symbol table** is a data structure with one record per name in the program: its name, kind (variable, function, type), type, scope, storage location, and for functions the number and types of parameters (Dragon Book 2.7).

Watch the record for `rate` fill up as the running program goes through the office. The declaration `float position, initial, rate;` comes first:

| Moment | What the record for `rate` holds |
|---|---|
| Lexer meets `rate` in the declaration | name `rate`; the token gets a pointer to it |
| Semantic analyzer reads the declaration | + kind variable, type float, scope global |
| Storage is laid out | + offset 8 (after `position` at 0 and `initial` at 4, 4 bytes each) |
| Lexer meets `rate` in `position = initial + rate * 60` | nothing new: it finds the record and hands back the same pointer, `<id,3>` |
| Semantic analyzer checks `rate * 60` | reads type float, so it inserts `inttofloat` |
| Code generator writes `LDF R2, id3` | reads the offset to know where to load from |

The offsets here assume 4-byte floats laid out in order, which is the usual picture in exam questions. Every desk reads or writes the same record; none keeps its own copy.

A symbol table must support fast insert and lookup, so it is usually a hash table. For nested scopes, it is a chain of tables, one per block: look in the innermost first, then the one around it, and so on outward. That is how an inner `int rate;` can hide the outer `float rate` inside one block and nowhere else.

<!-- teaches: error-phase = error recovery, panic mode -->
### Errors and recovery

A compiler that stops at the first error is annoying; you fix one, it finds the next, and so on twenty times. So each phase tries to **recover** and keep going:

- **Panic mode** (the most common): on an error, throw away input until a synchronizing token such as `;` or `}`, then carry on. Simple, never loops forever, may skip a lot.
- **Phrase-level**: make a small local fix, such as inserting a missing `;`.
- **Error productions**: add grammar rules for common mistakes, so the parser recognizes the mistake and gives a precise message.
- **Global correction**: find the fewest changes that make the program valid. Too costly in practice; a theory topic.

Here is panic mode at work on `x = a + / b; y = 2;`, with `;` as the synchronizing token. The parser reads `x`, `=`, `a`, `+`, all fine. Then `/`: after a `+` it needs an operand, so it reports "error before `/`". Now it discards `/`, then `b`, then the `;` itself, and starts fresh at `y`, as if a new statement began. `y = 2;` is parsed normally.

The price shows when two errors sit close together. In `x = a + / b; y = 2;`, both statements were checked. But in `x = a + / b, z = ; y = 2;` the second mistake (`z = ;`) lies inside the skipped stretch and is never reported. Fix the first, compile again, and a "new" error appears. It was there all along; panic mode just jumped over it.

**Check yourself**

<!-- q: idea=error-phase type=predict -->
1. A parser in panic mode, with `;` as its synchronizing token, meets the error at `+ /` in `x = a + / b; y = 2;`. What does it skip, and does it see `y = 2;`?

<details>
<summary>Answer</summary>

It discards tokens from the error up to and including the next `;` (`/ b ;`), then restarts at `y`. So yes, `y = 2;` is parsed normally and any error in it would also be reported. That is why panic mode is used: one bad statement does not hide the rest of the file.

</details>

<!-- q: idea=symbol-table type=explain wrong="each phase keeps its own table" -->
2. The code generator needs to know that `initial` lives at offset 4. When did that fact get into the notebook, and how did the code generator find the right record when all it had was the token `<id,2>`?

<details>
<summary>Answer</summary>

The offset was filled in when storage was laid out for the declaration, after the semantic analyzer had recorded the type (the size of a float decides the next offset). The token carries a pointer to record 2, so the code generator follows the pointer; it never searches by the name `initial` at all.

</details>

## 1.5 Bootstrapping and cross compilers

<!-- teaches: bootstrapping = bootstrapping, T-diagram -->
The first C compiler had to be written in something. Today's GCC is written in C and C++. How do you compile a compiler written in the very language it compiles? It sounds like lifting yourself up by your own bootstraps, which is where the name comes from: **bootstrapping**.

A compiler has three languages: the source language S it reads, the target language T it writes, and the implementation language I it is written in. Exams draw it as a **T-diagram**, a T shape with S on the left arm, T on the right arm and I at the foot:

```text
 ┌────────────────┐
 │  S    →    T   │
 └────┐     ┌─────┘
      │  I  │
      └─────┘
```

*Figure 1.5a: a T-diagram. The arms say what the compiler does; the foot says what it is made of.*

In running text this book writes it as S –I→ T. A compiler can run only if its foot is the language of the machine you have.

The classic bootstrap of a language L on machine M:

1. Write a tiny compiler for a small subset of L, in assembly: L₀ –M→ M. It runs on M.
2. Write the full compiler for L in L₀ itself: L –L₀→ M. It cannot run yet: its foot is L₀, not M.
3. Compile step 2's source with step 1's compiler. The result is L –M→ M: a full L compiler that runs on M.
4. From now on, improve the compiler in L and compile it with itself.

The rule for joining two T's: when compiler A's source arm matches compiler B's implementation language, running B's source through A changes B's foot to A's target. The arms of B never change; B still does the same job, it is just made of different stuff now.

Walk step 3 with that rule. A is L₀ –M→ M. B is L –L₀→ M. A's source arm (L₀) matches B's foot (L₀), so B's foot becomes A's target, M. Result: L –M→ M. The usual mistake is to change B's arms as well, writing L₀ –M→ M again; that is just A, and nothing would have been gained.

<!-- teaches: cross-compiler = cross compiler -->
A **cross compiler** runs on one machine but produces code for another: it runs on your x86 laptop and writes ARM code for a phone, or code for a microcontroller that is too small to run a compiler at all. In T-diagram terms: I (where it runs) differs from T (what it writes). Change one thing in the walk above: if step 2's compiler had been written as L –L₀→ N for some other machine N, step 3 would give L –M→ N, a cross compiler that runs on M and writes code for N. That is how a compiler first reaches a brand-new processor, before the new processor can run anything of its own.

**Check yourself**

<!-- q: idea=bootstrapping type=apply wrong="the foot changes to the source language" -->
1. You have a compiler `C –x86→ x86` (a C compiler running on x86, writing x86). You write a new compiler `C –C→ ARM` in C. What do you get when you compile the new compiler's source with the old one, and what is it called?

<details>
<summary>Answer</summary>

`C –x86→ ARM`: a C compiler that runs on x86 and writes ARM code. Running it on x86 to produce code for ARM makes it a cross compiler. The foot (the language it is written in) changed from C to x86 because the old compiler turned its C source into x86; its arms (C in, ARM out) did not change, because the program still does the same job.

</details>

<!-- q: idea=bootstrapping type=apply -->
2. Continue question 1: you now run `C –x86→ ARM` on the source of `C –C→ ARM` once more. What do you get, and where can it run?

<details>
<summary>Answer</summary>

`C –ARM→ ARM`: the same compiler, now made of ARM code, so it runs on the ARM machine itself and writes ARM code there. A native compiler for the new machine, built entirely on the old one.

</details>

## 1.6 Practice: name the phase

You can now follow a line of code through all six desks, tell what each desk reads and writes, and place the preprocessor, assembler and linker around the compiler. This practice proves you can name the right phase for any error or job, and translate a new line by hand end to end.

**Revise this**

- Name the six phases in order with what each reads and writes (§1.1).
- Say which phase catches a given error: lexical, syntax or semantic (§1.1).
- Translate a one-line assignment into tokens and simple instructions (§1.1).
- Place preprocessor, assembler, linker and loader around the compiler (§1.2).
- Count front ends and back ends for m languages on n machines (§1.3).
- Join two T-diagrams and name a cross compiler (§1.5).

<!-- q: idea=phase type=decide -->
**Task 1 (guided).** For each, name the phase that reports it: (a) `int 2abc;` (b) `if (x > ) y = 1;` (c) `int x; x = "hello";` (d) using variable `count` that was never declared (e) an `@` in the middle of a C expression.

<details>
<summary>Answer</summary>

(a) Lexical: a word that starts with a digit is not a valid identifier. gcc agrees: it reads `2abc` as one badly formed number and reports `invalid suffix "abc" on integer constant`. (A toy lexer might read `2` then `abc` and leave the complaint to the parser, but the exam answer is lexical.) (b) Syntax: `>` followed by `)` is a wrong arrangement. (c) Semantic: a type mismatch, the tokens and arrangement are fine. (d) Semantic: declaration checking uses the symbol table. (e) Lexical: `@` is not part of any C token.

</details>

<!-- q: idea=pass type=explain -->
**Task 2 (guided).** In one or two sentences each: what is the difference between a phase and a pass, and why does a one-pass compiler struggle with a forward `goto`?

<details>
<summary>Answer</summary>

A phase is a logical job; a pass is one full reading of the program. Several phases can run in one pass. A one-pass compiler meets `goto L` before it has seen `L`, so it does not know the address to jump to; it must emit the jump with a blank and fill it in when `L` appears (backpatching, §6.6).

</details>

<!-- q: idea=compiler type=apply unseen="float area line" -->
**Task 3 (on your own).** All variables are float: `area = pi * r * r + 1`. Give (a) the token stream with symbol-table indices in order of first appearance, (b) the tree, (c) the simple instructions after semantic analysis, (d) an optimized version.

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
- [ ] The tree has `*` below `-`.
- [ ] Semantic analysis converts `qty`, not `price`, to float.
- [ ] Every simple instruction has at most one operator on its right side.
- [ ] The optimized code has fewer instructions than the unoptimized code.
- [ ] The target code loads before it computes and ends with a store into `total`.

<details>
<summary>Answer</summary>

Tokens: `<id,1> <=> <id,2> <*> <id,3> <-> <id,4>` (7).

Tree: `=` with `total` on the left and `-` on the right; the `-` has `*` (of `price` and `qty`) on its left and `discount` on its right.

Semantic: `qty` is an int, so `inttofloat(qty)` is inserted under the `*`.

Simple instructions:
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
`LD` loads the integer `qty`; `ITOF` (integer to float) stands for the machine's conversion instruction, which §1.1 did not need. Unlike the constant 60 in §1.1, `qty` is a variable, so its conversion cannot be done at compile time: it stays.

</details>
