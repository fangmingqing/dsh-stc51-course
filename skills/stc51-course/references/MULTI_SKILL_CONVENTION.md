# 多技能共存规范（同类学习路径技能包通用）

当多个课程技能包（STC51、STM32、未来其他课程）在同一工作区使用时，必须遵守：

1. **档案文件名按技能 ID 命名空间**：`course-progress.<skill-id>.json`。
   - `skill-id` 用 SKILL.md front matter 里的 `name`（小写字母/数字/连字符）。
   - 例：`course-progress.stc51-course.json`、`course-progress.stm32-course.json`。
2. **新档案写入 `skill_id` 字段**，值等于 `skill-id`，明确归属。
3. **旧档案兼容迁移**：首次访问时若存在无命名空间的 `course-progress.json`，
   仅当 `skill_id` 匹配或 `course` 字段包含本技能关键字时才迁移；
   不匹配则绝不认领（防止错技能覆盖对方档案）。迁移只读一次，不覆盖命名空间档案。
4. **交接文件也命名空间化**：`reports/上次会话.<skill-id>.md`，避免互相覆盖。
5. **班级汇总扫描**：`--all` 只找本技能的 `course-progress.<skill-id>.json`，
   不要扫描通用文件名；读取用 `utf-8-sig` 兼容 BOM。
6. **课程代码目录也建议带技能前缀**（如 `L01_blink` 在两技能中相同但内容不同），
   若同工作区混用，学生应为不同课程建立不同工作区；本规范只保证进度档案不冲突。

新技能复制本规范时，只需在 `progress.py` 顶部改 `SKILL_ID`、`COURSE_KEYWORDS`
和课程常量，其余命名空间逻辑可原样复用。
