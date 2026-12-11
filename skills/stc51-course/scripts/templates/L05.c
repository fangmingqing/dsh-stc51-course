/* L05 参考实现：T0 每 1s 翻转 P1.0~P1.3；T1 每 3s 翻转 P1.4~P1.7
 * 11.0592MHz，50ms：65536-46080 = 0x4C00
 */
#include "board.h"

static unsigned char t0_cnt = 0;
static unsigned char t1_cnt = 0;
static unsigned char group_a = 1;
static unsigned char group_b = 1;

void t0_isr(void) __interrupt(1)
{
    TH0 = 0x4C; TL0 = 0x00;
    t0_cnt++;
    if (t0_cnt >= 20u) {                 /* 20 x 50ms = 1s */
        t0_cnt = 0;
        group_a = (unsigned char)!group_a;
    }
}

void t1_isr(void) __interrupt(3)
{
    TH1 = 0x4C; TL1 = 0x00;
    t1_cnt++;
    if (t1_cnt >= 60u) {                 /* 60 x 50ms = 3s */
        t1_cnt = 0;
        group_b = (unsigned char)!group_b;
    }
}

void main(void)
{
    TMOD = 0x11;
    TH0 = 0x4C; TL0 = 0x00;
    TH1 = 0x4C; TL1 = 0x00;
    ET0 = 1; ET1 = 1; EA = 1;
    TR0 = 1; TR1 = 1;

    for (;;) {
        unsigned char a = group_a ? (unsigned char)(LED_ACTIVE ? 0x0Fu : 0x00u)
                                  : (unsigned char)(LED_ACTIVE ? 0x00u : 0x0Fu);
        unsigned char b = group_b ? (unsigned char)(LED_ACTIVE ? 0xF0u : 0x00u)
                                  : (unsigned char)(LED_ACTIVE ? 0x00u : 0xF0u);
        LED_PORT = (unsigned char)(a | b);
    }
}
