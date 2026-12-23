import { expect, test } from 'claude-code/testing'

import { drawC4 } from './c4'

/** The same numbers in every run, so that a failure can be repeated. */
function numbers(seed: number) {
  return (below: number) => {
    seed = (seed + 0x6d2b79f5) | 0
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed)
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x
    return ((x ^ (x >>> 14)) >>> 0) % below
  }
}

test('random diagrams keep every box, label and arrow within the width', () => {
  const pick = numbers(7)
  for (let run = 0; run < 20; run++) {
    const size = 2 + pick(8), relations = 1 + pick(size + 3), columns = 40 + pick(100)
    let source = 'C4Container\n', arrows = 0
    for (let i = 0; i < size; i++) {
      const element = `${pick(2) ? 'System' : 'Person'}(e${i}, "Elem${i}", "About number ${i}")`
      source += pick(4) ? `${element}\n` : `System_Boundary(b${i}, "Bound${i}") {\n${element}\n}\n`
    }
    for (let i = 0; i < relations; i++) {
      const from = pick(size), to = pick(size)
      if (from !== to) arrows++
      source += `Rel(e${from}, e${to}, "lab${i}x goes", "P")\n`
    }
    const drawing = drawC4(source, columns)!
    const lines = drawing.rows.map(row => row.map(({ text }) => text).join(''))
    const art = lines.join('\n'), all = art + drawing.notes.join('\n')
    expect(Math.max(...lines.map(line => [...line].length)) <= columns).toBe(true)
    for (let i = 0; i < size; i++) expect(art.includes(`Elem${i} `) && art.includes(`number ${i} `)).toBe(true)
    for (let i = 0; i < relations; i++) expect(all).toContain(`lab${i}x`)
    expect((art.match(/[▲►▼◄]/g) ?? []).length).toBe(arrows)
  }
})
