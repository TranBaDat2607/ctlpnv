import { expect, test } from 'claude-code/testing'
import type { On } from 'claude-code'

import { DRAWING } from './drawing'

const FACTS = { model: 'm', promptModel: 'm', surfaces: [], tools: [], outputStyle: null, traits: [] } as const
const engine = (on: On) => on('prompt.compose', () => ({ sections: [{ id: 'intro', text: 'Intro', scope: 'shared' }] }))

test('every session is told what to draw with, beside how to ask', async ($, on) => {
  engine(on)
  const { sections } = await $.prompt.compose(FACTS)
  expect(sections.map(({ id }) => id).sort()).toEqual(['ctlpnv:asking', 'ctlpnv:drawing', 'intro'])
  expect(sections.find(({ id }) => id === 'ctlpnv:drawing')!.text).toBe(DRAWING)
})

test('the setting switches off only the drawing', { options: { draw_with_ctlpnv: false } }, async ($, on) => {
  engine(on)
  expect((await $.prompt.compose(FACTS)).sections.map(({ id }) => id)).toEqual(['intro', 'ctlpnv:asking'])
})
