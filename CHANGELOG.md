# Changelog

Versions follow [semantic versioning](https://semver.org). A change that makes a gate stricter is a major version, from
1.0.0 on.

## 0.4.0 - 2026-12-21

- New command `/ctlpnv-update`: updates the plugin to its latest version and shows what is new.
- Specs, plans, code comments and commit messages are written in English, whatever `language` is set in Claude Code.
  Questions and explanations follow that setting.

## 0.3.0 - 2026-12-20

- The plugin has a new name: `ctlpnv`. All commands now start with `/ctlpnv:`. Specs and settings in projects stay valid.

## 0.2.0 - 2026-12-20

First public version.

- Ten skills: `setup`, `design`, `grill`, `spec`, `plan`, `approve`, `build`, `review`, `explain`, `status`
- The agent `spec-critic`, which reads a spec, a plan or a finished change with fresh eyes
- The gate: no code before an approval, no code before a failing test, and a check for CI
