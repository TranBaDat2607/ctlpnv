/** One drawing for every kind of Mermaid diagram: C4 by c4.ts, the others by grok-mermaid. */
import { drawC4, isC4 } from './c4'
import type { Cls, Drawing, Span } from './c4'
import { render } from './vendor/grok-mermaid/index.js'

const CLASSES: Record<string, Cls> = { border: 'container', text: 'name', edge: 'edge', edgeLabel: 'edgeLabel', title: 'name' }

const KEPT = 60
const drawings = new Map<string, Drawing | undefined>()

/**
 * Undefined when the source cannot be drawn; the reader then sees the source. The chat asks again on every redraw, so
 * the latest drawings are kept.
 */
export function draw(source: string, columns: number): Drawing | undefined {
  const key = `${columns}\n${source}`
  if (!drawings.has(key)) {
    if (drawings.size >= KEPT) drawings.delete(drawings.keys().next().value!)
    drawings.set(key, drawNew(source, columns))
  }
  return drawings.get(key)
}

function drawNew(source: string, columns: number): Drawing | undefined {
  try {
    if (isC4(source)) return drawC4(source, columns)
    const art = render(source)
    if (!art) return undefined
    const rows = art.styled.map(row => row.map(({ text, cls }): Span => ({ text, cls: CLASSES[cls] ?? 'none' })))
    return { title: '', width: art.width, rows, notes: art.warnings.map(text => `Not understood: ${text}`) }
  } catch {
    return undefined
  }
}

/** The part of a row from one column on, at most so many columns wide. */
export function crop(row: Span[], from: number, columns: number, widthOf: (text: string) => number): Span[] {
  const out: Span[] = []
  let x = 0
  for (const { text, cls } of row) {
    let part = ''
    for (const ch of text) {
      const wide = widthOf(ch)
      if (x >= from && x + wide <= from + columns) part += ch
      x += wide
    }
    if (part) out.push({ text: part, cls })
  }
  return out
}

/** The Mermaid blocks of a reply, first to last, as the chat draws them: none that stand inside another block or a list. */
export function mermaidBlocks(text: string): string[] {
  const found: string[] = []
  let fence = '', language = '', lines: string[] = []
  for (const line of text.split('\n')) {
    const mark = /^ {0,3}(`{3,}|~{3,})\s*(\S*)/.exec(line)
    if (!fence) {
      if (mark) { fence = mark[1]!; language = mark[2]!.toLowerCase(); lines = [] }
    } else if (mark && !mark[2] && mark[1]!.startsWith(fence)) {
      if (language === 'mermaid') found.push(lines.join('\n'))
      fence = ''
    } else lines.push(line)
  }
  return found
}
