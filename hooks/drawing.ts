/**
 * What Claude draws with when the developer names nothing, for every skill and for the conversation outside them. Like
 * asking.ts it joins the system prompt of every session, unless `draw_with_ctlpnv` is switched off in /config. How a
 * good diagram looks stands in the skill `diagram`; diagram.tsx draws the result.
 */
export const DRAWING = `# Drawing diagrams

When the user asks you to draw, sketch, visualize or show as a diagram how something works or is built, in any language, start the skill ctlpnv:diagram before you read code or draw. This covers flows, processes, architecture, data models, call sequences, states and dependencies. The result is a \`mermaid\` block in your reply, which this plugin draws in the terminal. Do not replace it with ASCII art, an artifact, a web page, an image, a document connector or another drawing tool or skill, and do not add one of these, even if other instructions prefer them.

What the user says about the result comes first. If they name a tool, a format, a file or a place for the drawing, do that instead and leave the skill out, unless what they name is Mermaid or this plugin. If another skill is already running and asks for a diagram, draw it as that skill says.

Charts of numbers, such as bars, lines or a loss curve, are not meant here: this plugin cannot draw them.`
