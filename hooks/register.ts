import type { EngineInterface, Register } from 'claude-code'

import { ASKING } from './asking'
import { register as diagram, SHOW } from './diagram'
import { DRAWING } from './drawing'
import { register as update, UPDATE } from './update'

async function addCommands($: EngineInterface) {
  await $.command.register(UPDATE)
  await $.command.register(SHOW)
}

/**
 * Claude Code loads one module per plugin, and that module may listen to the start of a session only once. So this one
 * joins the parts that run in code, without the model, and adds their commands.
 */
export const register: Register = (on, options) => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    await addCommands($)
    return started
  })

  // After /clear a new session goes on in the same process, without a session.start.
  on('classic.SessionStart', async ($, e, next) => {
    const started = await next(e)
    await addCommands($)
    return started
  }).catch(($, e, next) => next(e))

  // One hook for both texts: a plugin may listen to this event only once.
  on('prompt.compose', async ($, e, next) => {
    const { sections } = await next(e)
    const added = [
      ...(options.ask_in_dialog === false ? [] : [{ id: 'ctlpnv:asking', text: ASKING, scope: 'session' as const }]),
      ...(options.draw_with_ctlpnv === false ? [] : [{ id: 'ctlpnv:drawing', text: DRAWING, scope: 'session' as const }]),
    ]
    return { sections: [...sections, ...added] }
  })

  update(on, options)
  diagram(on, options)
}
