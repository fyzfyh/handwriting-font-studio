// Load the installed skill with DeepSeek Harness's real registry and filesystem provider.
// Only inspect the isolated roots supplied by the integration test.
import { strict as assert } from 'node:assert'
import { readFile } from 'node:fs/promises'
import { resolve } from 'node:path'
import { Context } from '@deepseek-ai/cordis'
import { SkillRegistry } from '@deepseek-ai/dsh-skill'
import * as filesystem from '@deepseek-ai/dsh-skill-filesystem'

const [home, dshHome, source] = process.argv.slice(2)
assert(home && dshHome && ['user-agents', 'user-dsh'].includes(source))
const ctx = new Context()
try {
  await ctx.plugin(SkillRegistry)
  await ctx.plugin(filesystem, { dshHome, agentsHome: resolve(home, '.agents'), watch: false })
  const opts = { cwd: home }
  const name = 'handwriting-font-studio'
  const found = (await ctx.skills.list(opts)).filter(s => s.name === name)
  assert.equal(found.length, 1)
  const skill = await ctx.skills.get(name, opts)
  assert.equal(skill.source, source)
  assert(skill.invocation.modelInvocable && skill.invocation.userInvocable)
  assert.equal(skill.resourceBase.kind, 'directory')
  const dir = skill.resourceBase.path
  const script = process.platform === 'win32' ? 'studio.cmd' : 'studio.sh'
  assert(skill.content.includes(script))
  await readFile(resolve(dir, 'references/commands.md'))
  const launcher = resolve(dir, 'scripts', script)
  await readFile(launcher)
  console.log(JSON.stringify({ launcher, source: skill.source }))
} finally {
  await ctx.fiber.dispose()
}
