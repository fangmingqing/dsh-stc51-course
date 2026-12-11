/* L09 参考实现：8x8 点阵滚动显示姓名（示例 "AB"）
 * 点阵：列 C0~C7 = P0（低有效），行 R0~R7 = P1（NPN 基极低有效）
 * 按键：S17(P3.2) 启动/暂停，S18(P3.3) 复位到第一帧
 */
#include "board.h"

#define ROW_PORT DOT_ROW_PORT
#define COL_PORT DOT_COL_PORT

static CODE const unsigned char font_A[8] = {
    0x18, 0x3C, 0x66, 0x66, 0x7E, 0x66, 0x66, 0x00
};
static CODE const unsigned char font_B[8] = {
    0x7C, 0x66, 0x66, 0x7C, 0x66, 0x66, 0x7C, 0x00
};

static unsigned char frame[16];
static unsigned char offset = 0;
static unsigned char running = 0;
static unsigned int tick = 0;

static void delay_us(unsigned char n)
{
    while (n--) {
        ;
    }
}

static void build_frame(void)
{
    unsigned char i;
    for (i = 0; i < 8u; i++) {
        frame[i] = font_A[i];
        frame[8u + i] = font_B[i];
    }
}

static void show(void)
{
    unsigned char c, v;

    for (c = 0; c < 8u; c++) {
        v = frame[(unsigned char)((offset + c) & 0x0Fu)];
        COL_PORT = DOT_COL_OUT((unsigned char)(1u << c));
        ROW_PORT = DOT_ROW_OUT(v);
        delay_us(60);
        ROW_PORT = DOT_ROW_OUT(0);
    }
}

static unsigned char key_hit(unsigned char pin)
{
    if ((P3 & (unsigned char)(1u << pin)) == 0u) {
        unsigned int i;
        for (i = 0; i < 2000u; i++) {
            ;
        }
        if ((P3 & (unsigned char)(1u << pin)) == 0u) {
            while ((P3 & (unsigned char)(1u << pin)) == 0u) {
                ;
            }
            return 1;
        }
    }
    return 0;
}

void main(void)
{
    build_frame();
    offset = 0;
    running = 0;

    for (;;) {
        show();
        if (key_hit(2)) {
            running = (unsigned char)!running;
        }
        if (key_hit(3)) {
            running = 0;
            offset = 0;
        }
        if (running) {
            tick++;
            if (tick >= 40u) {
                tick = 0;
                offset = (unsigned char)((offset + 1u) & 0x0Fu);
            }
        }
    }
}
