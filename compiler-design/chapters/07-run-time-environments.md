# Chapter 7: Run-time environments

<!-- contents -->
- [7.1 Where a running program keeps things](#71-where-a-running-program-keeps-things)
- [7.2 Activation records and the call stack](#72-activation-records-and-the-call-stack)
- [7.3 Static scope and dynamic scope](#73-static-scope-and-dynamic-scope)
- [7.4 Reaching non-local names: access links and displays](#74-reaching-non-local-names-access-links-and-displays)
- [7.5 Parameter passing](#75-parameter-passing)
- [7.6 The heap and garbage collection](#76-the-heap-and-garbage-collection)
- [7.7 Practice: trace the stack](#77-practice-trace-the-stack)
<!-- /contents -->

## 7.1 Where a running program keeps things

So far the compiler has only translated text. But the code it writes will run, and running code needs places to keep things: the instructions themselves, global variables, the local variables of whichever functions are active right now, and objects created with `malloc` or `new`. Deciding where each kind of data lives, and generating code that finds it, is the compiler's job too. The arrangement it creates is the **run-time environment** (Dragon Book 7.1).

<!-- teaches: storage-layout = code area, static area, heap, stack -->
### The four areas

A typical program's memory, from low addresses to high:

```text
low   ┌──────────────┐
      │    Code      │  the target program's instructions; size known at compile time
      ├──────────────┤
      │   Static     │  globals, static locals, constants; size known at compile time
      ├──────────────┤
      │    Heap  ↓   │  data created and destroyed at the program's request (malloc/free)
      │              │
      │  free memory │
      │              │
      │    Stack ↑   │  one activation record per active function call
high  └──────────────┘
```

Heap and stack grow toward each other so that neither needs a fixed limit; they only run out when they meet. (On many real machines the stack grows toward *lower* addresses; the picture is the same idea, flipped.)

<!-- teaches: static-allocation = static allocation -->
### Static allocation, and why it cannot do recursion

If every name's address is fixed at compile time, that is **static allocation**. Early Fortran worked entirely this way: every procedure's locals had one fixed place. It is fast (no setup per call) but it has two hard limits:

1. **No recursion.** A recursive call would need a second copy of the locals while the first is still in use, but there is only one fixed place.
2. **No dynamic sizes.** Arrays must have sizes known at compile time, and data cannot be created on demand.

So modern languages keep only globals and `static` variables in the static area, and put locals on the stack.

**Check yourself**

<!-- q: idea=static-allocation type=explain wrong="static allocation only fails for big programs" -->
1. With purely static allocation, `fact(3)` calls `fact(2)`. What goes wrong with `n`?

<details>
<summary>Answer</summary>

Both calls share the single fixed location for `n`. When `fact(2)` sets `n = 2`, the `n = 3` of the outer call is overwritten; when control returns, the outer call computes `3 × ...` with `n` now 2 (or worse). Recursion needs a fresh copy of the locals per call, which is exactly what the stack gives.

</details>

## 7.2 Activation records and the call stack

### A hotel room per call

<!-- teaches: activation-record = activation record, frame, control link -->
Every time a function is called, it gets a fresh private room for its parameters and locals, and checks out when it returns. That room is the **activation record** (or **frame**), and the rooms are stacked: the newest call's room is on top, and returning removes it. The picture breaks for closures and heap-allocated frames, which can outlive the call; C-style languages do not have that problem.

A typical activation record (Dragon Book Fig. 7.5):

<!-- fig: id=ar-fields
title: One activation record (frame)
kind: layers
layer params: actual parameters @ written by the caller
layer ret: returned value
layer ctl: control link @ points to the caller's frame
layer acc: access link @ points to the enclosing scope's frame
layer saved: saved machine status @ return address, saved registers
layer locals: local data
layer temps: temporaries
-->
![Layers, top to bottom. actual parameters (written by the caller). returned value. control link (points to the caller's frame). access link (points to the enclosing scope's frame). saved machine status (return address, saved registers). local data. temporaries.](fig/07-run-time-environments/ar-fields.svg)

- **Actual parameters**: the arguments, placed by the caller (often in registers instead).
- **Returned value**: space for the result (also often a register).
- **Control link** (dynamic link): pointer to the **caller's** activation record, so the stack can be popped on return.
- **Access link** (static link): pointer to the record of the **enclosing scope** in the source, used to reach non-local variables in languages with nested functions (§7.4).
- **Saved machine status**: the return address and the registers that must be restored.
- **Local data** and **temporaries**.

<!-- teaches: activation-tree = activation tree, calling sequence -->
### The activation tree

Every run of a program has an **activation tree**: one node per call, children in the order they are called. For

```c
int fib(int n) { if (n < 2) return n; return fib(n-1) + fib(n-2); }
```

the call `fib(3)` gives:

```text
               fib(3)
             /        \
         fib(2)      fib(1)
        /      \
    fib(1)   fib(0)
```

Five activations. Two facts connect the tree to the stack:

- The calls are made in a **preorder** walk of the tree, and returns in a **postorder** walk.
- At any moment, the stack holds exactly the path from the root to the currently running node. When `fib(0)` runs, the stack holds `main, fib(3), fib(2), fib(0)`.

So the maximum stack depth equals the **height** of the tree (plus one for main). For `fib(n)`, that is n frames for fib, while the number of activations grows exponentially.

<!-- risk: fib(3) activation count 5 and max depth; hand count -->

### The calling sequence

The code that builds a frame is split between caller and callee (Dragon Book 7.2.3). The **calling sequence**: the caller evaluates the arguments and stores them, stores the return address and its frame pointer (the control link), and jumps; the callee saves registers, sets up its own locals and starts. The **return sequence** reverses it: the callee places the return value, restores registers and the frame pointer, and jumps back to the return address. Fields whose size is known to both sides (parameters, control link, status) go in the middle of the frame, so both can find them at fixed offsets from the frame pointer.

### Where it goes wrong

- Confusing control link and access link. Control link: who **called** me (runtime history). Access link: who **contains** me (source text structure). They differ as soon as a function is called from somewhere other than its own parent.
- Counting the activation tree's nodes when the question asks for maximum stack depth, or the other way round.

**Check yourself**

<!-- q: idea=activation-tree type=apply wrong="number of calls equals stack depth" -->
1. For `fib(4)`, how many activations of fib happen in total, and what is the maximum number of fib frames on the stack at once?

<details>
<summary>Answer</summary>

Calls: C(n) = 1 + C(n−1) + C(n−2) with C(0) = C(1) = 1: C(2) = 3, C(3) = 5, C(4) = 1 + 5 + 3 = **9 activations**. The deepest path is fib(4) → fib(3) → fib(2) → fib(1) (or fib(0)): **4 frames** of fib at once. Many calls, shallow stack.

</details>

<!-- q: idea=activation-record type=decide -->
2. Which field lets the callee pop its frame and resume the caller: the control link or the access link?

<details>
<summary>Answer</summary>

The **control link** (together with the saved return address). It points to the caller's frame, so restoring the frame pointer from it puts the caller's frame back on top. The access link is only for finding variables of enclosing scopes.

</details>

## 7.3 Static scope and dynamic scope

When a function uses a variable it did not declare, which declaration does it mean? There are two answers, and every GATE paper eventually asks you to run a program under both.

<!-- teaches: static-scope = static scope, lexical scope -->
**Static scope** (lexical scope): look in the **source text**. Go outward through the enclosing blocks and functions as they are *written*, and use the nearest declaration. C, Java, Python and almost every modern language use it. The compiler can resolve every name at compile time.

<!-- teaches: dynamic-scope = dynamic scope -->
**Dynamic scope**: look at the **call history**. Go back through the chain of active calls, most recent first, and use the most recent declaration still alive. Old Lisps, Bash variables (unless declared `local`), and Perl's `local` use it.

### The classic

```c
int x = 10;

void show() { printf("%d ", x); }

void twice() {
    int x = 20;
    show();
}

int main() {
    show();
    twice();
}
```

**Static scope.** `show` is written at the top level; the nearest `x` in the text around it is the global. Both calls print 10. Output: **`10 10`**.

**Dynamic scope.** First call: main calls `show`; the most recent live `x` is the global: 10. Second call: main calls `twice`, which declares `x = 20`, then calls `show`; looking back along the calls, `twice`'s `x` is the most recent: 20. Output: **`10 20`**.

### A harder one: assignment under dynamic scope

```c
int a = 1;

void p() { a = a + 1; }

void q() {
    int a = 5;
    p();
    printf("%d ", a);
}

int main() {
    q();
    printf("%d", a);
}
```

**Static**: `p` changes the global a to 2; `q` prints its own local a, 5; main prints 2. Output **`5 2`**.

**Dynamic**: `p` is called from `q`, so `a` in `p` means `q`'s a: it becomes 6. `q` prints 6; the global is untouched; main prints 1. Output **`6 1`**.

### How each is implemented

- Static scope: the compiler knows at compile time which frame holds each name; nested functions reach it through access links or a display (§7.4).
- Dynamic scope: at run time, search the stack from the top for the most recent binding (**deep access**), or keep one current value per name and save and restore it on entry and exit (**shallow access**).

**Check yourself**

<!-- q: idea=dynamic-scope type=predict wrong="dynamic scope follows the text" -->
1. In the classic program, add `void three() { int x = 30; twice(); }` and call `three()` from main after `twice()`. What does that call print under each rule?

<details>
<summary>Answer</summary>

Static: `show` always sees the global: **10**. Dynamic: the chain is main → three (x = 30) → twice (x = 20) → show. The most recent x is twice's: **20**. Under dynamic scope, `three`'s x is hidden by `twice`'s.

</details>

## 7.4 Reaching non-local names: access links and displays

<!-- teaches: access-link = nesting depth, access link -->
In languages with **nested functions** (Pascal, ML, JavaScript, Python), a function may use variables of the function it is written inside. Under static scope, how does running code find the right frame, given that recursion may have put many frames of the outer function on the stack?

Give each function a **nesting depth**: top-level functions have depth 1, a function written inside a depth-1 function has depth 2, and so on. Each frame stores an **access link** pointing to the most recent frame of the function that *textually* encloses it.

Rule: code in a function at depth n_p that uses a variable x declared at depth n_x follows **n_p − n_x access links**, then reads x at its known offset in that frame. The number of links is known at compile time; only the target frame is found at run time.

Example:

```text
procedure sort            depth 1, declares a[ ]
    procedure partition   depth 2
        procedure swap    depth 3, uses a
```

`swap` (depth 3) uses `a` (declared at depth 1): follow 3 − 1 = **2 access links**: swap → partition's frame → sort's frame.

When setting up a call, the caller computes the new frame's access link. If the callee is at depth n_q and the caller at depth n_p: when n_q = n_p + 1 (calling a function nested directly inside), the link is the caller's own frame; otherwise follow n_p − n_q + 1 links from the caller and use that frame.

<!-- teaches: display = display -->
### Displays

Following a chain of links costs one memory access per link. A **display** is an array d[1], d[2], ... where d[i] points to the most recent active frame at nesting depth i. To reach a variable at depth i, read d[i]: **one** access, however deep the nesting. On a call to a function at depth i, save the old d[i] in the new frame and set d[i] to the new frame; restore it on return.

**Check yourself**

<!-- q: idea=access-link type=apply -->
1. A function at depth 4 reads a variable declared at depth 2 and another declared at depth 4. How many access links does it follow for each? With a display?

<details>
<summary>Answer</summary>

Depth-2 variable: 4 − 2 = **2 links**. Depth-4 variable (its own local): **0 links**. With a display: one lookup of d[2] for the first, and its own frame pointer for the second.

</details>

## 7.5 Parameter passing

`f(a[i])`: what exactly does f receive? A copy of the value, the address of `a[i]`, or the expression `a[i]` itself to be evaluated later? The answer changes what the program prints, and that makes for the best numerical questions in this chapter (Dragon Book 1.6.6).

Terms: the **actual parameter** is what the caller writes (`a[i]`); the **formal parameter** is the name in the function (`x`).

<!-- teaches: call-by-value = call by value -->
### Call by value

The actual is evaluated and its **value is copied** into the formal. Changes to the formal stay inside the callee. C and Java (for primitives, and for references themselves) do this.

<!-- teaches: call-by-reference = call by reference, aliasing -->
### Call by reference

The **address** of the actual is passed; the formal is another name for the caller's variable. Every change is instantly visible to the caller. C++ `int&` and Fortran do this. Two names for one location is called **aliasing**, and it causes the surprises.

<!-- teaches: call-by-value-result = call by value-result, copy-restore -->
### Call by value-result (copy-restore)

The value is copied **in** at the call, the callee works on its private copy, and at return the final value is copied **out** to the actual's location. It behaves like reference unless there is aliasing or the callee touches the variable by another name. Ada `in out` parameters may work this way.

<!-- teaches: call-by-name = call by name, thunk -->
### Call by name

The actual is **not evaluated** at the call. It is substituted textually for the formal, as if the function body were rewritten with the actual's text, and re-evaluated **every time** the formal is used (in the caller's environment). Implemented with a small hidden function called a **thunk**. Algol 60 had it; macros behave similarly.

### One program, four answers

```c
int i = 1;
int a[3] = {0, 10, 20};      /* a[1] = 10, a[2] = 20 */

void p(int x) {
    i = i + 1;
    x = x + 5;
}

main: p(a[i]);   then print i, a[1], a[2]
```

| Method | What happens | i | a[1] | a[2] |
|---|---|---|---|---|
| Value | x = 10 (copy); i = 2; x = 15 (copy only) | 2 | 10 | 20 |
| Reference | x is a[1]; i = 2; a[1] = 15 | 2 | 15 | 20 |
| Value-result | x = 10; i = 2; x = 15; copied out to a[1] (address fixed at call) | 2 | 15 | 20 |
| Name | x means `a[i]`; i = 2; `a[i] = a[i] + 5` is a[2] = 25 | 2 | 10 | 25 |

Call by name is the odd one: because `a[i]` is evaluated *after* i changed, it hits a different element. For value-result, the copy-out address is usually computed at the call; if a question says it is computed at return, the copy goes to a[2] instead. Read the question.

<!-- risk: four-way parameter passing table worked by hand -->

### Aliasing separates reference from value-result

```c
int a = 1;
void f(int x, int y) { x = x + 1; y = y + 10; }
main: f(a, a); print a;
```

- **Reference**: x and y are both a. a = 2, then a = 12. Prints **12**.
- **Value-result**: x = 1, y = 1 (copies). x = 2, y = 11. Copy out x then y (left to right): a = 2, then a = 11. Prints **11**.
- **Value**: prints **1**.

### Where it goes wrong

- In call by name, evaluating the actual once at the start. It is re-evaluated at **each use**.
- In value-result, forgetting the copy-out order when the same variable is passed twice: the last copy wins.
- Saying "Java is call by reference for objects". Java passes the reference **by value**: you can change the object, but assigning a new object to the formal does not change the caller's variable.

**Check yourself**

<!-- q: idea=call-by-reference type=predict -->
1. `void swap(int x, int y) { int t = x; x = y; y = t; }` called as `swap(a, b)` with a = 3, b = 7. What are a and b after, under value and under reference?

<details>
<summary>Answer</summary>

Value: **a = 3, b = 7** (only the copies were swapped). Reference: **a = 7, b = 3**. This is why C needs `swap(&a, &b)` with pointers to get the reference effect.

</details>

<!-- q: idea=call-by-name type=predict wrong="name evaluates the actual once" -->
2. Call by name: `int i = 1; int a[3] = {0, 10, 20};` and `void q(int x) { x = 99; i = 2; x = x + 1; }` called as `q(a[i])`. Final a[1] and a[2]?

<details>
<summary>Answer</summary>

Substitute: `a[i] = 99` with i = 1: a[1] = 99. `i = 2`. `a[i] = a[i] + 1` with i = 2: a[2] = 20 + 1 = 21. Final **a[1] = 99, a[2] = 21**. Under reference it would be a[1] = 100 and a[2] = 20.

</details>

## 7.6 The heap and garbage collection

<!-- teaches: heap-allocation = first fit, best fit, fragmentation -->
Data that must outlive the function that created it (a node of a linked list, an object returned to the caller) cannot live on the stack. It lives on the **heap**, managed by a memory manager with two operations: allocate a block of a given size, and free it (Dragon Book 7.4).

Free memory is kept as a list of **holes**. To allocate n bytes:

- **First fit**: take the first hole big enough. Fast.
- **Best fit**: take the smallest hole big enough. Wastes less, but leaves tiny useless holes.
- **Next fit**: like first fit, but continue from where the last search stopped.

**Fragmentation**: after many allocations and frees, free memory is scattered in small holes, so a large request can fail even though the total free memory is enough. Freed neighbouring holes are merged (**coalesced**) to fight it.

<!-- teaches: garbage-collection = garbage collection, reference counting, mark-and-sweep -->
### Garbage collection

Forgetting to free causes leaks; freeing too early causes dangling pointers. **Garbage collection** frees automatically any object the program can no longer reach from its **root set** (globals, stack variables, registers):

- **Reference counting**: each object counts the pointers to it; at zero, free it at once. Simple and incremental, but **cannot reclaim cycles** (two objects pointing at each other keep each other's count at 1 forever), and every pointer assignment costs extra work.
- **Mark-and-sweep**: (1) mark everything reachable from the roots, (2) sweep the whole heap freeing the unmarked. Handles cycles, but the program pauses during collection.
- **Copying collection**: copy the reachable objects into a fresh half of the heap, packing them together; the old half is then entirely free. No fragmentation, but only half the heap is usable at a time.

**Check yourself**

<!-- q: idea=garbage-collection type=predict wrong="reference counting frees cycles" -->
1. Objects A and B point to each other; nothing else points to either. What happens under reference counting and under mark-and-sweep?

<details>
<summary>Answer</summary>

Reference counting: each has count 1 (from the other), never 0: **never freed**, a leak. Mark-and-sweep: neither is reachable from the roots, so neither is marked: **both freed** in the sweep.

</details>

## 7.7 Practice: trace the stack

You can now lay out a program's memory, read and build activation records and activation trees, run programs under static and dynamic scope, count access links, and predict the effect of each parameter-passing method.

**Revise this**

- Name the fields of an activation record and say who fills each (§7.2).
- Draw the activation tree; give total activations and maximum stack depth (§7.2).
- Run a program under static and dynamic scope and give both outputs (§7.3).
- Count access links as n_p − n_x; explain what a display saves (§7.4).
- Fill the value/reference/value-result/name table for a given call (§7.5).
- Say what reference counting cannot collect (§7.6).

<!-- q: idea=activation-tree type=apply -->
**Task 1 (guided).** `int f(int n) { if (n <= 1) return 1; return f(n-1) + f(n-1); }`. For `f(3)`: total calls, and maximum f frames on the stack at once.

<details>
<summary>Answer</summary>

Calls: T(1) = 1, T(n) = 1 + 2T(n−1): T(2) = 3, T(3) = **7**. Depth: f(3) → f(2) → f(1): **3 frames**.

</details>

<!-- q: idea=static-scope type=predict -->
**Task 2 (guided).** Run the "harder one" of §7.3 again, but delete the declaration `int a = 5;` from q (q now has no local a). Outputs under static and dynamic scope?

<details>
<summary>Answer</summary>

Now there is only the global a. Both rules find it: p makes it 2; q prints 2; main prints 2. Output **`2 2`** under both. Scoping rules only differ when two live declarations of the same name compete.

</details>

<!-- q: idea=call-by-value-result type=predict unseen="value-result with global" -->
**Task 3 (on your own).** `int g = 5; void h(int x) { x = x * 2; g = g + 1; }` called as `h(g)`. Final g under value, reference, value-result.

<details>
<summary>Answer</summary>

- Value: x = 10 (copy); g = 6. **g = 6**.
- Reference: x is g: g = 10; then g = 11. **g = 11**.
- Value-result: x = 5; x = 10; g = 6; at return, copy x (10) out to g. **g = 10**: the copy-out overwrites the increment.

</details>

<!-- q: idea=dynamic-scope type=predict unseen="three-function scoping program" -->
**Task 4 (on your own).**

```c
int n = 1;
void a() { n = n * 10; }
void b() { int n = 2; a(); printf("%d ", n); }
void c() { int n = 3; b(); printf("%d ", n); }
main: c(); printf("%d", n);
```

Give the output under static and dynamic scope.

<details>
<summary>Answer</summary>

Static: `a` changes the global: n = 10. b prints its own n, **2**; c prints its own, **3**; main prints the global, **10**. Output `2 3 10`.

Dynamic: a is called from b, so `n` in a is b's n: 2 × 10 = 20. b prints **20**; c prints **3**; main prints **1**. Output `20 3 1`.

</details>

<!-- q: idea=call-by-name type=build unseen="swap by name" -->
**Task 5 (chapter project).** The famous failure of call by name: `void swap(int x, int y) { int t = x; x = y; y = t; }` called as `swap(i, a[i])` with i = 1, a[1] = 5, a[2] = 7. Trace it under call by name and under call by reference, line by line, with every variable's value after each line. You are done when the checklist is yes.

<!-- checklist: id=swap-by-name -->
- [ ] Under call by name, every use of x is replaced by `i` and every use of y by `a[i]`.
- [ ] `a[i]` is re-evaluated using the current i at each line.
- [ ] Your by-name trace ends with i = 5.
- [ ] Your by-name trace shows that a[1] did not end up as 1.
- [ ] Under call by reference, the swap works: i = 5 and a[1] = 1.

<details>
<summary>Answer</summary>

**By name** (substitute x → i, y → a[i]):

| Line | Becomes | i | a[1] | a[2] |
|---|---|---|---|---|
| start | | 1 | 5 | 7 |
| t = x | t = i → t = 1 | 1 | 5 | 7 |
| x = y | i = a[i] → i = a[1] = 5 | 5 | 5 | 7 |
| y = t | a[i] = t → a[5] = 1 | 5 | 5 | 7 |

The last line writes a[5], outside the array (a real bug), and a[1] stays 5. The swap fails because `a[i]` means a different element once i has changed.

**By reference**: x is i's address, y is a[1]'s address (computed once, at the call). t = 1; i = 5; a[1] = 1. **Swapped correctly**: i = 5, a[1] = 1. It is the standard argument that call by name cannot express a correct general swap.

</details>
