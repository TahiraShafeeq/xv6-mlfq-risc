#ifndef WORKLOAD_H
#define WORKLOAD_H
// Strict decimal parsing with a pre-multiply bound: never overflow atoi().
static inline int
bounded_arg(char *s, int min, int max, int *value)
{
  int n = 0;
  if (!s || !*s)
    return -1;
  for (; *s; s++) {
    if (*s < '0' || *s > '9' || n > (max - (*s - '0')) / 10)
      return -1;
    n = n * 10 + *s - '0';
  }
  if (n < min || n > max)
    return -1;
  *value = n;
  return 0;
}
// bench passes an inherited gate FD as argv[2]. The workload waits after exec,
// so the release barrier covers exec/startup too. Standalone apps have no gate.
static inline int
workload_gate(int argc, char **argv, uint *start)
{
  if (argc == 4) {
    int fd, ready;
    if (bounded_arg(argv[2], 3, 15, &fd) < 0 ||
        bounded_arg(argv[3], 3, 15, &ready) < 0)
      return -1;
    if (write(ready, "R", 1) != 1) {
      close(ready);
      close(fd);
      return -1;
    }
    close(ready);
    int n = read(fd, start, sizeof(*start));
    close(fd);
    if (n != sizeof(*start))
      return -1;
  }
  return 0;
}
#endif
