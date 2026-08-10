# C debug fixture

Test-only MIT-licensed source. Build debug symbols with `cc -g -O0 -o demo main.c`, then inspect the repository-owned binary with `gdb ./demo`. CI compiles but does not attach to a running process.
