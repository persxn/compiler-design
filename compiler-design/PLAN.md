# Compiler Design, Explained Like a Story
for: a CS undergraduate preparing for semester exams and GATE, who knows basic C and a little automata theory, and has never looked inside a compiler
run: none
kind: system

## Part I · See the whole machine

### 1 What a compiler does, phase by phase
1.1 One line's journey through a compiler | teaches: compiler, phase | fig
1.2 Compilers, interpreters and their helpers | short | teaches: interpreter, language-processing-system
1.3 Front end, back end and passes | short | teaches: front-end, pass
1.4 The symbol table and errors in every phase | short | teaches: symbol-table, error-phase
1.5 Bootstrapping and cross compilers | short | teaches: bootstrapping, cross-compiler
1.6 Practice: name the phase | practice | level: 2

## Part II · The front end

### 2 Lexical analysis: chopping text into tokens
2.1 Tokens, lexemes and patterns | short | teaches: token, lexeme, pattern | needs: phase
2.2 Counting tokens like a GATE examiner | short | teaches: token-counting
2.3 Regular expressions and regular definitions | short | teaches: regular-definition
2.4 From a regular expression to an NFA | short | teaches: thompson-construction
2.5 From an NFA to a DFA | short | teaches: epsilon-closure, subset-construction
2.6 Making the DFA as small as possible | short | teaches: dfa-minimization
2.7 Lex, input buffering and lexical errors | short | teaches: lex-tool, input-buffering, lexical-error
2.8 Practice: build a scanner by hand | practice | level: 3

### 3 Grammars and top-down parsing
3.1 Grammars, derivations and parse trees | short | teaches: cfg, derivation, parse-tree | needs: token
3.2 Ambiguity, and how to get rid of it | short | teaches: ambiguity, precedence-grammar
3.3 Left recursion and left factoring | short | teaches: left-recursion, left-factoring
3.4 FIRST and FOLLOW | short | teaches: first-set, follow-set
3.5 Building the LL(1) table | short | teaches: ll1-table, ll1-test
3.6 Recursive descent and the predictive parsing loop | short | teaches: recursive-descent, predictive-trace
3.7 Practice: an LL(1) parser on paper | practice | level: 3

### 4 Bottom-up parsing: the LR family
4.1 Shift, reduce and handles | short | teaches: shift-reduce, handle | needs: derivation, parse-tree
4.2 LR(0) items and the canonical automaton | short | teaches: lr0-item, closure-goto
4.3 LR(0) and SLR(1) tables | short | teaches: lr0-table, slr-table, sr-conflict | needs: follow-set
4.4 Canonical LR(1) | short | teaches: lr1-item, clr-table | needs: first-set
4.5 LALR(1): merging look-alike states | short | teaches: lalr, merge-conflict
4.6 The power ladder | short | teaches: parser-hierarchy
4.7 Operator precedence and YACC's tie-breaking | short | teaches: operator-precedence, yacc-resolution
4.8 Practice: the full LR workout | practice | level: 3

### 5 Syntax-directed translation
5.1 Attributes: a backpack for every grammar symbol | short | teaches: sdd, synthesized-attribute, inherited-attribute | needs: parse-tree
5.2 Annotated parse trees and dependency graphs | short | teaches: annotated-tree, dependency-graph
5.3 S-attributed and L-attributed definitions | short | teaches: s-attributed, l-attributed | needs: shift-reduce, recursive-descent
5.4 Translation schemes: actions inside productions | short | teaches: sdt-scheme, embedded-action
5.5 Type checking and type expressions | short | teaches: type-checking, type-expression
5.6 Practice: run the translator by hand | practice | level: 3

### 6 Intermediate code
6.1 Syntax trees and DAGs | short | teaches: syntax-tree, expression-dag | needs: synthesized-attribute
6.2 Three-address code | short | teaches: three-address-code
6.3 Quadruples, triples and indirect triples | short | teaches: quadruple, triple, indirect-triple
6.4 Static single assignment | short | teaches: ssa
6.5 Translating array references | short | teaches: array-addressing
6.6 Boolean expressions, jumps and backpatching | short | teaches: short-circuit, backpatching | needs: sdt-scheme
6.7 Practice: from source to three-address code | practice | level: 3

## Part III · The back end

### 7 Run-time environments
7.1 Where a running program keeps things | short | teaches: storage-layout, static-allocation
7.2 Activation records and the call stack | short | teaches: activation-record, activation-tree | fig | needs: symbol-table
7.3 Static scope and dynamic scope | short | teaches: static-scope, dynamic-scope
7.4 Reaching non-local names: access links and displays | short | teaches: access-link, display
7.5 Parameter passing | short | teaches: call-by-value, call-by-reference, call-by-value-result, call-by-name
7.6 The heap and garbage collection | short | teaches: heap-allocation, garbage-collection
7.7 Practice: trace the stack | practice | level: 3

### 8 Basic blocks and code generation
8.1 Basic blocks and flow graphs | short | teaches: leader, basic-block, flow-graph | fig | needs: three-address-code
8.2 Optimizing a block with a DAG | short | teaches: block-dag | needs: expression-dag
8.3 A simple code generator | short | teaches: next-use, register-descriptor | needs: three-address-code
8.4 How many registers? Sethi-Ullman numbering | short | teaches: sethi-ullman
8.5 Register allocation by graph coloring | short | teaches: interference-graph
8.6 Peephole optimization | short | teaches: peephole
8.7 Practice: from blocks to machine code | practice | level: 3

### 9 Code optimization and data-flow analysis
9.1 The optimizer's toolbox | short | teaches: cse, constant-folding, copy-propagation, dead-code | needs: block-dag
9.2 Loop optimizations | short | teaches: code-motion, induction-variable, strength-reduction
9.3 Data-flow analysis: one recipe for many questions | short | teaches: dataflow-framework, gen-kill | needs: flow-graph
9.4 Reaching definitions | short | teaches: reaching-definitions
9.5 Live variables | short | teaches: live-variables | needs: next-use
9.6 Available expressions and constant propagation | short | teaches: available-expressions, constant-propagation
9.7 Dominators and natural loops | short | teaches: dominator, natural-loop
9.8 Practice: the data-flow workout | practice | level: 3

## Part IV · Exam kit

### 10 Cheat sheets
10.1 Cheat sheet: phases and lexical analysis | short | teaches: cheat-front | needs: token-counting, dfa-minimization
10.2 Cheat sheet: grammars, FIRST, FOLLOW and LL(1) | short | teaches: cheat-ll | needs: ll1-table
10.3 Cheat sheet: the LR family | short | teaches: cheat-lr | needs: lalr
10.4 Cheat sheet: syntax-directed translation | short | teaches: cheat-sdt | needs: l-attributed
10.5 Cheat sheet: intermediate code | short | teaches: cheat-icg | needs: backpatching
10.6 Cheat sheet: run-time environments | short | teaches: cheat-runtime | needs: call-by-name
10.7 Cheat sheet: code generation and optimization | short | teaches: cheat-backend | needs: live-variables
10.8 Practice: the one-page recall test | practice

### 11 Flashcards
11.1 Flashcards: phases and lexing | short | teaches: cards-front | needs: cheat-front
11.2 Flashcards: parsing | short | teaches: cards-parsing | needs: cheat-ll, cheat-lr
11.3 Flashcards: translation and intermediate code | short | teaches: cards-middle | needs: cheat-sdt, cheat-icg
11.4 Flashcards: run time | short | teaches: cards-runtime | needs: cheat-runtime
11.5 Flashcards: back end and optimization | short | teaches: cards-backend | needs: cheat-backend
11.6 Practice: shuffle and go | practice

### 12 GATE-pattern solved problems
12.1 Solved: lexical analysis | short | teaches: gate-lexing | needs: token-counting
12.2 Solved: grammars, FIRST, FOLLOW and LL(1) | short | teaches: gate-ll | needs: ll1-test
12.3 Solved: the LR family | short | teaches: gate-lr | needs: parser-hierarchy
12.4 Solved: syntax-directed translation | short | teaches: gate-sdt | needs: sdt-scheme
12.5 Solved: intermediate code and basic blocks | short | teaches: gate-icg | needs: basic-block
12.6 Solved: run time and parameter passing | short | teaches: gate-runtime | needs: dynamic-scope
12.7 Solved: optimization and data flow | short | teaches: gate-dataflow | needs: live-variables
12.8 Practice: a timed GATE mock | practice | level: 3

### 13 Semester exam survival
13.1 How to write a long answer that scores | short | teaches: long-answer-shape
13.2 Model answers: front end | short | teaches: sem-front | needs: phase
13.3 Model answers: parsing | short | teaches: sem-parsing | needs: slr-table
13.4 Model answers: translation and intermediate code | short | teaches: sem-middle | needs: backpatching
13.5 Model answers: run time, code generation and optimization | short | teaches: sem-backend | needs: reaching-definitions
13.6 Practice: a full mock semester paper | practice | level: 3
