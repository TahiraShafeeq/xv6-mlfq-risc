#!/bin/sh
case "$1" in
  --version|-help) ;;
  *) sleep 2 ;;
esac
exec /home/i7__6thgen/qemu-local/bin/qemu-system-riscv64 "$@"
