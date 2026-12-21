import type { CommandSpec, EngineInterface, Register } from 'claude-code'

/**
 * /ctlpnv-update: updates the plugin with Claude Code's own commands. It runs here in code, without the model, and only
 * when the developer types it. It knows nothing about the gate and touches no file of the project.
 */
const UPDATE: CommandSpec = {
  name: 'ctlpnv-update',
  description: 'Update ctlpnv to its latest version and show what is new',
}

const LIST_MS = 60_000
const REFRESH_MS = 180_000
const INSTALL_MS = 300_000
const RELEASES = 'https://github.com/TranBaDat2607/ctlpnv/releases'

type Install = { id?: string; installPath?: string }
type Result = { updateOutcome?: string; newVersion?: string; message?: string }

const parent = (path: string) => path.replace(/[\\/]+[^\\/]+[\\/]*$/, '')

/** Runs `claude plugin ...`. A failure is an error that carries what the command said. */
async function plugin($: EngineInterface, args: string[], timeoutMs: number): Promise<string> {
  const { exitCode, stdout, stderr } = await $.process.run(['claude', 'plugin', ...args], { timeoutMs })
  if (exitCode !== 0) throw new Error((stderr.trim() || stdout.trim() || `exit code ${exitCode}`).slice(0, 600))
  return stdout
}

/** The changelog's sections for the versions after `from`, up to and including `to`. */
export function changesBetween(changelog: string, from: string, to: string): string {
  const sections = changelog.split(/^(?=## )/m)
  const at = (version: string) => sections.findIndex(section => section.split(/\s+/)[1] === version)
  const first = at(to)
  if (first < 0) return ''
  const last = at(from)
  return sections.slice(first, last > first ? last : first + 1).join('').trim()
}

async function update($: EngineInterface): Promise<string> {
  const root = $.plugin.root
  const running = String(JSON.parse(await $.fs.read(`${root}/.claude-plugin/plugin.json`)).version)

  // Every version is installed in a folder of its own beside the others. This also finds the marketplace's name, which
  // differs where a company has its own.
  const installs = JSON.parse(await plugin($, ['list', '--json'], LIST_MS)) as Install[]
  const id = installs.find(one => one.id?.startsWith('ctlpnv@') && parent(one.installPath ?? '') === parent(root))?.id
  if (!id) return `This session runs version ${running} from the folder ${root}, not from a marketplace. Update that folder with git pull.`

  $.ui.toast('Updating ctlpnv...')
  // Without the refresh, Claude Code compares with an old list and reports that the old version is the latest.
  await plugin($, ['marketplace', 'update', id.slice('ctlpnv@'.length)], REFRESH_MS)
  const answer = JSON.parse((await plugin($, ['update', id, '--json'], INSTALL_MS)).trim().split('\n').pop() ?? '') as Result
  const latest = answer.newVersion
  if (!latest) throw new Error(answer.message ?? 'Claude Code did not name the new version.')
  if (latest === running) return `${running} is already the latest version.`

  // Also reached when the new version was installed earlier but this session has not loaded it yet.
  const changelog = await $.fs.read(`${parent(root)}/${latest}/CHANGELOG.md`).catch(() => '')
  const changes = changesBetween(changelog, running, latest) || `What is new: ${RELEASES}`
  return `Version ${latest} is installed. This session still runs ${running}: type /reload-plugins to load the new version.\n\n${changes}`
}

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    await $.command.register(UPDATE)
    return started
  })

  // After /clear a new session goes on in the same process, without a session.start.
  on('classic.SessionStart', async ($, e, next) => {
    const started = await next(e)
    await $.command.register(UPDATE)
    return started
  }).catch(($, e, next) => next(e))

  on('command.run', { command: 'ctlpnv-update' }, async $ => {
    try {
      return { text: await update($) }
    } catch (error) {
      const reason = error instanceof Error ? error.message : String(error)
      return { text: `The update failed: ${reason}\nYou can also update it under /plugin.` }
    }
  })
}
