/**
 * Draws Mermaid's C4 diagrams (C4Context, C4Container, C4Component, C4Dynamic, C4Deployment) as text.
 *
 * Every box shows what the C4 model asks for: name, [type: technology], description. The layout goes from top to
 * bottom and wraps to the columns it is given. A label that finds no room becomes a number, listed under the drawing.
 */
import { clusters, stringWidth } from './vendor/grok-mermaid/width.js'

export type Cls =
  | 'none' | 'edge' | 'edgeLabel' | 'frame' | 'name' | 'kind' | 'text'
  | 'person' | 'system' | 'container' | 'component' | 'external'
export type Span = { text: string; cls: Cls }
export type Drawing = { title: string; width: number; rows: Span[][]; notes: string[] }

type Shape = 'person' | 'system' | 'container' | 'component'
type Element = { is: 'element'; id: string; name: string; type: string; about: string; cls: Cls; isPerson: boolean }
type Group = { is: 'group'; id: string; name: string; items: Item[] }
type Item = Element | Group
type Relation = { from: string; to: string; label: string; isBoth: boolean; isUp: boolean }
type Rect = { x: number; y: number; w: number; h: number }
type Model = { title: string; root: Group; relations: Relation[]; unread: string[] }

const HEADER = /^C4(Context|Container|Component|Dynamic|Deployment)\b/

export const isC4 = (source: string): boolean =>
  HEADER.test(source.split('\n').map(line => line.trim()).find(line => line && !line.startsWith('%%')) ?? '')

// ------------------------------------------------------------------ reading

/** The arguments of a macro: quoted or bare, with `$name="value"` kept apart. */
function readArgs(text: string): { list: string[]; named: Record<string, string> } {
  const parts: string[] = []
  let current = '', isQuoted = false
  for (const ch of text) {
    if (ch === '"') isQuoted = !isQuoted
    if (ch === ',' && !isQuoted) { parts.push(current); current = '' } else current += ch
  }
  if (current.trim() || parts.length) parts.push(current)
  const list: string[] = [], named: Record<string, string> = {}
  const clean = (s: string) =>
    s.trim().replace(/^"|"$/g, '').replace(/<br\s*\/?>/gi, ' ').replace(/\s+/g, ' ').trim().normalize('NFC')
  for (const part of parts) {
    const match = /^\s*\$(\w+)\s*=\s*(.*)$/s.exec(part)
    if (match) named[match[1]!] = clean(match[2]!)
    else list.push(clean(part))
  }
  return { list, named }
}

export function parseC4(source: string): Model {
  const root: Group = { is: 'group', id: '', name: '', items: [] }
  const model: Model = { title: '', root, relations: [], unread: [] }
  const open: Group[] = [root]
  let waiting: Group | undefined, steps = 0
  const isDynamic = /^\s*C4Dynamic\b/m.test(source)
  for (const raw of source.split('\n')) {
    let line = raw.trim()
    if (!line || line.startsWith('%%') || HEADER.test(line) || /^(accTitle|accDescr|direction)\b/.test(line)) continue
    const title = /^title\s+(.*)$/.exec(line)
    if (title) { model.title = title[1]!.trim(); continue }
    if (line === '{' && waiting) { open.push(waiting); waiting = undefined; continue }
    while (line.startsWith('}')) { if (open.length > 1) open.pop(); line = line.slice(1).trim() }
    if (!line) continue
    const macro = /^(\w+)\s*\((.*)\)\s*(\{?)\s*(\}?)$/.exec(line)
    if (!macro) { model.unread.push(raw.trim()); continue }
    const [, word, inner, brace, end] = macro as unknown as [string, string, string, string, string]
    if (/^(Update|Add|Layout|SHOW_|HIDE_|Lay_)/.test(word)) continue
    const { list, named } = readArgs(inner)
    const parent = open[open.length - 1]!
    const relation = /^(Bi)?Rel(Index)?(_\w+)?$/.exec(word)
    if (relation) {
      if (relation[2]) list.shift()
      const [from = '', to = '', label = '', tech = ''] = list
      const technology = named.techn || tech, isBack = relation[3] === '_Back'
      steps++
      model.relations.push({
        from: isBack ? to : from, to: isBack ? from : to, isBoth: relation[1] === 'Bi',
        isUp: /^_(U|Up)$/.test(relation[3] ?? ''),
        label: (isDynamic ? `${steps}. ` : '') + label + (technology ? ` [${technology}]` : ''),
      })
      continue
    }
    const shape = /^(Person|System|Container|Component)(Db|Queue)?(_Ext)?$/.exec(word)
    if (shape) {
      const kind = shape[1]!.toLowerCase() as Shape, isExternal = !!shape[3]
      const hasTech = kind === 'container' || kind === 'component'
      const [id = '', name = id, third = '', fourth = ''] = list
      const tech = named.techn || (hasTech ? third : '')
      const store = shape[2] === 'Db' ? 'database' : shape[2] === 'Queue' ? 'queue' : ''
      const base = kind === 'person' ? 'Person' : kind === 'system' ? (isExternal ? 'System' : 'Software System') : shape[1]!
      const detail = [tech, store].filter(Boolean).join(', ')
      parent.items.push({
        is: 'element', id, name, isPerson: kind === 'person', cls: isExternal ? 'external' : kind,
        type: `[${isExternal ? 'External ' : ''}${base}${detail ? `: ${detail}` : ''}]`,
        about: named.descr || (hasTech ? fourth : third),
      })
      continue
    }
    if (/^(\w*_)?Boundary$|^(Deployment_)?Node(_[LR])?$/.test(word)) {
      const [id = '', name = id, type = ''] = list
      const known = /^Enterprise/.test(word) ? 'Enterprise' : /^System/.test(word) ? 'Software System'
        : /^Container/.test(word) ? 'Container' : named.type || type || (/Node/.test(word) ? 'Deployment Node' : '')
      const group: Group = { is: 'group', id, name: known ? `${name} [${known}]` : name, items: [] }
      parent.items.push(group)
      if (brace) { if (!end) open.push(group) } else waiting = group
      continue
    }
    model.unread.push(raw.trim())
  }
  return model
}

// ------------------------------------------------------------------ placing

const BOX = 30, GAP_X = 5, GAP_Y = 5, FRAME_X = 4, FRAME_TOP = 2, FRAME_BOTTOM = 2, MARGIN = 4
export const LEAST_COLUMNS = 40

function wrap(text: string, width: number): string[] {
  const lines: string[] = []
  let line = ''
  for (let word of text.split(' ').filter(Boolean)) {
    while (stringWidth(word) > width) {
      if (line) { lines.push(line); line = '' }
      let head = ''
      for (const ch of clusters(word)) { if (stringWidth(head + ch) > width) break; head += ch }
      if (!head) return lines
      lines.push(head)
      word = word.slice(head.length)
    }
    if (!word) continue
    if (line && stringWidth(`${line} ${word}`) > width) { lines.push(line); line = word } else line = line ? `${line} ${word}` : word
  }
  if (line) lines.push(line)
  return lines
}

type Placed = { boxes: Map<string, Rect>; frames: { rect: Rect; name: string }[]; w: number; h: number }
const boxLines = (el: Element, inner: number): Span[] => [
  ...wrap(el.name, inner).map(text => ({ text, cls: 'name' as const })),
  ...wrap(el.type, inner).map(text => ({ text, cls: 'kind' as const })),
  ...wrap(el.about, inner).map(text => ({ text, cls: 'text' as const })),
]

function idsOf(item: Item): string[] {
  return item.is === 'element' ? [item.id] : [item.id, ...item.items.flatMap(idsOf)]
}

/** The row of each item: below everything that leads to it. A relation that closes a circle is left out. */
function ranksOf(items: Item[], relations: Relation[]): Map<Item, number> {
  const owner = new Map<string, Item>()
  for (const item of items) for (const id of idsOf(item)) owner.set(id, item)
  const next = new Map<Item, Set<Item>>(items.map(item => [item, new Set()]))
  for (const { from, to, isUp } of relations) {
    const a = owner.get(isUp ? to : from), b = owner.get(isUp ? from : to)
    if (a && b && a !== b) next.get(a)!.add(b)
  }
  const state = new Map<Item, 'open' | 'done'>(), order: Item[] = []
  const visit = (item: Item): void => {
    state.set(item, 'open')
    for (const to of next.get(item)!) {
      if (state.get(to) === 'open') next.get(item)!.delete(to)
      else if (!state.has(to)) visit(to)
    }
    state.set(item, 'done')
    order.unshift(item)
  }
  for (const item of items) if (!state.has(item)) visit(item)
  const rank = new Map<Item, number>(items.map(item => [item, 0]))
  for (const item of order) for (const to of next.get(item)!) rank.set(to, Math.max(rank.get(to)!, rank.get(item)! + 1))
  return rank
}

function place(items: Item[], relations: Relation[], width: number): Placed {
  const rank = ranksOf(items, relations), out: Placed = { boxes: new Map(), frames: [], w: 0, h: 0 }
  const boxW = Math.min(BOX, width), perRow = Math.max(1, Math.floor((width + GAP_X) / (boxW + GAP_X)))
  type Part = { w: number; h: number; put: (x: number, y: number) => void }
  const rows: Part[][] = [], column = new Map<string, number>()
  const wish = (el: Element): number => {
    const at = relations.flatMap(r => (r.to === el.id ? [r.from] : r.from === el.id ? [r.to] : []))
      .map(id => column.get(id)).filter((n): n is number => n !== undefined)
    return at.length ? at.reduce((a, b) => a + b, 0) / at.length : 0.5
  }
  for (const level of [...new Set(rank.values())].sort((a, b) => a - b)) {
    const here = items.filter(item => rank.get(item) === level)
    const elements = here.filter((item): item is Element => item.is === 'element')
      .map((el, i) => ({ el, i, at: wish(el) })).sort((a, b) => a.at - b.at || a.i - b.i).map(one => one.el)
    for (let i = 0; i < elements.length; i += perRow) {
      const row = elements.slice(i, i + perRow)
      const h = Math.max(...row.map(el => boxLines(el, boxW - 4).length)) + 2
      row.forEach((el, n) => column.set(el.id, (n + 0.5) / row.length))
      rows.push(row.map(el => ({ w: boxW, h, put: (x, y) => void out.boxes.set(el.id, { x, y, w: boxW, h }) })))
    }
    for (const group of here.filter((item): item is Group => item.is === 'group')) {
      const inner = place(group.items, relations, width - 2 * FRAME_X)
      const nameW = Math.min(stringWidth(group.name) + 6, width)
      const w = Math.max(inner.w + 2 * FRAME_X, nameW), h = inner.h + FRAME_TOP + FRAME_BOTTOM
      rows.push([{ w, h, put: (x, y) => {
        const dx = x + Math.floor((w - inner.w) / 2), dy = y + FRAME_TOP
        out.frames.push({ rect: { x, y, w, h }, name: group.name })
        for (const [id, r] of inner.boxes) out.boxes.set(id, { ...r, x: r.x + dx, y: r.y + dy })
        for (const f of inner.frames) out.frames.push({ ...f, rect: { ...f.rect, x: f.rect.x + dx, y: f.rect.y + dy } })
        if (group.id && !out.boxes.has(group.id)) out.boxes.set(group.id, { x, y, w, h })
      } }])
    }
  }
  const rowW = (row: Part[]) => row.reduce((sum, part) => sum + part.w, 0) + GAP_X * (row.length - 1)
  out.w = Math.max(0, ...rows.map(rowW))
  let y = 0
  for (const row of rows) {
    let x = Math.floor((out.w - rowW(row)) / 2)
    for (const part of row) { part.put(x, y); x += part.w + GAP_X }
    y += Math.max(...row.map(part => part.h)) + GAP_Y
  }
  out.h = Math.max(0, y - GAP_Y)
  return out
}

// ------------------------------------------------------------------ drawing

const UP = 1, RIGHT = 2, DOWN = 4, LEFT = 8
const DIRS = [{ dx: 0, dy: -1, bit: UP }, { dx: 1, dy: 0, bit: RIGHT }, { dx: 0, dy: 1, bit: DOWN }, { dx: -1, dy: 0, bit: LEFT }]
const LINES: Record<number, string> = {
  [UP]: '│', [DOWN]: '│', [UP | DOWN]: '│', [LEFT]: '─', [RIGHT]: '─', [LEFT | RIGHT]: '─', [DOWN | RIGHT]: '┌',
  [DOWN | LEFT]: '┐', [UP | RIGHT]: '└', [UP | LEFT]: '┘', [UP | DOWN | LEFT | RIGHT]: '┼',
}
const HEADS = ['▲', '►', '▼', '◄']
/** What one column costs an arrow; one row costs 1. */
const STEP_X = 0.6
const FREE = 0, WALL = 1, FRAME_H = 2, FRAME_V = 3

class Canvas {
  readonly ch: string[]
  readonly cls: Cls[]
  readonly kind: Uint8Array
  readonly line: Uint8Array
  readonly w: number
  readonly h: number
  constructor(w: number, h: number) {
    this.w = w
    this.h = h
    this.ch = new Array(w * h).fill(' ')
    this.cls = new Array(w * h).fill('none')
    this.kind = new Uint8Array(w * h)
    this.line = new Uint8Array(w * h)
  }
  set(x: number, y: number, ch: string, cls: Cls, kind?: number): void {
    const at = y * this.w + x
    this.ch[at] = ch
    this.cls[at] = cls
    if (kind !== undefined) this.kind[at] = kind
  }
  text(x: number, y: number, text: string, cls: Cls): void {
    for (const ch of clusters(text)) {
      const wide = stringWidth(ch)
      if (!wide) continue
      this.set(x, y, ch, cls, WALL)
      if (wide === 2) this.set(x + 1, y, '', cls, WALL)
      x += wide
    }
  }
  isEmpty(x: number, y: number, w: number, h: number): boolean {
    if (x < 0 || y < 0 || x + w > this.w || y + h > this.h) return false
    for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) {
      const at = j * this.w + i
      if (this.kind[at] !== FREE || this.line[at]) return false
    }
    return true
  }
  rows(): Span[][] {
    const rows: Span[][] = []
    for (let y = 0; y < this.h; y++) {
      const row: Span[] = []
      for (let x = 0; x < this.w; x++) {
        const at = y * this.w + x, last = row[row.length - 1]
        const cls = this.ch[at] === ' ' ? (last?.cls ?? 'none') : this.cls[at]!
        if (last && last.cls === cls) last.text += this.ch[at]
        else row.push({ text: this.ch[at]!, cls })
      }
      const tail = row[row.length - 1]
      if (tail) tail.text = tail.text.trimEnd()
      rows.push(row.filter(span => span.text))
    }
    while (rows.length && !rows[rows.length - 1]!.length) rows.pop()
    return rows
  }
}

function drawFrame(canvas: Canvas, { x, y, w, h }: Rect, name: string): void {
  for (let i = x + 1; i < x + w - 1; i++) for (const j of [y, y + h - 1]) canvas.set(i, j, '┄', 'frame', FRAME_H)
  for (let j = y + 1; j < y + h - 1; j++) for (const i of [x, x + w - 1]) canvas.set(i, j, '┊', 'frame', FRAME_V)
  for (const [i, j, ch] of [[x, y, '┌'], [x + w - 1, y, '┐'], [x, y + h - 1, '└'], [x + w - 1, y + h - 1, '┘']] as const)
    canvas.set(i, j, ch, 'frame', WALL)
  canvas.text(x + 2, y, ` ${wrap(name, w - 6)[0] ?? ''} `, 'frame')
}

function drawBox(canvas: Canvas, { x, y, w, h }: Rect, el: Element): void {
  const [a, b, c, d] = el.isPerson ? '╭╮╰╯' : '┌┐└┘'
  for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) {
    const isSide = i === x || i === x + w - 1, isEdge = j === y || j === y + h - 1
    canvas.set(i, j, isSide && isEdge ? (j === y ? (i === x ? a! : b!) : i === x ? c! : d!) : isEdge ? '─' : isSide ? '│' : ' ', el.cls, WALL)
  }
  const lines = boxLines(el, w - 4), top = y + 1 + Math.floor((h - 2 - lines.length) / 2)
  lines.forEach(({ text, cls }, i) => canvas.text(x + Math.floor((w - stringWidth(text)) / 2), top + i, text, cls))
}

type Path = { cells: number[]; dirs: number[]; out: number }

/** The cheapest way from one box to another: short, few corners, across other lines but never along them. */
function route(canvas: Canvas, from: Rect, to: Rect): Path | undefined {
  const { w, h, kind, line } = canvas, size = w * h * 4
  const cost = new Float64Array(size).fill(Infinity), back = new Int32Array(size).fill(-1)
  const isDone = new Uint8Array(size)
  const heap: number[] = [], keys: number[] = []
  const push = (key: number, state: number): void => {
    let i = heap.length
    heap.push(state); keys.push(key)
    while (i > 0) {
      const up = (i - 1) >> 1
      if (keys[up]! <= key) break
      heap[i] = heap[up]!; keys[i] = keys[up]!; i = up
    }
    heap[i] = state; keys[i] = key
  }
  const pop = (): [number, number] => {
    const state = heap[0]!, key = keys[0]!, lastState = heap.pop()!, lastKey = keys.pop()!
    if (heap.length) {
      let i = 0
      for (;;) {
        let kid = 2 * i + 1
        if (kid >= heap.length) break
        if (kid + 1 < heap.length && keys[kid + 1]! < keys[kid]!) kid++
        if (keys[kid]! >= lastKey) break
        heap[i] = heap[kid]!; keys[i] = keys[kid]!; i = kid
      }
      heap[i] = lastState; keys[i] = lastKey
    }
    return [key, state]
  }
  /** Cells just outside a box, with the direction that leaves it and what it costs to use them. */
  const ports = (r: Rect): { at: number; dir: number; extra: number }[] => {
    const found: { at: number; dir: number; extra: number }[] = [], cx = r.x + (r.w - 1) / 2
    for (let x = r.x + 2; x < r.x + r.w - 2; x++) {
      const extra = Math.abs(x - cx) * 0.2
      if (r.y > 0) found.push({ at: (r.y - 1) * w + x, dir: 0, extra })
      if (r.y + r.h < h) found.push({ at: (r.y + r.h) * w + x, dir: 2, extra })
    }
    for (let y = r.y + 1; y < r.y + r.h - 1; y++) {
      if (r.x > 0) found.push({ at: y * w + r.x - 1, dir: 3, extra: 3 })
      if (r.x + r.w < w) found.push({ at: y * w + r.x + r.w, dir: 1, extra: 3 })
    }
    return found.filter(port => kind[port.at] === FREE && !line[port.at])
  }
  // The least that is still to pay from a cell to the ring around the target. It sends the search towards the target.
  const left = to.x - 1, right = to.x + to.w, top = to.y - 1, bottom = to.y + to.h
  const ahead = (x: number, y: number): number =>
    (x < left ? left - x : x > right ? x - right : 0) * STEP_X + (y < top ? top - y : y > bottom ? y - bottom : 0)
  const isNear = (at: number): boolean => at >= 0 && at < w * h && (kind[at] === WALL || line[at] !== 0)
  const goals = new Map<number, number>()
  for (const { at, dir, extra } of ports(to)) goals.set(at * 4 + ((dir + 2) % 4), extra)
  for (const { at, dir, extra } of ports(from)) {
    cost[at * 4 + dir] = extra
    push(extra + ahead(at % w, Math.floor(at / w)), at * 4 + dir)
  }
  let best = Infinity, end = -1
  while (heap.length) {
    const [key, state] = pop()
    if (key >= best) break
    if (isDone[state]) continue
    isDone[state] = 1
    const paid = cost[state]!, goal = goals.get(state)
    if (goal !== undefined && paid + goal < best) { best = paid + goal; end = state }
    const at = state >> 2, dir = state & 3, x = at % w, y = (at - x) / w
    const isBusy = line[at] !== 0 || kind[at] !== FREE
    for (let turn = 0; turn < 4; turn++) {
      if ((turn + 2) % 4 === dir || (isBusy && turn !== dir)) continue
      const nx = x + DIRS[turn]!.dx, ny = y + DIRS[turn]!.dy
      if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue
      const to = ny * w + nx, isVertical = turn % 2 === 0
      let step = isVertical ? 1 : STEP_X
      if (kind[to] === WALL || kind[to] === (isVertical ? FRAME_V : FRAME_H)) continue
      if (line[to]) {
        if (line[to] !== (isVertical ? LEFT | RIGHT : UP | DOWN)) continue
        step += 6
      }
      if (turn !== dir) step += 3
      const aside = isVertical ? 1 : w
      if (isNear(to - aside)) step += 0.7
      if (isNear(to + aside)) step += 0.7
      const total = paid + step, target = to * 4 + turn
      if (total < cost[target]!) { cost[target] = total; back[target] = state; push(total + ahead(nx, ny), target) }
    }
  }
  if (end < 0) return undefined
  const cells: number[] = [], dirs: number[] = []
  for (let state = end; state >= 0; state = back[state]!) { cells.unshift(state >> 2); dirs.unshift(state & 3) }
  return { cells, dirs, out: dirs[dirs.length - 1]! }
}

function drawPath(canvas: Canvas, path: Path, isBoth: boolean): void {
  const { cells, dirs } = path
  cells.forEach((at, i) => {
    const into = DIRS[(dirs[i]! + 2) % 4]!.bit, on = DIRS[dirs[i + 1] ?? path.out]!.bit
    canvas.line[at]! |= into | on
    const x = at % canvas.w, y = (at - x) / canvas.w
    canvas.set(x, y, LINES[canvas.line[at]!] ?? '┼', 'edge')
  })
  const last = cells[cells.length - 1]!, first = cells[0]!
  // A wall, so that no later line runs over the arrowhead.
  const head = (at: number, dir: number) => canvas.set(at % canvas.w, Math.floor(at / canvas.w), HEADS[dir]!, 'edge', WALL)
  head(last, path.out)
  if (isBoth && first !== last) head(first, (dirs[0]! + 2) % 4)
}

/** Writes the lines next to the path, as near to its middle as there is room. */
function drawLabel(canvas: Canvas, path: Path, lines: string[]): boolean {
  const w = Math.max(...lines.map(line => stringWidth(line))), h = lines.length, middle = (path.cells.length - 1) / 2
  let best: { x: number; y: number; score: number } | undefined
  path.cells.forEach((at, i) => {
    const x = at % canvas.w, y = (at - x) / canvas.w, isVertical = path.dirs[i]! % 2 === 0
    const spots = isVertical
      ? [{ x: x + 2, y: y - ((h - 1) >> 1), extra: 0 }, { x: x - 1 - w, y: y - ((h - 1) >> 1), extra: 0.5 }]
      : [{ x: x - (w >> 1), y: y - h, extra: 1 }, { x: x - (w >> 1), y: y + 1, extra: 1.5 }]
    for (const spot of spots) {
      const score = Math.abs(i - middle) + spot.extra
      if (best && best.score <= score) continue
      // One free column on each side keeps the words off the neighbouring lines.
      const isRight = isVertical && spot.x > x, isLeft = isVertical && !isRight
      if (canvas.isEmpty(isRight ? spot.x : spot.x - 1, spot.y, isRight || isLeft ? w + 1 : w + 2, h)) best = { ...spot, score }
    }
  })
  if (!best) return false
  lines.forEach((line, i) => canvas.text(best!.x, best!.y + i, line, 'edgeLabel'))
  return true
}

/** Undefined when there is nothing to draw, or not enough room for one box. */
export function drawC4(source: string, columns: number): Drawing | undefined {
  if (columns < LEAST_COLUMNS) return undefined
  const model = parseC4(source)
  const elements = new Map<string, Element>()
  const collect = (item: Item): void => item.is === 'element' ? void elements.set(item.id, item) : item.items.forEach(collect)
  collect(model.root)
  if (!elements.size) return undefined
  const placed = place(model.root.items, model.relations, columns - 2 * MARGIN)
  const canvas = new Canvas(placed.w + 2 * MARGIN, placed.h + 2)
  const shift = (r: Rect): Rect => ({ ...r, x: r.x + MARGIN, y: r.y + 1 })
  for (const { rect, name } of placed.frames) drawFrame(canvas, shift(rect), name)
  for (const [id, el] of elements) drawBox(canvas, shift(placed.boxes.get(id)!), el)

  const nameOf = (id: string): string => elements.get(id)?.name ?? (id || '?'), notes: string[] = []
  const lines: { relation: Relation; path: Path }[] = [], apart: Relation[] = []
  const distance = ({ from, to }: Relation): number => {
    const a = placed.boxes.get(from)!, b = placed.boxes.get(to)!
    return Math.abs(a.y - b.y) + Math.abs(a.x + a.w / 2 - b.x - b.w / 2) / 2
  }
  const known = model.relations.filter(r => elements.has(r.from) && elements.has(r.to) && r.from !== r.to)
  for (const relation of [...known].sort((a, b) => distance(a) - distance(b))) {
    const path = route(canvas, shift(placed.boxes.get(relation.from)!), shift(placed.boxes.get(relation.to)!))
    if (!path) { apart.push(relation); continue }
    drawPath(canvas, path, relation.isBoth)
    lines.push({ relation, path })
  }
  const numbered = lines.filter(({ relation: { label }, path }) => label && ![28, 20, 15, 11].some(width => {
    const words = wrap(label, width)
    return words.length <= 4 && drawLabel(canvas, path, words)
  }))
  const say = ({ from, to, label, isBoth }: Relation): string => `${nameOf(from)} ${isBoth ? '↔' : '→'} ${nameOf(to)}${label ? `: ${label}` : ''}`
  numbered.sort((a, b) => model.relations.indexOf(a.relation) - model.relations.indexOf(b.relation)).forEach(({ relation, path }, i) => {
    const isMarked = drawLabel(canvas, path, [`(${i + 1})`])
    notes.push(`${isMarked ? `(${i + 1})` : '(-)'} ${say(relation)}`)
  })
  notes.push(...[...apart, ...model.relations.filter(r => !known.includes(r))].map(r => `Not drawn: ${say(r)}`))
  notes.push(...model.unread.map(line => `Not understood: ${line}`))
  return { title: model.title, width: canvas.w, rows: canvas.rows(), notes }
}
