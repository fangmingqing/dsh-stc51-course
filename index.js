/**
 * Bundled `stc51-course` skill provider.
 *
 * 把 STC89C52RC 课程教练技能随 bundle 一起分发：安装后技能会出现
 * 在会话的 skill 目录里（source = bundled），无需再往 ~/.dsh/skills 拷文件。
 */
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'

const PROVIDER_NAME = 'stc51-course'
const SKILL_NAME = 'stc51-course'
const SKILL_BODY_URL = new URL('./skills/stc51-course/SKILL.md', import.meta.url)
const RESOURCE_BASE = {
  kind: 'directory',
  path: fileURLToPath(new URL('./skills/stc51-course/', import.meta.url)),
}
const INVOCATION = { modelInvocable: true, userInvocable: true }
const DESCRIPTION =
  'STC89C52RC 单片机技术与应用课程的个性化学习路径教练。学生说“开始学习/继续学单片机/第N级/考我/提交实训”时使用：先做学情诊断，再按十级进阶逐级执行“知识目标→知识过关→实训→判分→解锁”，自动判分并记录学习档案。也用于教师查看班级学情、调整课程与板卡映射。'

const CANDIDATE = {
  name: SKILL_NAME,
  description: DESCRIPTION,
  invocation: INVOCATION,
  provider: PROVIDER_NAME,
  source: 'bundled',
  resourceBase: RESOURCE_BASE,
  rank: 600,
  locator: SKILL_BODY_URL,
}

const provider = {
  name: PROVIDER_NAME,
  list: () => Promise.resolve([CANDIDATE]),
  async get() {
    return {
      name: SKILL_NAME,
      description: DESCRIPTION,
      invocation: INVOCATION,
      provider: PROVIDER_NAME,
      source: 'bundled',
      resourceBase: RESOURCE_BASE,
      content: await readFile(SKILL_BODY_URL, 'utf8'),
    }
  },
}

/** Cordis plugin name. */
export const name = 'stc51-course-bundle'
/** Service required by the bundled provider. */
export const inject = ['skills']

/** Register the bundled course-coach skill. */
export function apply(ctx) {
  ctx.skills.registerProvider(() => provider)
}
