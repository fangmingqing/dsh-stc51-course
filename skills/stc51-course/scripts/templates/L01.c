/* L01 参考实现：点亮/闪烁 P1.0 上的 LED（低电平点亮，经 NPN 驱动）
 * 板上 D201 对应 P1.0，串 1K 限流
 */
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

void main(void)
{
    unsigned char on = 1;
    for (;;) {
        if (on) {
            LED_PORT = (unsigned char)(LED_ALL_OFF & 0xFEu);  /* P1.0 拉低 */
        } else {
            LED_PORT = LED_ALL_OFF;
        }
        on = (unsigned char)!on;
        delay_ms(500);
    }
}
