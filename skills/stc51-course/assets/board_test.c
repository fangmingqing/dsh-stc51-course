/*
 * board_test.c -- 木西 01 基础板端口自检
 *
 * 拨码位置决定你看到的现象：
 *   DP1 ON              -> 8 个 LED 接地，P1 逐位拉低时对应 LED 亮
 *   DP2 ON              -> 第 1 位数码管公共端接地，P1 送段码即显示
 *   DP3~DP6 ON          -> 4 位公共端接 P0.0~P0.3，P0 逐位拉低选通
 *   DP1~DP6 全 OFF      -> P0.0~P0.7 是点阵列（低有效），P1 是点阵行（低有效）
 *
 * 四段现象依次为：P1 走马(300ms) -> P0 走马(300ms) -> 四位数码管 0->3 -> 蜂鸣器 0.5s
 * 若 LED/段码亮灭相反，把 board.h 的 LED_ACTIVE / SEG_ACTIVE 改成 1。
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
    unsigned char i;

    for (;;) {
        /* 1) P1 逐位拉低：LED / 段码（低有效） */
        for (i = 0; i < 8u; i++) {
            LED_PORT = (unsigned char)~(1u << i);
            delay_ms(300);
        }
        LED_PORT = 0xFFu;

        /* 2) P0 逐位拉低：点阵列（低有效）或 4 位公共端（DP3~DP6 ON 时） */
        for (i = 0; i < 8u; i++) {
            DOT_COL_PORT = (unsigned char)~(1u << i);
            delay_ms(300);
        }
        DOT_COL_PORT = 0xFFu;

        /* 3) 四位数码管依次显示 0/1/2/3（DP3~DP6 ON） */
        for (i = 0; i < 4u; i++) {
            DIG_PORT = (unsigned char)(0xF0u | DIG_SEL(i));
            SEG_PORT = SEG_OUT(0x3F);          /* "0" */
            delay_ms(400);
            SEG_PORT = 0xFFu;
        }
        DIG_PORT = (unsigned char)(0xF0u | DIG_NONE);

        /* 4) 蜂鸣器（J1/J2 跳线在蜂鸣器侧） */
        BUZZER_PORT = (unsigned char)(BUZZER_PORT & (unsigned char)~(1u << BUZZER_PIN));
        delay_ms(500);
        BUZZER_PORT = (unsigned char)(BUZZER_PORT | (unsigned char)(1u << BUZZER_PIN));
    }
}
