# From Zero to Viva — the complete guide to the xv6 MLFQ scheduler assignment

> **Who this is for:** someone who has never studied operating systems. Every idea is explained with a simple picture first, then the real name, then how it shows up in *our* code. If you read it top to bottom you can pass the viva. If you only have an hour before the viva, read **Part 0**, **Part 8**, **Part 10**, **Part 11** and **Part 13**.

---

# Part 0 — The whole assignment in 60 seconds

**The situation.** Your computer has one "brain" (the CPU) but runs many programs at once. Something has to decide *which program gets the brain right now*. That "something" is the **scheduler**, and it is a part of the **operating system (OS)**.

**xv6** is a tiny teaching operating system. Its scheduler is very simple: it gives every program a turn, one after another, in a circle (called **round-robin**).

**The problem with round-robin:** it treats a program that needs the CPU for *a few microseconds and then waits for the disk* the same as a program that wants the CPU *all the time*. So the quick, waiting-for-disk program gets stuck in the queue behind the greedy one and feels very slow.

**What the teacher asked you to do:**

1. Set up xv6 and make it run (QEMU + RISC-V tools). Measure it as it is (the **baseline**).
2. Replace the round-robin scheduler with a smarter one called **MLFQ** (Multi-Level Feedback Queue), and add a new **system call** `getprocinfo` that tells you facts about a process (how much CPU it used, how often it was scheduled…).
3. Write two small programs: one that **uses the CPU a lot** (CPU-bound) and one that **does lots of file I/O** (I/O-bound).
4. Run them *together* on the old scheduler and on the new scheduler. Measure. **Write a report** explaining *why* the results differ and what it teaches about how an OS design choice affects application performance.

**What you got:** all of that, already built and tested. One command (`bash tools/run_all.sh`) runs everything on your laptop and prints `ALL CHECKS PASSED - SUCCESS` if it works.

**The one-sentence result:** *the same two programs, only the scheduler changed — the I/O-bound program finished many times faster under MLFQ, while the CPU-bound program lost only a few percent.*

---

# Part 1 — The computer from scratch

## 1.1 The four main parts

Imagine a **kitchen**:

| Computer part | Kitchen picture | What it really does |
|---|---|---|
| **CPU** | the one cook | executes instructions, one tiny step at a time |
| **Memory (RAM)** | the counter space | holds what the cook is working on right now; fast, but forgets when power goes off |
| **Disk** | the pantry/storage room | holds files permanently; **very slow** compared to the cook |
| **Operating system** | the kitchen manager | decides who uses the cook, the counter and the pantry, so the programs don't fight |

## 1.2 Program vs process

* A **program** is a recipe written on paper: a file sitting on the disk (for example `cpubound`). It does nothing by itself.
* A **process** is a recipe *being cooked right now*: the program loaded into memory, with its own "current step", its own data, its own open files. If you run the same program twice you get two processes.

In xv6 each process has an entry in a table of 64 slots (`NPROC = 64`). The entry is a C structure called **`struct proc`** (file `kernel/proc.h`). It stores: the process id (**pid**), its **state**, its memory, and — thanks to us — its **queue number**, how many ticks it used, and so on.

## 1.3 Kernel mode vs user mode (why "system call" exists)

The CPU has two privilege levels.

* **User mode** — where normal programs run. They are *not allowed* to touch the disk or other programs directly (imagine customers not allowed in the kitchen).
* **Kernel mode** — where the OS runs. It can do everything.

When a user program needs something only the OS can do (read a file, create a process, ask for information) it makes a **system call**: it "rings the kitchen bell" and the CPU jumps into the kernel. `open`, `write`, `fork`, `exec`, `getpid` are system calls. **`getprocinfo` is the system call *you* added.**

---

# Part 2 — Many programs, one CPU

## 2.1 Multitasking is a trick

With one CPU, only **one** process can truly run at any instant. The OS creates the illusion of "everything runs at once" by switching between processes extremely fast — like one cook rapidly rotating between several pots, giving each a few stirs.

## 2.2 The timer interrupt: the kitchen alarm clock

How does the OS get control back from a program that never stops (like an endless loop)? The hardware has a **timer** that rings an alarm at fixed intervals. The ring is called a **timer interrupt**. It forces the CPU out of the user program and into the kernel, which can then decide: "time's up, next process!"

In xv6 the timer rings every **1,000,000 cycles of a 10 MHz clock = 0.1 second = 100 ms**. That interval is one **tick**. *Remember: **1 tick = 100 ms**. Every number of "ticks" in your results divides by 10 to give seconds.*

## 2.3 Time slice (quantum)

The amount of CPU time a process may use before the OS may take the CPU away is its **time slice** or **quantum**. In original xv6 the slice is 1 tick. In our MLFQ the slice depends on the queue (2, 4 or 8 ticks).

## 2.4 Context switch

Taking the CPU from process A and giving it to process B is a **context switch**. The OS must save A's registers (its "bookmark"), load B's registers, and continue B where B stopped. In xv6 that is the assembly function **`swtch`**. A context switch costs a little time (so too many of them is a small overhead — remember this for the results!).

## 2.5 Process states

At any moment a process is in one of these states (this is the `state` field of `struct proc`):

| State | Meaning | Kitchen picture |
|---|---|---|
| `UNUSED` | table slot is empty | empty stove |
| `RUNNABLE` | ready to run, **waiting for the CPU** | pot is ready, waiting for the cook |
| `RUNNING` | on the CPU right now | cook is stirring it |
| `SLEEPING` | waiting for something (disk, a pipe, a timer) | pot is waiting for the oven timer |
| `ZOMBIE` | finished, waiting for its parent to collect the result | finished dish waiting to be picked up |

```
            fork()                scheduler picks it
 UNUSED ───────────► RUNNABLE ─────────────────────► RUNNING
                        ▲  ▲                           │  │  │
        wakeup (I/O done)│  └───── timer tick: yield ──┘  │  │ exit()
                        │                                 │  ▼
                     SLEEPING ◄───── waits for I/O ──────┘ ZOMBIE
```

## 2.6 CPU-bound vs I/O-bound — the two characters of this assignment

Programs behave in one of two typical ways:

| | **CPU-bound** ("the greedy one") | **I/O-bound** ("the polite one") |
|---|---|---|
| Does | heavy calculation, e.g. counting primes | lots of waiting: read/write files, wait for a key press |
| CPU use | uses **every** moment it is given | uses **a tiny bit**, then goes to SLEEPING until the disk answers |
| Example | video encoding, our `cpubound` | a text editor, a database, our `iobound` |

The polite one does a few microseconds of work and then waits. While it waits, the CPU can serve somebody else. When the disk answers, the polite process becomes RUNNABLE again — **and now it needs the CPU quickly**, otherwise the disk sits idle and the whole job drags on.

> **Key idea of the whole assignment:** an I/O-bound process should get the CPU *immediately* when it wakes up, because it will use it for only a moment and then give it back. A good scheduler notices which processes are polite and serves them first.

---

# Part 3 — Scheduling: how to choose who runs

## 3.1 What makes a scheduler good?

| Goal | Meaning |
|---|---|
| **Response time** | how long until a process that wants the CPU gets it |
| **Turnaround/completion time** | how long from start to finish |
| **Throughput** | how much total work is done per second |
| **Fairness / no starvation** | nobody waits forever |

These goals pull against each other. That is the "complex engineering" part of the assignment.

## 3.2 Round-Robin (the original xv6 scheduler)

Rule: *everybody takes turns, in order, each for one time slice.*

Picture: a circle of kids on a swing; each gets one minute, then the next. Simple and fair.

**Its weakness, as a timeline** (H = greedy hog, I = polite I/O process; each box = 1 tick = 100 ms):

```
Round-Robin:      time →
CPU runs:  | H | I | H | H | I | H | H | I | H |
                ▲                ▲
   I asks for the disk, goes to sleep.  Disk answers a moment later,
   but I must wait until its turn comes round again — a whole tick or more.
```

Every time `I` finishes a disk operation it joins the back of the line behind `H`. `I` does ~15 small disk steps per iteration, so these waits add up to a huge delay although `I` needs almost no CPU.

## 3.3 MLFQ — Multi-Level Feedback Queue

**Idea:** *don't ask the program what it is — watch what it does, and rearrange the queue accordingly.* "Feedback" means: the scheduler learns from the program's behaviour.

There are several **queues**, each with a priority. In our code there are **3**: **Q0 (highest) → Q1 → Q2 (lowest)**. A process sits in exactly one queue at a time.

The rules (these are the *exact* rules the teacher listed, plus two extras):

| # | Rule | Why |
|---|---|---|
| 1 | **Always run a process from the highest non-empty queue.** | important/polite processes first |
| 2 | **Inside one queue, take turns** (round-robin). | fairness among equals |
| 3 | **A new process starts in the highest queue (Q0).** | give everyone a chance to prove they're polite |
| 4 | **If a process uses its whole time slice, demote it one queue.** | it's greedy → it goes down |
| 5 | **If a process gives up the CPU before its slice ends (e.g. to wait for I/O), it stays where it is.** | polite → keeps its high priority |
| 6 *(extra, standard MLFQ)* | **Every 100 ticks, move everyone back to Q0 ("priority boost").** | stops starvation and lets a process that changed behaviour recover |
| 7 *(extra, ours)* | **If a device interrupt (disk finished) wakes a higher-priority process, take the CPU from the running one right away.** | otherwise the polite process still has to wait for the next tick, and MLFQ would barely help |

**The same timeline under MLFQ:**

```
MLFQ:      time →
H's queue:  Q0 → Q1 → Q2 → Q2 → Q2 ...          (H keeps using whole slices → sinks)
I's queue:  Q0   Q0   Q0   Q0   Q0 ...          (I always blocks early → stays on top)

CPU runs:  | H | H | I | H | I | H | I | ...
                     ▲
        I's disk finished → I is in Q0, H is in Q2 → I takes the CPU IMMEDIATELY.
```

After a few ticks the greedy process is in Q2 and the polite process in Q0. From then on, whenever `I` is ready, it wins. That is why `I` finishes so much faster.

## 3.4 Worked example (do this on paper — vivas love it)

Slices: Q0 = 2 ticks, Q1 = 4 ticks, Q2 = 8 ticks. Process H is a pure hog.

| Tick | What happens to H |
|---|---|
| 1 | H runs in Q0, used 1 of 2 ticks |
| 2 | H used 2 of 2 → **whole slice used → demoted to Q1** |
| 3–6 | H runs in Q1: 4 ticks = whole slice → **demoted to Q2** |
| 7 → | H stays in Q2 (lowest; can't go lower) |
| 100 | **boost**: H back to Q0; it falls to Q2 again after 6 more ticks |

→ That is exactly what the `mlfqtest` table shows: `Q0 → Q2 within 10 ticks`, back to `Q0` at tick 100, `Q2` again by tick 110.

## 3.5 The weakness you must be able to admit

A clever program can **cheat**: if it sleeps for a tiny moment right *before* its slice ends, rule 5 says "polite!" and it keeps the high priority forever. (Real systems fix this by adding up the total time used at a level.) Mentioning this in the viva shows you really understand the design.

---

# Part 4 — The tools: xv6, RISC-V, QEMU, WSL

| Name | What it is, simply |
|---|---|
| **xv6** | a small teaching OS from MIT (about 10,000 lines). Real enough to have processes, files, system calls; small enough to read. |
| **RISC-V** | the *type of CPU* xv6 is written for (like "Intel" or "ARM", but open and simple). |
| **QEMU** | a program that **pretends to be a RISC-V computer**, so you can boot xv6 on your normal laptop. `make qemu` starts it. |
| **riscv64-linux-gnu-gcc** | the **cross-compiler**: runs on your laptop but produces code for the RISC-V CPU. |
| **WSL** | Windows Subsystem for Linux — a Linux terminal inside Windows, where the above tools run. |
| **make / Makefile** | the build script: "compile these files, then pack the programs into a disk image". |
| **`fs.img`** | the virtual disk image holding all programs (`cat`, `ls`, `cpubound`, …). |
| **`kernel/kernel`** | the compiled operating system itself. |

**What `make qemu` really does:** compile the kernel → compile all user programs → pack them into `fs.img` → start QEMU with `kernel/kernel` as the OS and `fs.img` as the disk → you get the xv6 prompt `$`.

**Leaving QEMU:** press **Ctrl-A**, release, then press **X**.

---

# Part 5 — The assignment, task by task, and what we did

## 5.1 The teacher's document, decoded

| Words in the document | Plain meaning |
|---|---|
| **CLO 3** | "Course Learning Outcome 3": be able to *build* OS components. |
| **CPA1 / CPA2 / CPA3** | "Complex Problem Attributes": the problem has no obvious solution (CPA1), mixes conflicting issues like speed vs fairness (CPA2), and goes beyond what you've seen before (CPA3). It is just the university's way of labelling "this is a hard, open-ended task". |
| **Environment Setup** | install QEMU + RISC-V toolchain, make xv6 boot. |
| **Baseline Compilation** | run unmodified xv6 and measure → our `SCHED=RR` build. |
| **MLFQ with ≥ 3 levels** | our Q0, Q1, Q2. |
| **Processes start at the highest priority** | rule 3 (`allocproc` sets `priority = 0`). |
| **Uses entire time slice → demoted** | rule 4 (`timer_yield`). |
| **Yields the CPU (e.g., I/O) → keeps priority** | rule 5 (`sleep`). |
| **`getprocinfo(int pid)`** | our new system call. |
| **CPU-bound application** | `user/cpubound.c`. |
| **I/O-bound application** | `user/iobound.c`. |
| **Functional Testing** | `user/proctest.c` (PASS/FAIL checks). |
| **Benchmark Execution — run both simultaneously on both schedulers** | `user/bench.c` + the `SCHED=RR` / `SCHED=MLFQ` switch. |
| **Performance Report** | compare completion time & CPU ticks; explain *why* MLFQ treats the two differently; conclude how the scheduler influences application design. |

## 5.2 The grading rubric and where each row is satisfied

| Rubric row | Where it is satisfied | How you prove it in the demo |
|---|---|---|
| **1. Scheduler logic & correctness** | `kernel/proc.c` (`scheduler`, `timer_yield`, `sleep`, `priority_boost`) | `mlfqtest 130`: hog Q0→Q2, boost at ~100, interactive stays Q0 |
| **2. Kernel integration & stability** | new code follows xv6 patterns (locks, `#ifdef`, same style); system call wired through 6 standard files | `proctest long` passes; `usertests` (in `--full`) passes on 1 and 3 CPUs, no panic |
| **3. Test application design** | `cpubound.c` never sleeps; `iobound.c` is dominated by disk waits | `bench` shows opposite behaviour of the two (queue and CPU ms) |
| **4. Functional demonstration** | `mlfqtest`, `bench` on both kernels | show MLFQ vs RR numbers side by side |
| **5. Code quality & readability** | comments on every new function, consistent C style, no warnings (`-Wall -Werror`) | open `kernel/proc.c` and read the comments |

## 5.3 Note on the system-call signature (be ready for this!)

The document writes `getprocinfo(int pid)`. A system call can return only **one number** (in xv6, one 64-bit value). But we need to return *many* numbers (ticks, times scheduled, queue…). So ours is:

```c
int getprocinfo(int pid, struct procinfo *info);   // 0 = success, -1 = error
```

The first argument is the pid the teacher asked for; the second is "a box in the user program where the kernel may put the answer". The kernel fills the box with `copyout`. This is the standard UNIX way (the same as `stat(path, &st)`).


---

# Part 6 — What we built, piece by piece (the code walkthrough)

> Open `kernel/proc.c` next to this part. Every function below has comments in the source. Line numbers drift, so search by function name.

## 6.0 Map of all changes

```
kernel/procinfo.h   NEW   NQUEUE=3, BOOST_TICKS=100, struct procinfo (the answer of the syscall)
kernel/proc.h       EDIT  struct proc gets: priority, slice_ticks, sched_count, cpu_ticks, cpu_cycles, ctime, ticks_at_level[3]
kernel/proc.c       EDIT  scheduler() rewritten; timer_yield(); priority_boost(); boost_due(); higher_priority_waiting();
                          kgetprocinfo(); allocproc() initialises fields; sleep() resets slice; procdump() shows queue
kernel/trap.c       EDIT  timer interrupt -> timer_yield();  device interrupt -> maybe preempt
kernel/syscall.h    EDIT  #define SYS_getprocinfo 23
kernel/syscall.c    EDIT  table entry  [SYS_getprocinfo] = sys_getprocinfo
kernel/sysproc.c    EDIT  sys_getprocinfo()  (reads the arguments)
kernel/defs.h       EDIT  declarations of the new kernel functions
user/usys.pl        EDIT  entry("getprocinfo")  -> generates the user-side stub
user/user.h         EDIT  declaration int getprocinfo(int, struct procinfo*);
Makefile            EDIT  SCHED=RR|MLFQ switch;  new programs added to UPROGS
user/cpubound.c  iobound.c  bench.c  mlfqtest.c  proctest.c    NEW test programs
```

## 6.1 The switch: `SCHED=RR` or `SCHED=MLFQ`

In the `Makefile`:

```make
SCHED ?= MLFQ
CFLAGS += -DSCHED_$(SCHED)
```

`-DSCHED_MLFQ` defines a name for the compiler. In `proc.c`, code wrapped in `#ifdef SCHED_MLFQ … #else … #endif` is compiled **only** for that choice. So **one source tree builds two different kernels**: the original round-robin (`SCHED=RR`) and the new MLFQ. That is how we get a fair "before/after" comparison with the identical test programs.

> **Why `make clean` when you switch?** `make` only recompiles files that *changed*. Changing a compiler flag doesn't change any file, so without `make clean` it would reuse the old compiled files. (Classic viva question.)

## 6.2 New fields in `struct proc` (kernel/proc.h)

```c
int    priority;                  // current queue: 0 (highest) .. 2 (lowest)
int    slice_ticks;               // ticks used in the current slice (reset when it blocks)
uint   sched_count;               // how many times the scheduler chose this process
uint   cpu_ticks;                 // total timer ticks charged to it
uint64 cpu_cycles;                // exact CPU time in timer cycles
uint   ctime;                     // creation time (in ticks)
uint   ticks_at_level[NQUEUE];    // ticks spent in each queue
```

They are protected by the process's own lock `p->lock` ("hold the lock when touching these").

## 6.3 New process starts in Q0 — rule 3 (`allocproc`)

```c
found:
  p->pid = allocpid();
  p->state = USED;
  p->priority = 0;          // start in the highest-priority queue
  p->slice_ticks = 0;
  p->sched_count = 0;  ... (all counters = 0)
  p->ctime = ticks;
```

`fork()` calls `allocproc()`, so **every child starts in Q0 — even if its parent was in Q2.** (`exec` does not change the queue.)

## 6.4 The heart: `timer_yield()` — rule 4 (demotion)

Every timer interrupt of a running process ends up here (called from `kernel/trap.c`):

```c
void timer_yield(void) {
  struct proc *p = myproc();
  acquire(&p->lock);
  p->cpu_ticks++;                         // charge one tick
  p->ticks_at_level[p->priority]++;
#ifdef SCHED_MLFQ
  p->slice_ticks++;                       // one more tick used in this slice
  if (p->slice_ticks >= quantum[p->priority]) {   // whole slice used?
    if (p->priority < NQUEUE - 1)
      p->priority++;                      // DEMOTE one queue
    p->slice_ticks = 0;                   // start a new slice
  }
#endif
  p->state = RUNNABLE;
  sched();                                // give the CPU back to the scheduler
  release(&p->lock);
}
```

with `static const int quantum[NQUEUE] = {2, 4, 8};` — slices of 2, 4, 8 ticks.

**Why slices of 2/4/8 and not 1?** The timer tick lands on *whoever is running at that instant*. A polite I/O process runs for only microseconds, so it is rarely hit; but if a slice were only 1 tick, one unlucky hit would demote it wrongly. Requiring **2+ consecutive ticks without blocking** makes a wrong demotion practically impossible. (Lower queues get longer slices because they hold CPU-heavy processes, which suffer less from long slices — the textbook design.)

## 6.5 Rule 5 — blocking keeps the queue (`sleep`)

In `sleep()` (where a process goes to wait for I/O) we added:

```c
p->slice_ticks = 0;      // new slice next time; priority is NOT touched
p->state = SLEEPING;
sched();
```

Priority is **not changed**; only the "used so far" counter is reset. So a process that keeps blocking never accumulates a full slice and therefore never gets demoted.

## 6.6 Rules 1 and 2 — the scheduler itself (`scheduler()`)

Each CPU runs this loop forever. (Simplified from the real code:)

```c
for (;;) {
  intr_on(); intr_off();
  if (boost_due()) priority_boost();               // rule 6
  found = 0;
  for (level = 0; level < NQUEUE && !found; level++) {       // Q0 first, then Q1, then Q2
    for (i = 0; i < NPROC; i++) {
      idx = (rr_next[level] + i) % NPROC;          // start where we stopped last time (round-robin)
      p = &proc[idx];
      acquire(&p->lock);
      if (p->state == RUNNABLE && p->priority == level) {
        p->state = RUNNING;
        p->sched_count++;                          // "times scheduled"
        t0 = r_time();
        swtch(&c->context, &p->context);           // *** run the process ***
        p->cpu_cycles += r_time() - t0;            // exact CPU time used
        rr_next[level] = (idx + 1) % NPROC;
        found = 1;
        release(&p->lock);
        break;                                     // after every run, start again from Q0
      }
      release(&p->lock);
    }
  }
  if (!found) asm volatile("wfi");                 // nothing to run: sleep the CPU until an interrupt
}
```

Plain-English reading:

1. Look at Q0: is any process there RUNNABLE? Take it (taking turns via `rr_next`).
2. If Q0 is empty, look at Q1, then Q2.
3. After a process has run (and come back), start again from Q0 — so a high-priority process that just became ready is *always* preferred.
4. `wfi` = "wait for interrupt": if nobody wants the CPU, the CPU naps.

**Why `rr_next`?** Without it, the lowest table index would always win inside a queue and its neighbours would starve. `rr_next[level]` remembers "where I stopped", giving fair turns.

**Why does the scheduler hold `p->lock` while running the process?** So that no *other* CPU can pick the same process while this CPU is still in the middle of switching to it. (The process itself releases the lock when it starts running; see `forkret`/`yield`.)

**Cost:** at most `NQUEUE × NPROC = 3 × 64 = 192` checks per decision. Tiny. (A real OS would keep linked lists per queue; we chose scanning because there are no list pointers to corrupt → more stable.)

## 6.7 Rule 6 — priority boost

```c
static int boost_due(void) {          // true once every BOOST_TICKS=100 ticks, for exactly one CPU
  acquire(&boost_lock);
  now = ticks;
  if (now - last_boost >= BOOST_TICKS) { last_boost = now; due = 1; }
  release(&boost_lock);
  return due;
}
static void priority_boost(void) {    // everyone back to Q0
  for each process p:  acquire(&p->lock); if (p->state != UNUSED) { p->priority = 0; p->slice_ticks = 0; } release(&p->lock);
}
```

Why? (1) **No starvation:** if short jobs kept arriving, a hog sitting in Q2 would never run. (2) **Changed behaviour:** a program that was a hog at first but later becomes interactive could otherwise be stuck at the bottom forever. 100 ticks = 10 seconds.

## 6.8 Rule 7 — preempt when a more important process wakes up

Without this rule an I/O process whose disk read just completed would still wait for the *next timer tick* (up to 100 ms) while the hog continues — the benefit of MLFQ would mostly vanish. In `usertrap()` (kernel/trap.c):

```c
if (which_dev == 2)                          // 2 = timer interrupt
    timer_yield();
else if (which_dev == 1 && higher_priority_waiting())   // 1 = device interrupt (e.g. the disk)
    yield();                                 // take the CPU away right now
```

`higher_priority_waiting()` simply asks: "is any RUNNABLE process in a *better* queue than the one running now?" If yes, preempt.

## 6.9 The system call, end to end (very likely viva question!)

What happens when a user program calls `getprocinfo(pid, &info)`:

```
user program                         kernel
────────────                         ──────
getprocinfo(pid,&info)
  └ stub made by usys.pl:  li a7, 23  (23 = SYS_getprocinfo);  ecall
                                      └► CPU switches to kernel mode, jumps to usertrap() (trap.c)
                                         └► syscall() (syscall.c): looks up number 23 in the table
                                            └► sys_getprocinfo() (sysproc.c): reads args
                                                   argint(0,&pid);  argaddr(1,&uaddr);
                                               └► kgetprocinfo(pid, uaddr) (proc.c):
                                                    1. find the process with that pid in proc[]
                                                    2. lock it, copy its numbers into a local struct, unlock
                                                    3. copyout() the struct into the user's buffer
                                      returns 0 (ok) or -1 (error) in register a0
  info now contains the answer
```

**Error cases handled (all tested in `proctest`):** pid ≤ 0, pid not found, bad user pointer → returns `-1`, never crashes the kernel.

**Why copy into a local struct and release the lock *before* `copyout`?** `copyout` writes to user memory, which can trigger page-fault handling; you should not do slow/complex things while holding a spinlock.

**To add *any* system call in xv6 you touch six places:** `syscall.h` (number), `syscall.c` (table + extern), `sysproc.c` (handler), `defs.h` (kernel function), `usys.pl` (user stub), `user.h` (user declaration). Memorise this list.

## 6.10 Two ways of counting CPU time (and why)

| Counter | How measured | Strength / weakness |
|---|---|---|
| `cpu_ticks` | +1 for whoever is running when the timer rings | simple, but a *sample*: a process that runs only in tiny bursts is almost never "caught" (our I/O program shows 0–6 ticks) |
| `cpu_cycles` → `cpu_time` (shown as `cpu_ms`) | read the clock register before and after `swtch` | exact |

That is why in your results the I/O process may show `cpu_ticks=0` but `cpu_ms=300`. Both are right; they measure differently.

## 6.11 Locks and safety (what "kernel stability" means)

* **Race condition:** two CPUs touching the same data at once → corruption. Prevented with **spinlocks** (`acquire`/`release`).
* **Deadlock:** A waits for B while B waits for A → freeze. In xv6 the timer code holds `tickslock` and then takes every `p->lock` (via `wakeup`). So the rule is: **never take `tickslock` while holding a `p->lock`** (opposite order = deadlock). That is why `allocproc` reads `ticks` *without* the lock (a single aligned 32-bit read is safe).
* `boost_lock` is used only to decide which CPU performs the boost.
* `rr_next[]` is updated without a lock: a stale value only changes *which* equal-priority process goes next, never correctness.
* **Proof of stability:** `usertests -q` (xv6's own stress suite) passes on 1 and 3 CPUs, with no panic.

---

# Part 7 — The user programs, explained

All of them live in `user/`. They are normal programs that use system calls.

## 7.1 `cpubound.c` — the greedy one

```c
for (n = 2; n < limit; n++) primes += is_prime(n);   // trial division
```

Counts primes below 10,000,000 (answer **664,579** — that exact number printed in every run proves the work was identical under both schedulers). It never sleeps, never uses the disk, so every tick it gets is fully used → it sinks to Q2 under MLFQ.

## 7.2 `iobound.c` — the polite one

```c
for (i = 0; i < 20; i++) {
    fd = open(name, O_CREATE | O_WRONLY | O_TRUNC);   // create/clear a file
    write(fd, data, 64);                               // write 64 bytes
    close(fd);
}
unlink(name);
```

Every `open`/`write`/`close` goes through the xv6 file-system log and the disk, so the process sleeps ~15 times per iteration waiting for the disk, using only microseconds of CPU in between → it stays in Q0.

## 7.3 `bench.c` — run both at the same time

1. `pipe()` to make a pipe, `fork()` to create a child, in the child `close(1); dup(p[1])` (so the child's *output* goes into the pipe), then `exec("cpubound")`.
2. Same for `iobound`.
3. The parent reads both pipes and prints the results.

Why pipes? If both children printed straight to the screen at the same time their lines would be mixed up letter by letter. With pipes each result line stays intact. Each child measures its own completion time with `uptime()` (ticks since boot) before and after its work — both start together, so "elapsed" = completion time.

Optional arguments: `bench [prime_limit] [io_iterations] [number_of_cpu_hogs]`.

## 7.4 `mlfqtest.c` — the live picture

Forks a pure **hog** and an **interactive** process (a short burst of work, then `pause(1)`, repeated). The parent calls `getprocinfo()` on both every 10 ticks and prints a table. Under MLFQ you literally *see* the hog fall to Q2 while the interactive process stays in Q0 and the boost bring the hog back at tick 100.

## 7.5 `proctest.c` — the functional tests

Prints `[PASS]`/`[FAIL]` per check and ends with `ALL TESTS PASSED`:

1. `getprocinfo` basics: own pid/name correct; unknown pid, pid 0, negative pid and an invalid pointer all return −1 (and the kernel survives).
2. Counters: `cpu_ticks` and `cpu_time` grow while computing; `sched_count` grows after sleeping; the sum of `ticks_at_level[]` equals `cpu_ticks`.
3. A forked child starts in Q0.
4. A hog is demoted to Q2.
5. A process that sleeps often stays in Q0.
6. A parent can read a running child's info; after the child is reaped, its pid returns −1.
7. (`proctest long`) the boost brings a demoted process back to Q0.

On Round-Robin the demotion tests expect "no change" instead — that is why RR shows 20 checks and MLFQ 22.


---

# Part 8 — Running it and reading the output

## 8.1 The one command

```bash
bash tools/run_all.sh          # 10–15 min.   (add --full for the big stability suite)
cat results/SUMMARY.md | head -40
```

It must say **`VERDICT: ALL CHECKS PASSED - SUCCESS`**. The checklist inside covers: both kernels build; `proctest` passes on both; the demo shows the hog reaching Q2, the interactive process staying in Q0 and the boost happening; Round-Robin shows no demotion; the benchmark shows MLFQ clearly faster for the I/O process without wrecking the CPU process; both schedulers computed the same prime count.

## 8.2 How to read a benchmark line

```
[iobound ] pid=5 iterations=20 elapsed=14 ticks | cpu_ticks=3 cpu_ms=294 sched=310 final_queue=0 (ticks per queue: Q0=3 Q1=0 Q2=0)
```

| Piece | Meaning |
|---|---|
| `pid=5` | process id |
| `iterations=20` | it did 20 create-write-close rounds |
| **`elapsed=14 ticks`** | **completion time = 14 × 100 ms = 1.4 s** ← *the headline number* |
| `cpu_ticks=3` | timer ticks that happened to land on it (a sample) |
| `cpu_ms=294` | exact CPU time actually used: 0.294 s |
| `sched=310` | the scheduler picked it 310 times (≈15 per iteration: it keeps blocking and waking) |
| `final_queue=0` | still in Q0 at the end (polite!) |
| `Q0=3 Q1=0 Q2=0` | all its ticks were spent in Q0 |

```
[cpubound] pid=4 primes=664579 elapsed=215 ticks | cpu_ticks=211 cpu_ms=20989 sched=517 final_queue=2 (ticks per queue: Q0=6 Q1=12 Q2=193)
```

Here: finished after 21.5 s; ended in **Q2**; its ticks: **6 in Q0, 12 in Q1, 193 in Q2**. Why exactly 6 and 12? The run lasted ~215 ticks, so the process made **3 trips down the queues**: one at the start and one after each priority boost (at ticks ~100 and ~200). Each trip costs 2 ticks in Q0 (its Q0 slice) and 4 ticks in Q1 (its Q1 slice) before it lands in Q2: 3 × 2 = **6** and 3 × 4 = **12**. The rest (**193**) is Q2. This is a beautiful piece of evidence that rules 4 and 6 work as designed. The `sched=517` (vs ~220 under Round-Robin) shows the process was interrupted far more often — every time the I/O process needed the CPU.

## 8.3 A real example (from an actual run on the project owner's laptop — yours will differ)

| Metric | Round-Robin | MLFQ | Change |
|---|---|---|---|
| I/O-bound completion | 216, 218, 218 → **217 ticks (21.7 s)** | 14, 14, 15 → **14 ticks (1.4 s)** | **≈ 15× faster** |
| CPU-bound completion | 213, 215, 215 → 214 ticks | 215, 218, 220 → 218 ticks | ≈ +1.6 % |
| CPU-bound times scheduled | ≈ 220 | ≈ 519 | ≈ 2.4× more |

Why do the numbers differ from machine to machine? QEMU's speed depends on the laptop. Under Round-Robin the I/O time is dominated by *waiting for the CPU hog's ticks*, so it is large and very stable. Under MLFQ the I/O time is dominated by how fast QEMU emulates the *disk*, so it is small but varies between machines and runs (we saw 2 to 14 ticks). Therefore the **speed-up ratio varies a lot (about 7× to 50×)**, and in the report you should quote your own mean *and* the range of your trials. **The direction never changes: MLFQ massively helps the I/O process and barely hurts the CPU process.**

> **Invalid trials:** if your computer is very busy while the benchmark runs (video, downloads, many browser tabs), QEMU can finish a disk request before xv6 goes to sleep. Then the I/O program never waits, and the trial proves nothing. `run_all.sh` detects this (the I/O program should be scheduled ~290 times; if it was scheduled fewer than 100 times the trial is invalid), repeats the trial automatically, and keeps the discarded attempt in `results/bench_trials_discarded.txt`. **Tip: don't use the laptop for anything else while `run_all.sh` runs.**

## 8.4 Why the I/O-bound process is so much faster (the explanation your report needs)

* Under Round-Robin the I/O process needed only ~0.3 s of CPU but took ~21.7 s: it was *running* only about 1–2 % of that time. The remaining ~98 % it was **RUNNABLE but waiting behind the CPU hog**, every one of its ~300 wake-ups.
* Under MLFQ it blocks long before its slice ends → rule 5 → it stays in **Q0**. The hog drops to **Q2** after ~6 ticks. Whenever the I/O process is ready it **wins** (rule 1) and, thanks to rule 7, it can **interrupt the hog the instant the disk answers**.
* The hog loses very little: it simply runs whenever the I/O process is asleep, which is most of the time. It pays a small extra cost because it is interrupted more often (each interruption = a context switch).
* **Total throughput stays the same** — MLFQ changes *who gets the CPU when*, not *how much CPU exists*.

---

# Part 9 — Live demo script (what to say and type)

**Before the viva:** run `bash tools/run_all.sh` once, so `results/SUMMARY.md` exists as a backup. Know where it is.

### 3-minute version

1. *"This is xv6 with our MLFQ scheduler. The original round-robin is still in the code, selected with `SCHED=RR`."*  
   `make clean && make qemu CPUS=1`
2. *"First, functional tests."* → `proctest long` → point at `ALL TESTS PASSED`.
3. *"Now the demonstration."* → `mlfqtest 130` → *"The hog starts in Q0, falls to Q2 within about 6 ticks because it always uses its full slice. The interactive process blocks every tick, so it keeps Q0. At tick 100 the priority boost returns the hog to Q0, and it falls again."*
4. *"Now the benchmark: a CPU-bound and an I/O-bound process started together."* → `bench` → *"The I/O process finished in N ticks."* (Write N down.)
5. Quit (Ctrl-A, X). `make clean && make qemu CPUS=1 SCHED=RR` → `bench` → *"The same I/O program now needs M ticks — M/N times longer. Only the scheduler changed."*
6. *"The CPU-bound process finished in about the same time in both, so we did not trade throughput for responsiveness."*

### Extra if time permits

* `cpubound` then **Ctrl-P** in another moment → the kernel prints each process with its queue (`q0/q1/q2`).
* `bench 10000000 20 2` → two hogs + one I/O.
* Open `kernel/proc.c` and show `timer_yield` (demotion), `sleep` (stay), `scheduler` (highest queue first).

---

# Part 10 — "What if the teacher asks me to change something?"

Always: edit → `make clean` → `make qemu CPUS=1` → test.

| Request | Where / how |
|---|---|
| Change time slices | `kernel/proc.c`: `static const int quantum[NQUEUE] = {2, 4, 8};` e.g. `{1, 2, 4}` |
| Change boost interval | `kernel/procinfo.h`: `#define BOOST_TICKS 100` (e.g. 50) |
| More queues (e.g. 4) | `kernel/procinfo.h`: `#define NQUEUE 4`, and add a 4th value in `quantum[]`. (The test programs print Q0–Q2 only; `ticks_at_level[]` automatically has 4 slots.) |
| Disable the boost | in `scheduler()` delete/comment `if (boost_due()) priority_boost();` |
| Disable "preempt on wake-up" | in `kernel/trap.c` remove the `else if (which_dev == 1 && higher_priority_waiting())` branch; rerun `bench` — the I/O speed-up shrinks a lot. (Great experiment to *explain* rule 7.) |
| Show it's not just luck | run `bench` 3 times; run `mlfqtest` again |
| Show the original scheduler | `make clean && make qemu CPUS=1 SCHED=RR` |
| Make a program run longer/shorter | `cpubound 20000000`, `iobound 40`, `bench 20000000 40` |

---

# Part 11 — Viva question bank with model answers

## A. Basics

**Q1. What is an operating system?** Software that manages the hardware and shares it among programs: CPU time, memory, disk, devices. It provides services (system calls) and protection.

**Q2. What is a process? A program?** A program is a file on disk; a process is a running instance with its own memory, registers and state.

**Q3. What is a scheduler?** The OS component that decides which RUNNABLE process gets the CPU next.

**Q4. What is a context switch and is it free?** Saving one process's registers and loading another's. It costs time (and cache warmth), so more switches = small overhead. Our CPU-bound process was scheduled ~2.4–5× more often under MLFQ and became a few percent slower: that's the overhead.

**Q5. What is a timer interrupt and why does the OS need it?** A hardware alarm; without it a process in an endless loop would keep the CPU forever. In xv6 it rings every 100 ms.

**Q6. What is a time slice/quantum? A tick?** Slice = CPU time allowed before the OS may take the CPU away. Tick = one timer interrupt (100 ms). Ours: 2/4/8 ticks.

**Q7. Name the process states in xv6.** UNUSED, USED, SLEEPING, RUNNABLE, RUNNING, ZOMBIE.

**Q8. CPU-bound vs I/O-bound?** CPU-bound uses the CPU continuously (primes); I/O-bound spends most time blocked waiting for I/O (file writes), using the CPU in short bursts.

**Q9. What is a system call? How is it different from a function call?** A controlled entry into the kernel via the `ecall` instruction, switching from user to kernel mode; the kernel validates the arguments. A normal function call stays in user mode.

## B. Scheduling theory

**Q10. Explain round-robin and its weakness.** Everyone takes turns for one slice. Fair, but it ignores behaviour: an I/O process that wakes up must queue behind CPU hogs, so response time is poor.

**Q11. Explain MLFQ.** Several priority queues; a new process starts on top; using a full slice demotes it, blocking early keeps it; always run the highest non-empty queue; round-robin inside a queue; periodic boost. It approximates "shortest job first" without knowing the future by *learning* from behaviour.

**Q12. Why "feedback"?** The scheduler uses the observed behaviour of each process as feedback to change its priority.

**Q13. What is starvation and how did you prevent it?** A low-priority process never getting the CPU. The priority boost every 100 ticks moves everyone to Q0.

**Q14. What is the weakness of MLFQ?** Gaming: sleeping right before the slice ends keeps a process in Q0. Also tuning (slice sizes, boost interval) matters.

**Q15. Why do lower queues have longer slices?** CPU-bound processes sit there; long slices mean fewer context switches for them, and they are not latency-sensitive.

**Q16. Why did you choose slices 2/4/8 and not 1?** The timer tick is a *sample*: it lands on whoever runs at that moment. With a 1-tick slice one unlucky tick could demote a polite process. Requiring consecutive ticks without blocking avoids that.

**Q17. Does MLFQ increase total throughput?** No. It changes the order and therefore response/completion times; the total CPU is the same. Our 2-hog experiment finished at essentially the same time under both schedulers.

**Q18. Does MLFQ always beat round-robin?** No. If all processes are CPU-bound it behaves similarly (and adds a little overhead). Its benefit is for mixes of interactive/I/O and CPU-bound work.

## C. Our implementation

**Q19. Where is the priority stored?** In `struct proc` (`p->priority`), protected by `p->lock`.

**Q20. Where does a process start?** `allocproc()` sets `priority = 0`. Children do **not** inherit the parent's queue.

**Q21. Where does demotion happen?** `timer_yield()`, called from `usertrap()`/`kerneltrap()` on a timer interrupt: increments `slice_ticks`; if it reaches `quantum[priority]`, `priority++`.

**Q22. Where do we guarantee "yield keeps priority"?** `sleep()` only resets `slice_ticks`; priority is untouched.

**Q23. How does the scheduler pick the next process?** Scan queue 0, then 1, then 2; in each, scan the process table starting from a per-queue cursor `rr_next`; choose the first `RUNNABLE` process with that priority; after it runs, start again from Q0.

**Q24. Why restart from Q0 after every run?** So that a higher-priority process that became RUNNABLE meanwhile is chosen immediately.

**Q25. What is `rr_next` for?** Fair round-robin inside a queue; without it the lowest-numbered process would always win.

**Q26. What does the boost do and when?** Every 100 ticks sets priority = 0 and slice_ticks = 0 for all non-UNUSED processes. `boost_due()` uses `boost_lock` so only one CPU does it per interval.

**Q27. Why preempt when a device interrupt wakes a higher-priority process?** Without it the I/O process would wait until the next timer tick (up to 100 ms) after every disk completion, so MLFQ would help very little in xv6. Implemented in `usertrap()` via `higher_priority_waiting()`.

**Q28. How is `SCHED=RR` vs `MLFQ` implemented?** Compiler flag `-DSCHED_RR/-DSCHED_MLFQ`, `#ifdef` in `proc.c`. One source tree, two kernels.

**Q29. Why `make clean` after changing SCHED?** `make` doesn't notice a changed flag, only changed files.

**Q30. What is `wfi`?** "Wait for interrupt": idle the CPU when no process is RUNNABLE.

**Q31. What is `swtch`?** Assembly routine that saves the current kernel context (callee-saved registers, return address, stack pointer) and loads another; the scheduler uses it to enter and leave processes.

**Q32. Why does the scheduler hold `p->lock` across `swtch`?** To stop another CPU from picking the same process while it is half-switched. The process releases it once it runs.

**Q33. What did you add to `struct proc` and why?** priority, slice_ticks (scheduling decisions) and sched_count, cpu_ticks, cpu_cycles, ctime, ticks_at_level (statistics for `getprocinfo`).

**Q34. Complexity of your scheduler?** O(NQUEUE × NPROC) = 3 × 64 checks per decision — negligible here; a big OS would keep per-queue lists.

**Q35. Why implicit queues (scan) rather than linked lists?** Fewer places to introduce races/corruption; chosen for stability in this lab. Trade-off: doesn't scale.

## D. System call

**Q36. Walk me through `getprocinfo`.** `usys.pl` stub loads 23 into `a7` and executes `ecall` → `usertrap` → `syscall()` → table → `sys_getprocinfo` (reads pid and pointer with `argint`/`argaddr`) → `kgetprocinfo` finds the process, copies fields into a local struct under `p->lock`, releases, `copyout`s to user memory → returns 0/−1.

**Q37. Why two arguments when the lab says `getprocinfo(int pid)`?** A syscall returns one integer, but we must return many metrics, so the second argument is a user pointer to a struct that the kernel fills. Same pattern as `fstat`.

**Q38. What errors does it handle?** pid ≤ 0, unknown pid, invalid pointer → `-1`, no panic (tested in `proctest`).

**Q39. What six files do you edit to add a syscall?** `syscall.h`, `syscall.c`, `sysproc.c`, `defs.h`, `usys.pl`, `user.h` (+ implementation in `proc.c`).

**Q40. Why `copyout` and not a direct pointer write?** The kernel and user have separate address spaces; the user pointer is only valid in the user's page table. `copyout` translates and checks it.

**Q41. Why release the process lock before `copyout`?** `copyout` may fault/allocate; you shouldn't do that while holding a spinlock.

## E. Concurrency/safety

**Q42. What's a race condition? How did you avoid them?** Two CPUs modifying shared data at once. Per-process fields are only touched with `p->lock` held; boost uses `boost_lock`; the only unlocked shared variable (`rr_next`) is benign.

**Q43. What deadlock did you have to avoid?** Lock-order inversion: `clockintr` takes `tickslock` then every `p->lock` (in `wakeup`). So code holding a `p->lock` must not take `tickslock`. That's why `allocproc` reads `ticks` without the lock.

**Q44. How do you know it's stable?** Functional tests, the xv6 `usertests -q` stress suite on 1 and 3 CPUs with no panic/deadlock (be honest: testing can't *prove* absence of races, but heavy stress found none).

## F. Results

**Q45. What did you measure and how?** Completion time of each program (ticks via `uptime()`), CPU ticks and exact CPU time (`getprocinfo`), times scheduled, final queue; 3 trials each on 1 CPU under both schedulers.

**Q46. What were the results?** (Quote your SUMMARY.md.) I/O-bound: X ticks (RR) → Y ticks (MLFQ), Z× faster; CPU-bound: only a few % slower.

**Q47. Why was the CPU-bound process slightly slower under MLFQ?** More preemptions → more context switches (it was scheduled ~2–5× more often), plus it runs in Q2 and yields to the I/O process every time that needs the CPU.

**Q48. Why does `iobound` show `cpu_ticks=0` but `cpu_ms=300`?** `cpu_ticks` is a sample (the tick hits whoever is running); the I/O process runs in tiny bursts and is rarely hit. `cpu_ms` is measured exactly with the clock around `swtch`.

**Q49. Why one CPU for the benchmark?** With one CPU the programs must share it; with more CPUs both could run in parallel and the scheduler would matter much less.

**Q50. Why 3 trials?** To check the result is repeatable and to average out noise (QEMU timing varies).

**Q51. Why do the prime counts match in all runs?** Same work (664,579 primes below 10,000,000): it proves the scheduler changes *when* work runs, not *what* is computed.

**Q52. Why did `bench` use pipes?** So the children's result lines don't interleave on the console.

## G. Conclusions

**Q53. How does the scheduler influence application design?** Applications are classified by behaviour. Programs that do short bursts and block on events are rewarded; programs that spin/poll burn their slices and sink. So well-behaved applications block instead of busy-waiting, and latency-critical work should be done in short bursts. Long computations should expect only spare capacity.

**Q54. What would you improve?** Account total CPU time per level (anti-gaming), per-queue linked lists, tune slices/boost, maybe per-CPU queues for scalability.

**Q55. What did you learn?** A one-component change in the kernel changed the performance of unmodified user programs by an order of magnitude; OS design decisions are visible to applications; you need kernel support (`getprocinfo`) to measure them.

## H. Tricky "gotcha" questions

**Q56. "If the I/O process is always in Q0 and the hog always in Q2, can the hog starve?"** Not forever: the boost every 100 ticks lifts it to Q0, and the I/O process sleeps most of the time, leaving the CPU free anyway.

**Q57. "What happens to a process's queue on `fork`/`exec`?"** `fork` → new process starts in Q0 (allocproc). `exec` keeps the same process, so the queue is unchanged.

**Q58. "What if two processes in Q0 both want the CPU?"** They alternate via the round-robin cursor `rr_next`.

**Q59. "What if all processes are asleep?"** The scheduler finds nothing and executes `wfi` until an interrupt.

**Q60. "Could a CPU-bound process get a better deal by sleeping a bit?"** Yes — that is the gaming weakness; it would stay in Q0. A fix: charge total time at a level instead of per consecutive slice.

**Q61. "Is `getprocinfo` safe to call on a zombie?"** Yes; the entry still exists until the parent calls `wait`, so the lookup works; afterwards the pid is gone and returns −1 (we test that).

**Q62. "Why is a tick 100 ms?"** QEMU's timer runs at 10 MHz and xv6 programs the next interrupt 1,000,000 cycles ahead (kernel/start.c and trap.c).

---

# Part 12 — Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `Permission denied` on the script | `bash tools/run_all.sh` |
| `$'\r': command not found` | Windows line endings → `sudo apt install dos2unix; dos2unix tools/*.sh tools/*.py` |
| `qemu-system-riscv64: command not found` | `sudo apt install qemu-system-misc` |
| `riscv64-linux-gnu-gcc: command not found` | `sudo apt install gcc-riscv64-linux-gnu` |
| Changed `SCHED` but nothing changed | forgot `make clean` |
| `exec xxx failed` inside xv6 | the program is missing from `fs.img` (stale build) → `make clean` then rebuild; or a program with a very large array |
| Very slow | run from WSL's own disk: `cp -r /mnt/c/.../xv6-riscv-mlfq ~/ && cd ~/xv6-riscv-mlfq` |
| xv6 seems frozen | `Ctrl-A` then `X` leaves QEMU |
| SUMMARY says FAIL on a benchmark ratio | machine was busy during the run (close other apps) and rerun `bash tools/run_all.sh` |

---

# Part 13 — Glossary

| Word | Meaning |
|---|---|
| **Baseline** | the measurement of the original system, used to compare |
| **Boost** | periodically moving every process back to the top queue |
| **CPU-bound** | process that mostly computes |
| **Context switch** | switching the CPU from one process to another |
| **Demotion** | moving a process to a lower-priority queue |
| **I/O-bound** | process that mostly waits for I/O |
| **Interrupt** | a hardware signal that makes the CPU jump into the kernel |
| **Kernel** | the core of the OS, runs in privileged mode |
| **Lock (spinlock)** | tool to let only one CPU use some data at a time |
| **MLFQ** | Multi-Level Feedback Queue scheduler |
| **Preemption** | taking the CPU away from a running process |
| **Priority / queue** | importance level; Q0 is highest here |
| **Quantum / time slice** | CPU time allowed before preemption |
| **Round-robin** | scheduler giving each process equal turns in order |
| **Starvation** | a process never getting the CPU |
| **System call** | request from a user program to the kernel |
| **Tick** | one timer interrupt = 100 ms in xv6 |
| **QEMU** | emulator that pretends to be a RISC-V computer |
| **WSL** | Linux inside Windows |
| **pid** | process id |
| **`struct proc`** | the kernel's record for one process |

---

# Part 14 — One-page cheat sheet (read this 10 minutes before the viva)

* **Goal:** replace round-robin with MLFQ; add `getprocinfo`; CPU-bound + I/O-bound programs; benchmark; explain.
* **MLFQ rules:** 3 queues · start Q0 · full slice → demote · block early → stay · highest queue first · round-robin inside · boost every 100 ticks · wake-up preempt.
* **Numbers to remember:** tick = 100 ms · slices 2/4/8 ticks · boost 100 ticks (= 10 s) · 3 queues · 64 processes · syscall number 23 · 22 checks (MLFQ) / 20 (RR) in `proctest`.
* **Files:** logic in `kernel/proc.c`; hooks in `kernel/trap.c`; syscall in `sysproc.c`+`syscall.*`+`usys.pl`+`user.h`+`defs.h`; programs `cpubound iobound bench mlfqtest proctest`.
* **Commands:** `bash tools/run_all.sh` → `cat results/SUMMARY.md` · `make clean && make qemu CPUS=1` · `make clean && make qemu CPUS=1 SCHED=RR` · inside xv6: `proctest long`, `mlfqtest 130`, `bench` · quit: Ctrl-A, X.
* **Headline result:** I/O-bound finishes many times faster under MLFQ; CPU-bound loses only a few %. Why: polite process stays in Q0 and preempts the hog; the hog sinks to Q2.
* **Admit:** system-call has 2 arguments (needs a result buffer) · gaming weakness · implicit queues don't scale · rule 7 is our addition.
* **Golden sentence for the conclusion:** *"A scheduling policy decided inside the kernel changed the performance of unmodified applications by an order of magnitude — so OS design choices directly shape how applications should be written and how they perform."*
