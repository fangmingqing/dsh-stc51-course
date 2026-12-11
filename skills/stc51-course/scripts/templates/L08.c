/* L08 参考实现：4x4 矩阵键盘（P2）按键 -> 一位数码管显示 0-F
 * 矩阵：P2.4~P2.7 行（逐行拉低），P2.0~P2.3 列（读入）
 * 数码管：段 P1（低有效）；位选由 SW1 直接接地（静态显示）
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

static unsigned char scan_key(void)
{
    unsigned char r, v, c;

    for (r = 0; r < 4u; r++) {
        MATRIX_PORT = (unsigned char)(MATRIX_ROWS_LOW |
                       (unsigned char)(0xF0u & ~(1u << (4u + r))));
        delay_ms(1);
        v = (unsigned char)(MATRIX_PORT & 0x0Fu);
        if (v != 0x0Fu) {
            for (c = 0; c < 4u; c++) {
                if (!(v & (unsigned char)(1u << c))) {
                    MATRIX_PORT = 0xFFu;
                    return (unsigned char)(r * 4u + c);
                }
            }
        }
    }
    MATRIX_PORT = 0xFFu;
    return 0xFFu;
}

void main(void)
{
    unsigned char k, d;

    SEG_PORT = SEG_OUT(seg_code[0]);

    for (;;) {
        k = scan_key();
        if (k != 0xFFu) {
            delay_ms(15);
            if (scan_key() == k) {
                SEG_PORT = SEG_OUT(seg_code[k & 0x0Fu]);
                while (scan_key() != 0xFFu) {
                    delay_ms(5);
                }
            }
        }
    }
}
