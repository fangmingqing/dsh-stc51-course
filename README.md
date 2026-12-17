# DSH STC51 单片机课程教练

把《STC89C52RC 单片机技术与应用》的十级学习路径装进 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)：
学情诊断、知识关卡、实训判分、学习档案，学生说“继续学习”就能接着上次。

- 开发者：珠海城市职业技术学院 方明清
- npm：`@mingqing_fang/dsh-stc51-course`
- 最新版本：`1.0.4`
- Discover 索引：`https://fangmingqing.github.io/dsh-stc51-course/dsh-index.json`
- 社区市场来源：`https://fangmingqing.github.io/dsh-stc51-course/catalog/catalog-source.json`

## 多课程共存

与 STM32 课程技能共用工作区时，两门课的进度文件、交接文件各自带技能 ID 命名空间：

- `course-progress.stc51-course.json` / `course-progress.stm32-course.json`
- `reports/上次会话.stc51-course.md` / `reports/上次会话.stm32-course.md`

旧版无命名空间的 `course-progress.json` 会自动迁移，且只认领属于本课程的档案。

## 安装

在 DSH Desktop 二选一：

- **插件 → 发现 → 索引源**：添加 `https://fangmingqing.github.io/dsh-stc51-course/dsh-index.json`
- **设置 → 插件 → 插件市场 → 来源**：添加 `https://fangmingqing.github.io/dsh-stc51-course/catalog/catalog-source.json`

然后搜索“单片机 / STC51”安装。

或直接装 npm 包：

```bash
npm i @mingqing_fang/dsh-stc51-course
```

装完**新开一个会话**，说“开始学习单片机”。

## 它做什么

| 能力 | 说明 |
|---|---|
| 十级路径 | 点灯 → 跑马灯 → 数码管 → 定时器 → 外部中断/PWM → 按键 → 矩阵键盘 → 点阵 → 交通灯 |
| 双关卡 | 每级先过知识关（5 题 ≥80），再做实训（机器 60 + 证据 30 + 追问 10 ≥80） |
| 学情分析 | 12 题诊断决定起点，失败类型决定补练方向 |
| 学习档案 | 进度写 `course-progress.json`，跨会话交接，不依赖聊天记录 |
| 报告 | 一条命令导出一页纸 docx/pdf |

## 目录

```
stc51-course-bundle/
├─ index.js              # 注册 bundled 技能
├─ cordis.patch.yml      # bundle 补丁
├─ skills/stc51-course/  # 技能本体（SKILL.md + references + scripts + assets）
├─ locale/{zh,en}.json   # 市场卡片文案
├─ docs/DETAIL.md        # 市场详情
├─ catalog/              # 社区市场目录源（GitHub Pages 托管）
├─ dsh-index.json        # DSH「发现」索引（format 1）
└─ icon.svg
```

## 要求

- DSH ≥ 0.2.2（`engines.dsh`）
- 实训需要 8051 开发板（默认木西微电子 01 基础板）+ SDCC 或 Keil

## 许可

MIT
