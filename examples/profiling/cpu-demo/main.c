#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint64_t total = 0;
    for (uint64_t i = 0; i < 10000; ++i) total += i;
    printf("%llu\n", (unsigned long long)total);
    return 0;
}
