# Contributing

Bug reports and real sessions that went wrong are the most useful contributions. Please say which command you typed, what
you expected and what happened, and leave out anything private.

## Before you change something

- The reasons behind the design are in [docs/architecture/SAD.md](docs/architecture/SAD.md). Section 9 lists the decisions
  and what was rejected.
- ctlpnv stays small and general: no built-in language, test tool, CI system or industry standard. The gate is two
  Python files with the standard library only and at most 1,000 lines each: `gate.py` decides, `proof.py` runs tests and
  replaces code for a moment.
- Rules that must hold belong in the gate, with a test. Skills hold what needs judgement.

## Try it out

```
git clone https://github.com/TranBaDat2607/ctlpnv
cd ctlpnv
python3 -m pytest tests                          # needs pytest and the packages below, and Node.js for one test
ruff check .                                     # needs ruff, in the version that tests.yml names
claude plugin test .                             # /ctlpnv-update, and the diagrams
claude plugin validate . --strict
claude --plugin-dir .                            # use your copy in a project
```

The tests of the CI workflow and of the skills' form need `pip install pytest-xdist pytest-split pyyaml`. With them,
`python3 -m pytest tests -n auto` is much faster. CI splits the tests into parts of similar length with the times in
`tests/durations.json`. A test that is missing there still runs.
When the parts have drifted apart, measure again:

```
python3 -m pytest tests -n auto --store-durations --clean-durations --durations-path tests/durations.json
```

Changed a skill? Try it in a small throwaway project, also outside auto mode: permissions behave differently there.
The cases in `evals/` run with `claude plugin eval . --scaffold --allow-tools Bash Write Edit --no-publish`. They use the
model and cost money.

## Release

Users get an update only when `version` in `.claude-plugin/plugin.json` on `main` changes. So raise it only in the commit
that is tagged as the release, together with the changelog entry, which `/ctlpnv-update` shows.

## Licences

Do not copy from projects whose licence does not allow it. Adapted MIT text needs an entry in `THIRD_PARTY_NOTICES`.
