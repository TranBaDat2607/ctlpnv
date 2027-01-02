import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

import { ASKING } from './asking'

const FACTS = { model: 'm', promptModel: 'm', surfaces: [], tools: [], outputStyle: null, traits: [] } as const
const engine = (on: On) => on('prompt.compose', () => ({ sections: [{ id: 'intro', text: 'Intro', scope: 'shared' }] }))

test('every session is told how to ask, after what Claude Code says itself', async ($, on) => {
  engine(on)
  const { sections } = await $.prompt.compose(FACTS)
  expect(sections[0]!.id).toBe('intro')
  expect(sections.find(({ id }) => id === 'ctlpnv:asking')!.text).toBe(ASKING)
})

test('the setting switches it off', { options: { ask_in_dialog: false } }, async ($, on) => {
  engine(on)
  expect((await $.prompt.compose(FACTS)).sections.map(({ id }) => id)).toEqual(['intro', 'ctlpnv:drawing'])
})
