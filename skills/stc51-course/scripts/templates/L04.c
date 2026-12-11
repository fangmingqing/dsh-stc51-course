/* L04 参考实现：四位共阴数码管 0000-9999 动态扫描
 * 拨码：DP1~DP2 OFF，DP3~DP6 ON —— 4 位公共端由 P0.0~P0.3 控制（低有效）
 * 段码：P1（低有效）
 */
#include "board.h"

static CODE const unsigned char seg_code[10] = {
    0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F
};

static unsigned int count = 0;
static unsigned char ms_tick = 0;

static void delay_1ms(void)
{
    unsigned int i;
    for (i = 0; i < 110u; i++) {
        ;
    }
}

static void display(unsigned int value)
{
    unsigned char i, d;
    unsigned int v = value;
    unsigned char buf[4];

    for (i = 0; i < 4u; i++) {
        buf[i] = (unsigned char)(v % 10u);
        v /= 10u;
    }
    for (i = 0; i < 4u; i++) {
        d = buf[3u - i];
        SEG_PORT = 0xFFu;                                   /* 消隐 */
        DIG_PORT = (unsigned char)(0xF0u | DIG_SEL(i));      /* 选第 i 位 */
        SEG_PORT = SEG_OUT(seg_code[d]);
        delay_1ms();
        SEG_PORT = 0xFFu;
    }
    DIG_PORT = (unsigned char)(0xF0u | DIG_NONE);           /* 全不选 */
}

void main(void)
{
    for (;;) {
        display(count);
        ms_tick++;
        if (ms_tick >= 40u) {
            ms_tick = 0;
            count = (unsigned int)((count + 1u) % 10000u);
        }
    }
}
