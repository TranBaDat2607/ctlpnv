import { expect, test } from 'claude-code/testing'

const C4 = `C4Container
title Shop
Person(user, "Customer", "Buys things")
System_Boundary(shop, "Shop") {
  Container(web, "Web UI", "React", "Shows orders")
}
Rel(user, web, "Orders with", "HTTPS")`
const WIDE = 'flowchart LR\n' + 'abcdefgh'.split('').map((n, i, all) => `${n}[Component ${n}] --> ${all[i + 1] ?? 'z'}[Component ${all[i + 1] ?? 'z'}]`).join('\n')
const TYPED = { origin: { kind: 'composer' }, presentation: { isFullscreen: true, columns: 120 } } as const
const block = (source: string, language = 'mermaid', isClosed = true) => ({
  plugin: 'ctlpnv', component: 'CodeBlock', requestId: `b-${source.length}`, surface: 'terminal',
  viewport: { columns: 90, rows: 40 }, props: { language, source, isClosed },
} as const)
const pane = (bodyColumns: number) => ({
  plugin: 'ctlpnv', component: 'Pane', requestId: 'diagram', surface: 'terminal',
  props: { title: 'Diagram', isFocused: true, bodyColumns, placement: 'dock', scroll: { offset: 0, bodyRows: 30 }, view: {} },
} as const)

test('a click on a C4 diagram in the chat opens it in the panel', async ($, on) => {
  const opened: string[] = []
  on('ui.open', (_, e) => { opened.push(e.id); return { value: { isPlaced: true } } })
  const chat = await $.ui.mount(block(C4))
  for (const text of [/Customer/, /\[Container: React\]/, /Shows orders/, /Orders with \[HTTPS\]/, /Shop \[Software System\]/])
    expect(await chat.find({ type: 'Text', text })).toBeDefined()
  await chat.press({ key: `open-b-${C4.length}` })
  expect(opened).toEqual(['diagram'])
  const panel = await $.ui.mount(pane(60))
  expect(await panel.find({ type: 'Text', text: /\[Container: React\]/ })).toBeDefined()
  expect(await panel.find({ key: 'right' })).toBeUndefined()
})

test('a drawing wider than the panel moves sideways and stops at its end', async ($, on) => {
  on('ui.open', () => ({ value: { isPlaced: true } }))
  const chat = await $.ui.mount(block(WIDE))
  expect(await chat.find({ type: 'Text', text: /Cut off/ })).toBeDefined()
  await chat.press({ key: `open-b-${WIDE.length}` })
  const panel = await $.ui.mount(pane(50))
  expect(await panel.find({ type: 'Text', text: /Component z/ })).toBeUndefined()
  for (let i = 0; i < 12; i++) await panel.press({ key: 'right' })
  expect(await panel.find({ type: 'Text', text: /Component z/ })).toBeDefined()
  for (let i = 0; i < 12; i++) await panel.press({ key: 'left' })
  expect(await panel.find({ type: 'Text', text: /columns 1-50/ })).toBeDefined()
})

test('what cannot be drawn is left to Claude Code', async ($, on) => {
  on('ui.render', ($, e) => { const { Text } = $.ui.resolve(e); return <Text>source</Text> })
  for (const one of [block('gantt\n title Plan'), block('C4Context\n title Empty'), block('print(1)', 'python')])
    expect((await (await $.ui.mount(one)).find({ type: 'Text', text: /source/ }))?.text).toBe('source')
})

test('/show-diagram counts back from the latest diagram', async ($, on) => {
  const c4 = (name: string) => `C4Context\nSystem(s, "${name}", "One system")`
  const reply = (text: string) => ({ role: 'assistant' as const, text, toolUses: [] })
  const fenced = (source: string) => `Here:\n\`\`\`mermaid\n${source}\n\`\`\`\nDone.`
  on('session.messages', () => ({ value: [
    reply(fenced(c4('Oldest'))),
    { role: 'user' as const, text: fenced(c4('Pasted')), toolUses: [] },
    reply(`${fenced(c4('Middle'))}\n${fenced(c4('Newest'))}`),
    reply(`\`\`\`\`markdown\n${fenced(c4('Quoted'))}\n\`\`\`\`\n${fenced('gantt\n title Plan')}`),
  ] }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  for (const [args, name] of [['', 'Newest'], ['1', 'Newest'], ['2', 'Middle'], ['3', 'Oldest']] as const) {
    await $.command.run({ command: 'show-diagram', args, ...TYPED })
    const panel = await $.ui.mount(pane(60))
    expect(await panel.find({ type: 'Text', text: new RegExp(name) })).toBeDefined()
    await panel.unmount()
  }
  for (const args of ['4', '0', 'x'])
    expect((await $.command.run({ command: 'show-diagram', args, ...TYPED }))?.text).toBe('Give a number from 1 (the latest) to 3 (the oldest).')
})
