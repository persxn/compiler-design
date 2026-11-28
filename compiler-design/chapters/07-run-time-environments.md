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

Heap and stack grow toward each other so that neither needs a fixed limit; they only run out when they meet. As drawn, the stack grows toward *lower* addresses, which is what real machines do; the Dragon Book's examples assume the opposite, a stack growing toward higher addresses, only so that offsets come out positive (Dragon Book 7.1).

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

### Three copies of `n` at once

Section 7.1 left a problem open. In

```c
int fact(int n) { if (n <= 1) return 1; return n * fact(n - 1); }
```

the call `fact(3)` calls `fact(2)`, which calls `fact(1)`. While `fact(1)` runs, the other two are still waiting to finish their multiplication, each with its own `n`: 3 and 2. Three different `n`s are alive at the same moment, so `n` cannot have one fixed address. The compiler needs a place that is created when a call starts, holds that call's private data, and disappears when the call returns.

### A hotel room per call

<!-- teaches: activation-record = activation record, frame, control link -->
Every time a function is called, it gets a fresh private room for its parameters and locals, and checks out when it returns. That room is the **activation record** (or **frame**), and the rooms are stacked: the newest call's room is on top, and returning removes it. The hotel is strict: you can only check out of the top room, which is fine, because a function always returns before its caller does. The picture breaks for closures and heap-allocated frames, which can outlive the call; C-style languages do not have that problem.

A typical activation record (Dragon Book Fig. 7.5):

<!-- fig: id=ar-fields
title: One activation record (frame)
kind: layers
layer params: actual parameters @ written by the caller
layer ret: returned value
layer ctl: control link @ points to the caller's frame
layer acc: link to the enclosing function's frame @ for nested functions only
layer saved: saved machine status @ return address, saved registers
layer locals: local data
layer temps: temporaries
-->
![Layers, top to bottom. actual parameters (written by the caller). returned value. control link (points to the caller's frame). link to the enclosing function's frame (for nested functions only). saved machine status (return address, saved registers). local data. temporaries.](fig/07-run-time-environments/ar-fields.svg)

- **Actual parameters**: the arguments, placed by the caller (often in registers instead).
- **Returned value**: space for the result (also often a register).
- **Control link** (dynamic link): pointer to the **caller's** activation record, so the stack can be popped on return.
- **Link to the enclosing function's frame**: used only in languages where a function can be written inside another function and read its variables. Section 7.4 names it the access link and shows how it is followed.
- **Saved machine status**: the return address (where in the caller to continue) and the registers that must be restored.
- **Local data** and **temporaries**: the function's own variables, and the t1, t2, ... of chapter 6 that did not fit in registers.

### How the code finds `n`: offsets from the symbol table

Inside `fact`, the generated code cannot say "the address of n", because there are three of them. It says something like "8 bytes from the start of whichever frame is on top". A register called the **frame pointer** always points into the current frame, and every local is reached as frame pointer plus a fixed offset.

The offsets are decided at compile time. When the compiler processes `fact`'s declarations, it gives each parameter and local a slot in the frame and writes the slot's offset into that name's symbol-table entry (§1.4 listed "storage location" among the fields of an entry: this is it). When code generation later meets `n`, it looks `n` up, finds "offset 8 in the current frame", and emits a load from frame pointer + 8. The same instruction finds n = 3, 2 or 1, depending only on which frame the frame pointer is pointing at when it runs.

That is the key idea of the whole chapter. The *offset* is fixed at compile time; the *frame* is chosen at run time.

### Walk the stack of `fact(3)`

Each row shows the stack after one event, bottom frame first. Every frame holds its own `n`, a return address into its caller, and a control link pointing to the frame below it.

| Event | Stack after the event (bottom → top) | What happens |
|---|---|---|
| main calls fact(3) | main, fact(n=3) | a frame is pushed; its control link points to main's frame |
| fact(3) calls fact(2) | main, fact(n=3), fact(n=2) | fact(3) is suspended in the middle of `3 * ...` |
| fact(2) calls fact(1) | main, fact(n=3), fact(n=2), fact(n=1) | three `n`s alive at once, each at offset 8 of its own frame |
| fact(1) returns 1 | main, fact(n=3), fact(n=2) | the top frame is popped: the frame pointer is restored from its control link |
| fact(2) returns 2 | main, fact(n=3) | 2 × 1, using the n = 2 that was never disturbed |
| fact(3) returns 6 | main | 3 × 2 |

Compare this with static allocation in §7.1: there, `fact(2)` overwrote the only `n`. Here each call writes into its own room, and the room below is untouched until control comes back to it.

### The activation tree

<!-- teaches: activation-tree = activation tree, calling sequence -->
The stack only shows the present. To see the whole run at once, draw the **activation tree**: one node per call, children in the order they are called. `fact(3)` gives a straight line (main → fact(3) → fact(2) → fact(1)). A function that calls itself twice gives a real tree. For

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

- The calls are made in a **preorder** walk of the tree, and the returns happen in a **postorder** walk.
- At any moment, the stack holds exactly the path from the root to the currently running node.

Walk it. The calls come in the order fib(3), fib(2), fib(1), fib(0), fib(1), and the stack at each call is:

```text
main fib(3)
main fib(3) fib(2)
main fib(3) fib(2) fib(1)
main fib(3) fib(2) fib(0)        fib(1) has returned and been popped
main fib(3) fib(1)               the whole fib(2) subtree is gone
```

So the maximum stack depth equals the **height** of the tree (plus one for main). For `fib(n)` with n ≥ 1 that is n frames of fib, while the number of activations grows exponentially: 5 for fib(3), 9 for fib(4), 15 for fib(5), 25 for fib(6). Many calls, shallow stack: the tree is wide, but only one path of it is ever on the stack.

> **GATE radar.** Two numbers are asked for the same recursion: the total number of calls (count the nodes of the activation tree) and the maximum stack depth (the height). Write the recurrence for the first, C(n) = 1 + C(n−1) + C(n−2) for fib, and follow the longest path for the second.

### Change one thing: call yourself twice with the same argument

`int f(int n) { if (n <= 1) return 1; return f(n-1) + f(n-1); }`. Each node now has two children with the same argument, so the tree is complete: f(3) has two f(2) children, each with two f(1) children. Calls: T(1) = 1 and T(n) = 1 + 2T(n−1), so T(2) = 3, T(3) = 7, T(4) = 15. Depth: f(3) → f(2) → f(1), still **3** frames. Doubling the work did not make the stack one frame deeper; only the length of the longest chain of unfinished calls matters.

### The calling sequence

The code that builds a frame is split between caller and callee (Dragon Book 7.2.3):

| Step | Who | Does what |
|---|---|---|
| 1 | caller | evaluates the arguments and stores them in the new frame (or registers) |
| 2 | caller | stores the return address and its own frame pointer (the control link), then jumps to the callee |
| 3 | callee | saves the registers it will use, moves the frame pointer to the new frame, makes room for locals and temporaries |
| 4 | callee | runs its body |
| 5 | callee | places the return value, restores the registers and the old frame pointer from the control link |
| 6 | callee | jumps to the return address; the caller continues with the value |

Why split it? The caller is the only one who knows the arguments; the callee is the only one who knows how many locals it has. Fields whose size both sides know (parameters, control link, status) go in the middle of the frame, so each side can find them at fixed offsets from the frame pointer. Putting the work in the callee where possible also keeps the program small: a function called from 50 places has its setup code once, not 50 times.

### Make the mistakes happen

**Recursion that never stops.** Delete the `if (n <= 1)` test from `fact`. Every call pushes a new frame and none ever returns, so the stack grows until it reaches the limit the operating system gives it. On a Linux machine with an 8 MB stack, a test program whose frames each held a 100-byte local array got about 60,000 calls deep (the bare `fact`, with smaller frames, about 260,000) and then died with the shell printing `Segmentation fault`. The depth depends on the stack limit (`ulimit -s`) and the frame size. There is no friendly message; a crash deep inside a recursive function, with no obvious bad pointer, is the usual sign.
<!-- checked: how=run date=2026-11-29 ref="throwaway script scratch/ch7rev/rec.c, rec2.c: gcc 13.3, ulimit -s 8192; 100-byte array frame died at 58,000 (-O0) to 65,000 (-O2) calls, bare fact at 261,000; exit 139 Segmentation fault" h=939b65f8 -->

**Returning the address of a local.** `int *room(void) { int x = 5; return &x; }` hands back the room number after checking out. The next call will be given that same room and write over x. GCC refuses to let it pass quietly: it warns `function returns address of local variable [-Wreturn-local-addr]`, and GCC 13 even returns a null pointer instead, so the bug shows up as a crash rather than as a wrong number.

**Confusing control link and access link.** Control link: who **called** me (the run-time history). Access link: who **contains** me (the structure of the source text). They differ as soon as a function is called from somewhere other than its own parent (§7.4).

**Counting the wrong thing.** Counting the activation tree's nodes when the question asks for maximum stack depth, or the other way round.

**Check yourself**

<!-- q: idea=activation-tree type=apply wrong="number of calls equals stack depth" -->
1. For `fib(4)`, how many activations of fib happen in total, and what is the maximum number of fib frames on the stack at once?

<details>
<summary>Answer</summary>

Calls: C(n) = 1 + C(n−1) + C(n−2) with C(0) = C(1) = 1: C(2) = 3, C(3) = 5, C(4) = 1 + 5 + 3 = **9 activations**. The deepest path is fib(4) → fib(3) → fib(2) → fib(1) (or fib(0)): **4 frames** of fib at once. Many calls, shallow stack.

</details>

<!-- q: idea=activation-record type=decide -->
2. Which field lets the callee pop its frame and resume the caller: the control link or the link to the enclosing function's frame?

<details>
<summary>Answer</summary>

The **control link** (together with the saved return address). It points to the caller's frame, so restoring the frame pointer from it puts the caller's frame back on top. The other link is only for finding variables of enclosing functions.

</details>

<!-- q: idea=activation-tree type=predict -->
3. During `fib(4)`, the very last call of the whole run is executing. Which call is it, and which frames are on the stack, bottom to top?

<details>
<summary>Answer</summary>

Calls are made in preorder, so the last call is the rightmost leaf of the tree: fib(4)'s right child is fib(2), and fib(2)'s right child is **fib(0)**. The stack is **main, fib(4), fib(2), fib(0)**: only the path from the root. The whole fib(3) subtree, 5 calls, has already been pushed and popped.

</details>

## 7.3 Static scope and dynamic scope

### Which `x` did you mean?

A function uses a variable it did not declare. Somewhere there are two declarations of that name: a global one, and a local one inside some other function. Which one does the use refer to? There are two answers, both used by real languages, and every GATE paper eventually asks you to run a small program under both.

<!-- teaches: static-scope = static scope, lexical scope -->
**Static scope** (lexical scope): look in the **source text**. Go outward through the enclosing blocks and functions as they are *written*, and use the nearest declaration. C, Java, Python and almost every modern language use it. The compiler can resolve every name at compile time (Dragon Book 1.6.3).

<!-- teaches: dynamic-scope = dynamic scope -->
**Dynamic scope**: look at the **call history**. Go back through the chain of active calls, most recent first, and use the most recent declaration still alive. Old Lisps, Bash variables declared `local`, and Perl's `local` use it (Dragon Book 1.6.5).

In hotel terms (§7.2): a guest in room 304 calls out "where is the x?". Static scope answers from the building plan: the x belongs to whatever is printed on the plan around room 304, whoever happens to be staying elsewhere tonight. Dynamic scope answers from the guest book: walk back through the rooms checked into tonight, newest first, and take the first x you find. The picture stops being exact in one place: in most languages the building plan for a top-level function is just "the globals", so static scope is often a one-step search.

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

Walk it call by call. For each call of `show`, write the stack (bottom first), then where each rule finds `x`:

| Moment | Stack | Static: nearest x in the text around `show` | Dynamic: newest x on the stack | Printed (static / dynamic) |
|---|---|---|---|---|
| main calls show | main, show | global x = 10 | no x in show or main, so the global: 10 | 10 / 10 |
| main calls twice | main, twice (x = 20) | | | |
| twice calls show | main, twice (x = 20), show | global x = 10 | twice's x = 20 | 10 / 20 |

**Static scope.** `show` is written at the top level; the nearest `x` in the text around it is the global. It does not matter who calls it. Output: **`10 10`**.

**Dynamic scope.** The second time, the newest frame with an `x` below `show` is `twice`'s. Output: **`10 20`**.

You can see dynamic scope with your own eyes, because Bash variables declared `local` follow it. This is the same program in Bash (version 5.2):

<!-- code: id=bash-dynamic mode=fragment -->
```text
$ x=10
$ show() { echo -n "$x "; }
$ twice() { local x=20; show; }
$ show; twice; echo
10 20 
```

The `show` called from inside `twice` printed twice's local. In C the same program prints `10 10`.

### Change one thing: assign instead of declare

Delete the word `int` in `twice`, so it reads `x = 20;`, and call `show()` once more at the end of main. Now there is only one `x` in the whole program, the global. `twice` changes it to 20, and every later `show` sees 20. Output: **`10 20 20`** under both rules. The rules only disagree when **two declarations of the same name** are alive and compete. An assignment is not a declaration; it changes whichever x the rule finds, and here both rules find the same one.

### A harder one: assignment under dynamic scope

Now a function *writes* a non-local variable:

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

| Moment | Stack | Static: p's `a` is | Dynamic: p's `a` is |
|---|---|---|---|
| main calls q | main, q (a = 5) | | |
| q calls p | main, q (a = 5), p | the global: 1 → 2 | q's a: 5 → 6 |
| q prints its a | main, q | q's a is still 5 | q's a is 6 |
| main prints a | main | the global, 2 | the global, never touched: 1 |

**Static**: `p` changes the global a to 2; `q` prints its own local a, 5; main prints 2. Output **`5 2`**.

**Dynamic**: `p` is called from `q`, so `a` in `p` means `q`'s a: it becomes 6. `q` prints 6; the global is untouched; main prints 1. Output **`6 1`**. The Bash version of this program printed `6 1` too.

Under dynamic scope, `p` reached *into another function's room* and changed its local variable, without that variable being passed to it. That is the power and the danger of dynamic scope in one line.

Change one thing again: main also calls `p()` directly, after `q()` and before its print. Static: the first call made the global 2, the direct call makes it 3: output **`5 3`**. Dynamic: the call from q changed q's a to 6; the direct call from main finds no a in p or main, so it changes the global from 1 to 2: output **`6 2`**. The same function, called twice, changed two different variables.

### An exam-style numerical

```c
int x = 1, y = 2;
void f() { printf("%d ", x + y); }
void h() { int y = 20; f(); }
void g() { int x = 10; f(); h(); }
int main() { g(); h(); }
```

Three calls of `f`. Write the stack for each, then search it:

| Call of f | Stack | Static x, y | Dynamic x, y | Printed (static / dynamic) |
|---|---|---|---|---|
| 1st, from g | main, g (x = 10), f | 1, 2 | g's x = 10, global y = 2 | 3 / 12 |
| 2nd, from h called by g | main, g (x = 10), h (y = 20), f | 1, 2 | g's x = 10, h's y = 20 | 3 / 30 |
| 3rd, from h called by main | main, h (y = 20), f | 1, 2 | global x = 1, h's y = 20 | 3 / 21 |

Static output **`3 3 3`**; dynamic output **`12 30 21`**. Notice the second row: under dynamic scope, `x` and `y` were found in two *different* frames. Each name is searched for separately, and the search for `x` simply walked past `h`, which has no `x`.

> **GATE radar.** For "what does this print under static / dynamic scope?", draw the stack at each use of a non-local name and search it. Static: ignore the stack, look at where the function is written. Dynamic: search from the top of the stack down, one name at a time.

### How each is implemented, and why static won

- **Static scope**: the compiler knows at compile time which declaration each use means. For a global it is a fixed address; for a local, a fixed offset in the current frame (§7.2). Only languages with functions written inside functions need more: a pointer to the right frame of the enclosing function, followed at run time (§7.4).
- **Dynamic scope**: the declaration depends on who called whom, which is only known at run time. Either search the stack from the top for the most recent binding of the name (**deep access**: slow lookups, cheap calls), or keep one "current value" slot per name, and on entering a function that declares the name save the old value and put the new one in, restoring it on return (**shallow access**: fast lookups, more work per call).

Static scope won because a reader, and a compiler, can tell what a name means by reading the function and the text around it. Under dynamic scope the meaning of `show` depends on every possible caller, so it cannot be understood or type-checked on its own, and a helper can quietly change a local of whoever called it, as `p` did to `q`. The price static scope pays is small: the access links of §7.4, and only for nested functions.

### Where it goes wrong

- **Following the text under dynamic scope.** Under dynamic scope the place a function is written does not matter at all; only the stack does.
- **Searching the caller of the definer.** Under dynamic scope you search the frames that are on the stack *now*, newest first, not the function where `show` was defined.
- **Treating an assignment as a declaration.** `x = 20;` without a type declares nothing; it changes the x the rule finds.
- **Searching for two names together.** Each non-local name is searched for on its own; x and y may come from different frames.

**Check yourself**

<!-- q: idea=dynamic-scope type=predict wrong="dynamic scope follows the text" -->
1. In the classic program, add `void three() { int x = 30; twice(); }` and call `three()` from main after `twice()`. What does that call print under each rule?

<details>
<summary>Answer</summary>

Static: `show` always sees the global: **10**. Dynamic: the chain is main → three (x = 30) → twice (x = 20) → show. The most recent x is twice's: **20**. Under dynamic scope, `three`'s x is hidden by `twice`'s. The full outputs are `10 10 10` and `10 20 20`.

</details>

<!-- q: idea=static-scope type=predict -->
2. In the exam-style program, `h` is changed to `void h() { y = 20; f(); }` (assignment, no declaration). Predict both outputs.

<details>
<summary>Answer</summary>

Now there is one y, the global, and the first call to h sets it to 20 for good. Static: f sees global x and y. Call 1: 1 + 2 = 3. Call 2: y is now 20, so 21. Call 3: 21. Output **`3 21 21`**. Dynamic: x is still found in g when g is on the stack. Call 1: 10 + 2 = 12. Call 2: 10 + 20 = 30. Call 3 (g has returned): 1 + 20 = 21. Output **`12 30 21`**: unchanged, because in calls 2 and 3 f still finds y = 20 (now the global, which h set).

</details>

<!-- q: idea=dynamic-scope type=decide -->
3. A program's helper `log()` reads a variable `level` that it does not declare. Under which scoping rule can a caller change what `log()` prints by declaring its own `level`, and why is that considered risky?

<details>
<summary>Answer</summary>

Under **dynamic scope**: `log()` finds the most recent `level` on the stack, so any caller that declares one changes its behaviour. It is risky because nobody reading `log()` alone can tell which `level` it will use, and a caller can change it by accident just by choosing the same name for one of its own locals.

</details>

## 7.4 Reaching non-local names: access links and displays

<!-- teaches: access-link = nesting depth, access link -->
In languages with **nested functions** (Pascal, ML, JavaScript, Python), a function may use variables of the function it is written inside. Under static scope, how does running code find the right frame, given that recursion may have put many frames of the outer function on the stack (Dragon Book 7.3)?

Give each function a **nesting depth**: top-level functions have depth 1, a function written inside a depth-1 function has depth 2, and so on. Each frame stores an **access link** pointing to the most recent frame of the function that *textually* encloses it. This is the "link to the enclosing function's frame" of §7.2.

Rule: code in a function at depth n_p that uses a variable x declared at depth n_x follows **n_p − n_x access links**, then reads x at its known offset in that frame. The number of links is known at compile time; only the target frame is found at run time.

### One run, two chains

Take the Dragon Book's sorting program, cut down (Dragon Book 7.3.5):

```text
sort            depth 1, declares the array a
  exchange      depth 2, uses a
  quicksort     depth 2, recursive, declares n
    partition   depth 3, uses a and n, calls exchange
```

Run `sort`, which calls `quicksort` three times recursively, then `partition`, which calls `exchange`. The two chains of links, from the top frame down (as a simulation of the run printed them):

```text
control links:  exchange → partition → quicksort → quicksort → quicksort → sort → main
access links:   exchange → sort
                partition → quicksort (the newest one) → sort
```

`partition` (depth 3) reads `n` (depth 2) by following 3 − 2 = **1** link, to the newest quicksort frame, and reads `a` (depth 1) by following 3 − 1 = **2** links. `exchange` (depth 2) reads `a` with 2 − 1 = **1** link, straight to sort's frame, skipping the four frames in between. The control link says who called; the access link says who contains.

When setting up a call, the caller computes the new frame's access link. If the callee is at depth n_q and the caller at depth n_p: when n_q = n_p + 1 (calling a function nested directly inside), the link is the caller's own frame; otherwise follow n_p − n_q + 1 links from the caller and use that frame. `partition` (3) calling `exchange` (2): 3 − 2 + 1 = 2 links, partition → quicksort → sort. That is exactly where exchange's access link pointed.

<!-- teaches: display = display -->
### Displays

Following a chain of links costs one memory access per link. A **display** is an array d[1], d[2], ... where d[i] points to the most recent active frame at nesting depth i. To reach a variable at depth i, read d[i]: **one** access, however deep the nesting. On a call to a function at depth i, save the old d[i] in the new frame and set d[i] to the new frame; restore it on return (Dragon Book 7.3.8). In the run above, while `exchange` runs, d[1] is sort's frame and d[2] is exchange's own; the quicksort frames are hidden behind it, saved, until exchange returns.

The usual mistake is to count links with stack positions ("exchange is 5 frames above sort, so 5 links"). The count comes from the source text, depth minus depth, never from the stack.

**Check yourself**

<!-- q: idea=access-link type=apply -->
1. A function at depth 4 reads a variable declared at depth 2 and another declared at depth 4. How many access links does it follow for each? With a display?

<details>
<summary>Answer</summary>

Depth-2 variable: 4 − 2 = **2 links**. Depth-4 variable (its own local): **0 links**. With a display: one lookup of d[2] for the first, and its own frame pointer for the second.

</details>

## 7.5 Parameter passing

### What exactly does `f` receive?

`f(a[i])`: what exactly does f receive? A copy of the value, the address of `a[i]`, or the expression `a[i]` itself to be evaluated later? The answer changes what the program prints, and that makes for the best numerical questions in this chapter (Dragon Book 1.6.6).

Terms: the **actual parameter** is what the caller writes (`a[i]`); the **formal parameter** is the name in the function (`x`). In the frame of §7.2, the caller fills the "actual parameters" slot before the jump. The four methods differ only in *what* it puts in that slot, and *when* things are copied back.

Picture lending a recipe book to a friend. You can hand them a photocopy of the page (whatever they scribble stays on the copy). You can hand them the book itself (their scribbles are in your book at once). You can hand them a photocopy and, when they give it back, paste their copy over your page (their scribbles arrive, but only at the end). Or you can hand them a note saying "the book on shelf i", so they walk to the shelf every time they need it, and if someone changes i in between, they read a different book. Those are the four methods, in order. The picture is exact enough to trust; it only hides who pays: every walk to the shelf is code that runs.

<!-- teaches: call-by-value = call by value -->
### Call by value

The actual is evaluated and its **value is copied** into the formal. Changes to the formal stay inside the callee. C and Java (for primitives, and for references themselves) do this. The slot holds a number.

<!-- teaches: call-by-reference = call by reference, aliasing -->
### Call by reference

The **address** of the actual is passed; the formal is another name for the caller's variable. Every change is instantly visible to the caller. C++ `int&` and Fortran do this. The slot holds an address, and every use of the formal in the callee goes through it. If the actual is an expression like `i + 1`, which has no address, the compiler puts its value in a temporary and passes the temporary's address. Two names for one location is called **aliasing**, and it causes the surprises.

<!-- teaches: call-by-value-result = call by value-result, copy-restore -->
### Call by value-result (copy-restore)

The value is copied **in** at the call, the callee works on its private copy, and at return the final value is copied **out** to the actual's location. It behaves like reference unless there is aliasing or the callee touches the variable by another name. Ada `in out` parameters may work this way. The slot holds a value, and the caller also keeps the address to copy back to.

<!-- teaches: call-by-name = call by name, thunk -->
### Call by name

The actual is **not evaluated** at the call. It is substituted textually for the formal, as if the function body were rewritten with the actual's text, and re-evaluated **every time** the formal is used (in the caller's environment). It is implemented with a small hidden function called a **thunk**, which computes the actual's address when called; the slot holds a pointer to the thunk. Algol 60 had it; macros behave similarly.

The smallest program that shows the difference: `f(a[i])` with i = 1 and a = {0, 10, 20, 30}, where f does `print x; i = i + 1; print x`. Under value, reference and value-result the output is `10 10`: x was tied to a[1] at the call. Under name it is `10 20`: the second `print x` evaluates `a[i]` again, and i is now 2.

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

Walk it once per method. Before the call, i = 1, a[1] = 10, a[2] = 20 in every case.

**Value.** At the call, `a[i]` is evaluated: a[1] = 10, so x = 10 in p's frame. `i = i + 1` makes the global i 2. `x = x + 5` makes x 15, in p's frame only. p returns and its frame is popped, x and all. Result: i = 2, a[1] = 10, a[2] = 20.

**Reference.** At the call, the address of `a[i]` is computed: the address of a[1]. `i = i + 1` makes i 2, but x still holds a[1]'s address, worked out at the call. `x = x + 5` reads a[1] (10) and writes 15 into a[1]. Result: i = 2, a[1] = 15, a[2] = 20.

**Value-result.** At the call, x = 10 is copied in and the address of a[1] is noted. i becomes 2, x becomes 15 privately. At the return, 15 is copied out to the noted address, a[1]. Result: same as reference.

**Name.** Nothing is evaluated at the call; x means "the text `a[i]`". `i = i + 1` makes i 2. `x = x + 5` becomes `a[i] = a[i] + 5`, and with i = 2 now, that is a[2] = 20 + 5 = 25. Result: i = 2, a[1] = 10, a[2] = 25.

| Method | What happens | i | a[1] | a[2] |
|---|---|---|---|---|
| Value | x = 10 (copy); i = 2; x = 15 (copy only) | 2 | 10 | 20 |
| Reference | x is a[1]; i = 2; a[1] = 15 | 2 | 15 | 20 |
| Value-result | x = 10; i = 2; x = 15; copied out to a[1] (address fixed at call) | 2 | 15 | 20 |
| Name | x means `a[i]`; i = 2; `a[i] = a[i] + 5` is a[2] = 25 | 2 | 10 | 25 |

Call by name is the odd one: because `a[i]` is evaluated *after* i changed, it hits a different element. For value-result, the copy-out address is usually computed at the call; if a question says it is computed at return, the 15 is copied to a[2] instead, giving a[1] = 10 and a[2] = 15. Read the question. All four rows, and that copy-at-return variant, were checked by running a small simulator of the four methods.

### Change one thing: pass the same variable twice

```c
int a = 1;
void f(int x, int y) { x = x + 1; y = y + 10; }
main: f(a, a); print a;
```

- **Reference**: x and y are both a. a = 2, then a = 12. Prints **12**.
- **Value-result**: x = 1, y = 1 (copies). x = 2, y = 11. Copy out x then y (left to right): a = 2, then a = 11. Prints **11**.
- **Value**: prints **1**.
- **Name**: x and y both mean the text `a`, so it behaves like reference here: prints **12**.

This is the test that separates reference from value-result. Without aliasing they agree; with it, reference sees each change at once, while value-result works on two private copies and the last copy out wins.

### An exam-style numerical

```c
int x = 5;
void P(int y) { y = y + 1; x = x + y; print(x, y); }
main: P(x); print(x);
```

| Method | Inside P | P prints | main prints |
|---|---|---|---|
| Value | y = 5 → 6; x = 5 + 6 = 11 | 11 6 | 11 |
| Reference | y is x: x = 6; then x = 6 + 6 = 12 | 12 12 | 12 |
| Value-result | y = 5 → 6; x = 5 + 6 = 11; at return y (6) is copied out to x | 11 6 | 6 |
| Name | y means `x`: same as reference | 12 12 | 12 |

Look at value-result: P printed 11, and then main printed 6. The copy-out at return overwrote the global's 11 with y's 6. A question that asks only for main's output, and offers 11, 12 and 6 as options, is testing exactly this.

> **GATE radar.** Make a column for every variable, run the callee line by line, and decide for each line which *location* it writes. Under reference, the formal's location is fixed at the call. Under name, work it out again on every use. Under value-result, do nothing to the caller until the return, then copy out in parameter order.

### Why four methods, and what each costs

Call by value is the safe default: the callee cannot damage the caller's variables. Its cost is the copy, which matters for a large structure; that is why C passes arrays as a pointer to their first element. Call by reference avoids the copy and lets a function return several results, at the price of aliasing: inside f, writing x may silently change y. Value-result keeps reference's "results come back" without aliasing during the call, and it suits cases where the callee cannot reach the caller's memory directly; its cost is surprising answers when the same variable is passed twice. Call by name lets one actual stand for a whole computation that changes as the callee runs, which is clever, but every use runs a thunk, and as the practice shows, even a swap cannot be written correctly with it. Those surprises are why call by name is now mainly of historical interest (Dragon Book 1.6.6).
<!-- checked: how=source date=2026-11-29 ref="Dragon Book 1.6.6, p. 35: call-by-name used in Algol 60, 'primarily of historical interest', 'not favored today'" h=cf4f05ff -->

### Where it goes wrong

- **Evaluating a call-by-name actual once at the start.** It is re-evaluated at **each use**; the `10 20` example is the quickest check.
- **Computing a reference's address too late.** Under reference the address of `a[i]` is taken at the call; later changes to i do not move it.
- **Forgetting the copy-out order** when the same variable is passed twice under value-result: the last copy wins.
- **Forgetting the copy-out at all** in value-result: the exam-style numerical above gives 11 instead of 6.
- **Saying "Java is call by reference for objects".** Java passes the reference **by value**: you can change the object, but assigning a new object to the formal does not change the caller's variable.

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

<!-- q: idea=call-by-value-result type=predict wrong="value-result always equals reference" -->
3. `int g = 5; void h(int x) { x = x * 2; g = g + 1; }` called as `h(g)`. Final g under value, reference, value-result.

<details>
<summary>Answer</summary>

- Value: x = 10 (copy); g = 6. **g = 6**.
- Reference: x is g: g = 10; then g = 11. **g = 11**.
- Value-result: x = 5; x = 10; g = 6; at return, copy x (10) out to g. **g = 10**: the copy-out overwrites the increment.

</details>

## 7.6 The heap and garbage collection

<!-- teaches: heap-allocation = first fit, best fit, fragmentation -->
Data that must outlive the function that created it (a node of a linked list, an object returned to the caller) cannot live on the stack. It lives on the **heap**, managed by a memory manager with two operations: allocate a block of a given size, and free it (Dragon Book 7.4).

Free memory is kept as a list of **holes**. To allocate n bytes:

- **First fit**: take the first hole big enough. Fast.
- **Best fit**: take the smallest hole big enough. Wastes less, but leaves tiny useless holes.
- **Next fit**: like first fit, but continue from where the last search stopped.

**Fragmentation**: after many allocations and frees, free memory is scattered in small holes, so a large request can fail even though the total free memory is enough. Freed neighbouring holes are merged (**coalesced**) to fight it.

Watch it happen. The holes are 100, 500, 200, 300 and 600 bytes, in that order, and requests arrive for 212, 417, 112 and 426 bytes:

| Request | First fit takes | Holes after | Best fit takes | Holes after |
|---|---|---|---|---|
| 212 | 500 (288 left) | 100, 288, 200, 300, 600 | 300 (88 left) | 100, 500, 200, 88, 600 |
| 417 | 600 (183 left) | 100, 288, 200, 300, 183 | 500 (83 left) | 100, 83, 200, 88, 600 |
| 112 | 288 (176 left) | 100, 176, 200, 300, 183 | 200 (88 left) | 100, 83, 88, 88, 600 |
| 426 | **fails** | 959 bytes free in total, no hole of 426 | 600 (174 left) | 100, 83, 88, 88, 174 |

First fit carved up the big holes early and had nothing left for 426, though 959 bytes were free: that is fragmentation. Best fit saved the 600 for the request that needed it, at the price of three slivers of 83 to 88 bytes that few requests will ever fit. Neither wins every time; change the order of the requests and the result can flip.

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

<!-- q: idea=activation-record type=apply look="Bash's own help: help ulimit" -->
**Task 3 (find it yourself).** Every call of §7.2 takes a room in the stack, and the stack has a size limit set by the operating system. Find, using only your shell's own help (`help ulimit` in Bash), the option that shows the maximum stack size and the unit it is reported in. Run it. If each frame of `fact` takes 64 bytes, roughly how deep can `fact` recurse before the crash of §7.2?

<details>
<summary>Answer</summary>

`help ulimit` lists `-s` as "the maximum stack size" and says values are in 1024-byte increments. `ulimit -s` printed `8192` on the Linux machine used for this book: 8192 × 1024 = 8,388,608 bytes, and 8,388,608 / 64 = 131,072 frames, so roughly 130,000 calls deep (a little less, since main and the C library use some stack too). Your number may differ: the limit is a setting, and some systems print `unlimited`.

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
