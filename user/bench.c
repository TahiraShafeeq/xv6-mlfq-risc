// bench.c -- runs the CPU-bound and I/O-bound workloads AT THE SAME TIME.
//
// Each workload runs as a child process whose stdout is redirected into a pipe
// so that their result lines do not interleave on the console.  Both children
// print their own completion time (elapsed ticks) and scheduling statistics
// obtained with getprocinfo().
//
// usage: bench [cpu_limit] [io_iterations] [num_cpu_hogs]
//   defaults: 10000000 20 1

#include "kernel/types.h"
#include "kernel/stat.h"
#include "kernel/procinfo.h"
#include "user/user.h"

// Start prog with one argument, stdout connected to a pipe.
// Returns the child's pid; *rfd receives the read end of the pipe.
static int
spawn(char *prog, char *arg, int *rfd)
{
  int p[2];

  if (pipe(p) < 0) {
    fprintf(2, "bench: pipe failed\n");
    exit(1);
  }
  int pid = fork();
  if (pid < 0) {
    fprintf(2, "bench: fork failed\n");
    exit(1);
  }
  if (pid == 0) {
    close(1);
    dup(p[1]);              // child's stdout -> pipe
    close(p[0]);
    close(p[1]);
    char *args[] = {prog, arg, 0};
    exec(prog, args);
    fprintf(2, "bench: exec %s failed\n", prog);
    exit(1);
  }
  close(p[1]);
  *rfd = p[0];
  return pid;
}

// Copy everything from fd to the console until EOF.
static void
drain(int fd)
{
  char buf[256];
  int n;
  while ((n = read(fd, buf, sizeof(buf))) > 0)
    write(1, buf, n);
  close(fd);
}

int
main(int argc, char *argv[])
{
  char *cpu_arg = argc > 1 ? argv[1] : "10000000";
  char *io_arg = argc > 2 ? argv[2] : "20";
  int ncpu = argc > 3 ? atoi(argv[3]) : 1;
  int cpu_fd[8], io_fd, i;

  if (ncpu < 1 || ncpu > 8)
    ncpu = 1;

  struct procinfo me;
  getprocinfo(getpid(), &me);
  printf("bench: scheduler = %s, %d cpubound(%s) + 1 iobound(%s) started together\n",
         me.policy == POLICY_MLFQ ? "MLFQ" : "Round-Robin", ncpu, cpu_arg, io_arg);

  uint start = uptime();
  for (i = 0; i < ncpu; i++)
    spawn("cpubound", cpu_arg, &cpu_fd[i]);
  spawn("iobound", io_arg, &io_fd);

  for (i = 0; i < ncpu; i++)
    drain(cpu_fd[i]);
  drain(io_fd);
  for (i = 0; i < ncpu + 1; i++)
    wait(0);

  printf("bench: total wall time = %d ticks\n", uptime() - start);
  exit(0);
}
