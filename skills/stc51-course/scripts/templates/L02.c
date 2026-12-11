/* L02 参考实现：跑马灯（P1.0~P1.7，低电平点亮） */
#include "board.h"

static void delay_ms(unsigned int ms)
{
    unsigned int i;
    while (ms--) {
        for (i = 0; i < 110u; i++) {
            ;
        }
    }
}

static void marquee_left(unsigned char times)
{
    unsigned char i;
    unsigned int pat;
    while (times--) {
        pat = 0x00FEu;                       /* bit0 为 0：最左灯亮 */
        for (i = 0; i < 8u; i++) {
            LED_PORT = (unsigned char)pat;
            delay_ms(120);
            pat = (pat << 1) | 0x0001u;
        }
    }
}

static void marquee_right(unsigned char times)
{
    unsigned char i;
    unsigned int pat;
    while (times--) {
        pat = 0x007Fu;                       /* bit7 为 0 */
        for (i = 0; i < 8u; i++) {
            LED_PORT = (unsigned char)pat;
            delay_ms(120);
            pat = (pat >> 1) | 0x0080u;
        }
    }
}

void main(void)
{
    for (;;) {
        marquee_left(2);
        marquee_right(2);
    }
}
