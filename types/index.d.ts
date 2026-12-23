/** The diagram in the panel, and the first column it shows when the drawing is wider than the panel. */
export type Shown = { source: string; from: number }

declare module 'claude-code' {
  interface PluginState {
    'ctlpnv': { shown: Shaped<Shown> }
  }
}
