# Sanitizer fixture

Test-only MIT-licensed source with one bounded out-of-bounds read. Compile without running it: `cc -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -o sanitizer-demo main.c`. Sanitizers come from GCC/Clang; no separate package is installed.
