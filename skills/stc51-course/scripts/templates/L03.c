/* L03 参考实现：一位共阴数码管显示 0-F
 * 拨码：DP2 ON，其余 OFF —— 第 1 位公共端直接接地，P0 不用编程
 * 段码 a~dp 与 LED 共用 P1（低有效）
 */
#include "board.h"

static CODE const unsigned char seg_code[16] = {
    0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07,
    0x7F, 0x6F, 0x77, 0x7C, 0x39, 0x5E, 0x79, 0x71
};

static void delay_ms(unsigned int ms)
{
    unsigned int i;
    while (ms--) {
        for (i = 0; i < 110u; i++) {
            ;
        }
    }
}

void main(void)
{
    unsigned char i = 0;

    for (;;) {
        SEG_PORT = SEG_OUT(seg_code[i]);
        i = (unsigned char)((i + 1u) & 0x0Fu);
        delay_ms(500);
    }
}
