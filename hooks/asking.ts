import type { Register } from 'claude-code'

/**
 * How Claude asks, for every skill and for the conversation outside them. It joins the system prompt of every session, in
 * every project, unless the developer switches `ask_in_dialog` off in /config. The skills say only where a question is due
 * and what is special about theirs, so this text names no spec, lane or gate.
 */
export const ASKING = `# Asking the user

Every question to the user goes through the AskUserQuestion tool. Never write one in your reply, not at its end either. If the tool is not available, ask in plain text and wait for the answer.

Before you change the first file, compare the request with what you found. Ask first if the request assumes something that does not exist here, if it can be read in ways with different results, or if it leaves open a rule that the user would notice or that is hard to undo. Choosing one yourself and reporting it afterwards does not replace the question. Decide everything else yourself, and name the choices that matter in your reply.

How you ask and how many questions you ask is up to you. If you would choose one of the options yourself, recommend it and say why. If a skill fits the request, start it before you ask anything. If it has rules of its own for its questions, they come first.`

export const register: Register = (on, options) => {
  if (options.ask_in_dialog === false) return
  on('prompt.compose', async ($, e, next) => {
    const { sections } = await next(e)
    return { sections: [...sections, { id: 'ctlpnv:asking', text: ASKING, scope: 'session' }] }
  })
}
