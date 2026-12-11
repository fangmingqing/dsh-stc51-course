/* L06 参考实现：外部中断 INT0/INT1 切换呼吸灯快慢（P1.0~P1.7，低有效）
 * 软件 PWM：T0 每 1ms 一次，100 级占空比
 */
#include "board.h"

static unsigned char duty = 10;
static unsigned char pwm_cnt = 0;
static unsigned char speed = 2;          /* 1=快 2=慢 */

void t0_isr(void) __interrupt(1)
{
    TH0 = 0xFC; TL0 = 0x66;
    pwm_cnt++;
    if (pwm_cnt >= 100u) {
        pwm_cnt = 0;
    }
    if (pwm_cnt < duty) {
        LED_PORT = LED_ALL_ON;
    } else {
        LED_PORT = LED_ALL_OFF;
    }
}

void int0_isr(void) __interrupt(0)
{
    speed = 1;
}

void int1_isr(void) __interrupt(2)
{
    speed = 2;
}

void main(void)
{
    unsigned char dir = 1, sub = 0;

    TMOD = 0x01;
    TH0 = 0xFC; TL0 = 0x66;
    ET0 = 1; IT0 = 1; IT1 = 1; EX0 = 1; EX1 = 1; EA = 1; TR0 = 1;

    for (;;) {
        unsigned char step = (speed == 1u) ? 1u : 4u;
        sub++;
        if (sub >= step) {
            sub = 0;
            if (dir) {
                duty++;
                if (duty >= 100u) { duty = 100u; dir = 0; }
            } else {
                if (duty == 0u) { dir = 1; } else { duty--; }
            }
        }
        {
            unsigned int i;
            for (i = 0; i < 900u; i++) {
                ;
            }
        }
    }
}
