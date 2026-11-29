# Chapter 13: Semester exam survival

<!-- contents -->
- [13.1 How to write a long answer that scores](#131-how-to-write-a-long-answer-that-scores)
- [13.2 Model answers: front end](#132-model-answers-front-end)
- [13.3 Model answers: parsing](#133-model-answers-parsing)
- [13.4 Model answers: translation and intermediate code](#134-model-answers-translation-and-intermediate-code)
- [13.5 Model answers: run time, code generation and optimization](#135-model-answers-run-time-code-generation-and-optimization)
- [13.6 Practice: a full mock semester paper](#136-practice-a-full-mock-semester-paper)
<!-- /contents -->

## 13.1 How to write a long answer that scores

<!-- teaches: long-answer-shape = long-answer structure -->
GATE rewards a correct number. A university paper rewards a **complete, well-laid-out answer**: the examiner has a marking scheme with points, and gives marks for each point they can find quickly. The same knowledge scores very differently depending on the **long-answer structure** you use.

The shape that works for almost every 8 to 16 mark question:

1. **Definition** (1–2 lines). Say what the thing is, in the book's words.
2. **Diagram.** A labelled figure: the phase diagram, an activation record, a flow graph, a parse tree. Many schemes give a mark for the diagram alone.
3. **Mechanism in numbered steps.** The algorithm or the rules, numbered.
4. **Worked example.** A small, complete one. The examiner's own example (the Dragon Book's) is safest, because the scheme was written for it.
5. **Advantages / disadvantages or comparison table.** Two or three of each.
6. **One-line conclusion.**

Habits that add marks: underline key terms; write grammar productions and sets in a box; show every intermediate set in FIRST/FOLLOW and in item construction, not just the final table; state assumptions ("assume row-major order"). Habits that lose marks: one long paragraph; a table with no steps before it; an example that skips the "why".

Here is the difference on a 5-mark question, "What is a basic block?". A weak answer: *"A basic block is a block of code that runs sequentially without jumps. It is used in optimization."* Two vague sentences, perhaps 1 mark. A strong answer, in the same five minutes: the definition (a maximal sequence of consecutive instructions entered only at the first and left only at the last); the three leader rules, numbered; a six-line piece of three-address code with its leaders circled and its blocks bracketed; one line on use ("the unit of local optimization and of the flow graph"). Every point of the scheme is now visible at a glance, and the example proves you can apply the rules, not just recite them.

Time: marks ÷ total marks × total minutes, minus 10% for checking. A 10-mark question in a 100-mark, 3-hour paper gets about 16 minutes.

**Check yourself**

<!-- q: idea=long-answer-shape type=decide -->
1. A 10-mark question asks "Explain the SLR parsing algorithm." You know the table construction well. What do you write first, and what must not be missing?

<details>
<summary>Answer</summary>

Start with a two-line definition (SLR = LR(0) items with reduces placed by FOLLOW), then the parser model diagram (input, stack, ACTION/GOTO table, output). Must not be missing: the numbered construction steps (augment, items, CLOSURE/GOTO, table rules), a worked example with the item sets and the table, and a short parse trace. Finish with its limitation (the `L = R` conflict). That covers every point a scheme can hold.

</details>

## 13.2 Model answers: front end

<!-- teaches: sem-front = front-end model answer -->
A university examiner marks a 10-mark answer with a scheme in front of them: something like "definition 1, diagram 2, each phase explained 4, example 2, symbol table and error handler 1". They give a mark for each point they can *find*. So a strong answer is not the longest one; it is the one where every point of the scheme sits in a labelled place, in the shape of §13.1. Each **front-end model answer** below gives that shape first (the **skeleton**, one line you can memorise), then the content that fills it, written the way you would write it in the exam hall. The section numbers say where each idea is explained properly; the model answer is what you *write*, not where you *learn*.

Read one, close the book, write it from the skeleton, then compare. The gaps you find are your revision list.

### Q1. Explain the phases of a compiler with a neat diagram. Show the output of each phase for `position = initial + rate * 60`. (10–12 marks)

**Skeleton.** Definition → diagram → six phases, one paragraph each → the running example through all six → symbol table and error handler → front end and back end.

**Definition.** A compiler is a program that reads a program in a source language and translates it into an equivalent program in a target language, reporting any errors it finds in the source. It works as a sequence of **phases**, each of which transforms one representation of the program into the next.

**Diagram.**

```text
            character stream
                   │
          ┌────────▼────────┐
          │ Lexical analyzer │
          └────────┬────────┘
                   │ token stream
          ┌────────▼────────┐
          │ Syntax analyzer  │
          └────────┬────────┘          ┌───────────────┐
                   │ syntax tree       │               │
          ┌────────▼────────┐          │    Symbol     │
          │ Semantic analyzer│ ◄──────►│    table      │
          └────────┬────────┘          │               │
                   │ annotated tree    └───────────────┘
          ┌────────▼─────────────┐       (connected to
          │ Intermediate code gen │        every phase;
          └────────┬─────────────┘        so is the
                   │ three-address code    error handler)
          ┌────────▼────────┐
          │ Code optimizer   │
          └────────┬────────┘
                   │ better intermediate code
          ┌────────▼────────┐
          │ Code generator   │
          └────────┬────────┘
                   ▼
            target machine code
```

*Figure 13.2a: Phases of a compiler. In the exam, draw the symbol table and the error handler as two boxes at the side, each joined to all six phases.*

**The six phases.**

1. *Lexical analysis* reads the characters and groups them into lexemes; for each lexeme it outputs a token ⟨token-name, attribute⟩. It removes white space and comments and enters identifiers in the symbol table.
2. *Syntax analysis* (parsing) checks that the tokens form a sentence of the grammar and builds a syntax tree, in which each interior node is an operator and its children are its operands.
3. *Semantic analysis* checks the tree for meaning, chiefly types, using the symbol table, and inserts type conversions (coercions) where the language allows them.
4. *Intermediate code generation* produces a machine-independent, low-level form, usually three-address code: at most one operator on the right of each instruction, with temporaries for intermediate values.
5. *Code optimization* improves the intermediate code (faster, shorter) without changing what it computes.
6. *Code generation* maps the intermediate code to target instructions, choosing registers and memory locations.

**Worked example** (assume all three variables are `float`; the outputs are those of §1.1):

| Phase | Output for `position = initial + rate * 60` |
|---|---|
| Lexical | `<id,1> <=> <id,2> <+> <id,3> <*> <60>` (7 tokens; position, initial, rate are symbol-table entries 1, 2, 3) |
| Syntax | tree: `=` with children `<id,1>` and `+`; `+` has `<id,2>` and `*`; `*` has `<id,3>` and `60` |
| Semantic | the same tree with `60` replaced by `inttofloat(60)`, because rate is a float |
| Intermediate | `t1 = inttofloat(60)` / `t2 = id3 * t1` / `t3 = id2 + t2` / `id1 = t3` |
| Optimization | `t1 = id3 * 60.0` / `id1 = id2 + t1` |
| Code generation | `LDF R2, id3` / `MULF R2, R2, #60.0` / `LDF R1, id2` / `ADDF R1, R1, R2` / `STF id1, R1` |

Draw the two trees in full in the exam; they carry marks of their own.

**Symbol table and error handler.** The symbol table holds one record per name (type, scope, storage address, and for functions the parameters); the lexer creates entries, the semantic analyzer adds types, the code generator reads addresses (§1.4). Every phase can detect errors: lexical (`@` in C), syntax (missing `;`), semantic (adding an array to a function); each reports them and recovers so that compilation can continue.

**Conclusion.** Phases 1 to 3 (and 4) form the **front end**, which depends on the source language; phases 5 and 6 form the **back end**, which depends on the target machine. Several phases are usually grouped into one **pass** over the program (§1.3).

### Q2. What is the role of the lexical analyzer? Define token, pattern and lexeme with examples. Why is lexical analysis separated from parsing? (6–8 marks)

**Skeleton.** Role in a diagram → three definitions with a table → why separate → lexical errors and recovery.

**Role.** The lexical analyzer is the first phase. It reads the source characters, groups them into lexemes and returns one token each time the parser asks for one (`getNextToken`). Along the way it strips comments and white space, keeps track of line numbers for error messages, and enters identifiers into the symbol table.

```text
source ──► Lexical analyzer ──token──► Parser ──► rest of compiler
program        ▲    │     ◄─getNextToken─
               │    ▼
            Symbol table
```

**Definitions** (§2.1).

- A **token** is a pair ⟨token-name, optional attribute value⟩; the name is an abstract symbol the parser uses, such as `id` or `number`.
- A **pattern** describes the form the lexemes of a token may take; for keywords it is the keyword itself, for identifiers a regular expression.
- A **lexeme** is a sequence of characters in the source that matches a pattern and is identified as an instance of a token.

| Token | Informal pattern | Sample lexemes |
|---|---|---|
| `if` | the characters i, f | `if` |
| `relop` | `<`, `<=`, `=`, `<>`, `>`, `>=` (the Dragon Book's Pascal set; C writes `==`, `!=`) | `<=`, `>` |
| `id` | letter followed by letters and digits | `rate`, `D2` |
| `number` | any numeric constant | `60`, `3.14e-2` |
| `literal` | anything but `"`, surrounded by `"` | `"core dumped"` |

For `printf("total = %d\n", score);` the lexemes `printf` and `score` give `id` tokens, and the whole quoted string is one `literal` token.

**Why separate the lexer from the parser.** (1) *Simpler design*: the grammar does not have to describe white space and comments. (2) *Efficiency*: specialised buffering and a DFA make reading characters fast, and reading the source takes a large share of compile time. (3) *Portability*: peculiarities of the input alphabet and device are confined to the lexer.

**Lexical errors.** The lexer sees one word at a time, so it can catch only badly formed tokens: an illegal character, an unterminated string or comment, a malformed number. Recovery is usually **panic mode** (delete characters until a token can start); other options are deleting, inserting or replacing one character, or swapping two neighbours (§2.7). Note that `fi (x)` is *not* a lexical error: `fi` is a valid identifier.

### Q3. Explain input buffering. How do sentinels help? (6 marks)

**Skeleton.** Why buffering is needed → buffer pair with two pointers (diagram) → the cost without sentinels → sentinel version with its code → conclusion.

**Need.** Reading one character at a time from disk is slow, and the lexer often must look ahead one or more characters before deciding (`>` or `>=`; `=` or `==`) and then step back.

**Buffer pair.** The buffer is split into two halves of N characters each, N being the size of a disk block (e.g. 4096). One system read fills a whole half. Two pointers: **lexemeBegin** marks the start of the current lexeme; **forward** scans ahead until a pattern match is found. When the lexeme is identified, `forward` is set to its last character and, after the token is returned, `lexemeBegin` moves to the character right after it. When `forward` runs off the end of one half, the other half is reloaded and `forward` moves to its start.

```text
 ┌─────────────────────────┬─────────────────────────┐
 │ E = M * C * * 2 eof     │                         │
 └─────────────────────────┴─────────────────────────┘
   ▲             ▲
lexemeBegin    forward
```

**Without sentinels**, every advance of `forward` needs two tests: "have I reached the end of a half?" and "which character is this?".

**With sentinels.** Put a special character `eof` at the end of each half (and after the real end of the input). Now one test, "is it `eof`?", covers both cases, and it is false almost always:

```c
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

**Conclusion.** Buffer pairs make reading fast and allow lookahead; sentinels cut the per-character cost to a single test. The limit: a lexeme longer than N characters cannot be handled, and lookahead is limited to what fits in the buffer.

### Q4. Convert `(a|b)*abb` to an NFA by Thompson's construction, then to a DFA by subset construction, and minimize the DFA. (12–16 marks)

**Skeleton.** Thompson's rules with small figures → the 11-state NFA → ε-closure and move defined → subset-construction table → DFA table and diagram → partition refinement → minimal DFA → test two strings.

**1. Thompson's rules** (§2.4): draw the five pieces: for ε and for a symbol a, a start state and an accepting state joined by one arrow; for s|t, a new start with ε-arrows into both machines and ε-arrows from both accepting states to a new accept; for st, the accepting state of s merged with the start of t; for s*, a new start and accept, with ε-arrows start→s, s's accept→s's start (repeat), s's accept→new accept, and start→new accept (skip).

**2. The NFA.** Numbering states 0 to 10: ε-arrows 0→1, 0→7, 1→2, 1→4, 3→6, 5→6, 6→1, 6→7; symbol arrows 2 –a→ 3, 4 –b→ 5, 7 –a→ 8, 8 –b→ 9, 9 –b→ 10. Start 0, accept 10. **11 states** (draw it as Figure 2.4c).

**3. Definitions.** ε-closure(T) is the set of NFA states reachable from states in T by ε-arrows alone (T included); move(T, a) is the set of states reachable from T by one arrow labelled a. Start state of the DFA: ε-closure({0}); each new DFA state U = ε-closure(move(T, a)).

**4. Subset construction** (§2.5):

| DFA state | NFA states | on a | on b |
|---|---|---|---|
| → A | {0,1,2,4,7} | B | C |
| B | {1,2,3,4,6,7,8} | B | D |
| C | {1,2,4,5,6,7} | B | C |
| D | {1,2,4,5,6,7,9} | B | E |
| * E | {1,2,4,5,6,7,10} | B | C |

E is accepting because it contains NFA state 10. Show at least one row worked: move(A, a) = {3, 8}; ε-closure({3, 8}) = {1, 2, 3, 4, 6, 7, 8} = B.

**5. Minimization by partition refinement** (§2.6):

- Π₀ = {A, B, C, D} {E} (non-accepting, accepting).
- On b, D goes to E's group, the others stay: Π₁ = {A, B, C} {D} {E}.
- On b, B goes to {D}, A and C stay: Π₂ = {A, C} {B} {D} {E}.
- No group splits further. **4 states**:

| State | on a | on b |
|---|---|---|
| → {A,C} | B | {A,C} |
| B | B | D |
| D | B | E |
| * E | B | {A,C} |

**6. Check.** `abb`: {A,C} → B → D → E, accepted. `abab`: {A,C} → B → D → B → D, rejected. Conclude: the minimal DFA is unique up to renaming of states, and each state "remembers" how much of `abb` has just been seen.

### Q5. What is a symbol table? What does it store, and how is it organised? (6–8 marks)

**Skeleton.** Definition and uses → contents of an entry → operations → three organisations compared → handling nested scopes → a small worked hash example.

**Definition.** A symbol table is a data structure, used by all phases, with one entry per name in the program, recording the information the compiler gathers about that name (§1.4).

**Contents of an entry.** The lexeme (or a pointer to it in a string area); the kind (variable, constant, procedure, type, label); the type; the scope or nesting level; the storage information (static, stack offset, size); for arrays the bounds; for procedures the number and types of parameters and the return type; and the line where it was declared.

**Operations.** `insert(name, info)` when a declaration is seen; `lookup(name)` at every use; and, for block-structured languages, `enterScope()` and `exitScope()`.

**Organisations.**

| Organisation | Insert | Lookup | Remarks |
|---|---|---|---|
| Linear list (array or linked) | O(1) at the end | O(n) | simplest; fine for small programs |
| Ordered list / binary search tree | O(log n) on average | O(log n) on average | a tree can degenerate to a list |
| Hash table with chaining | O(1) on average | O(1) on average | the usual choice |

**Worked example.** A hash table with 7 buckets and h(name) = (sum of the character codes) mod 7, names inserted in the order position, initial, rate, i, x, sum:

| Name | Sum of codes | h | Bucket |
|---|---|---|---|
| position | 885 | 3 | 3 |
| initial | 746 | 4 | 4 |
| rate | 428 | 1 | 1 |
| i | 105 | 0 | 0 |
| x | 120 | 1 | 1 (collides with rate: chained after it, or in front) |
| sum | 341 | 5 | 5 |

Lookup of `x` hashes to bucket 1 and walks a chain of two entries instead of six. (Draw the 7 buckets with the chain at bucket 1.)

**Nested scopes.** Keep one table per scope, each pointing to the table of the enclosing scope; lookup searches the innermost table first and moves outward; `exitScope` simply discards the innermost table. Alternatively, one hash table where each chain keeps the innermost declaration first, and leaving a scope deletes that scope's entries.

### Q6. Explain the language-processing system: preprocessor, compiler, assembler, linker and loader. Distinguish compiler and interpreter. (6–8 marks)

**Skeleton.** Pipeline diagram → one line per tool → comparison table → one example of each language style.

**Diagram and roles** (§1.2):

```text
source program ─► Preprocessor ─► modified source ─► Compiler ─► assembly program
   ─► Assembler ─► relocatable machine code ─► Linker/Loader ─► target machine code
                                                (+ library files, other object files)
```

- **Preprocessor**: expands macros (`#define`), includes files (`#include`), handles conditional compilation.
- **Compiler**: translates the expanded source into assembly (or object) code.
- **Assembler**: turns assembly into relocatable machine code.
- **Linker**: joins several relocatable object files and libraries, resolving external references.
- **Loader**: puts the executable into memory, adjusting relocatable addresses, and starts it.

**Compiler versus interpreter.**

| | Compiler | Interpreter |
|---|---|---|
| Works on | the whole program, before it runs | one statement at a time, while it runs |
| Output | a target program, run later | no target program; results directly |
| Speed of execution | faster | slower |
| Error reporting | all errors after analysis | stops at the first error reached, with better diagnostics |
| Examples | C, C++ (gcc) | Python, shell scripts |

Java combines both: compiled to bytecode, which a virtual machine interprets (or compiles just in time).

### Where marks leak in front-end answers

The commonest loss in Q1 is the token stream: writing `id1 = id2 + id3 * 60` instead of token pairs, and forgetting that the identifiers point into the symbol table. In Q4 it is jumping from the NFA straight to the minimal DFA: the scheme gives marks for the subset table and for each refinement step, so write the intermediate tables even when you can see the answer. In Q5 students list "hash table" and stop; the examiner wants the comparison and the scope handling.

**Check yourself**

<!-- q: idea=sem-front type=apply -->
1. For Q1, which phase's output is most often written wrongly, and how?

<details>
<summary>Answer</summary>

The token stream: students write `id1 = id2 + id3 * 60` instead of token pairs, or forget that all three identifiers are entered in the symbol table. Write `<id,1> <=> <id,2> <+> <id,3> <*> <60>` exactly.

</details>

<!-- q: idea=sem-front type=apply -->
2. Rewrite Q1's worked example for `total = count * 4 + base`, where all three variables are `int`. Give the token stream, the three-address code and an optimized version.

<details>
<summary>Answer</summary>

Tokens: `<id,1> <=> <id,2> <*> <4> <+> <id,3>`: 7 tokens. No conversion: all integers. Three-address code: `t1 = id2 * 4` / `t2 = t1 + id3` / `id1 = t2`. Optimized: `t1 = id2 * 4` / `id1 = t1 + id3` (and a strength-reducing optimizer may write `t1 = id2 << 2`). The semantic row says "no change": say so in the answer rather than leaving the row empty.

</details>

<!-- q: idea=sem-front type=decide -->
3. A 6-mark question says "Explain the symbol table." You have 10 minutes. Which three parts of the Q5 answer would you keep, and why those?

<details>
<summary>Answer</summary>

The definition with the contents of an entry, the comparison table of the three organisations, and the scope handling. Those are the three points nearly every scheme holds; the worked hash example is the first thing to drop when time is short, replaced by one sentence ("names are hashed into buckets; collisions are chained").

</details>

## 13.3 Model answers: parsing

<!-- teaches: sem-parsing = parsing model answer -->
Parsing questions carry the biggest marks in most papers, often a full 16-mark question with no choice inside it. Every **parsing model answer** has the same backbone: transform the grammar if needed, compute the sets, build the table, decide (is it LL(1)? SLR(1)?), then parse one string with a trace. The examiner's scheme mirrors that backbone, and each stage carries marks even if a later stage goes wrong, so a mistake in the table costs you the table, not the question, provided the earlier stages are on the page.

The trap in these answers is time. A full SLR answer is two pages of item sets and a table; if you start drawing the table before writing the item sets, you will make an error you cannot trace. Write in the order below, and number everything.

### Q1. Construct the predictive (LL(1)) parsing table for E → E + T | T, T → T * F | F, F → ( E ) | id and parse `id + id * id`. (12–16 marks)

**Skeleton.** Remove left recursion → FIRST and FOLLOW with the rules → table rules → filled table → "LL(1)" verdict → parser model → trace.

**Step 1: remove left recursion** (§3.3). Rule: `A → A α | β` becomes `A → β A'`, `A' → α A' | ε`. Applying it to E and T:

```text
1  E  → T E'        5  T' → * F T'
2  E' → + T E'      6  T' → ε
3  E' → ε           7  F  → ( E )
4  T  → F T'        8  F  → id
```

**Step 2: FIRST and FOLLOW** (§3.4). State the rules first: FIRST(X) for a terminal is {X}; for `X → Y₁Y₂...` add FIRST(Y₁) without ε, and continue to Y₂ only if Y₁ can vanish. FOLLOW: put `$` in FOLLOW(E); for `A → αBβ` add FIRST(β) − {ε} to FOLLOW(B); if β is empty or can vanish, add FOLLOW(A) to FOLLOW(B).

| | FIRST | FOLLOW |
|---|---|---|
| E | ( id | ) $ |
| E' | + ε | ) $ |
| T | ( id | + ) $ |
| T' | * ε | + ) $ |
| F | ( id | * + ) $ |

Show the working for at least FOLLOW(T): from `E → T E'`, FIRST(E') − ε = {+}; E' can vanish, so FOLLOW(E) = {), $} as well.

**Step 3: table rules.** For each production `A → α`: (1) for each terminal a in FIRST(α), put `A → α` in M[A, a]; (2) if ε ∈ FIRST(α), put `A → α` in M[A, b] for each b in FOLLOW(A) (including `$`).

**Step 4: the table** (§3.5):

| | id | + | * | ( | ) | $ |
|---|---|---|---|---|---|---|
| E | E → TE' | | | E → TE' | | |
| E' | | E' → +TE' | | | E' → ε | E' → ε |
| T | T → FT' | | | T → FT' | | |
| T' | | T' → ε | T' → *FT' | | T' → ε | T' → ε |
| F | F → id | | | F → (E) | | |

**Step 5: verdict.** No cell has more than one production, so the grammar is **LL(1)**.

**Step 6: parser model** (Figure 3.6b, §3.6). Draw an input buffer (`id + id * id $`), a stack (`$ E` at the start, top on the right), the parsing table, and the output (productions used). The algorithm: if the top is a terminal equal to the input, pop and advance; if it is a nonterminal A, replace it by the body of M[A, a], pushed in reverse; if both are `$`, accept; otherwise, error.

**Step 7: trace** (§3.6):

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

**Conclusion.** The productions in the action column, read top to bottom, form the leftmost derivation of the input.

### Q2. What is a handle? Explain shift-reduce parsing with an example, and the conflicts that can arise. (8 marks)

**Skeleton.** Bottom-up parsing in one line → handle and handle pruning → the four actions → stack trace → two conflicts with examples.

**Bottom-up parsing** builds the parse tree from the leaves up, which amounts to tracing a rightmost derivation in reverse (§4.1).

**Handle.** If S ⇒* αAw ⇒ αβw by a rightmost derivation, then the production A → β in the position after α is a **handle** of the right-sentential form αβw. Informally: the substring that matches a body *and* whose reduction is one step back along the rightmost derivation. Replacing handles by their heads, again and again until only the start symbol is left, is **handle pruning**.

For `id * id` with the expression grammar, the rightmost derivation is E ⇒ T ⇒ T * F ⇒ T * id ⇒ F * id ⇒ id * id. Read backwards, the handles are: the first `id` (F → id), `F` (T → F), the second `id` (F → id), `T * F` (T → T * F), `T` (E → T).

**Shift-reduce parser.** A stack holds grammar symbols, the input holds the rest of the string; four actions: **shift** the next input symbol onto the stack; **reduce** a handle on top of the stack to its head; **accept**; **error**. The handle always appears on top of the stack, never inside it.

| Stack | Input | Action |
|---|---|---|
| $ | id * id $ | shift |
| $ id | * id $ | reduce by F → id |
| $ F | * id $ | reduce by T → F |
| $ T | * id $ | shift |
| $ T * | id $ | shift |
| $ T * id | $ | reduce by F → id |
| $ T * F | $ | reduce by T → T * F |
| $ T | $ | reduce by E → T |
| $ E | $ | accept |

**Conflicts.**

- *Shift/reduce*: the parser cannot decide whether to shift or to reduce. Example: the dangling else, `stmt → if expr then stmt | if expr then stmt else stmt`; with `if E then S` on the stack and `else` next, both are possible.
- *Reduce/reduce*: two different reductions are possible. Example: in a language where `p(i, j)` can be a procedure call or an array reference and both `parameter → id` and `expr → id` apply to `i`.

Note at row 4: with `T` on the stack and `*` next, reducing E → T would be wrong. Deciding this correctly is exactly what the LR tables do.

### Q3. Construct the SLR parsing table for E → E + T | T, T → T * F | F, F → ( E ) | id and parse `id * id + id`. (16 marks)

**Skeleton.** Augment and number → LR(0) item, CLOSURE and GOTO defined → item sets I0 to I11 → GOTO transitions → FOLLOW → table rules → table → parse.

**Step 1.** Augment: E' → E. Number: (1) E → E + T, (2) E → T, (3) T → T * F, (4) T → F, (5) F → ( E ), (6) F → id.

**Step 2. Definitions** (§4.2). An LR(0) item is a production with a dot in its body, such as `E → E·+ T`. CLOSURE(I): start with I; if `A → α·Bβ` is in it, add `B → ·γ` for every production of B; repeat. GOTO(I, X) = CLOSURE of the items `A → αX·β` for every `A → α·Xβ` in I.

**Step 3. The canonical collection.**

```text
I0:  E' → ·E   E → ·E + T   E → ·T   T → ·T * F   T → ·F   F → ·( E )   F → ·id
I1 = GOTO(I0, E):   E' → E·         E → E·+ T
I2 = GOTO(I0, T):   E → T·          T → T·* F
I3 = GOTO(I0, F):   T → F·
I4 = GOTO(I0, ( ):  F → (·E )   E → ·E + T   E → ·T   T → ·T * F   T → ·F   F → ·( E )   F → ·id
I5 = GOTO(I0, id):  F → id·
I6 = GOTO(I1, +):   E → E +·T   T → ·T * F   T → ·F   F → ·( E )   F → ·id
I7 = GOTO(I2, *):   T → T *·F   F → ·( E )   F → ·id
I8 = GOTO(I4, E):   F → ( E·)   E → E·+ T
I9 = GOTO(I6, T):   E → E + T·  T → T·* F
I10 = GOTO(I7, F):  T → T * F·
I11 = GOTO(I8, ) ): F → ( E )·
```

Other transitions go to existing states: GOTO(I4, T) = I2, GOTO(I4, F) = I3, GOTO(I4, ( ) = I4, GOTO(I4, id) = I5, GOTO(I6, F) = I3, GOTO(I6, ( ) = I4, GOTO(I6, id) = I5, GOTO(I7, ( ) = I4, GOTO(I7, id) = I5, GOTO(I8, +) = I6, GOTO(I9, *) = I7. (Drawing the GOTO graph earns the same marks.)

**Step 4. FOLLOW** (§3.4): FOLLOW(E) = {+, ), $}; FOLLOW(T) = FOLLOW(F) = {+, *, ), $}.

**Step 5. SLR(1) parsing table rules** (§4.3): (a) if `A → α·aβ` is in Iᵢ and GOTO(Iᵢ, a) = Iⱼ, ACTION[i, a] = shift j; (b) if `A → α·` is in Iᵢ (A ≠ E'), ACTION[i, a] = reduce A → α for every a in FOLLOW(A); (c) if `E' → E·` is in Iᵢ, ACTION[i, $] = accept; (d) GOTO[i, A] = j if GOTO(Iᵢ, A) = Iⱼ; (e) every other entry is error.

**Step 6. Table.**

| State | id | + | * | ( | ) | $ | E | T | F |
|---|---|---|---|---|---|---|---|---|---|
| 0 | s5 | | | s4 | | | 1 | 2 | 3 |
| 1 | | s6 | | | | acc | | | |
| 2 | | r2 | s7 | | r2 | r2 | | | |
| 3 | | r4 | r4 | | r4 | r4 | | | |
| 4 | s5 | | | s4 | | | 8 | 2 | 3 |
| 5 | | r6 | r6 | | r6 | r6 | | | |
| 6 | s5 | | | s4 | | | | 9 | 3 |
| 7 | s5 | | | s4 | | | | | 10 |
| 8 | | s6 | | | s11 | | | | |
| 9 | | r1 | s7 | | r1 | r1 | | | |
| 10 | | r3 | r3 | | r3 | r3 | | | |
| 11 | | r5 | r5 | | r5 | r5 | | | |

No entry has two actions, so the grammar is SLR(1). Point out I2: `E → T·` and `T → T·* F` would clash in an LR(0) table; FOLLOW(E) does not contain `*`, so SLR settles it.

**Step 7. Parse `id * id + id`.**

| Stack | Symbols | Input | Action |
|---|---|---|---|
| 0 | | id * id + id $ | s5 |
| 0 5 | id | * id + id $ | r6: F → id |
| 0 3 | F | * id + id $ | r4: T → F |
| 0 2 | T | * id + id $ | s7 |
| 0 2 7 | T * | id + id $ | s5 |
| 0 2 7 5 | T * id | + id $ | r6: F → id |
| 0 2 7 10 | T * F | + id $ | r3: T → T * F |
| 0 2 | T | + id $ | r2: E → T |
| 0 1 | E | + id $ | s6 |
| 0 1 6 | E + | id $ | s5 |
| 0 1 6 5 | E + id | $ | r6: F → id |
| 0 1 6 3 | E + F | $ | r4: T → F |
| 0 1 6 9 | E + T | $ | r1: E → E + T |
| 0 1 | E | $ | accept |

**Conclusion.** SLR is simple and its table is small, but FOLLOW is a blunt tool: on `S → L = R | R`, `L → * R | id`, `R → L` it gives a shift/reduce conflict on `=` that canonical LR and LALR do not have (§4.3).

### Q4. Construct the CLR(1) and LALR(1) parsing tables for S → C C, C → c C | d. Compare SLR, CLR and LALR. (16 marks)

**Skeleton.** LR(1) item and CLOSURE with lookahead → the 10 states → CLR table → merge by core → LALR table → comparison table.

**Step 1. LR(1) items** (§4.4): `[A → α·β, a]`, where the lookahead a matters only when the dot is at the end (reduce only on a). CLOSURE: for `[A → α·Bβ, a]` and each `B → γ`, add `[B → ·γ, b]` for every b in FIRST(βa). GOTO moves the dot and keeps the lookahead.

**Step 2. States.** Augmented: (0) S' → S, (1) S → C C, (2) C → c C, (3) C → d.

```text
I0:  [S' → ·S, $]   [S → ·C C, $]   [C → ·c C, c/d]   [C → ·d, c/d]
I1 = GOTO(I0, S):  [S' → S·, $]
I2 = GOTO(I0, C):  [S → C·C, $]     [C → ·c C, $]     [C → ·d, $]
I3 = GOTO(I0, c):  [C → c·C, c/d]   [C → ·c C, c/d]   [C → ·d, c/d]
I4 = GOTO(I0, d):  [C → d·, c/d]
I5 = GOTO(I2, C):  [S → C C·, $]
I6 = GOTO(I2, c):  [C → c·C, $]     [C → ·c C, $]     [C → ·d, $]
I7 = GOTO(I2, d):  [C → d·, $]
I8 = GOTO(I3, C):  [C → c C·, c/d]
I9 = GOTO(I6, C):  [C → c C·, $]
```

Explain one lookahead: in I0, `C → ·c C` gets c/d because it comes from `[S → ·C C, $]`, where the first C is followed by another C, and FIRST(C $) = {c, d}.

**Step 3. CLR table**: shifts as in SLR; reduce `A → α` only on the item's own lookahead.

| State | c | d | $ | S | C |
|---|---|---|---|---|---|
| 0 | s3 | s4 | | 1 | 2 |
| 1 | | | acc | | |
| 2 | s6 | s7 | | | 5 |
| 3 | s3 | s4 | | | 8 |
| 4 | r3 | r3 | | | |
| 5 | | | r1 | | |
| 6 | s6 | s7 | | | 9 |
| 7 | | | r3 | | |
| 8 | r2 | r2 | | | |
| 9 | | | r2 | | |

**Step 4. LALR**: merge states with the same **core** (items without lookaheads), uniting lookaheads (§4.5): I3 and I6 → I36; I4 and I7 → I47; I8 and I9 → I89. 10 states become 7.

| State | c | d | $ | S | C |
|---|---|---|---|---|---|
| 0 | s36 | s47 | | 1 | 2 |
| 1 | | | acc | | |
| 2 | s36 | s47 | | | 5 |
| 36 | s36 | s47 | | | 89 |
| 47 | r3 | r3 | r3 | | |
| 5 | | | r1 | | |
| 89 | r2 | r2 | r2 | | |

**Step 5. Comparison.**

| | SLR(1) | LALR(1) | CLR(1) |
|---|---|---|---|
| Items | LR(0) | LR(1), merged by core | LR(1) |
| Reduce on | FOLLOW(A) | merged lookaheads | exact lookaheads |
| States | n (as LR(0)) | n (same as SLR) | often many more |
| Power | least | between | most |
| Conflicts | shift/reduce and reduce/reduce | merging can add only reduce/reduce | only if the grammar is not LR(1) |
| Error detection | may reduce before detecting | may reduce before detecting | detects at the earliest token |
| Used by | hand exercises | YACC, Bison | rarely, because of size |

### Q5. Explain error recovery strategies in parsing. (6–8 marks)

**Skeleton.** Goals of error handling → four strategies, each with an example → how LL and LR parsers apply panic mode.

**Goals.** Report errors clearly and accurately, recover quickly enough to find later errors, and add little cost to correct programs.

**Strategies** (§1.4, §3.6, §4.7).

1. *Panic mode*: on an error, discard input symbols until a **synchronizing token** (such as `;` or `}`) is found. Simple, never loops, but may skip a lot of input. In `x = a + * b; y = 2;` the parser skips to the `;` and parses `y = 2;` normally.
2. *Phrase level*: make a local correction to the remaining input: insert a missing `;`, replace a `,` by a `;`, delete an extra `)`. Risk: an insertion that loops forever.
3. *Error productions*: add productions for common mistakes, such as `stmt → if expr stmt` (missing `then`), so the parser recognises the mistake and gives a precise message.
4. *Global correction*: find the smallest number of insertions, deletions and changes that turn the program into a valid one. Too costly in practice; of theoretical interest.

**In an LL(1) parser**: put the symbols of FOLLOW(A) into a synchronizing set for A, and mark them `synch` in the table. If M[A, a] is blank, skip a; if it is `synch`, pop A and continue; if a terminal on top does not match, pop it.

**In an LR parser**: panic mode pops states until one with a GOTO on some nonterminal A is found, discards input until a symbol that can follow A, pushes GOTO(s, A) and continues. Phrase-level recovery fills the blank table entries with calls to small error routines. LR parsers detect an error as soon as the input seen so far cannot be continued to a valid sentence (the viable-prefix property); YACC lets you write error productions with its `error` token.

### Q6. Explain left recursion and left factoring. Give the algorithms with examples. (8 marks)

**Skeleton.** Why top-down parsers need both → immediate left recursion rule → general algorithm with an indirect example → left factoring rule and example.

**Left recursion.** A grammar is left recursive if A ⇒⁺ Aα for some α. A top-down parser expanding A would call A again without consuming input: an infinite loop (§3.3).

*Immediate left recursion*: replace `A → Aα₁ | ... | Aαₘ | β₁ | ... | βₙ` by `A → β₁A' | ... | βₙA'`, `A' → α₁A' | ... | αₘA' | ε`. Example: `E → E + T | T` becomes `E → T E'`, `E' → + T E' | ε`.

*General algorithm* (§3.3, Dragon Book Algorithm 4.19; for grammars without cycles or ε-productions): order the nonterminals A₁, ..., Aₙ. For i = 1 to n: for j = 1 to i − 1, replace each `Aᵢ → Aⱼγ` by `Aᵢ → δ₁γ | ... | δₖγ`, where `Aⱼ → δ₁ | ... | δₖ` are Aⱼ's current productions; then remove the immediate left recursion of Aᵢ.

Example (Dragon Book Example 4.20): `S → A a | b`, `A → A c | S d | ε`, order S, A (the algorithm assumes no ε-productions, but here `A → ε` turns out to be harmless, as the Dragon Book notes). S has no immediate left recursion. For A, substitute S: `A → A c | A a d | b d | ε`. Remove the immediate recursion:

```text
S  → A a | b
A  → b d A' | A'
A' → c A' | a d A' | ε
```

**Left factoring.** When two alternatives start with the same prefix, a predictive parser cannot choose with one token. Rule: replace `A → αβ₁ | αβ₂` by `A → αA'`, `A' → β₁ | β₂`, taking α as the longest common prefix. Example: `S → i E t S | i E t S e S | a` becomes `S → i E t S S' | a`, `S' → e S | ε`.

**Conclusion.** Both transformations are needed before building an LL(1) table, but neither guarantees LL(1): the factored if-then-else grammar still has a conflict in M[S', e] (the dangling else).

### Q7. Explain operator precedence parsing with an example. (8 marks)

**Skeleton.** Operator grammar → three relations → precedence table → algorithm → trace → advantages and limits.

**Operator grammar.** No production body is ε and no body has two adjacent nonterminals. Such grammars describe expressions and can be parsed using precedence relations between terminals only (§4.7).

**Relations** between terminals a and b: a ⋖ b (a yields precedence to b: b's handle starts later), a ≐ b (same precedence: part of the same handle), a ⋗ b (a takes precedence: the handle ends at a). `$` ⋖ everything and everything ⋗ `$`. (§4.7 computes the same relations from the grammar with LEADING and TRAILING, and gives the pop rule and precedence functions.)

**Table** for id, +, * (with * higher than +, both left associative):

| | id | + | * | $ |
|---|---|---|---|---|
| id | | ⋗ | ⋗ | ⋗ |
| + | ⋖ | ⋗ | ⋖ | ⋗ |
| * | ⋖ | ⋗ | ⋗ | ⋗ |
| $ | ⋖ | ⋖ | ⋖ | |

**Algorithm.** Let a be the topmost terminal on the stack and b the next input. If a and b are both `$`, accept. If a ⋖ b or a ≐ b, shift b. If a ⋗ b, reduce: pop terminals until the terminal on top is ⋖ the one most recently popped. Otherwise, error.

**Trace** for `id + id * id` (stack shows terminals only):

| Stack | Input | Relation | Action |
|---|---|---|---|
| $ | id + id * id $ | $ ⋖ id | shift |
| $ id | + id * id $ | id ⋗ + | reduce id |
| $ | + id * id $ | $ ⋖ + | shift |
| $ + | id * id $ | + ⋖ id | shift |
| $ + id | * id $ | id ⋗ * | reduce id |
| $ + | * id $ | + ⋖ * | shift |
| $ + * | id $ | * ⋖ id | shift |
| $ + * id | $ | id ⋗ $ | reduce id |
| $ + * | $ | * ⋗ $ | reduce * |
| $ + | $ | + ⋗ $ | reduce + |
| $ | $ | | accept |

The `*` is reduced before the `+`: precedence comes out of the table.

**Advantages and limits.** Simple, small tables, easy to build by hand for expressions. But it handles only operator grammars, has trouble with an operator such as unary minus that has two precedences, and accepts some invalid strings, so real compilers use LR parsers and keep operator precedence only as a YACC-style tie-breaker.

### Where marks leak in parsing answers

The two big leaks are the order of work and unlabelled tables. A table with no FIRST/FOLLOW working above it gets the table's marks only if every cell is right; with the working shown, a single wrong cell costs one mark. And an item set with no name ("I7 = GOTO(I2, *)") cannot be checked by the examiner, who then marks the whole collection as unverifiable. Label every state with where it came from.

**Check yourself**

<!-- q: idea=sem-parsing type=decide -->
1. A paper asks "Construct the LALR table" but gives only 10 minutes for it. Which route is faster and still correct?

<details>
<summary>Answer</summary>

For a small grammar, build the LR(1) states and merge by core: it is mechanical and the examiner can follow it. (Computing LALR lookaheads by propagation directly from the LR(0) kernels is faster for big grammars, but rarely expected and easy to get wrong under time pressure.) State the merge explicitly: "I3 and I6 have the same core; merged into I36 with lookaheads c/d/$".

</details>

<!-- q: idea=sem-parsing type=apply -->
2. In Q3's answer, a student wrote r2 in ACTION[2, *]. Which table rule did they apply wrongly, and what does the correct entry say?

<details>
<summary>Answer</summary>

They placed the reduce `E → T` on every terminal, which is the LR(0) rule. The SLR rule puts it only under FOLLOW(E) = {+, ), $}. `*` is not in FOLLOW(E), and I2 has `T → T·* F`, so ACTION[2, *] = **s7**. With r2 there, `id * id` would be parsed as if `*` could follow a whole expression, and the parser would report an error at `*`.

</details>

<!-- q: idea=sem-parsing type=apply -->
3. Using Q7's table, which relation decides that `id * id + id` reduces the `*` before shifting the `+`?

<details>
<summary>Answer</summary>

With `$ * ` on the stack after the second id is reduced, the top terminal is `*` and the next input is `+`: **`*` ⋗ `+`**, so the parser reduces the `*` first. In `id + id * id` it was the other way round: `+` ⋖ `*`, so `*` was shifted on top of the `+`.

</details>

## 13.4 Model answers: translation and intermediate code

<!-- teaches: sem-middle = translation model answer -->
The middle of the compiler gives the most predictable questions in the paper: define an SDD and draw an annotated tree; write quadruples, triples and indirect triples; explain backpatching; translate an `if` or a `while` into three-address code. Each **translation model answer** below has a fixed worked example, and the scheme gives most of its marks for that example, worked visibly: every attribute value on the tree, every temporary in the table, every list after every reduction. A correct final table with no steps typically earns about half. The skeleton keeps you from skipping the steps when the clock is running.

### Q1. What is a syntax-directed definition? Distinguish synthesized and inherited attributes. Draw the annotated parse tree for `3 * 5 + 4 n`. (10 marks)

**Skeleton.** SDD definition → the desk-calculator SDD → synthesized versus inherited (table) → annotated tree → evaluation order → S-attributed and L-attributed.

**Definition** (§5.1). A syntax-directed definition (SDD) is a context-free grammar together with attributes and rules. Each grammar symbol has a set of attributes, and each production has a set of semantic rules for computing the values of the attributes of the symbols in that production.

**The desk calculator SDD.**

| Production | Semantic rule |
|---|---|
| L → E n | print(E.val) |
| E → E₁ + T | E.val = E₁.val + T.val |
| E → T | E.val = T.val |
| T → T₁ * F | T.val = T₁.val × F.val |
| T → F | T.val = F.val |
| F → ( E ) | F.val = E.val |
| F → digit | F.val = digit.lexval |

**Synthesized versus inherited.**

| | Synthesized | Inherited |
|---|---|---|
| Defined at a node N by a rule of | the production at N (N is the head) | the production at N's parent (N is in the body) |
| Computed from | N's children and N itself | N's parent, N's siblings and N itself |
| Information flows | up the tree | down and sideways |
| Example | E.val above | L.inh in `D → T L { L.inh = T.type }` |

Terminals have synthesized attributes only (their values come from the lexer, such as digit.lexval).

**Annotated parse tree** (§5.2): a parse tree with the value of each attribute at each node.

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

**Evaluation order.** Draw the dependency graph (an edge from each attribute to every attribute computed from it); any topological order is a valid evaluation order. A cycle means the SDD cannot be evaluated.

**S- and L-attributed** (§5.3). An SDD is **S-attributed** if every attribute is synthesized; it can be evaluated during a bottom-up parse, at each reduction. It is **L-attributed** if every inherited attribute of a body symbol Xᵢ depends only on inherited attributes of the head and on attributes of X₁ ... Xᵢ₋₁ (symbols to its left), plus Xᵢ's own attributes, without cycles. Every S-attributed SDD is L-attributed. Example of an L-attributed SDD, for declarations:

| Production | Semantic rules |
|---|---|
| D → T L | L.inh = T.type |
| T → int | T.type = integer |
| T → float | T.type = float |
| L → L₁ , id | L₁.inh = L.inh; addType(id.entry, L.inh) |
| L → id | addType(id.entry, L.inh) |

For `float a, b` the type flows from T across to L and down the chain of L's, entering float for both a and b.

### Q2. Write the quadruples, triples and indirect triples for `a = b * -c + b * -c`. Compare them. (8 marks)

**Skeleton.** Three-address code → quadruple table → triple table → indirect triple table → comparison table.

**Three-address code** (writing `minus` for unary minus):

```text
t1 = minus c
t2 = b * t1
t3 = minus c
t4 = b * t3
t5 = t2 + t4
a = t5
```

**Quadruples** (op, arg1, arg2, result):

| | op | arg1 | arg2 | result |
|---|---|---|---|---|
| 0 | minus | c | | t1 |
| 1 | * | b | t1 | t2 |
| 2 | minus | c | | t3 |
| 3 | * | b | t3 | t4 |
| 4 | + | t2 | t4 | t5 |
| 5 | = | t5 | | a |

**Triples** (op, arg1, arg2; a result is referred to by its position):

| | op | arg1 | arg2 |
|---|---|---|---|
| 0 | minus | c | |
| 1 | * | b | (0) |
| 2 | minus | c | |
| 3 | * | b | (2) |
| 4 | + | (1) | (3) |
| 5 | = | a | (4) |

**Indirect triples**: the same triples, plus a list of pointers in execution order:

| Instruction | Points to |
|---|---|
| 35 | (0) |
| 36 | (1) |
| 37 | (2) |
| 38 | (3) |
| 39 | (4) |
| 40 | (5) |

**Comparison** (§6.3).

| | Space | Moving instructions (optimization) | Temporaries |
|---|---|---|---|
| Quadruples | most (four fields) | easy: results are named | entered in the symbol table |
| Triples | least | hard: moving one changes the numbers others refer to | none needed |
| Indirect triples | between | easy: reorder the pointer list only | none needed |

### Q3. Explain backpatching with an example. (10 marks)

**Skeleton.** The problem → the three functions and the two lists → the marker M → translation scheme → worked example with lists after each step → final code.

**The problem** (§6.6). In one-pass code generation for boolean expressions and jumps, a jump is emitted before its target is known. Backpatching emits the jump with its target blank, keeps the jump's number on a list, and fills in the target for the whole list when it becomes known.

**Lists and functions.** Each boolean expression B has two synthesized attributes: **B.truelist**, the jumps to be filled with the address where control goes if B is true; **B.falselist**, likewise for false. `makelist(i)` creates a list containing only instruction i; `merge(p₁, p₂)` concatenates two lists; `backpatch(p, i)` inserts i as the target of every instruction on list p. The marker `M → ε { M.instr = nextinstr }` records the number of the next instruction.

**Translation scheme.**

```text
B → B₁ || M B₂   { backpatch(B₁.falselist, M.instr);
                   B.truelist  = merge(B₁.truelist, B₂.truelist);
                   B.falselist = B₂.falselist; }
B → B₁ && M B₂   { backpatch(B₁.truelist, M.instr);
                   B.truelist  = B₂.truelist;
                   B.falselist = merge(B₁.falselist, B₂.falselist); }
B → ! B₁         { B.truelist = B₁.falselist; B.falselist = B₁.truelist; }
B → ( B₁ )       { B.truelist = B₁.truelist; B.falselist = B₁.falselist; }
B → E₁ relop E₂  { B.truelist  = makelist(nextinstr);
                   B.falselist = makelist(nextinstr + 1);
                   emit('if' E₁.addr relop.op E₂.addr 'goto _');
                   emit('goto _'); }
B → true         { B.truelist = makelist(nextinstr); emit('goto _'); }
B → false        { B.falselist = makelist(nextinstr); emit('goto _'); }
```

**Worked example**: `x < 100 || x > 200 && x != y`, instructions numbered from 100.

1. `x < 100` emits 100 and 101: truelist {100}, falselist {101}.
2. M records 102. `x > 200` emits 102, 103: truelist {102}, falselist {103}.
3. M records 104. `x != y` emits 104, 105: truelist {104}, falselist {105}.
4. `&&` reduces (it binds tighter): backpatch({102}, 104). Result truelist {104}, falselist {103, 105}.
5. `||` reduces: backpatch({101}, 102). Result truelist {100, 104}, falselist {103, 105}.

```text
100: if x < 100 goto _
101: goto 102
102: if x > 200 goto 104
103: goto _
104: if x != y goto _
105: goto _
```

Draw the annotated parse tree with the truelist and falselist at every B node (Dragon Book Fig. 6.44). The four remaining blanks are filled by the enclosing statement, once the addresses of its `then` part and its end are known.

**Conclusion.** Backpatching lets jumping code be generated in a single pass, with no labels and no second pass to resolve them.

### Q4. Explain the different forms of intermediate code. Give the syntax tree, DAG, postfix form and three-address code for `a + a * (b - c) + (b - c) * d`. (8–10 marks)

**Skeleton.** Why an intermediate form → graphical forms (syntax tree, DAG) → linear forms (postfix, three-address code and its three layouts, SSA) → the example in each form.

**Why.** An intermediate representation separates the front end from the back end: m languages and n machines need m front ends and n back ends instead of m × n compilers, and machine-independent optimization works on it.

**The forms.**

1. *Syntax tree* (§6.1): interior nodes are operators, leaves are operands.
2. *DAG*: a syntax tree in which a common subexpression is built once and shared.
3. *Postfix notation*: operators after their operands; evaluated with a stack.
4. *Three-address code* (§6.2): instructions with at most one operator on the right, `x = y op z`, plus copies, jumps, calls and indexed assignments; stored as quadruples, triples or indirect triples (§6.3).
5. *Static single assignment* (§6.4): three-address code in which every name is assigned exactly once, with φ-functions where paths join.

**The example.**

```text
Syntax tree (13 nodes)               DAG (9 nodes), one row per node

              +                      n1: leaf a      n6: + (n1, n5)
           /     \                   n2: leaf b      n7: leaf d
          +        *                 n3: leaf c      n8: * (n4, n7)
         / \      / \                n4: - (n2, n3)  n9: + (n6, n8)
        a   *    -   d               n5: * (n1, n4)
           / \  / \
          a   - b  c                 n1 (a) has two parents, n5 and n6;
             / \                     n4 (b - c) has two parents, n5 and n8.
            b   c
```

*Figure 13.4a: the syntax tree repeats `b - c` and the leaf a; the DAG builds each once and shares it. In the exam, draw the DAG as a picture with the shared nodes drawn once.*

- Postfix: `a a b c - * + b c - d * +`
- Three-address code from the DAG:

```text
t1 = b - c
t2 = a * t1
t3 = a + t2
t4 = t1 * d
t5 = t3 + t4
```

From the syntax tree (no sharing) the code would compute `b - c` twice: six instructions instead of five.

### Q5. What is type checking? Explain type expressions and type equivalence. (6–8 marks)

**Skeleton.** Definition, static versus dynamic → type expressions with constructors → equivalence (structural, name) with an example → a type-checking rule with coercion.

**Type checking** (§5.5) verifies that the type of each construct matches what its context expects: operands of `+` are numbers, the number and types of arguments match the parameters, a function is called and not an integer. *Static* checking is done by the compiler; *dynamic* checking is done at run time (array bounds in Java). A language is *strongly typed* if a compiler can guarantee that accepted programs run without type errors.

**Type expressions.** A basic type (`boolean`, `char`, `integer`, `float`, `void`) or a type name is a type expression; so is any constructor applied to type expressions: **array**(number, T), **record** with fields, **pointer**(T), **function** S → T, and the product S × T for argument lists. Examples: `int a[2][3]` is array(2, array(3, integer)); `int *f(char, char)` is char × char → pointer(integer).

**Equivalence.** Two type expressions are *structurally* equivalent if they are the same basic type or the same constructor applied to structurally equivalent types. Under *name* equivalence, a type name stands only for itself. Example, in Pascal-like notation:

```text
type link = ↑cell;
var next, last : link;
    p : ↑cell;
```

Structurally, next, last and p all have type pointer(cell). By name, next and last have type `link`, but p has type pointer(cell): next and p are not equivalent.

**A checking rule with coercion.**

```text
E → E₁ + E₂  { if E₁.type = integer and E₂.type = integer then E.type = integer
               else if E₁.type = float and E₂.type = integer then
                    { E₂ converted with inttofloat; E.type = float }
               else if E₁.type = integer and E₂.type = float then
                    { E₁ converted with inttofloat; E.type = float }
               else if both are float then E.type = float
               else E.type = type_error }
```

This is the rule that inserted `inttofloat(60)` in the running example (§1.1).

### Q6. Generate three-address code for `if` and `while` statements, with the translation scheme. Translate `while (a < b) { if (c < d) x = y + z; else x = y - z; a = a + 1; }`. (10 marks)

**Skeleton.** The code layout of each statement (diagram) → the semantic rules with `newlabel` → the worked translation.

**Layouts.** For `if (B) S₁ else S₂`: B's code jumps to B.true or B.false; S₁ follows label B.true and ends with `goto S.next`; S₂ follows label B.false. For `while (B) S₁`: a label `begin` before B's code; B.true leads into S₁; S₁ ends with `goto begin`; B.false is S.next.

**Rules** (Dragon Book 6.6.3).

```text
S → if ( B ) S₁ else S₂   B.true = newlabel(); B.false = newlabel();
                          S₁.next = S₂.next = S.next;
                          S.code = B.code || label(B.true) || S₁.code
                                   || gen('goto' S.next)
                                   || label(B.false) || S₂.code
S → while ( B ) S₁        begin = newlabel(); B.true = newlabel();
                          B.false = S.next; S₁.next = begin;
                          S.code = label(begin) || B.code || label(B.true)
                                   || S₁.code || gen('goto' begin)
```

**Worked translation.**

```text
L1: if a < b goto L2
    goto L5
L2: if c < d goto L3
    goto L4
L3: t1 = y + z
    x = t1
    goto L6
L4: t2 = y - z
    x = t2
L6: t3 = a + 1
    a = t3
    goto L1
L5:
```

L1 is `begin`; L5 is the statement after the loop (S.next); L6 is the `next` of the `if`, where the two branches meet before `a = a + 1`.

### Q7. How are array references translated into three-address code? Translate `x = c + a[i][j]` for `int a[2][3]`, 4-byte integers. (6 marks)

**Skeleton.** Address formula → widths from the type → the semantic idea → the worked translation.

**Formula** (§6.5). For a row-major array with lower bounds 0, the address of `a[i₁][i₂]` is base + i₁ × w₁ + i₂ × w₂, where w₁ is the width of a row and w₂ the width of an element. With lower bounds lᵢ, use (iᵢ − lᵢ) instead.

**Widths.** a has type array(2, array(3, integer)): an element is 4 bytes, a row is 3 × 4 = 12 bytes, the whole array 24.

**Translation.** The translation scheme accumulates the offset in a temporary, one dimension at a time, and finishes with an indexed copy:

```text
t1 = i * 12
t2 = j * 4
t3 = t1 + t2
t4 = a[t3]
t5 = c + t4
x = t5
```

`a[t3]` means "the contents of the location t3 bytes past the start of a".

### Where marks leak in translation answers

In Q1, students draw the parse tree but leave out the `n` node or the `digit.lexval` leaves: the scheme marks the tree as incomplete. In Q2, triples written with `t1`, `t2` in them are marked wrong, because the whole point of triples is that results have no names. In Q3, the final code without the lists after each reduction gets half: the examiner wants to see *when* each blank was filled.

**Check yourself**

<!-- q: idea=sem-middle type=apply -->
1. In Q3's worked example, what are the truelist and falselist at the node for `x > 200 && x != y`?

<details>
<summary>Answer</summary>

truelist = **{104}**, falselist = **{103, 105}** (§6.6).

</details>

<!-- q: idea=sem-middle type=apply -->
2. Write Q2's three tables for `x = (a + b) * (a + b)` with the common subexpression shared. How many rows does each have?

<details>
<summary>Answer</summary>

Three-address code with sharing: `t1 = a + b; t2 = t1 * t1; x = t2`. Quadruples: (+, a, b, t1), (*, t1, t1, t2), (=, t2, , x): **3 rows**. Triples: (0) + a b; (1) * (0) (0); (2) = x (1): **3 rows**. Indirect triples: the same 3 triples and a pointer list of 3 entries.

</details>

<!-- q: idea=sem-middle type=apply -->
3. Using Q6's rules, translate `if (a < b) x = y + z; else x = y - z;` alone.

<details>
<summary>Answer</summary>

```text
    if a < b goto L1
    goto L2
L1: t1 = y + z
    x = t1
    goto L3
L2: t2 = y - z
    x = t2
L3:
```

L1 is B.true, L2 is B.false, L3 is S.next. The `goto L3` after the then-part is the line students forget; without it, control falls into the else-part.

</details>

## 13.5 Model answers: run time, code generation and optimization

<!-- teaches: sem-backend = back-end model answer -->
The back half of the paper is where semester syllabi go beyond GATE: code generator design, register allocation, peephole and loop optimization, loop detection. These questions look like essays, and that is the trap: a **back-end model answer** written as an essay scores badly, because the scheme wants a list of named points, each with a small example. "Code motion moves invariant code out of loops" is one point stated; the same sentence followed by a three-line before-and-after is one point *shown*, and only that earns the full mark. So every answer below pairs each point with its smallest convincing example.

### Q1. Explain the storage organization of a program and the storage-allocation strategies. (10 marks)

**Skeleton.** Memory layout diagram → static allocation (how, limits) → stack allocation (activation record, calling sequence, activation tree) → heap allocation (why, how, garbage collection) → comparison table.

**Storage organization** (§7.1).

```text
low   ┌──────────────┐
      │    Code      │  target instructions; size fixed at compile time
      ├──────────────┤
      │   Static     │  globals, static locals, constants
      ├──────────────┤
      │    Heap  ↓   │  data allocated and freed under program control
      │  free memory │
      │    Stack ↑   │  activation records of active calls
high  └──────────────┘
```

*Figure 13.5a: run-time memory. Heap and stack grow towards each other.*

**1. Static allocation.** Every name is bound to a fixed address at compile time, for the whole run. Used for globals and `static` variables, and for all data in early Fortran. Fast, and values persist between calls; but recursion is impossible (one copy of each local), data structures cannot be created at run time, and sizes must be known at compile time.

**2. Stack allocation** (§7.2). Each call pushes an **activation record**; return pops it. Fields:

| Field | Purpose |
|---|---|
| Actual parameters | values (or addresses) passed by the caller |
| Returned value | space for the result |
| Control link | points to the caller's activation record |
| Access link | points to the record of the enclosing scope (for non-local names) |
| Saved machine status | return address and saved registers |
| Local data | the callee's local variables |
| Temporaries | intermediate values of expressions |

The **calling sequence** is split between caller (evaluates arguments, stores return address and old frame pointer, jumps) and callee (saves registers, initialises locals); the **return sequence** reverses it. The calls of one run form an **activation tree**; for `fib(3)`, the root fib(3) has children fib(2) and fib(1), and fib(2) has children fib(1) and fib(0): 5 activations. The stack at any moment holds the path from the root to the running call: while fib(0) runs, main, fib(3), fib(2), fib(0).

**3. Heap allocation** (§7.6). For data that must outlive the call that created it (list nodes, objects, closures). A memory manager keeps free *holes* and allocates by first fit, best fit or next fit; freeing coalesces adjacent holes to limit fragmentation. Garbage collection frees unreachable objects automatically: reference counting (cannot free cycles), mark-and-sweep (pauses the program), copying collection (no fragmentation, half the heap unused).

**Comparison.**

| | Static | Stack | Heap |
|---|---|---|---|
| Bound at | compile time | call | explicit request |
| Lifetime | whole run | one activation | until freed or collected |
| Recursion | no | yes | yes |
| Cost | none at run time | push/pop per call | allocation and freeing, fragmentation |

### Q2. Explain the parameter-passing methods with an example. (8 marks)

**Skeleton.** Actual and formal → four methods, each with its implementation → one program under all four → aliasing.

The **actual parameter** is written in the call; the **formal parameter** is the name in the procedure (§7.5).

1. **Call by value**: the actual is evaluated and its value copied into the formal, a local of the callee. Changes stay local. (C, Java.)
2. **Call by reference**: the address of the actual is passed; every use of the formal is an indirect access to the caller's variable. (C++ `&`, Fortran.)
3. **Call by value-result** (copy-restore): the value is copied in; at return the formal's final value is copied out to the actual's address. (Ada `in out`.)
4. **Call by name**: the actual is substituted textually for the formal and re-evaluated at each use, in the caller's environment; implemented by a parameterless procedure, the *thunk*. (Algol 60.)

**Example.**

```c
int i = 1;  int a[3] = {0, 10, 20};
void p(int x) { i = i + 1; x = x + 5; }
main: p(a[i]);  print i, a[1], a[2];
```

| Method | What happens | i | a[1] | a[2] |
|---|---|---|---|---|
| Value | x = 10; i = 2; x = 15 (local only) | 2 | 10 | 20 |
| Reference | x is a[1]; i = 2; a[1] = 15 | 2 | 15 | 20 |
| Value-result | x = 10; i = 2; x = 15; copied out to a[1] | 2 | 15 | 20 |
| Name | x means `a[i]`; i = 2; a[2] = a[2] + 5 | 2 | 10 | 25 |

**Aliasing** separates reference from value-result: with `void f(int x, int y) { x = x + 1; y = y + 10; }` and `f(a, a)` for a = 1, reference gives a = 12 (one location changed twice); value-result gives 11 (copies 2 and 11 written back in turn, the last wins). And call by name breaks `swap(i, a[i])`, because the first assignment changes i and so changes which element `a[i]` means.

### Q3. What is a basic block? Give the algorithm for partitioning three-address code into basic blocks and constructing the flow graph, with an example. (10 marks)

**Skeleton.** Definition → leader algorithm (numbered) → flow-graph edges → worked example → loops in the graph.

**Definition** (§8.1). A basic block is a maximal sequence of consecutive three-address instructions such that control enters only at the first instruction and leaves only at the last, with no halt or branch inside except possibly at the end.

**Algorithm.**

1. Find the **leaders**: (a) the first instruction; (b) every target of a conditional or unconditional jump; (c) every instruction that immediately follows a jump.
2. Each leader's basic block consists of the leader and all instructions up to, not including, the next leader (or the end of the program).

**Flow graph.** The blocks are the nodes. There is an edge B → C if C's first instruction is the target of a jump at the end of B, or if C immediately follows B and B does not end in an unconditional jump. Add ENTRY → first block and an edge to EXIT from every block that can end the program.

**Example** (Dragon Book Fig. 8.7, the code that zeroes a 10 × 10 matrix and sets its diagonal to 1):

```text
 1) i = 1                    10) i = i + 1
 2) j = 1                    11) if i <= 10 goto (2)
 3) t1 = 10 * i              12) i = 1
 4) t2 = t1 + j              13) t5 = i - 1
 5) t3 = 8 * t2              14) t6 = 88 * t5
 6) t4 = t3 - 88             15) a[t6] = 1.0
 7) a[t4] = 0.0              16) i = i + 1
 8) j = j + 1                17) if i <= 10 goto (13)
 9) if j <= 10 goto (3)
```

Leaders: 1 (rule a); 3, 2, 13 (targets, rule b); 10, 12 (after jumps, rule c).

| Block | Instructions | Successors |
|---|---|---|
| B1 | 1 | B2 |
| B2 | 2 | B3 |
| B3 | 3–9 | B3, B4 |
| B4 | 10–11 | B2, B5 |
| B5 | 12 | B6 |
| B6 | 13–17 | B6, EXIT |

Draw the graph: ENTRY → B1 → B2 → B3 (self-loop) → B4 → back to B2 and on to B5 → B6 (self-loop) → EXIT. **Conclusion**: the graph shows three loops, {B3}, {B2, B3, B4} and {B6}, which the optimizer finds formally with dominators (Q10).

### Q4. Explain the issues in the design of a code generator. (8 marks)

**Skeleton.** Role and main criterion → five issues, each with a one-line example → conclusion.

The code generator maps the intermediate representation and the symbol table to a target program. Its first requirement is **correctness**; then quality of code (speed, size); and it should be easy to implement, test and maintain. The issues (Dragon Book 8.1):

1. **Input to the code generator.** The IR (quadruples, triples, syntax trees, DAGs, bytecode, postfix) plus symbol-table information used to find the run-time address of each name. It is assumed that type checking is done, conversions are inserted and the input is free of errors.
2. **The target program.** The instruction set (RISC: many registers, three-address instructions, simple addressing; CISC: few registers, two-address instructions, many addressing modes; stack-based, as in the JVM) and the form of output: absolute machine code (load and run at once), relocatable code (separate compilation, needs a linker), or assembly language (easier to generate, needs an assembler).
3. **Instruction selection.** Mapping each IR statement to machine instructions. Naive templates give poor code: `a = b + c; d = a + e` becomes `LD R0, b / ADD R0, R0, c / ST a, R0 / LD R0, a / ADD R0, R0, e / ST d, R0`, where the fourth instruction is redundant. Machine idioms matter: `a = a + 1` is one `INC a` where available, instead of load, add, store.
4. **Register allocation and assignment.** Allocation decides *which* values live in registers at each point; assignment picks *which register*. Finding an optimal assignment is NP-complete, and machine conventions (such as even-odd register pairs for multiplication) complicate it (§8.5).
5. **Evaluation order.** The order of computations changes how many registers are needed (§8.4, Sethi-Ullman numbering); choosing the best order is NP-complete in general, so simple generators keep the order produced by the front end.

Many syllabi also list **memory management**, mapping names to run-time addresses (static, stack offsets) using the symbol table, which is part of issue 1 here. **Conclusion**: a simple generator (Q6) makes reasonable choices for 3 to 5 block by block; peephole optimization (Q8) cleans up after it.

### Q5. Explain the DAG representation of a basic block and its applications. (8 marks)

**Skeleton.** What the DAG holds → construction steps → worked example → rebuilding code → applications → arrays and pointers.

**The DAG** (§8.2) of a basic block has a leaf for the initial value of each variable used in the block (b₀, c₀), an interior node for each distinct computation, labelled by its operator, and attached to each node the list of variables whose current value it is.

**Construction**, for each instruction `x = y op z` in order:

1. Find the nodes currently holding y and z; create leaves if they do not exist.
2. Look for an existing node labelled op with exactly these children; if there is one, use it (a common subexpression); otherwise create it.
3. Remove x from the node it was attached to, and attach x to this node.

**Example** (Dragon Book Example 8.10):

```text
a = b + c
b = a - d
c = b + c
d = a - d
```

n1 = + (b₀, c₀) holding a; n2 = − (n1, d₀) holding b; n3 = + (n2, c₀) holding c (b has changed, so this is *not* n1); the fourth line finds − (n1, d₀) = n2 already exists: d is attached to n2, which now holds b and d. Three interior nodes for four instructions. If b is dead at the end of the block, the code rebuilt from the DAG is `a = b + c; d = a - d; c = d + c`.

**Applications.** (1) Eliminating local common subexpressions; (2) eliminating dead code: delete a root with no live variable attached, and repeat; (3) applying algebraic identities (`x + 0`, `x * 1`, constant folding) while building nodes; (4) finding which names are used in the block and which computed values may be used outside it; (5) reordering instructions for better code.

**Arrays and pointers.** In `x = a[i]; a[j] = y; z = a[i]`, the two `a[i]` must not be merged, because i may equal j: an assignment to an array element *kills* every node that reads that array, and an assignment through a pointer kills every node.

### Q6. Explain a simple code-generation algorithm. Illustrate register and address descriptors. (10 marks)

**Skeleton.** Next-use information → the two descriptors → getReg → the algorithm for `x = y op z` and for copies → end of block → worked example.

**Next-use** (§8.3). Scan the block backwards; at each `x = y op z`, attach the current liveness and next-use of x, y and z to the instruction, then mark x dead and y, z live with next use here.

**Descriptors.** A *register descriptor* records, for each register, which variables' current values it holds. An *address descriptor* records, for each variable, where its current value can be found: a register, its memory location, or both.

**getReg(I)** chooses registers for an instruction: for an operand, a register already holding it; otherwise an empty register; otherwise one whose variables are all safely in memory or dead; as a last resort it spills (stores a value to free a register).

**Algorithm** for `x = y op z`: (1) getReg gives Ry, Rz, Rx; (2) if y is not in Ry, emit `LD Ry, y` (likewise z); (3) emit `OP Rx, Ry, Rz`; (4) update: Rx holds only x; x's only location is Rx; remove Rx from other variables' descriptors. For a copy `x = y`: load y if needed, then simply add x to that register's descriptor. At the end of the block, `ST x, R` for every live variable whose value is only in a register.

**Example** (Dragon Book Example 8.16; t, u, v temporaries, a, b, c, d live on exit):

| Instruction | Code generated | R1 | R2 | R3 |
|---|---|---|---|---|
| t = a - b | LD R1, a / LD R2, b / SUB R2, R1, R2 | a | t | |
| u = a - c | LD R3, c / SUB R1, R1, R3 | u | t | c |
| v = t + u | ADD R3, R2, R1 | u | t | v |
| a = d | LD R2, d | u | a, d | v |
| d = v + u | ADD R1, R3, R1 | d | a | v |
| end | ST a, R2 / ST d, R1 | | | |

10 instructions. Point out two decisions: overwriting R1 (holding a) in `u = a - c` is safe because a is also in memory; `a = d` costs only one load because a and d share R2.

### Q7. Explain register allocation by graph coloring. (8 marks)

**Skeleton.** The problem → interference graph → coloring steps → spilling → example.

**Steps** (§8.5).

1. Generate code as if there were unlimited symbolic registers, one per variable or temporary.
2. Compute liveness, and build the **interference graph**: a node per symbolic register, an edge between two that are live at the same point.
3. Color the graph with k colors, k = number of machine registers, adjacent nodes getting different colors. Heuristic: a node with fewer than k neighbours can always be colored, so remove it, color the rest recursively, put it back with a free color.
4. If every remaining node has k or more neighbours, choose one to **spill** (keep in memory, load before each use, store after each definition), and repeat.

**Example.** Liveness after each line of `a = 1; b = 10; c = 20; d = a + b; e = c + d; f = c + e; b = c + e; e = b + f; d = 5 + e; return d + f` gives the live sets {a}, {a, b}, {a, b, c}, {c, d}, {c, e}, {c, e, f}, {b, f}, {e, f}, {d, f}, {}. Interference edges: a–b, a–c, b–c, c–d, c–e, c–f, e–f, b–f, d–f. At most 3 values are live together, so 3 registers are needed, and a 3-coloring exists: c → R1; f, a → R2; b, d, e → R3.

### Q8. Explain peephole optimization with examples. (6 marks)

**Skeleton.** Definition and characteristics → six transformations, each with before/after.

**Definition** (§8.6). A simple technique applied to the target code (or IR): examine a short sliding window of instructions, the peephole, and replace any sequence in it by a shorter or faster one. Repeated passes help, since each improvement can expose another.

1. **Redundant loads and stores**: `ST a, R0` followed by `LD R0, a` (no label on the load): delete the load.
2. **Unreachable code**: an unlabelled instruction right after an unconditional jump can never run: delete it. `if debug == 1 goto L1` with `debug` known to be 0 becomes a jump that is never taken, and the code it guarded disappears.
3. **Flow-of-control**: `goto L1 ... L1: goto L2` becomes `goto L2 ... L1: goto L2`; if nothing else jumps to L1, its line may then go too.
4. **Algebraic simplification**: delete `x = x + 0` and `x = x * 1`.
5. **Reduction in strength**: `x * 2` becomes `x + x` or a shift; `x²` becomes `x * x`.
6. **Machine idioms**: `x = x + 1` becomes `INC x`; auto-increment addressing for `p++`.

### Q9. Explain the principal sources of optimization. (10 marks)

**Skeleton.** Why redundancy exists → function-preserving transformations (four, each with an example) → loop transformations (three) → one loop optimized step by step.

**Why redundancy exists** (Dragon Book 9.1). Much of it is created by the compiler itself: array indexing and field access expand into repeated address arithmetic that the programmer could not have written better at source level.

**Function-preserving (semantics-preserving) transformations** (§9.1).

| Transformation | Before | After |
|---|---|---|
| Common subexpression elimination | `t1 = 4 * i; ... t2 = 4 * i` (i unchanged) | `t2 = t1` |
| Copy propagation | `x = t1; y = x + 1` | `y = t1 + 1` |
| Dead code elimination | `x = t1` with x never used again | deleted |
| Constant folding | `x = 2 * 3.14` | `x = 6.28` |

**Loop transformations** (§9.2).

| Transformation | Before | After |
|---|---|---|
| Code motion | `while (i <= limit - 2)` | `t = limit - 2; while (i <= t)` |
| Strength reduction on an induction variable | `t2 = 4 * i` each iteration, i += 1 | `t2 = t2 + 4` |
| Induction-variable elimination | test `i >= n` with i used only to compute t2 | test `t2 >= t6`, with `t6 = 4 * n` before the loop |

**Worked loop.** `for (i = 0; i < n; i++) x[i] = y[i] + k * 2;` with 4-byte elements, i not used after the loop:

```text
Before                          After
    i = 0                           t1 = k * 2
L1: if i >= n goto L2               t2 = 0
    t1 = k * 2                      t6 = 4 * n
    t2 = 4 * i                  L1: if t2 >= t6 goto L2
    t3 = y[t2]                      t3 = y[t2]
    t4 = t3 + t1                    t4 = t3 + t1
    t5 = 4 * i                      x[t2] = t4
    x[t5] = t4                      t2 = t2 + 4
    i = i + 1                       goto L1
    goto L1                     L2:
L2:
```

Steps: (1) CSE: `t5 = 4 * i` is t2; copy propagation turns `x[t5]` into `x[t2]`, and t5 is dead. (2) Code motion: `t1 = k * 2` is invariant (k is not changed in the loop): move it to the preheader. (3) Strength reduction: t2 grows by 4 whenever i grows by 1: initialise t2 = 0 and add 4 each time. (4) Induction-variable elimination: replace `i >= n` by `t2 >= t6` with `t6 = 4 * n` computed once; i is now dead and goes. Each iteration now runs 6 instructions instead of 9, and none of them is a multiplication.

### Q10. How are loops detected in a flow graph? Explain dominators, back edges and natural loops. (8 marks)

**Skeleton.** Why find loops → dominator definition and algorithm → back edge → natural-loop algorithm → example.

**Dominators** (§9.7). Node d dominates n if every path from the entry to n passes through d. Every node dominates itself. They are computed iteratively: D(entry) = {entry}; for every other node, start with all nodes and repeat D(n) = {n} ∪ ⋂ D(p) over the predecessors p of n until nothing changes.

**Back edge.** An edge a → h is a back edge if h dominates a. h is the loop's **header**.

**Natural loop** of the back edge a → h: h plus every node that can reach a without passing through h. Algorithm: put h and a in the loop; push a on a stack; while the stack is not empty, pop m and add each predecessor of m not yet in the loop, pushing it.

**Example**: the flow graph of Q3.

| Block | Dominators |
|---|---|
| B1 | B1 |
| B2 | B1, B2 |
| B3 | B1, B2, B3 |
| B4 | B1–B4 |
| B5 | B1–B5 |
| B6 | B1–B6 |

Back edges: B3 → B3, B4 → B2 (B2 dominates B4), B6 → B6. Natural loops: {B3}; {B2, B3, B4} (from B4 walk back to B3, then stop at the header B2); {B6}. A loop's single entry, the header, is where the preheader for code motion goes.

### Q11. Explain data-flow analysis. Write the data-flow equations for reaching definitions and solve them for an example. (10 marks)

**Skeleton.** Purpose → framework (domain, direction, transfer, meet) → three problems table → gen and kill → equations → iterative algorithm → worked example with bit vectors.

**Purpose and framework** (§9.3). Data-flow analysis computes, for every point of a flow graph, a fact that holds over all paths. A problem is fixed by its domain, its direction (forward or backward), its transfer function per block, and its meet operator (union or intersection).

| Problem | Domain | Direction | Meet | Equation |
|---|---|---|---|---|
| Reaching definitions | definitions | forward | ∪ | OUT[B] = gen[B] ∪ (IN[B] − kill[B]) |
| Live variables | variables | backward | ∪ | IN[B] = use[B] ∪ (OUT[B] − def[B]) |
| Available expressions | expressions | forward | ∩ | OUT[B] = e_gen[B] ∪ (IN[B] − e_kill[B]) |

**Reaching definitions** (§9.4). gen[B]: the definitions in B that reach its end; kill[B]: all other definitions of the variables B defines. IN[B] = ∪ OUT[P] over predecessors P.

**Iterative algorithm.**

```text
OUT[ENTRY] = ∅;
for (each basic block B other than ENTRY) OUT[B] = ∅;
while (changes to any OUT occur)
    for (each basic block B other than ENTRY) {
        IN[B]  = ∪ over predecessors P of B of OUT[P];
        OUT[B] = gen[B] ∪ (IN[B] − kill[B]);
    }
```

**Example** (Dragon Book Example 9.12): B1 = {d1: i = m − 1, d2: j = n, d3: a = u1}, B2 = {d4: i = i + 1, d5: j = j − 1}, B3 = {d6: a = u2}, B4 = {d7: i = u3}; edges ENTRY → B1 → B2, B2 → B3, B2 → B4, B3 → B4, B4 → B2, B4 → EXIT.

| Block | gen | kill |
|---|---|---|
| B1 | {d1, d2, d3} = 1110000 | {d4, d5, d6, d7} = 0001111 |
| B2 | {d4, d5} = 0001100 | {d1, d2, d7} = 1100001 |
| B3 | {d6} = 0000010 | {d3} = 0010000 |
| B4 | {d7} = 0000001 | {d1, d4} = 1001000 |

| Block | OUT after pass 1 | IN (final) | OUT (final) |
|---|---|---|---|
| B1 | 1110000 | 0000000 | 1110000 |
| B2 | 0011100 | 1110111 | 0011110 |
| B3 | 0001110 | 0011110 | 0001110 |
| B4 | 0010111 | 0011110 | 0010111 |

Pass 2 changes OUT[B2] (d6 now arrives round the loop); pass 3 changes nothing. **Conclusion**: IN[B2] = 1110111 shows two definitions of i (d1 and d7) reaching `i = i + 1`, so i there is not a known constant; d4 does not reach it, because every way round the loop passes B4, which kills d4.

### Where marks leak in back-end answers

The single biggest leak is the bare list: "issues are input, target program, instruction selection, register allocation, evaluation order" earns perhaps 3 of 8. Each point needs one sentence of meaning and one small example. The second leak is the data-flow answer that gives the equations but no worked table: the scheme reserves about half the marks for the iteration, pass by pass.

**Check yourself**

<!-- q: idea=sem-backend type=decide -->
1. For Q4, which two issues does the rest of this book work out in detail, and where?

<details>
<summary>Answer</summary>

Register allocation (§8.3 descriptors and getReg, §8.5 graph coloring) and evaluation order (§8.4 Sethi-Ullman numbering). Pointing to them with one worked line each lifts a list answer into a full-marks one.

</details>

<!-- q: idea=sem-backend type=apply -->
2. In Q9's worked loop, suppose `i` is printed after the loop. Which of the four steps must you undo, and what does the optimized loop look like then?

<details>
<summary>Answer</summary>

Step 4, induction-variable elimination: i must survive. Keep `i = 0` before the loop, `if i >= n goto L2` as the test and `i = i + 1` in the body, together with `t2 = t2 + 4`. Steps 1 to 3 (CSE, code motion, strength reduction) are still valid, because none of them removed i.

</details>

<!-- q: idea=sem-backend type=apply -->
3. In Q10's example, add an edge B5 → B2. Is it a back edge? What is its natural loop?

<details>
<summary>Answer</summary>

B2 dominates B5 (every path to B5 passes B1, B2, B3, B4), so **yes**, it is a back edge with header B2. Its natural loop: B2, plus the nodes that reach B5 without passing B2: B5, B4, B3. Loop **{B2, B3, B4, B5}**. Since it shares the header B2 with the loop of B4 → B2, a compiler would normally merge the two into one loop.

</details>

## 13.6 Practice: a full mock semester paper

Three hours, 100 marks. Attempt any five full questions, choosing at least two from Part A. Write each answer in the shape of §13.1, then compare with the outlines.

**Revise this**

- The phase diagram with the running line (§13.2).
- Thompson → subset → minimize for `(a|b)*abb` (§13.2).
- LL(1) table and trace for the expression grammar (§13.3).
- SLR table and trace; CLR and LALR for S → CC (§13.3).
- Annotated parse tree; quadruples/triples; backpatching (§13.4).
- Activation records, parameter passing, basic blocks, data flow (§13.5).
- Symbol tables, code generator issues, loop detection, sources of optimization (§13.2, §13.5).

<!-- q: idea=sem-front type=build unseen="mock paper Q1" -->
**Q1 (Part A, 20 marks).** (a) Explain the phases of a compiler with the output of each for `sum = sum + i * 4`, all integers. (12) (b) Count the tokens in `printf("sum = %d\n", sum);` and explain your rule. (3) (c) Distinguish compiler, interpreter and cross compiler. (5)

<details>
<summary>Answer</summary>

(a) Tokens `<id,1> <=> <id,1> <+> <id,2> <*> <4>` (7 tokens, `sum` is entry 1 both times); tree with `*` under `+`; no conversion needed (all integers); TAC `t1 = id2 * 4; t2 = id1 + t1; id1 = t2`; optimized `t1 = id2 * 4; id1 = id1 + t1` (or `t1 = id2 << 2`, strength reduction); code `LD R1, id2 / MUL R1, R1, #4 / LD R2, id1 / ADD R2, R2, R1 / ST id1, R2`.

(b) `printf ( "sum = %d\n" , sum ) ;` = **7**: a string literal is one token whatever it contains.

(c) §1.2 table, plus cross compiler definition and T-diagram (§1.5).

</details>

<!-- q: idea=sem-parsing type=build unseen="mock paper Q2" -->
**Q2 (Part A, 20 marks).** For `S → A a | b A c | d c | b d a`, `A → d`: (a) compute FIRST and FOLLOW; is it LL(1)? (6) (b) Show that it is LALR(1) but not SLR(1). (14)

<details>
<summary>Answer</summary>

(a) FIRST(A) = {d}; FIRST(S) = {d, b}. FOLLOW(S) = {$}; FOLLOW(A) = {a, c}. Not LL(1): `S → A a` and `S → d c` both start with d; `b A c` and `b d a` both start with b.

(b) Two LR(0) states cause trouble. After `d` from I0: items `A → d·` and `S → d·c`. After `b d`: items `A → d·` and `S → b d·a`. SLR reduces A → d on FOLLOW(A) = {a, c}: in the first state that clashes with the shift on c, in the second with the shift on a. **Two shift/reduce conflicts: not SLR(1).**

In LR(1), the first state is `[A → d·, a]`, `[S → d·c, $]` (reduce only on a, shift on c) and the second is `[A → d·, c]`, `[S → b d·a, $]` (reduce only on c, shift on a): no conflict. The LR(1) automaton has 11 states, the same as LR(0), so no two LR(1) states share a core and LALR merges nothing: **LALR(1) = CLR(1) here, with no conflicts.**

</details>

<!-- q: idea=sem-middle type=build unseen="mock paper Q3" -->
**Q3 (Part B, 20 marks).** (a) Give quadruples, triples and indirect triples for `x = (a + b) * (c - d) + (a + b)`. (10) (b) Explain S-attributed and L-attributed definitions with an example each. (10)

<details>
<summary>Answer</summary>

(a) TAC (with sharing): `t1 = a + b; t2 = c - d; t3 = t1 * t2; t4 = t3 + t1; x = t4`. Quadruples: 5 rows with results t1 to t4 and x. Triples: (0) + a b; (1) − c d; (2) * (0) (1); (3) + (2) (0); (4) = x (3). Indirect: a pointer list 0 to 4.

(b) §5.3: desk calculator (S-attributed) and the declaration SDD with `L.inh` (L-attributed), with the rule for L-attribution and the inclusion S ⊂ L.

</details>

<!-- q: idea=sem-backend type=build unseen="mock paper Q4" -->
**Q4 (Part B, 20 marks).** (a) Partition into basic blocks and draw the flow graph (10):

```text
1) prod = 0
2) i = 1
3) t1 = 4 * i
4) t2 = a[t1]
5) t3 = 4 * i
6) t4 = b[t3]
7) t5 = t2 * t4
8) prod = prod + t5
9) i = i + 1
10) if i <= 20 goto (3)
```

(b) Apply common subexpression elimination and strength reduction to the loop. (10)

<details>
<summary>Answer</summary>

(a) Leaders: 1, 3 (target), and 11 if it existed. Blocks: **B1 = {1, 2}**, **B2 = {3–10}**. Edges: B1 → B2, B2 → B2 (back edge), B2 → exit.

(b) CSE: `t3 = 4 * i` is the same as t1 (i unchanged in between): replace with `t3 = t1`, then copy-propagate to `t4 = b[t1]` and delete t3. Strength reduction: t1 is an induction variable (4 per iteration): initialise `t1 = 4` in B1 (since i = 1), and in the loop replace `t1 = 4 * i` with `t1 = t1 + 4` placed after `i = i + 1`. Optionally eliminate i by testing `t1 <= 80`. Final loop:

```text
B1: prod = 0
    t1 = 4
B2: t2 = a[t1]
    t4 = b[t1]
    t5 = t2 * t4
    prod = prod + t5
    t1 = t1 + 4
    if t1 <= 80 goto B2
```

</details>

<!-- q: idea=sem-backend type=build unseen="mock paper Q5" -->
**Q5 (Part B, 20 marks).** (a) Explain call by value, reference, value-result and name, and give the output of `p(a[i])` from §7.5 under each. (10) (b) Explain the activation record and draw the stack while `fib(0)` runs inside `fib(3)`. (10)

<!-- checklist: id=mock-paper -->
- [ ] Each answer opens with a definition and has a diagram.
- [ ] Every algorithm is written as numbered steps.
- [ ] Every worked example shows intermediate sets or tables, not only the final answer.
- [ ] You finished five questions in three hours.
- [ ] You compared each with its outline and listed what you missed.

<details>
<summary>Answer</summary>

(a) The four definitions and the table of §7.5: value {i 2, a[1] 10, a[2] 20}; reference and value-result {2, 15, 20}; name {2, 10, 25}.

(b) The seven-field activation record (§7.2). Stack while fib(0) runs: main, fib(3), fib(2), fib(0) (bottom to top), each frame with its parameter n, control link to the frame below, return address; the path from the root of the activation tree to the fib(0) leaf.

</details>

<!-- q: idea=sem-backend type=apply unseen="GCC global CSE flag" look="the GCC manual, Options That Control Optimization" -->
**Q6 (after the paper, no marks).** §13.5 lists common subexpression elimination among the principal sources of optimization. Real compilers let you switch it on and off. In the GCC manual's chapter on optimization options, find the flag that performs *global* common subexpression elimination (across basic blocks), and the lowest `-O` level at which it is turned on. Then write one sentence you could add to a 10-mark answer on Q9 of §13.5 using what you found.

<details>
<summary>Answer</summary>

The flag is `-fgcse`, enabled at `-O2`, `-O3` and `-Os` (so not at `-O1`). A sentence for the answer: "Production compilers apply these transformations at higher optimization levels; for example GCC performs global common subexpression elimination (`-fgcse`) from `-O2` upwards." One concrete fact like this, correctly stated, shows the examiner you know the idea is real, not just a textbook list.
<!-- checked: how=run date=2026-11-29 ref="gcc 13.3.0 -Q --help=optimizers: -fgcse disabled at -O1, enabled at -O2, -O3, -Os" h=a0002291 -->

</details>
