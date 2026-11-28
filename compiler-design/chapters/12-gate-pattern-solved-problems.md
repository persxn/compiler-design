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
Every problem in this chapter follows a **GATE lexing pattern** or its cousins: a pattern that has appeared in GATE CS papers again and again, rewritten with fresh numbers. Each section shows worked problems first, then more under **Check yourself** for you to try before opening. Do them with a pen and a timer: one-mark questions in about a minute, two-mark ones in about three.

### Problem 1 (1 mark, numerical)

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

**22 tokens.** `"%d"` is one token; `++` is one token.

### Problem 2 (1 mark, numerical)

Tokens in `a = b /* c */ + c // d` followed on the next line by `;`?

**Solution.** The block comment and the line comment vanish: `a = b + c ;` → **6 tokens**. The `;` on the next line still counts.

### Problem 3 (1 mark, MCQ)

Which phase reports the error in each? (i) `int 3d;` (ii) `x = ;` (iii) `float f; f();` (iv) `char c = '@';`

**Solution.** (i) lexical (malformed identifier, in exam convention). (ii) syntax. (iii) semantic: calling something that is not a function. (iv) **no error**: `'@'` is a valid character constant; `@` is illegal only *outside* quotes.

### Problem 4 (2 marks, numerical)

How many states does the minimal DFA have for strings over {a, b} whose **third symbol from the end is b**?

**Solution.** The DFA must remember the last three symbols: 2³ = **8** states, all reachable and all distinguishable. Rule: "k-th from the end" needs 2ᵏ.

<!-- risk: minimal DFA for third-from-end is b has 8 states; confirmed by a throwaway script -->

### Problem 5 (1 mark, MCQ)

A Lex specification lists, in order: `[a-z]+ { return ID; }`, `"if" { return IF; }`. What tokens does `if iffy` produce?

**Solution.** `if`: both rules match 2 characters; the first-listed wins: **ID**. `iffy`: the first rule matches 4 characters, the second 2: **ID**. Output: ID ID. (The keyword rule is useless in this order.)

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

`x = y ++ + z -- ;`: **8**.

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

## 12.2 Solved: grammars, FIRST, FOLLOW and LL(1)

<!-- teaches: gate-ll = GATE LL pattern -->
The GATE LL pattern: compute one FIRST or FOLLOW set, fill one table cell, or decide LL(1). All are mechanical with chapter 3's rules; the marks are lost on "can vanish".

### Problem 1 (2 marks)

```text
S → A C B | C b B | B a
A → d a | B C
B → g | ε
C → h | ε
```

Find FOLLOW(A), FOLLOW(B), FOLLOW(C).

**Solution.** FIRST(B) = {g, ε}, FIRST(C) = {h, ε}, FIRST(A) = {d} ∪ FIRST(B C) = {d, g, h, ε}.

- FOLLOW(S) = {$}.
- A appears in `S → A C B`: FIRST(C B) = {h, g, ε}; it can vanish, so add FOLLOW(S). **FOLLOW(A) = {h, g, $}**.
- B appears in: `S → A C B` (last: FOLLOW(S) = {$}); `S → C b B` (last: {$}); `S → B a` (a); `A → B C` (FIRST(C) = {h}, and C can vanish, so FOLLOW(A) = {h, g, $}). **FOLLOW(B) = {a, g, h, $}**.
- C appears in: `S → A C B` (FIRST(B) = {g}, B can vanish: FOLLOW(S)); `S → C b B` (b); `A → B C` (last: FOLLOW(A)). **FOLLOW(C) = {b, g, h, $}**.

<!-- risk: FOLLOW sets of the S → ACB grammar; confirmed with a throwaway script -->

### Problem 2 (1 mark)

For `S → a S b S | b S a S | ε`, which LL(1) table entries hold more than one production?

**Solution.** FOLLOW(S) = {a, b, $}. `S → ε` goes under a, b, $. So **M[S, a] = {S → aSbS, S → ε}** and **M[S, b] = {S → bSaS, S → ε}**; M[S, $] = {S → ε} alone. Not LL(1).

### Problem 3 (1 mark)

Is `S → A a | b`, `A → c | ε` LL(1)?

**Solution.** For S: FIRST(A a) = {c, a}, FIRST(b) = {b}: disjoint. For A: FIRST(c) = {c}; ε-alternative: FOLLOW(A) = {a}; {c} ∩ {a} = ∅. **Yes, LL(1).**

### Problem 4 (1 mark)

Remove left recursion: `E → E + E | E * E | a`.

**Solution.** α₁ = `+ E`, α₂ = `* E`, β = `a`: `E → a E'`, `E' → + E E' | * E E' | ε`. (Still ambiguous, so still not LL(1): removing left recursion does not fix ambiguity.)

### Problem 5 (1 mark)

How many parse trees does `id * id * id * id` have with `E → E * E | id`?

**Solution.** 3 operators: C₃ = **5**.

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

## 12.3 Solved: the LR family

<!-- teaches: gate-lr = GATE LR pattern -->
The GATE LR pattern: count states or items, place a grammar in the hierarchy, find a conflict, or say what YACC does. Always augment first and number the productions.

### Problem 1 (2 marks)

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

**9 states.** Every complete item is alone in its state, so it is even **LR(0)**, and therefore SLR(1).

<!-- risk: LR(0) collection for S → (L) | x has 9 states and no conflicts; confirmed with a throwaway script -->

### Problem 2 (1 mark)

How many items are in I0 for the expression grammar `E → E + T | T`, `T → T * F | F`, `F → ( E ) | id`?

**Solution.** I0 = CLOSURE({E' → ·E}): E' → ·E, E → ·E + T, E → ·T, T → ·T * F, T → ·F, F → ·( E ), F → ·id: **7 items**.

### Problem 3 (1 mark)

The grammar `S → L = R | R`, `L → * R | id`, `R → L` is: (A) LL(1) (B) SLR(1) but not LALR(1) (C) LALR(1) but not SLR(1) (D) ambiguous.

**Solution.** **(C).** SLR has a shift/reduce conflict on `=` because `=` ∈ FOLLOW(R); LALR's lookahead for `R → L·` in that state is only `$`. It is not LL(1) (S's alternatives both start with `*` or `id`).

### Problem 4 (1 mark)

`S → C C`, `C → c C | d`. Number of states in CLR(1) and in LALR(1)?

**Solution.** **10** and **7**.

### Problem 5 (2 marks)

YACC with `%left '-'` then `%right '^'` and the ambiguous `E → E - E | E ^ E | num`, actions computing subtraction and power. Value of `8 - 2 - 1` and `2 ^ 3 ^ 2`?

**Solution.** `-` is left associative: (8 − 2) − 1 = **5**. `^` is right associative and binds tighter: 2 ^ (3 ^ 2) = 2⁹ = **512**. In `8 - 2 ^ 2` the `^` binds tighter: 8 − 4 = 4.

### Problem 6 (1 mark)

In a right sentential form `E + T * id` of the expression grammar, what is the handle?

**Solution.** `id` (by F → id). The rightmost derivation must have produced `id` last; `T` and `E + T` are not handles because `* ...` follows T.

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

## 12.4 Solved: syntax-directed translation

<!-- teaches: gate-sdt = GATE SDT pattern -->
The GATE SDT pattern: "what does this print / evaluate to?" or "which SDD is L-attributed?". Draw the tree with *this* grammar's precedence, then walk it.

### Problem 1 (2 marks)

```text
E → E₁ * T   { E.val = E₁.val − T.val }
E → T        { E.val = T.val }
T → T₁ − F   { T.val = T₁.val × F.val }
T → F        { T.val = F.val }
F → num      { F.val = num.val }
```

Evaluate `8 * 2 − 3 * 4`.

**Solution.** `−` lives at the T level (binds tighter), `*` at the E level. Group: `(8 * (2 − 3)) * 4`. Now apply the *meanings*: `2 − 3` means 2 × 3 = 6; `8 * 6` means 8 − 6 = 2; `2 * 4` means 2 − 4 = **−2**.

### Problem 2 (1 mark)

```text
S → x S y   { print("1") }
S → z       { print("2") }
```

Output of a bottom-up parser on `x x z y y`?

**Solution.** Reductions: z → S (**2**), x S y → S (**1**), x S y → S (**1**). Output **211**.

### Problem 3 (1 mark)

```text
S → x x W  { print "1" }     S → y  { print "2" }     W → S z  { print "3" }
```

Output on `x x x x y z z`?

**Solution.** **23131** (§5.4).

### Problem 4 (1 mark)

Which is L-attributed? (P) `A → B C`, B.i = A.i, C.i = B.s. (Q) `A → B C`, B.i = C.s.

**Solution.** **P only.** Q's B.i uses C, to its right.

### Problem 5 (2 marks)

Binary SDD: `N → B` {N.v = B.v}, `B → B₁ b` {B.v = 2·B₁.v + b.v}, `B → b` {B.v = b.v}. Value for `10110`?

**Solution.** 1 → 2 → 5 → 11 → **22**.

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

## 12.5 Solved: intermediate code and basic blocks

<!-- teaches: gate-icg = GATE intermediate-code pattern -->
The GATE intermediate-code pattern: count DAG nodes, temporaries, quadruples or triples, SSA versions, basic blocks; compute an array address.

### Problem 1 (1 mark)

Minimum number of nodes in the DAG for `((a+a)+(a+a))+((a+a)+(a+a))`?

**Solution.** a; n1 = a + a; n2 = n1 + n1; n3 = n2 + n2. **4 nodes**.

### Problem 2 (2 marks)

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

**Solution.** Leaders 1, 2, 3, 10, 12, 13: **6 blocks**. Edges B1→B2, B2→B3, B3→B3, B3→B4, B4→B2, B4→B5, B5→B6, B6→B6: **8 edges** (10 with ENTRY and EXIT).

### Problem 3 (1 mark)

`x = (a + b) * (a + b) - c`. Minimum temporaries in TAC that reuses common subexpressions, with x not a temporary?

**Solution.** `t1 = a + b; t1 = t1 * t1; x = t1 - c`: **1 temporary**.

### Problem 4 (2 marks)

SSA of `x = a + b; y = x * c; x = y - a; z = x + y; x = z * 2`. Number of distinct variables (versions plus inputs)?

**Solution.** x1, y1, x2, z1, x3 (5 versions) and a, b, c (3 inputs): **8**.

### Problem 5 (1 mark)

`int A[10][20]`, 4 bytes, row-major, base 2000, from 0. Address of A[4][5]?

**Solution.** 2000 + (4 × 20 + 5) × 4 = 2000 + 340 = **2340**.

### Problem 6 (1 mark)

How many quadruples and how many triples for `a = b * -c + b * -c` (no sharing)?

**Solution.** 6 TAC instructions → **6 quadruples** and **6 triples** (the final `a = t5` is one quadruple and one triple). Sharing would make it 4 each.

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

## 12.6 Solved: run time and parameter passing

<!-- teaches: gate-runtime = GATE run-time pattern -->
The GATE run-time pattern: predict output under static vs dynamic scope or under four parameter-passing methods, or count activations and stack depth.

### Problem 1 (2 marks)

```c
int x = 1;
void p() { x = x * 3; }
void q() { int x = 5; p(); print(x); }
main() { q(); print(x); }
```

Output under static and dynamic scope?

**Solution.** Static: p changes the global: 3. q prints its own x: **5**; main prints **3**. Output `5 3`. Dynamic: p is called from q, so it changes q's x to 15. q prints **15**; main prints **1**. Output `15 1`.

### Problem 2 (2 marks)

```c
int i = 0, a[3] = {1, 2, 3};
void f(int x) { x = x + 10; i = i + 1; x = x + 100; }
main: f(a[i]);
```

Final a under value, reference, value-result, name.

**Solution.**
- Value: **{1, 2, 3}**.
- Reference: x is a[0]: 11, then 111: **{111, 2, 3}**.
- Value-result: copy 1, becomes 111, copied out to a[0]: **{111, 2, 3}**.
- Name: `a[i] = a[i] + 10` with i = 0: a[0] = 11; i = 1; `a[i] = a[i] + 100` with i = 1: a[1] = 102: **{11, 102, 3}**.

### Problem 3 (1 mark)

`int f(int n) { if (n <= 1) return 1; return f(n-1) + f(n-2); }`. Number of calls for f(5)?

**Solution.** C(0) = C(1) = 1; C(n) = 1 + C(n−1) + C(n−2): C(2) = 3, C(3) = 5, C(4) = 9, C(5) = **15**.

### Problem 4 (1 mark)

A procedure at nesting depth 3 accesses a variable declared at depth 1. Access links followed?

**Solution.** 3 − 1 = **2**.

**Check yourself**

<!-- q: idea=gate-runtime type=predict -->
1. `int a = 2; void f(int x, int y) { x = x * 2; y = y + 3; }` called `f(a, a)`. Final a under reference and under value-result (copy out x, then y)?

<details>
<summary>Answer</summary>

Reference: a = 4, then 7: **7**. Value-result: x = 4, y = 5; copy x then y: **5**.

</details>

<!-- q: idea=gate-runtime type=predict -->
2. Maximum number of activation records of f on the stack during f(5) above?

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

## 12.7 Solved: optimization and data flow

<!-- teaches: gate-dataflow = GATE data-flow pattern -->
The GATE data-flow pattern: live variables at a point, reaching definitions, available expressions, minimum registers, or naming an optimization. The GATE 2027 syllabus names constant propagation, liveness and common subexpression elimination explicitly.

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

**Solution.** Backward: IN[B5] = {x, y}. IN[B3] = {z} ∪ ({x, y} − {x}) = **{y, z}**. IN[B4] = {z} ∪ ({x, y} − {y}) = {x, z}. OUT[B2] = IN[B3] ∪ IN[B4] = **{x, y, z}**.

### Problem 2 (2 marks)

Number definitions d1 `x = 5`, d2 `y = 3`, d3 `z = x + y`, d4 `x = z − 1`, d5 `y = z + 1`, d6 `w = x * y`. Which reach the entry of B5?

**Solution.** OUT[B3] = {d2, d3, d4} (d4 kills d1); OUT[B4] = {d1, d3, d5} (d5 kills d2). IN[B5] = **{d1, d2, d3, d4, d5}**: five definitions.

<!-- risk: live-variable and reaching-definition sets for the five-block graph; confirmed with a throwaway solver -->

### Problem 3 (1 mark)

Can constant propagation make `w` a constant?

**Solution.** At B5, x = 5 (via B4) or z − 1 (via B3); z = 8, so z − 1 = 7: x = 5 meet 7 = NAC. **No.** (Notice z = 8 *is* a constant, so the branch `z > 10` is always false; an optimizer that folds it first would delete B3, and then x = 5, y = 9, w = 45. The order of optimizations matters.)

### Problem 4 (1 mark)

Minimum registers without spilling for: `a = 1; b = 10; c = 20; d = a + b; e = c + d; f = c + e; b = c + e; e = b + f; d = 5 + e; return d + f`?

**Solution.** The maximum number of values live at once is **3** (§8.5).

### Problem 5 (1 mark)

Name each transformation: (i) `x = 2 * 3.5` → `x = 7.0`; (ii) `while (i < n) { t = k * 8; ... }` → `t = k * 8` before the loop; (iii) `t = 4 * i` inside a loop → `t = t + 4`; (iv) delete `y = x` when y is never used.

**Solution.** (i) constant folding; (ii) loop-invariant code motion; (iii) strength reduction; (iv) dead code elimination.

**Check yourself**

<!-- q: idea=gate-dataflow type=apply -->
1. In the flow graph above, live variables at the entry of B2?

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

## 12.8 Practice: a timed GATE mock

Twelve questions in the GATE style, 25 minutes. Score 1 or 2 marks as shown; no negative marking for numericals, one-third negative for one-mark MCQs and two-thirds for two-mark MCQs. Write answers first, then open.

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

<!-- q: idea=gate-icg type=build unseen="mock Q12 blocks" -->
**Q12 (2 marks, NAT).** Number of basic blocks:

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
- [ ] You answered all twelve before opening any answer.
- [ ] You finished in 25 minutes.
- [ ] You scored at least 12 out of 18 marks.
- [ ] For each miss, you reread the section in the answer.

<details>
<summary>Answer</summary>

Leaders: 1, 3 (target), 4 (after jump), 8 (target, and after the goto). Blocks {1, 2}, {3}, {4–7}, {8}: **4**.

Marks: Q1 1, Q2 1, Q3 1, Q4 2, Q5 2, Q6 1, Q7 1, Q8 2, Q9 2, Q10 2, Q11 1, Q12 2 = 18. Under 12: redo §12.2 to §12.7's Check yourself first.

</details>
