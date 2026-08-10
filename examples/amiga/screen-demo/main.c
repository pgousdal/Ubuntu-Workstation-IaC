#define COLOR00 (*(volatile unsigned short *)0xdff180)
void _start(void) { COLOR00 = 0x00f; for (;;) { __asm__ volatile ("nop"); } }
