#include "kernel/types.h"
#include "user/user.h"

// xv6 sh does not propagate child status. The host uses a unique per-command
// token, then validates this wrapper's wait status rather than a shell prompt.
int
main(int argc, char **argv)
{
  int status = 125;
  if (argc < 3 || strlen(argv[1]) != 16) {
    fprintf(2, "runstatus: token and executable required\n");
    exit(125);
  }
  int pid = fork();
  if (pid == 0) {
    exec(argv[2], &argv[2]);
    fprintf(2, "runstatus: exec %s failed\n", argv[2]);
    exit(127);
  }
  if (pid > 0 && wait(&status) != pid)
    status = 125;
  printf("__XV6_STATUS_%s__=%d\n", argv[1], status);
  exit(status != 0);
}
