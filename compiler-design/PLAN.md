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
2.1 Tokens, lexemes and patterns | teaches: token, lexeme, pattern, get-next-token | needs: phase | fig
2.2 Counting tokens like a GATE examiner | teaches: token-counting
2.3 Regular expressions and regular definitions | teaches: regular-definition, string-language, transition-diagram, reserved-word
2.4 From a regular expression to an NFA | teaches: thompson-construction
2.5 From an NFA to a DFA | teaches: epsilon-closure, subset-construction, nfa-simulation
2.6 Making the DFA as small as possible | teaches: dfa-minimization, table-filling, followpos
2.7 Lex, input buffering and lexical errors | teaches: lex-tool, lex-dfa, input-buffering, lexical-error | fig
2.8 Practice: build a scanner by hand | practice | level: 3
2.9 Question bank | practice | level: 3

### 3 Grammars and top-down parsing
3.1 Grammars, derivations and parse trees | teaches: cfg, derivation, sentential-form, parse-tree, syntax-tree-vs-parse-tree | needs: token, get-next-token | fig
3.2 Ambiguity, and how to get rid of it | teaches: ambiguity, precedence-grammar, inherent-ambiguity | fig
3.3 Left recursion and left factoring | teaches: left-recursion, general-left-recursion, left-factoring
3.4 FIRST and FOLLOW | teaches: first-set, follow-set
3.5 Building the LL(1) table | teaches: ll1-table, ll1-test, ll-k
3.6 Recursive descent and the predictive parsing loop | teaches: recursive-descent, predictive-model, predictive-trace, ll-error-recovery | fig
3.7 Practice: an LL(1) parser on paper | practice | level: 3
3.8 Question bank | practice | level: 3

### 4 Bottom-up parsing: the LR family
4.1 Shift, reduce and handles | teaches: shift-reduce, handle | needs: derivation, parse-tree, sentential-form
4.2 LR(0) items and the canonical automaton | teaches: lr0-item, closure-goto | needs: subset-construction
4.3 LR(0) and SLR(1) tables | teaches: lr-driver, lr0-table, slr-table, sr-conflict | needs: follow-set | fig
4.4 Canonical LR(1) | teaches: lr1-item, clr-table | needs: first-set
4.5 LALR(1): merging look-alike states | teaches: lalr, merge-conflict, lalr-propagation
4.6 The power ladder | teaches: parser-hierarchy | fig
4.7 Operator precedence, YACC and error recovery | teaches: operator-precedence, precedence-function, yacc-structure, yacc-resolution, lr-error-recovery | needs: ll-error-recovery | fig
4.8 Practice: the full LR workout | practice | level: 3
4.9 Question bank | practice | level: 3

### 5 Syntax-directed translation
5.1 Attributes: a backpack for every grammar symbol | teaches: sdd, synthesized-attribute, inherited-attribute | needs: parse-tree
5.2 Annotated parse trees and dependency graphs | teaches: annotated-tree, dependency-graph | fig
5.3 S-attributed and L-attributed definitions | teaches: s-attributed, value-stack, l-attributed | needs: shift-reduce, recursive-descent | fig
5.4 Translation schemes: actions inside productions | teaches: sdt-scheme, embedded-action, lsdd-to-sdt, marker-nonterminal, left-recursion-sdt | needs: left-recursion | fig
5.5 Type checking and type expressions | teaches: type-checking, type-expression, type-equivalence, coercion-widening, polymorphism | fig
5.6 Practice: run the translator by hand | practice | level: 3
5.7 Question bank | practice | level: 3

### 6 Intermediate code
6.1 Syntax trees and DAGs | teaches: intermediate-representation, syntax-tree, expression-dag | needs: synthesized-attribute
6.2 Three-address code | teaches: three-address-code
6.3 Quadruples, triples and indirect triples | short | teaches: quadruple, triple, indirect-triple
6.4 Static single assignment | short | teaches: ssa
6.5 Translating array references | short | teaches: array-addressing
6.6 Boolean expressions, jumps and backpatching | teaches: short-circuit, backpatching | needs: sdt-scheme
6.7 Practice: from source to three-address code | practice | level: 3

## Part III · The back end

### 7 Run-time environments
7.1 Where a running program keeps things | short | teaches: storage-layout, static-allocation
7.2 Activation records and the call stack | teaches: activation-record, activation-tree | fig | needs: symbol-table
7.3 Static scope and dynamic scope | teaches: static-scope, dynamic-scope
7.4 Reaching non-local names: access links and displays | short | teaches: access-link, display
7.5 Parameter passing | teaches: call-by-value, call-by-reference, call-by-value-result, call-by-name
7.6 The heap and garbage collection | short | teaches: heap-allocation, garbage-collection
7.7 Practice: trace the stack | practice | level: 3

### 8 Basic blocks and code generation
8.1 Basic blocks and flow graphs | teaches: leader, basic-block, flow-graph | fig | needs: three-address-code
8.2 Optimizing a block with a DAG | teaches: block-dag | needs: expression-dag
8.3 A simple code generator | teaches: next-use, register-descriptor | needs: three-address-code
8.4 How many registers? Sethi-Ullman numbering | short | teaches: sethi-ullman
8.5 Register allocation by graph coloring | short | teaches: interference-graph
8.6 Peephole optimization | short | teaches: peephole
8.7 Practice: from blocks to machine code | practice | level: 3

### 9 Code optimization and data-flow analysis
9.1 The optimizer's toolbox | teaches: cse, constant-folding, copy-propagation, dead-code | needs: block-dag
9.2 Loop optimizations | teaches: code-motion, induction-variable, strength-reduction
9.3 Data-flow analysis: one recipe for many questions | teaches: dataflow-framework, gen-kill | needs: flow-graph
9.4 Reaching definitions | teaches: reaching-definitions
9.5 Live variables | teaches: live-variables | needs: next-use
9.6 Available expressions and constant propagation | teaches: available-expressions, constant-propagation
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
11.1 Flashcards: phases and lexing | short | teaches: cards-front | needs: token-counting
11.2 Flashcards: parsing | short | teaches: cards-parsing | needs: ll1-table, lalr
11.3 Flashcards: translation and intermediate code | short | teaches: cards-middle | needs: sdt-scheme, backpatching
11.4 Flashcards: run time | short | teaches: cards-runtime | needs: call-by-name
11.5 Flashcards: back end and optimization | short | teaches: cards-backend | needs: live-variables
11.6 Practice: shuffle and go | practice

### 12 GATE-pattern solved problems
12.1 Solved: lexical analysis | teaches: gate-lexing | needs: token-counting
12.2 Solved: grammars, FIRST, FOLLOW and LL(1) | teaches: gate-ll | needs: ll1-test
12.3 Solved: the LR family | teaches: gate-lr | needs: parser-hierarchy
12.4 Solved: syntax-directed translation | teaches: gate-sdt | needs: sdt-scheme
12.5 Solved: intermediate code and basic blocks | teaches: gate-icg | needs: basic-block
12.6 Solved: run time and parameter passing | teaches: gate-runtime | needs: dynamic-scope
12.7 Solved: optimization and data flow | teaches: gate-dataflow | needs: live-variables
12.8 Practice: a timed GATE mock | practice | level: 3

### 13 Semester exam survival
13.1 How to write a long answer that scores | short | teaches: long-answer-shape
13.2 Model answers: front end | teaches: sem-front | needs: phase
13.3 Model answers: parsing | teaches: sem-parsing | needs: slr-table
13.4 Model answers: translation and intermediate code | teaches: sem-middle | needs: backpatching
13.5 Model answers: run time, code generation and optimization | teaches: sem-backend | needs: reaching-definitions
13.6 Practice: a full mock semester paper | practice | level: 3
