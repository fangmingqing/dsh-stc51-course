/* L07 参考实现：4 个独立按键 S17~S20（P3.2~P3.5）切换 4 个 LED（P1.0~P1.3）
 * 低电平有效，15ms 消抖 + 等松手
 */
#include "board.h"

static unsigned char led = 0x0F;          /* bit=0 表示亮 */

static void delay_ms(unsigned int ms)
{
    unsigned int i;
    while (ms--) {
        for (i = 0; i < 110u; i++) {
            ;
        }
    }
}

static unsigned char key_down(unsigned char pin)
{
    return (unsigned char)((KEY_PORT & (unsigned char)(1u << pin)) == 0u);
}

static void refresh(void)
{
    LED_PORT = (unsigned char)((led & 0x0Fu) | 0xF0u);
}

void main(void)
{
    unsigned char i;

    refresh();

    for (;;) {
        for (i = 0; i < 4u; i++) {
            if (key_down((unsigned char)(KEY1_PIN + i))) {
                delay_ms(15);
                if (key_down((unsigned char)(KEY1_PIN + i))) {
                    led ^= (unsigned char)(1u << i);
                    refresh();
                    while (key_down((unsigned char)(KEY1_PIN + i))) {
                        delay_ms(5);
                    }
                }
            }
        }
    }
}
