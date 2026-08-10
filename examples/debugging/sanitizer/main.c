#include <stddef.h>

int main(void) {
    int values[2] = {1, 2};
    volatile size_t bounded_test_index = 2;
    return values[bounded_test_index]; /* Deliberate, bounded ASan test fixture. */
}
