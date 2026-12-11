/*
 * board.h -- 木西微电子 51 开发板（01 基础板）端口映射
 *
 * 依据：01 基础板原理图 + 教师确认的 SW1（DP1~DP6）拨码规则
 *
 *   资源              端口                  有效电平   说明
 *   8 路 LED          P1.0~P1.7             低         Q201~Q208 NPN，基极低导通
 *   数码管段 a~dp     P1.0~P1.7             低         与 LED 同组段码网络（NPN 反相后驱动段）
 *   4 位数码管位选    P0.0~P0.3             低         DP3~DP6 ON 时由 P0 控制
 *   1 位数码管        P0.0 直接接地          —          DP2 ON，P00 不用编程
 *   点阵列 C0~C7      P0.0~P0.7             低         DP1~DP6 全 OFF 时
 *   点阵行 R0~R7      P1.0~P1.7(a~g)        低(基极)   NPN 导通后发射极输出高电平驱动行
 *   4x4 矩阵          行 P2.4~P2.7 列 P2.0~P2.3  低
 *   独立按键          P3.2~P3.5             低
 *   蜂鸣器            P3.5（J1/J2 跳线）    低响
 *   串口              P3.0/P3.1             —
 *
 * 极性若与实物相反，只改对应 *_ACTIVE 的 0/1。
 */
#ifndef BOARD_H
#define BOARD_H

#if defined(SDCC)
#  include <8051.h>
#  define CODE __code
#  define IDATA __idata
#else
#  include <reg52.h>
#  define CODE code
#  define IDATA idata
#endif

#define FOSC_HZ            11059200UL

/* ---------- 8 路 LED / 段码 / 点阵行：P1（低有效） ---------- */
#define LED_PORT           P1
#define LED_ACTIVE         0
#define LED_ALL_ON         (LED_ACTIVE ? 0xFF : 0x00)
#define LED_ALL_OFF        (LED_ACTIVE ? 0x00 : 0xFF)

#define SEG_PORT           P1
#define SEG_ACTIVE         0
/* 共阴段码 -> 实际输出（低有效时取反） */
#define SEG_OUT(code)      ((unsigned char)(SEG_ACTIVE ? (code) : (unsigned char)~(code)))

/* ---------- 8x8 点阵：列 P0（低有效），行 P1（低有效） ---------- */
#define DOT_COL_PORT       P0
#define DOT_COL_ACTIVE     0
#define DOT_ROW_PORT       P1
#define DOT_ROW_ACTIVE     0
#define DOT_COL_OUT(mask)  ((unsigned char)(DOT_COL_ACTIVE ? (mask) : (unsigned char)~(mask)))
#define DOT_ROW_OUT(mask)  ((unsigned char)(DOT_ROW_ACTIVE ? (mask) : (unsigned char)~(mask)))

/* ---------- 4 位数码管位选：P0.0~P0.3（低有效，DP3~DP6 拨 ON） ---------- */
#define DIG_PORT           P0
#define DIG_MASK           0x0Fu
#define DIG_ACTIVE         0
#define DIG_NONE           0x0Fu
#define DIG_SEL(d)         ((unsigned char)(DIG_ACTIVE ? (1u << (d)) : (unsigned char)(DIG_MASK & ~(1u << (d)))))

/* ---------- 4x4 矩阵键盘：P2 低 4 位列、高 4 位行 ---------- */
#define MATRIX_PORT        P2
#define MATRIX_ROW_SHIFT   4
#define MATRIX_ROWS_LOW    0x0F          /* 列线保持高，行线逐位拉低 */

/* ---------- 独立按键 S17~S20：P3.2~P3.5（低有效） ---------- */
#define KEY_PORT           P3
#define KEY1_PIN           2             /* S17 / INT0 */
#define KEY2_PIN           3             /* S18 / INT1 */
#define KEY3_PIN           4             /* S19 / T0   */
#define KEY4_PIN           5             /* S20 / T1   */

/* ---------- 蜂鸣器：P3.5（与 S20 共用，J1/J2 跳线选择） ---------- */
#define BUZZER_PORT        P3
#define BUZZER_PIN         5
#define BUZZER_ON          0

#endif /* BOARD_H */
