import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

import { changesBetween } from './update'

const RUN = {
  command: 'ctlpnv-update',
  args: '',
  origin: { kind: 'composer' },
  presentation: { isFullscreen: false, columns: 100 },
} as const

const CHANGELOG = '# Changelog\n\n## Unreleased\n\n- not yet\n\n## 0.5.0 - x\n\n- five\n\n## 0.4.0 - x\n\n- four\n\n## 0.3.0 - x\n\n- three\n'

/** Stands for the computer: version 0.3.0 runs, `latest` is on offer. Returns the commands that were run. */
function computer(on: On, latest: string, change: { isInstalled?: boolean; failing?: string } = {}): string[] {
  const ran: string[] = []
  let root = ''
  on('ui.toast', () => ({ value: undefined }))
  on('fs.read', (_, e) => {
    if (e.path.endsWith('/plugin.json')) {
      root = e.path.replace('/.claude-plugin/plugin.json', '')
      return { value: '{"version": "0.3.0"}' }
    }
    if (e.path.endsWith(`/${latest}/CHANGELOG.md`)) return { value: CHANGELOG }
    throw new Error(`unexpected file ${e.path}`)
  })
  on('process.run', (_, e) => {
    const line = e.argv.join(' ')
    ran.push(line)
    const answer = (exitCode: number, stdout: string, stderr = '') => ({
      value: { exitCode, stdout, stderr, isStdoutTruncated: false, isStderrTruncated: false },
    })
    if (change.failing && line.includes(change.failing)) return answer(1, '', 'no network')
    if (line.includes('list')) return answer(0, JSON.stringify(change.isInstalled === false ? [] : [{ id: 'ctlpnv@company', installPath: root }]))
    if (line.includes('marketplace')) return answer(0, 'ok')
    return answer(0, JSON.stringify({ updateOutcome: 'updated', newVersion: latest }) + '\n')
  })
  return ran
}

test('refreshes the marketplace it came from, updates, and shows what is new', async ($, on) => {
  const ran = computer(on, '0.5.0')
  const { text } = await $.command.run(RUN)
  expect(ran).toEqual([
    'claude plugin list --json',
    'claude plugin marketplace update company',
    'claude plugin update ctlpnv@company --json',
  ])
  expect(text).toContain('Version 0.5.0 is installed')
  expect(text).toContain('/reload-plugins')
  expect(text).toContain('- five')
  expect(text).toContain('- four')
  expect(text?.includes('- three')).toBe(false)
  expect(text?.includes('- not yet')).toBe(false)
})

test('says so when there is nothing new', async ($, on) => {
  computer(on, '0.3.0')
  expect((await $.command.run(RUN)).text).toBe('0.3.0 is already the latest version.')
})

test('changes nothing when ctlpnv runs from a folder', async ($, on) => {
  const ran = computer(on, '0.5.0', { isInstalled: false })
  expect((await $.command.run(RUN)).text).toContain('git pull')
  expect(ran).toEqual(['claude plugin list --json'])
})

test('installs nothing after a failed refresh, and shows the reason', async ($, on) => {
  const ran = computer(on, '0.5.0', { failing: 'marketplace update' })
  expect((await $.command.run(RUN)).text).toContain('The update failed: no network')
  expect(ran.length).toBe(2)
})

test('the changelog of an unknown old version shows only the new one', () => {
  expect(changesBetween(CHANGELOG, '0.1.0', '0.5.0')).toBe('## 0.5.0 - x\n\n- five')
  expect(changesBetween(CHANGELOG, '0.3.0', '9.0.0')).toBe('')
})
