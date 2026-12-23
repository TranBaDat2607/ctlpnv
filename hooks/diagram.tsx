import { atom, read, update } from 'claude-code'
import type { CommandSpec, Register, TextProps } from 'claude-code'

import type { Shown } from '../types'
import type { Cls } from './c4'
import { crop, draw, mermaidBlocks } from './draw'
import { stringWidth } from './vendor/grok-mermaid/width.js'

/**
 * Draws the Mermaid diagrams in Claude's replies, and shows one in a panel after a click or /show-diagram. It only
 * draws: the reply keeps its source, and neither the gate nor a file of the project is touched.
 */
export const SHOW: CommandSpec = {
  name: 'show-diagram',
  description: 'Show the latest diagram in a panel; 2 shows the second latest, and so on',
}

const PANE = 'diagram'
const TITLE = 'Diagram'
const NOTHING: Shown = { source: '', from: 0 }
const shown = atom({ plugin: 'ctlpnv', key: 'shown' } as const, NOTHING, { shape: 'shown-1' })

// Blue for what belongs to the system and grey for what does not, as the C4 model draws them.
const STYLE: Record<Cls, TextProps> = {
  none: {}, text: {}, kind: { dimColor: true }, name: { bold: true }, edge: { dimColor: true }, edgeLabel: { italic: true },
  frame: { color: '#8a8f98' }, external: { color: '#999999' },
  person: { color: '#3d85c6' }, system: { color: '#2f7fd1' }, container: { color: '#438dd5' }, component: { color: '#5fa3dc' },
}

export const register: Register = on => {
  on('command.run', { command: 'show-diagram' }, async ($, e) => {
    // Read from the conversation, so the order holds after a reload or a resume.
    const replies = (await $.session.messages()).filter(message => message.role === 'assistant')
    const latestFirst = replies.flatMap(({ text }) => mermaidBlocks(text)).filter(one => draw(one, 200)).reverse()
    const number = Number(e.args.trim() || 1), count = latestFirst.length
    const source = latestFirst[number - 1]
    if (!source) return { text: count ? `Give a number from 1 (the latest) to ${count} (the oldest).` : 'There is no diagram in this conversation yet.' }
    await update($, shown, () => ({ source, from: 0 }))
    const opened = await $.ui.open({ id: PANE, title: TITLE })

    return { text: opened.isPlaced ? `${number === 1 ? 'The latest' : `Number ${number} from the latest`} of ${count} diagram${count === 1 ? '' : 's'} is in the panel.` : `The panel is waiting: ${opened.reason}` }
  })

  on('ui.render', { component: 'CodeBlock', props: { language: 'mermaid' } }, async ($, e, next) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    if (!e.props.isClosed) return <Text dimColor>Drawing a diagram...</Text>
    const { source } = e.props
    // The reply is indented by two columns, and the button keeps one for its focus bar.
    const columns = Math.max(20, (e.viewport?.columns ?? 80) - 6)
    const drawing = draw(source, columns)
    if (!drawing) return next(e)
    const isCut = drawing.width > columns

    return (
      <Button
        key={`open-${e.requestId}`}
        label="Open the diagram in the panel"
        plain
        onPress={async () => {
          await update($, shown, () => ({ source, from: 0 }))
          await $.ui.open({ id: PANE, title: TITLE })
        }}
      >
        <Box flexDirection="column">
          {drawing.title && <Text bold>{drawing.title}</Text>}
          {drawing.rows.map(row => (
            <Text wrap="truncate-end">
              {row.length ? crop(row, 0, columns, stringWidth).map(({ text, cls }) => <Text {...STYLE[cls]}>{text}</Text>) : ' '}
            </Text>
          ))}
          {drawing.notes.map(note => <Text>{note}</Text>)}
          <Text dimColor>
            {isCut ? `Cut off: ${drawing.width} columns wide. ` : ''}Click to open it in the panel
          </Text>
        </Box>
      </Button>
    )
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Button, Text } = $.ui.resolve(e)
    const { source, from } = await read($, shown)
    if (!source) return <Text dimColor>No diagram yet. Click one in the chat.</Text>
    const columns = e.props.bodyColumns
    const drawing = draw(source, columns)
    if (!drawing) return <Text>The panel is too narrow for this diagram. Make it wider.</Text>
    const last = Math.max(0, drawing.width - columns), start = Math.min(from, last)
    const step = Math.max(10, Math.floor(columns / 2))
    const move = (to: number) => () => update($, shown, now => ({ ...now, from: Math.max(0, Math.min(last, to)) }))

    return (
      <Box flexDirection="column">
        <Box flexDirection="row" columnGap={1}>
          {last > 0 && <Button key="left" hotkey="h" onPress={move(start - step)}>left</Button>}
          {last > 0 && <Button key="right" hotkey="l" onPress={move(start + step)}>right</Button>}
          {e.props.placement !== 'full' && (
            <Button key="full" hotkey="f" onPress={async () => void (await $.ui.open({ id: PANE, title: TITLE, placement: 'full' }))}>
              full window
            </Button>
          )}
          {last > 0 && <Text dimColor>columns {start + 1}-{start + columns} of {drawing.width}</Text>}
        </Box>
        {drawing.title && <Text bold>{drawing.title}</Text>}
        <Box flexDirection="column" overflowY="scroll">
          {drawing.rows.map(row => (
            <Text wrap="truncate-end">
              {row.length ? crop(row, start, columns, stringWidth).map(({ text, cls }) => <Text {...STYLE[cls]}>{text}</Text>) : ' '}
            </Text>
          ))}
          {drawing.notes.map(note => <Text>{note}</Text>)}
        </Box>
      </Box>
    )
  })
}
