// procinfo.h -- data returned by the getprocinfo() system call.
// Shared between the kernel and user programs.
#ifndef PROCINFO_H
#define PROCINFO_H

#define NQUEUE 3 // number of MLFQ priority levels (0 = highest)
#define BOOST_TICKS                                                            \
  100 // every BOOST_TICKS timer ticks all procs go back to level 0

#define POLICY_RR   0 // instrumented xv6 round-robin policy
#define POLICY_MLFQ 1 // multi-level feedback queue scheduler

struct procinfo {
  int pid;          // process id
  int state;        // enum procstate (see proc.h)
  int priority;     // current MLFQ queue (always 0 under RR)
  int policy;       // POLICY_RR or POLICY_MLFQ (how kernel was built)
  uint cpu_ticks;   // timer ticks charged to this process (total CPU ticks)
  uint sched_count; // number of times the scheduler picked it
  uint64
    cpu_time; // elapsed scheduled time in 0.1 ms units, active interval included
  uint slice_ticks;            // timer charges used in current allotment
  uint boosts;                 // number of priority boosts applied
  uint ctime;                  // tick count at which the process was created
  uint ticks_at_level[NQUEUE]; // CPU ticks consumed while at each queue level
  char name[16];               // process name
};

#endif
