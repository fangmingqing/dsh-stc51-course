/* L10 参考实现：简单交通灯（LED + 数码管倒计时）
 *
 * 拨码：DP1~DP2 OFF，DP3~DP6 ON（倒计时用 4 位数码管）
 * 倒计时：段 P1（低有效），位选 P0.0（十位）/P0.1（个位），低有效
 * 交通灯（板载 8 灯与段码共用 P1，需外接 6 只 LED，各串 1K，低电平亮）：
 *   东西：红 P2.4 / 黄 P2.5 / 绿 P2.6
 *   南北：红 P2.7 / 黄 P3.6 / 绿 P3.7
 * 状态机：EW_GREEN(20s) -> EW_YELLOW(3s) -> NS_GREEN(20s) -> NS_YELLOW(3s)
 */
#include "board.h"

static CODE const unsigned char seg_code[10] = {
    0x3F, 0x06, 0x5B, 0x4F, 0x66, 0x6D, 0x7D, 0x07, 0x7F, 0x6F
};

static unsigned char state = 0;
static unsigned char remain = 20;
static unsigned char tick50 = 0;
static unsigned char second_flag = 0;
static unsigned char lights = 0x3F;       /* 位=0 表示亮 */

void t0_isr(void) __interrupt(1)
{
    TH0 = 0x4C; TL0 = 0x00;
    tick50++;
    if (tick50 >= 20u) {
        tick50 = 0;
        second_flag = 1;
    }
}

static void set_lights(void)
{
    unsigned char hi = (unsigned char)((lights & 0x0Fu) << 4);
    P2 = (unsigned char)((P2 & 0x0Fu) | hi);
    P3 = (unsigned char)((P3 & 0x3Fu) | (unsigned char)((lights & 0x30u) << 2));
}

static void display2(unsigned char v)
{
    unsigned char t = (unsigned char)(v / 10u);
    unsigned char o = (unsigned char)(v % 10u);

    DIG_PORT = (unsigned char)(0xF0u | DIG_SEL(0));
    SEG_PORT = SEG_OUT(seg_code[t]);
    { unsigned int i; for (i = 0; i < 300u; i++) { ; } }

    DIG_PORT = (unsigned char)(0xF0u | DIG_SEL(1));
    SEG_PORT = SEG_OUT(seg_code[o]);
    { unsigned int i; for (i = 0; i < 300u; i++) { ; } }

    DIG_PORT = (unsigned char)(0xF0u | DIG_NONE);
    SEG_PORT = 0xFFu;
}

static void next_state(void)
{
    state = (unsigned char)((state + 1u) & 0x03u);
    remain = (state == 0u || state == 2u) ? 20u : 3u;
    switch (state) {
    case 0: lights = (unsigned char)~0x04u; break;   /* EW 绿 */
    case 1: lights = (unsigned char)~0x02u; break;   /* EW 黄 */
    case 2: lights = (unsigned char)~0x20u; break;   /* NS 绿 */
    default: lights = (unsigned char)~0x10u; break;  /* NS 黄 */
    }
}

void main(void)
{
    TMOD = 0x01;
    TH0 = 0x4C; TL0 = 0x00;
    ET0 = 1; EA = 1; TR0 = 1;

    lights = (unsigned char)~0x04u;
    set_lights();

    for (;;) {
        display2(remain);

        if (second_flag) {
            second_flag = 0;
            if (remain) {
                remain--;
            }
            if (remain == 0u) {
                next_state();
                set_lights();
            }
        }
    }
}
