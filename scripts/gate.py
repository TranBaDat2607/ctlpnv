#!/usr/bin/env python3
"""ctlpnv gate: records the approval, runs the tests itself and records the result.

Standard library only. The same file runs in the hooks, on the command line and in CI. It holds the commands, the hooks
and the reading of spec folders; proof.py next to it runs the tests and replaces code for a moment.
Design and reasons: docs/architecture/SAD.md, sections 5.4, 6 and 8.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import re
import shlex
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))  # `python3 -I` leaves this folder out
from proof import (  # noqa: E402, F401
    CONFIG, GateError, Repo, Test, break_once, broken_code, check_listed, compare_tests, content, fails_anyway,
    fingerprint, line_ranges, measure_coverage, old_code, recover, replaced, run_again, run_before, run_broken,
    run_coverage, run_near, run_suite, run_tests, save_for_restore, target_base, test_files, without_new_tests)

CHECKS = ("checklist", "coverage", "flaky")  # what a spec can switch on
DIMENSIONS = ("boundary values", "empty, one and many", "invalid input", "failure halfway", "no permission",
              "done twice or at the same time", "old data")
BREAK_FORM = "--file <code file> --old <text> --new <text> --what <what is broken>"
BREAKS = re.compile(r"^## Breaks[ \t]*$.*?(?=^## |\Z)", flags=re.M | re.S)  # the part of tasks.md that the gate writes
GATE = shlex.quote(str(pathlib.Path(__file__).resolve()))  # in full, so that an agent can run what a message says


# ------------------------------------------------------------- finding the repository

def git_root(start: pathlib.Path) -> pathlib.Path | None:
    for folder in (start, *start.parents):
        if (folder / ".git").exists():
            return folder
    return None


def open_repo(start: pathlib.Path) -> Repo | None:
    """None when the repository has not been set up; the plugin then stays silent."""
    root = git_root(start)
    return Repo(root) if root and (root / CONFIG).is_file() else None


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ spec folders

def items(text: str, title: str) -> list[str]:
    """The list items under a heading, without the dash."""
    section = re.search(rf"^## {re.escape(title)}[ \t]*$(.*?)(?=^#{{1,6}} |\Z)", text, flags=re.M | re.S)
    return [line[2:].strip() for line in section[1].splitlines() if line.startswith("- ")] if section else []


def section(text: str, start: str) -> str:
    """The part of a file from the `## ` heading that matches to the next one."""
    found = re.search(rf"^## {start}.*?(?=^## |\Z)", text, flags=re.M | re.S)
    return found[0].strip() if found else ""


class Slice:
    def __init__(self, identifier: str, refactor: bool):
        self.id, self.refactor, self.tests = identifier, refactor, []


class Spec:
    def __init__(self, repo: Repo, folder: str, revision: str | None = None):
        self.repo, self.folder, self.revision = repo, folder, revision
        self.number = folder.split("-")[0]
        self.lane, self.scenarios, self.unmarked, self.uncovered = None, {}, [], []
        self.slices: dict[str, Slice] = {}
        self._read_spec(self.text("spec.md"))
        self._read_tasks(BREAKS.sub("", self.text("tasks.md")))
        self.approval = self._json("approval.json")
        self.evidence = self._read_evidence()

    def relative(self, name: str) -> str:
        return f"specs/{self.folder}/{name}"

    def file(self, name: str) -> pathlib.Path:
        return self.repo.path(self.relative(name))

    def text(self, name: str) -> str:
        if self.revision:
            return (self.repo.at(self.revision, self.relative(name)) or b"").decode(errors="replace")
        return self.file(name).read_text(encoding="utf-8") if self.file(name).is_file() else ""

    def _json(self, name: str):
        try:
            return json.loads(self.text(name) or "null")
        except ValueError as error:
            raise GateError(f"{self.relative(name)} is damaged: {error}") from error

    def _read_spec(self, text: str) -> None:
        lane = re.search(r"\*\*Lane\*\*:\s*(small|full)\b", text)
        self.lane = lane[1] if lane else None
        checks = re.search(r"^\*\*Checks\*\*:(.*)$", text, flags=re.M)
        names = [name.strip(" `.").lower() for name in checks[1].split(",")] if checks else []
        self.checks = [name for name in names if name not in ("", "none")]
        self.removed: list[tuple[Test, str]] = []
        for item in items(text, "Removed tests"):
            entry = re.match(r"`([^`]+)`[\s:\-\u2013\u2014]*(.*)", item)
            self.removed.append((Test("", entry[1]), entry[2].strip()) if entry else (Test("", item), ""))
        self.edge_cases = {name.strip().lower(): answer.strip() for name, _, answer in
                           (item.partition(":") for item in items(text, "Edge cases"))}
        story, listing, current, covered = None, False, None, {}
        for line in text.splitlines():
            heading = re.match(r"#{1,6}\s+(.*)", line)
            item = re.match(r"(\d+)\.\s+(.*)", line)
            if heading:
                title = re.match(r"User Story (\d+)", heading[1])
                story, listing, current = (title[1] if title else None), False, None
            elif story and "Acceptance Scenarios" in line:
                listing = True
            elif listing and item:
                current = f"US{story}/AC{item[1]}"
                mark = re.match(r"\[(new|preserve)\]", item[2])
                self.scenarios[current] = mark[1] if mark else None
                covered[current] = item[2]
            elif current:
                covered[current] += line
        self.wording = covered
        self.unmarked = [name for name, mark in self.scenarios.items() if not mark]
        required = re.findall(r"\bFR-\d{3}\b", text)
        named = re.findall(r"\bFR-\d{3}\b", " ".join(covered.values()))
        self.uncovered = sorted(set(required) - set(named))

    def _read_tasks(self, text: str) -> None:
        current = None
        for line in text.splitlines():
            heading = re.match(r"##\s+(S\d+)\b(.*)", line)
            entry = re.match(r"\s*-\s+(?:\[[ xX]\]\s+)?(US\d+/AC\d+):(.*)", line)
            if heading:
                current = self.slices[heading[1]] = Slice(heading[1], "[refactor]" in heading[2])
            elif entry and current:
                current.tests += [Test(entry[1], name) for name in re.findall(r"`([^`]+)`", entry[2])]

    def _read_evidence(self) -> list[dict]:
        try:
            return [json.loads(line) for line in self.text("evidence.jsonl").splitlines() if line.strip()]
        except ValueError as error:
            raise GateError(f"{self.relative('evidence.jsonl')} is damaged: {error}") from error

    def record(self, event: str, **fields) -> None:
        entry = {"event": event, "at": now(), **fields}
        with self.file("evidence.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps(entry, ensure_ascii=False) + "\n")
        self.evidence.append(entry)

    def breaks(self) -> list[dict]:
        """The breaks in tasks.md, one JSON object per line."""
        section, found = BREAKS.search(self.text("tasks.md")), []
        for line in section[0].split("\n") if section else []:
            if not line.startswith("- "):
                continue
            try:
                entry = json.loads(line[2:])
                needed = ["scenario", "file", "what"] + ([] if entry.get("restore") is True else ["old", "new"])
                if not all(isinstance(entry.get(key), str) for key in needed):
                    raise ValueError(f"it needs {', '.join(needed)}")
            except (ValueError, AttributeError) as error:
                raise GateError(f"{self.relative('tasks.md')} holds a damaged break: {line}\n{error}") from error
            found.append(entry)
        return found

    def write_break(self, entry: dict, outdated: list[dict]) -> None:
        """Add a break to tasks.md in place of the outdated ones."""
        text, line = self.text("tasks.md"), "- " + json.dumps(entry, ensure_ascii=False)
        section = BREAKS.search(text)
        before, rest = (text[:section.start()], text[section.end():]) if section else (text, "")
        gone = [*outdated, entry]
        lines = [old for old in (section[0] if section else "## Breaks\n").rstrip("\n").split("\n")
                 if not (old.startswith("- ") and json.loads(old[2:]) in gone)]
        if not any(old.startswith("- ") for old in lines):
            lines = ["\n".join(lines).rstrip("\n"), ""]
        text = before.rstrip("\n") + "\n\n" + "\n".join([*lines, line]) + "\n" + ("\n" + rest if rest else "")
        self.file("tasks.md").write_text(text, encoding="utf-8")

    def tick(self, slice_id: str) -> None:
        """Tick the scenarios of a finished slice in tasks.md, for whoever reads it. The gate itself never reads the ticks."""
        text = self.text("tasks.md")
        ticked = re.sub(rf"^##[ \t]+{slice_id}\b.*?(?=^##\s|\Z)", lambda section: re.sub(
            r"^(\s*-\s+)\[ \](?=\s+US\d+/AC\d+:)", r"\1[x]", section[0], flags=re.M), text, flags=re.M | re.S)
        if ticked != text:
            self.file("tasks.md").write_text(ticked, encoding="utf-8")

    def break_files(self, entry: dict) -> dict[str, str | None]:
        """What the result of a break depends on: the broken file and the tests of its scenario."""
        names = [entry["file"], *test_files(self.started_tests(entry["scenario"]))]
        return {name: fingerprint(self.repo.path(name)) for name in names}

    def record_break(self, entry: dict, noticed: list[str]) -> None:
        self.record("break", **{"break": entry, "noticed": noticed, "files": self.break_files(entry)})

    def still_noticed(self, entry: dict) -> bool:
        """Nothing that matters changed since the break was noticed."""
        files = self.break_files(entry)
        return any(old["event"] == "break" and old["break"] == entry and old.get("files") == files
                   for old in self.evidence)

    # state, always worked out from the files

    def approved_files(self) -> list[str]:
        return ["spec.md"] if self.lane == "small" else ["spec.md", "plan.md"]

    def changed_since_approval(self) -> list[str]:
        marks = self.approval["fingerprints"]
        names = sorted(set(marks) | set(self.approved_files()))
        return [name for name in names if fingerprint(self.file(name)) != marks.get(name)]

    def last(self, slice_id: str, event: str) -> tuple[int, dict | None]:
        for position in range(len(self.evidence) - 1, -1, -1):
            entry = self.evidence[position]
            if entry["event"] == event and entry.get("slice") == slice_id:
                return position, entry
        return -1, None

    def is_done(self, slice_id: str) -> bool:
        return self.last(slice_id, "done")[1] is not None

    def finished(self) -> bool:
        return bool(self.slices) and all(self.is_done(name) for name in self.slices)

    def frozen(self) -> bool:
        """Finished and merged into the target branch. Later changes get a spec of their own (SAD, ADR-2)."""
        base = target_base(self.repo)
        return bool(base) and Spec(self.repo, self.folder, base).finished()

    def open_slice(self) -> str | None:
        return next((name for name in self.slices
                     if self.last(name, "red")[1] and not self.is_done(name)), None)

    def next_slice(self) -> str | None:
        return self.open_slice() or next((name for name in self.slices if not self.is_done(name)), None)

    def must_pass_before(self, part: Slice, test: Test) -> bool:
        return part.refactor or self.scenarios.get(test.scenario) == "preserve"

    def unproven(self, part: Slice) -> list[Test]:
        """Tests that only ever passed, so nothing shows yet that they can fail."""
        return [test for test in part.tests if self.must_pass_before(part, test) and not self.proven(test)]

    def proven(self, test: Test) -> bool:
        mark = fingerprint(self.repo.path(test.file))
        return any((entry["event"] == "can-fail" and entry["scenario"] == test.scenario
                    and entry["files"].get(test.file) == mark)
                   or (entry["event"] == "red" and entry["tests"].get(test.id) in ("failed", "error"))
                   for entry in self.evidence)

    def started_tests(self, scenario: str) -> list[Test]:
        """The tests of a [new] scenario that exist by now; those of later slices may not be written yet."""
        return [test for name, part in self.slices.items() if self.last(name, "red")[1]
                for test in self.tests_to_break(part) if test.scenario == scenario]

    def tests_to_break(self, part: Slice) -> list[Test]:
        return [test for test in part.tests if self.scenarios.get(test.scenario) == "new"]

    def new_tests(self, part: Slice) -> list[Test]:
        """The tests that need a break. In a refactoring, those of earlier slices have theirs already."""
        parts = list(self.slices.values())
        earlier = {test.id for other in parts[:parts.index(part)] for test in other.tests} if part.refactor else set()
        return [test for test in self.tests_to_break(part) if test.id not in earlier]

    def without_break(self, part: Slice) -> list[Test]:
        """New tests for which no noticed break is recorded. `done` does not rely on this and tries the breaks again."""
        written = self.breaks()
        noticed = {name for entry in self.evidence if entry["event"] == "break" and entry["break"] in written
                   for name in entry["noticed"]}
        return [test for test in self.new_tests(part) if test.id not in noticed]

    def problems(self, old: str | None) -> list[str]:
        """Everything that stands in the way of an approval."""
        if not self.file("spec.md").is_file():
            return [f"{self.relative('spec.md')} is missing"]
        found = []
        for name in ("spec.md", "plan.md", "tasks.md"):
            text = BREAKS.sub("", self.text(name)) if name == "tasks.md" else self.text(name)
            found += [f"open question in {name}: {mark}" for mark in re.findall(r"\[NEEDS CLARIFICATION[^\]]*\]?", text)]
            found += [f"citation in {name} does not resolve: {cite}" for cite in broken_citations(self.repo, text, old)]
        if not self.lane:
            found.append("spec.md does not state its lane; add `**Lane**: small` or `**Lane**: full`")
        if self.lane == "full" and not self.file("plan.md").is_file():
            found.append("plan.md is missing; the full lane needs it")
        if not self.scenarios:
            found.append("spec.md has no acceptance scenarios")
        found += [f"scenario {name} is marked neither [new] nor [preserve]" for name in self.unmarked]
        found += [f"requirement {name} has no acceptance scenario" for name in self.uncovered]
        found += [f"the optional check {name} does not exist; known are: {', '.join(CHECKS)}"
                  for name in self.checks if name not in CHECKS]
        found += [f"the removed test `{test.id}` " + ("needs a reason after its name" if test.name else
                                                      "is not written as `file::name`, or as the path of a file, with a reason")
                  for test, reason in self.removed if not reason or not (
                      test.name or self.repo.path(test.file).is_file() or old and self.repo.mode(old, test.file))]
        found += self.edge_case_problems() if "checklist" in self.checks else []
        if not self.slices:
            found.append("tasks.md is missing or has no slices (`## S1 - name`)")
            return found
        tests = [test for part in self.slices.values() for test in part.tests]
        tested = {test.scenario for test in tests}
        found += [f"scenario {name} has no test in tasks.md" for name in self.scenarios if name not in tested]
        found += [f"tasks.md names the unknown scenario {name}" for name in sorted(tested - set(self.scenarios))]
        found += [f"test `{test.id}` is not written as `file::name`" for test in tests if not test.name]
        return found

    def edge_case_problems(self) -> list[str]:
        """The checklist needs a scenario or a reason for every dimension."""
        found = []
        for name in DIMENSIONS:
            answer = self.edge_cases.get(name)
            named = re.findall(r"\bUS\d+/AC\d+\b", answer or "")
            unknown = [scenario for scenario in named if scenario not in self.scenarios]
            if not answer:
                found.append(f"`## Edge cases` in spec.md lacks the dimension: {name}")
            elif unknown:
                found.append(f"edge case {name} names an unknown scenario: {', '.join(unknown)}")
            elif not named and not re.match(r"does not apply\W+\w", answer):
                found.append(f"edge case {name} needs a scenario such as US1/AC1, or `does not apply - <reason>`")
        return found

    def missing_settings(self) -> list[str]:
        """Only for the approval: verify reads the settings of the target branch and skips what they lack."""
        if "coverage" in self.checks and not self.repo.config.get("coverage", {}).get("command"):
            return [f"the optional check coverage is not configured; {CONFIG} needs `coverage.command`"]
        return []


def all_specs(repo: Repo) -> list[Spec]:
    folders = sorted(path.name for path in repo.path("specs").iterdir()
                     if path.is_dir() and re.match(r"\d+-", path.name))
    return [Spec(repo, name) for name in folders]


NEW_CHANGE = "A new change usually starts with an interview: the skill ctlpnv:grill."


def active_spec(repo: Repo) -> Spec:
    """The one approved change with unfinished slices. Everything else is a reason to stop."""
    specs = all_specs(repo)
    active = [spec for spec in specs if spec.approval and not spec.finished() and not spec.frozen()]
    if len(active) > 1:
        raise GateError("More than one approved spec is unfinished: " + ", ".join(s.folder for s in active)
                        + ". Finish one, or delete the approval.json of the one that waits.")
    if not active:
        drafts = [spec for spec in specs if not spec.approval]
        if drafts:
            raise GateError(f"{drafts[-1].folder} is not approved yet. The developer approves it by typing "
                            f"/ctlpnv:approve {drafts[-1].number}")
        if specs and not specs[-1].frozen():
            raise GateError(f"All slices of {specs[-1].folder} are done. To correct this same change, add a slice to its "
                            f"tasks.md. {NEW_CHANGE}")
        raise GateError(("The existing specs are merged and stay as they are. " if specs else "") + NEW_CHANGE)
    return unchanged(active[0])


def unchanged(spec: Spec) -> Spec:
    changed = spec.changed_since_approval()
    if changed:
        raise GateError(f"{' and '.join(changed)} of {spec.folder} changed after the approval. The developer "
                        f"approves again by typing /ctlpnv:approve {spec.number}")
    return spec


def spec_to_break(repo: Repo) -> Spec:
    """Also a change whose slices are all done: a break is repaired without a new slice."""
    waiting = [spec for spec in all_specs(repo) if spec.approval and not spec.frozen()]
    if waiting and all(spec.finished() for spec in waiting):
        return unchanged(waiting[-1])
    return active_spec(repo)


# --------------------------------------------------------------------- citations

def broken_citations(repo: Repo, text: str, old: str | None = None) -> list[str]:
    """Citations that resolve neither in the working copy nor in the old code."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
    broken = []
    for match in re.finditer(r"`([^`\s:]+):(\d+)(?:-(\d+))?`", text):
        path, first, last = match[1], int(match[2]), int(match[3] or match[2])
        if "/" not in path and not re.search(r"\.[A-Za-z]\w*$", path):
            continue  # localhost:8080
        file = repo.path(path).resolve()
        inside = repo.root.resolve() in file.parents
        versions = [content(file) if inside else None, repo.at(old, path) if old and inside else None]
        if not any(data is not None and 1 <= first <= last <= len(data.splitlines()) for data in versions):
            broken.append(match[0].strip("`"))
    return broken


# ------------------------------------------------------------- commands for a slice

def get_slice(spec: Spec, slice_id: str) -> Slice:
    part = spec.slices.get(slice_id)
    if not part:
        raise GateError(f"tasks.md has no slice {slice_id}. It has: {', '.join(spec.slices) or 'none'}")
    if not part.tests:
        raise GateError(f"Slice {slice_id} lists no tests in tasks.md")
    unknown = [test.scenario for test in part.tests if not spec.scenarios.get(test.scenario)]
    if unknown:
        raise GateError(f"Slice {slice_id} names scenarios that spec.md does not have: {', '.join(unknown)}")
    if spec.is_done(slice_id):
        raise GateError(f"Slice {slice_id} is done. Add a new slice to tasks.md for further work.")
    other = spec.open_slice()
    if other and other != slice_id:
        raise GateError(f"Slice {other} is still open. Finish it with `{GATE} done {other}` first.")
    return part


def cmd_red(repo: Repo, slice_id: str) -> str:
    spec = active_spec(repo)
    part = get_slice(spec, slice_id)
    again = spec.open_slice() == slice_id
    check_listed(repo, part.tests)
    unproven = [] if again else spec.unproven(part)
    if unproven:
        test = unproven[0]
        raise GateError(f"`{test.id}` has never been seen failing. Show that it can: "
                        f"`{GATE} can-fail {test.scenario} --file <code file> --old <text> --new <text> --what <what is broken>`")
    tree = spec.last(slice_id, "red")[1]["tree"] if again else repo.snapshot()
    start = old_code(repo, tree, repo.snapshot()) if again else {}
    states, output = run_before(repo, [(test, spec.must_pass_before(part, test)) for test in part.tests], start, tree)
    wrong = []
    for test in part.tests:
        state = states[test.id]
        if spec.must_pass_before(part, test):
            if state != "passed":
                wrong.append(f"`{test.id}` protects existing behaviour and must pass before the change, but it is: {state}")
        elif state == "passed" and any(spec.is_done(name) for name in spec.slices):
            if not spec.proven(test):
                wrong.append(f"`{test.id}` already passes, probably because an earlier slice brought the behaviour. "
                             f"Show that it can fail with `{GATE} can-fail {test.scenario} ...`, then run red again.")
        elif state == "passed":
            wrong.append(f"`{test.id}` already passes without the new code. Either the behaviour exists "
                         "(mark the scenario [preserve]) or the test checks nothing.")
        elif state in ("skipped", "missing"):
            wrong.append(f"`{test.id}` did not run ({state})")
    if wrong:
        raise GateError("\n".join(wrong) + "\n" + output)
    spec.record("red", slice=slice_id, tests=states, tree=tree,
                files={file: fingerprint(repo.path(file)) for file in test_files(part.tests)})
    lines = [f"red {slice_id} recorded. Production code may be changed now."]
    lines += [f"  {name}: {'could not run yet (' + state + ')' if state == 'error' else state}"
              for name, state in states.items()]
    return "\n".join(lines + [f"Next: write the code, then `{GATE} green {slice_id}`"])


def same_tests(spec: Spec, part: Slice) -> None:
    _, red = spec.last(part.id, "red")
    if not red:
        raise GateError(f"No red is recorded for {part.id}. Run `{GATE} red {part.id}` first.")
    current = {file: fingerprint(spec.repo.path(file)) for file in test_files(part.tests)}
    if current != red["files"]:
        raise GateError(f"The tests of {part.id} changed after red. Run `{GATE} red {part.id}` again; "
                        "it checks them against the code from the start of the slice.")


def cmd_green(repo: Repo, slice_id: str) -> str:
    spec = active_spec(repo)
    part = get_slice(spec, slice_id)
    same_tests(spec, part)
    results = run_tests(repo, "slice", test_files(part.tests))
    states = {test.id: results.status(test) for test in part.tests}
    waiting = [f"{name} ({state})" for name, state in states.items() if state != "passed"]
    if waiting:
        raise GateError("Not green yet: " + ", ".join(waiting) + "\n" + results.tail())
    spec.record("green", slice=slice_id, tests=states)
    return f"green {slice_id} recorded. Tidy up now if needed.\n{next_step(spec)}"


def cmd_done(repo: Repo, slice_id: str) -> str:
    spec = active_spec(repo)
    part = get_slice(spec, slice_id)
    same_tests(spec, part)
    if spec.last(slice_id, "green")[0] < spec.last(slice_id, "red")[0]:
        raise GateError(f"No green is recorded after red. Run `{GATE} green {slice_id}` first.")
    near, replayed, notes = "near" in repo.config["tests"], "", []
    if near:
        wrong, note = run_near(repo, part.tests, target_base(repo) or "HEAD")
        notes += [note] if note else []
        notes.append("the full suite runs at review")
    else:
        wrong = run_suite(repo, part.tests)
    result = {}
    if not wrong and "flaky" in spec.checks:
        settings = repo.config.get("flaky", {})
        result["flaky"] = run_again(repo, part.tests, settings.get("reruns", 3))
        flaky = [f"flaky: `{name}` passed {count} times" for name, count in result["flaky"].items()]
        notes += flaky or ["no flaky test was found"]
        if len(flaky) > settings.get("max", len(flaky)):
            wrong = [*flaky, f"The settings allow at most {settings['max']} flaky test(s)."]
    if not wrong:
        wrong, replayed = replay_breaks(spec, part)
    if wrong:
        raise GateError(f"{slice_id} is not done:\n" + "\n".join(wrong))
    if "coverage" in spec.checks:
        notes.append("coverage is measured at review")
    spec.record("done", slice=slice_id, **result)
    spec.tick(slice_id)
    linter = "linter passed" if repo.config.get("lint") else "no linter is set up"
    ran = "full suite" if not near else "tests of the slice" if note else "nearby tests"
    return "\n".join([f"{slice_id} is done: {ran} passed, {linter}, {replayed}.",
                      *(f"note: {note}" for note in notes), next_step(spec)])


def cmd_can_fail(repo: Repo, scenario: str, change: tuple[str, str, str], what: str) -> str:
    """Break existing behaviour for a moment and see whether its tests notice."""
    spec = active_spec(repo)
    if spec.open_slice():
        raise GateError(f"Slice {spec.open_slice()} has started. can-fail runs before the code is changed.")
    if scenario not in spec.scenarios:
        raise GateError(f"{spec.folder} has no scenario {scenario}")
    if spec.scenarios[scenario] != "preserve" and not any(spec.is_done(name) for name in spec.slices):
        raise GateError(f"{scenario} is [new], so its test fails by itself before the code exists. Use `{GATE} red`.")
    listed = [test for part in spec.slices.values() for test in part.tests]
    tests = [test for test in listed if test.scenario == scenario]
    check_listed(repo, tests)
    hidden = without_new_tests(repo, [(test, test.scenario == scenario) for test in listed])
    broken = break_once(repo, *change)
    with replaced(repo, {**broken, **hidden}):
        results = run_tests(repo, "slice", test_files(tests))
    states = {test.id: results.status(test) for test in tests}
    if "failed" not in states.values():
        if set(states.values()) == {"passed"}:
            raise GateError(f"The test of {scenario} still passes although the behaviour is broken ({what}). "
                            "It checks nothing useful here. Improve it, or break what it is meant to protect.")
        raise GateError(f"The tests of {scenario} could not run with this change, which proves nothing. "
                        f"Break the behaviour, not the build.\n{results.tail()}")
    with replaced(repo, hidden):
        after = run_tests(repo, "slice", test_files(tests))
    failing = [test.id for test in tests if after.status(test) != "passed"]
    if failing:
        raise GateError(f"{', '.join(failing)} does not pass on the unchanged code\n{after.tail()}")
    spec.record("can-fail", scenario=scenario, what=what, broken=sorted(broken), tests=states,
                files={file: fingerprint(repo.path(file)) for file in test_files(tests)})
    return f"The tests of {scenario} noticed the break ({what}). The code is restored.\n{next_step(spec)}"


def cmd_break(repo: Repo, entry: dict) -> str:
    """Break the new code for a moment. If its tests notice, write the break into tasks.md."""
    spec = spec_to_break(repo)
    name, scenario = spec.open_slice(), entry["scenario"]
    if not spec.finished() and (not name or spec.last(name, "green")[0] < spec.last(name, "red")[0]):
        raise GateError(f"A break belongs after green, because it needs the finished new code. {next_step(spec)}")
    if scenario not in spec.scenarios:
        raise GateError(f"{spec.folder} has no scenario {scenario}")
    if spec.scenarios[scenario] != "new":
        raise GateError(f"{scenario} is [preserve]. `{GATE} can-fail` shows before the change that its tests can fail.")
    tests = spec.started_tests(scenario)
    if not tests:
        raise GateError(f"No slice that has started lists a test of {scenario}")
    check_listed(repo, tests)
    tree, base = repo.snapshot(), break_base(spec)
    noticed, problem = try_break(repo, entry, broken_code(repo, base, tree, entry), tests, base)
    problem = problem or fails_anyway(repo, tests)
    if problem:
        raise GateError(problem)
    outdated = [old for old in spec.breaks() if old["scenario"] == scenario and old != entry
                and not spec.still_noticed(old) and try_again(repo, old, tests, base, tree)[1]]
    spec.write_break(entry, outdated)
    spec.record_break(entry, noticed)
    replaced_text = f" in place of {len(outdated)} outdated" if outdated else ""
    return (f"Noticed by {', '.join(noticed)} ({entry['what']}). The code is restored and the break is written into "
            f"{spec.relative('tasks.md')}{replaced_text}.\n{next_step(spec)}")


def break_base(spec: Spec) -> str:
    """The state before the change. On the target branch itself, a commit would move the merge base past the new code."""
    repo = spec.repo
    branch = (repo.git("symbolic-ref", "--short", "-q", "HEAD", check=False) or b"").decode().strip()
    if branch == repo.config.get("target", "main"):
        return next((entry["tree"] for entry in spec.evidence if entry["event"] == "red"), "HEAD")
    return target_base(repo) or "HEAD"


def try_break(repo: Repo, entry: dict, broken: dict[str, bytes | None], tests: list[Test],
              base: str) -> tuple[list[str], str]:
    """The tests that fail under a break, and what is wrong with it. An error is no proof, only a failure is."""
    states, results = run_broken(repo, broken, tests, base if entry.get("restore") else None)
    noticed = [name for name, state in states.items() if state == "failed"]
    if noticed:
        return noticed, ""
    if "error" in states.values():
        return [], (f"The tests of {entry['scenario']} could not run with this break ({entry['what']}), which proves "
                    f"nothing. Make the result wrong, not the code unusable.\n{results.tail()}")
    return [], (f"No test of {entry['scenario']} noticed this break ({entry['what']}). Improve the test, or break what "
                "the scenario asks for.")


def try_again(repo: Repo, entry: dict, tests: list[Test], base: str, tree: str) -> tuple[list[str], str]:
    """Like try_break, for a break that already stands in tasks.md."""
    if not tests:
        return [], (f"tasks.md holds a break of {entry['scenario']}, but no slice that has started lists a test of it as "
                    f"[new] behaviour. Delete this line under `## Breaks` in tasks.md:\n- {json.dumps(entry, ensure_ascii=False)}")
    try:
        broken = broken_code(repo, base, tree, entry)
    except GateError as error:
        noticed, problem = [], f"The break of {entry['scenario']} ({entry['what']}) no longer applies: {error}"
    else:
        noticed, problem = try_break(repo, entry, broken, tests, base)
    if problem:
        problem += f"\nRecord it again: `{GATE} break {entry['scenario']} {BREAK_FORM}`"
    return noticed, problem


def asks_for_break(tests: list[Test], noticed: set[str]) -> list[str]:
    return [f"`{test.id}` has not noticed any break of the new code. "
            f"Name one: `{GATE} break {test.scenario} {BREAK_FORM}`" for test in tests if test.id not in noticed]


def replay_breaks(spec: Spec, part: Slice) -> tuple[list[str], str]:
    """Every new test of the slice must notice a break, and breaks of other slices must stay valid.

    Tries the breaks of this slice, and those whose files changed since they were last noticed. Returns what is wrong
    and what was done.
    """
    needed, seen, wrong, replayed, waiting = spec.new_tests(part), set(), [], 0, 0
    own, base, tree = {test.scenario for test in part.tests}, break_base(spec), spec.repo.snapshot()
    ran = {test.id for test in part.tests}  # `done` has just seen these pass
    for entry in spec.breaks():
        if entry["scenario"] not in own and spec.still_noticed(entry):
            waiting += 1
            continue
        replayed += 1
        tests = spec.started_tests(entry["scenario"])
        noticed, problem = try_again(spec.repo, entry, tests, base, tree)
        problem = problem or fails_anyway(spec.repo, [test for test in tests if test.id not in ran])
        seen.update(noticed)
        if problem:
            wrong.append(problem)
        else:
            spec.record_break(entry, noticed)
    wrong += asks_for_break(needed, seen)
    done = f"{replayed} break{' was' if replayed == 1 else 's were'} replayed"
    if waiting:
        done += f", {waiting} {'is unchanged and waits' if waiting == 1 else 'are unchanged and wait'} for review"
    return wrong, done


# ------------------------------------------------------------------------- status

def next_step(spec: Spec) -> str:
    if not spec.approval and not spec.text("spec.md"):
        return "Next: /ctlpnv:grill, which starts spec.md"
    if not spec.approval and not spec.slices:
        command = "plan" if spec.scenarios and spec.lane == "full" else "spec"
        return f"Next: /ctlpnv:{command} {spec.number}, once no question is open"
    if not spec.approval:
        return f"Next: the developer reads the spec and types /ctlpnv:approve {spec.number}"
    if spec.finished():
        reviewed = bool(spec.text("summary.md"))
        return (f"All slices are done{' and reviewed' if reviewed else ''}. "
                f"Next: /ctlpnv:{'explain' if reviewed else 'review'} {spec.number}")
    if spec.changed_since_approval():
        return (f"{' and '.join(spec.changed_since_approval())} changed after the approval. "
                f"Next: /ctlpnv:approve {spec.number}")
    if not (name := spec.next_slice()):
        return "Next: add slices to tasks.md"
    if spec.open_slice():
        if spec.last(name, "green")[0] < spec.last(name, "red")[0]:
            return f"Next: write the code, then `{GATE} green {name}`"
        if waiting := spec.without_break(spec.slices[name]):
            return (f"Next: break the new code so that `{waiting[0].id}` notices: "
                    f"`{GATE} break {waiting[0].scenario} {BREAK_FORM}`")
        return f"Next: `{GATE} done {name}`"
    if unproven := spec.unproven(spec.slices[name]):
        return f"Next: write the tests of {name}, then `{GATE} can-fail {unproven[0].scenario}`"
    return f"Next: write the tests of {name}, then `{GATE} red {name}`"


def cmd_status(repo: Repo) -> str:
    specs = all_specs(repo)
    if not specs:
        return "No specs yet. Next: /ctlpnv:grill"
    shown = [spec for spec in specs if not (spec.approval and (spec.finished() or spec.frozen()))]
    if not shown and specs[-1].frozen():
        return f"No change is in progress; {len(specs)} spec(s) are merged. {NEW_CHANGE}"
    lines = []
    for spec in shown or specs[-1:]:
        lines.append(f"{spec.folder} ({spec.lane or 'no'} lane)")
        if spec.approval:
            lines.append(f"  approved by {spec.approval['by']} on {spec.approval['at']}")
        else:
            lines += [f"  before approval: {problem}"
                      for problem in spec.problems(target_base(repo)) + spec.missing_settings()]
        for name in spec.slices:
            events = [event for event in ("red", "green", "done") if spec.last(name, event)[1]]
            lines.append(f"  {name}: {events[-1] if events else 'not started'}")
        lines.append("  " + next_step(spec))
    return "\n".join(lines)


def without_alternatives(decisions: str) -> str:
    """Leave out the rejected alternatives. A table in another form stays as it is."""
    if not re.search(r"^\| *Decision *\| *Why *\|[^|]*\| *Slices *\| *$", decisions, flags=re.M):
        return decisions
    rows = [(line, re.split(r"(?<!\\)\|", line.strip())) for line in decisions.splitlines()]  # six parts: the first and last are empty
    return "\n".join("|".join(cells[:3] + cells[4:]) if len(cells) == 6 else line for line, cells in rows)


def cmd_brief(repo: Repo, slice_id: str) -> str:
    """What one slice needs from the spec folder. The files as a whole would stay in the conversation until its end."""
    spec = active_spec(repo)
    names = dict.fromkeys(test.scenario for test in get_slice(spec, slice_id).tests)
    text, plan, tasks = spec.text("spec.md"), spec.text("plan.md"), BREAKS.sub("", spec.text("tasks.md"))
    needed, own = " ".join(spec.wording[name] for name in names), section(tasks, rf"{slice_id}\b")
    entry = r"^- .*(?:\n(?![-#]).*)*"  # a list item with its further lines
    rules = [rule.strip() for rule in re.findall(entry, section(text, "Requirements"), flags=re.M)
             if not (named := re.search(r"\bFR-\d{3}\b", rule)) or named[0] in needed]
    decided = [line.strip() for line in re.findall(entry, tasks.replace(own, ""), flags=re.M) if line.startswith("- Decision:")]
    shown = ("Requirements", "Assumptions", "Summary", "Flow and failures", "Decisions", "Test boundaries")
    hidden = [f"{spec.relative(name)}:{number} {line[3:].strip()}" for name in ("spec.md", "plan.md", "tasks.md")
              for number, line in enumerate(spec.text(name).splitlines(), 1)
              if line.startswith("## ") and not line[3:].startswith(shown) and not re.match(r"## S\d+\b", line)]
    parts = [own, "## Scenarios\n\n" + "\n".join(f"- {name}: {' '.join(spec.wording[name].split())}" for name in names),
             "## Requirements\n\n" + "\n".join(rules) if rules else "", section(text, "Assumptions"),
             *(without_alternatives(section(plan, title)) for title in shown[2:]),
             "## Decided in other slices\n\n" + "\n".join(decided) if decided else "",
             "Never print a whole file of these: search it for a word, or read one part from its line on. Not shown: rejected alternatives, and\n" + "\n".join(hidden) if hidden else "", next_step(spec)]
    return "\n\n".join(part for part in parts if part)


def cmd_check_setup(repo: Repo) -> str:
    """Try the settings out, so that mistakes show up now and not in the middle of a change."""
    files = [name for name in repo.git("ls-files", "-co", "--exclude-standard", "-z").decode().split("\0") if name]
    kinds: dict[str, list[str]] = {}
    for name in files:
        kinds.setdefault(repo.kind(name), []).append(name)
    if not kinds.get("tests"):
        raise GateError(f"No file matches files.tests in {CONFIG}")
    results = run_tests(repo, "all")
    wrong = run_suite(repo, [], results)
    if wrong:
        raise GateError("The settings do not work yet:\n" + "\n".join(wrong))
    lines = [f"The full run passed and reported {len(results.cases)} test(s)."]
    if repo.config.get("coverage", {}).get("command"):
        lines.append(f"The coverage command works; its report names {len(run_coverage(repo))} file(s) of this project.")
    for kind in ("production", "tests", "dependencies", "exempt"):
        names = kinds.get(kind, [])
        lines.append(f"{kind}: {len(names)} files, such as {', '.join(names[:8])}" if names else f"{kind}: none")
    return "\n".join(lines)


def cmd_cites(repo: Repo, file: str) -> str:
    if broken := broken_citations(repo, pathlib.Path(file).read_text(encoding="utf-8"), target_base(repo)):
        raise GateError(f"Citations in {file} that do not resolve: {', '.join(broken)}")
    return f"All citations in {file} resolve."


# -------------------------------------------------------------------------- hooks

def decide(decision: str, reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": f"ctlpnv: {reason}"}}))


def check_shell(event: dict) -> None:
    """PreToolUse hook for shell commands that mention the approval. Stops shortcuts, not a determined attacker."""
    command = event["tool_input"].get("command", "")
    starts = re.search(r"(gate\.py|hook\.sh)\W+record-approval|\bclaude\b.*ctlpnv:approve", command, flags=re.S)
    if starts and git_root(pathlib.Path(os.path.realpath(event["cwd"]))):
        decide("deny", "Only the developer approves, by typing /ctlpnv:approve with the number of the spec.")


def record_approval(event: dict) -> None:
    """UserPromptExpansion hook: runs when the developer types the command, before Claude sees it."""
    try:
        message = approve(pathlib.Path(os.path.realpath(event["cwd"])), event.get("command_args", "").strip())
    except GateError as error:
        print(json.dumps({"decision": "block", "reason": str(error)}))
        return
    print(json.dumps({"systemMessage": message, "hookSpecificOutput": {
        "hookEventName": "UserPromptExpansion", "additionalContext": message}}))


def approve(folder: pathlib.Path, number: str) -> str:
    repo = open_repo(folder)
    if not repo:
        raise GateError("This repository is not set up. Type /ctlpnv:setup first.")
    recover(repo)
    specs = all_specs(repo)
    chosen = [spec for spec in specs if number and number in (spec.number, spec.folder)]
    if len(chosen) != 1:
        names = ", ".join(spec.folder for spec in specs if not spec.approval) or "none"
        raise GateError(f"Say which spec you approve{f', not {number}' if number else ''}. Waiting for approval: {names}")
    spec = chosen[0]
    problems = spec.problems(target_base(repo)) + spec.missing_settings()
    if problems:
        raise GateError(f"{spec.folder} cannot be approved yet:\n- " + "\n- ".join(problems))
    person = [(repo.git("config", key, check=False) or b"unknown").decode().strip() for key in ("user.name", "user.email")]
    marks = {name: fingerprint(spec.file(name)) for name in spec.approved_files()}
    spec.file("approval.json").write_text(json.dumps(
        {"spec": spec.folder, "lane": spec.lane, "by": f"{person[0]} <{person[1]}>", "at": now(), "fingerprints": marks},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return f"{spec.folder} is approved. Next: type /clear, then /ctlpnv:build {spec.number}"


# ----------------------------------------------------------------------------- CI

def cmd_verify(root: pathlib.Path, base: str) -> int:
    """Work everything out again, without trusting what the developer's machine recorded. SAD 6.4."""
    show = subprocess.run(["git", "show", f"{base}:{CONFIG}"], cwd=root, capture_output=True, text=True)
    if show.returncode != 0:
        if subprocess.run(["git", "rev-parse", "--verify", "-q", base], cwd=root, capture_output=True).returncode != 0:
            raise GateError(f"{base} is not known here. CI needs the full Git history.")
        print(f"ctlpnv: not set up on {base}, so there is nothing to verify yet.")
        return 0
    repo = Repo(root, show.stdout)  # from the target branch: a change must not choose its own checks
    recover(repo)
    old = repo.merge_base(base)
    if not old:
        raise GateError(f"No common history with {base}. CI needs the full Git history.")
    if repo.git("status", "--porcelain", "--untracked-files=no").strip():
        raise GateError("There are uncommitted changes. verify checks the committed state.")
    changed = repo.changed(old, "HEAD")
    code = [path for path in changed if repo.kind(path) in ("production", "dependencies")]
    folders = {path.split("/")[1] for path in changed if re.fullmatch(
        r"specs/\d+-[^/]+/(spec\.md|plan\.md|tasks\.md|approval\.json)", path)}
    specs = [spec for spec in all_specs(repo) if spec.folder in folders and spec.approval]
    wrong: list[str] = []
    print(f"ctlpnv verify: {len(changed)} changed files, approved specs: {', '.join(s.folder for s in specs) or 'none'}")
    if CONFIG in changed:
        print(f"note: {CONFIG} changes in this branch. This run uses the version on {base}.")
    for path in (path for path in changed if repo.kind(path) == "dependencies"):
        print(f"note: the dependency file {path} changes. The reviewer decides.")
    if code and not specs:
        text = "no approved spec covers these files: " + ", ".join(code)
        if repo.config.get("missing_spec", "report") == "block":
            wrong.append(text)
        else:
            print(f"warning: {text}")
    usable = []
    for spec in specs:
        found = spec.problems(old) + [f"{name} changed after the approval" for name in spec.changed_since_approval()]
        wrong += [f"{spec.folder}: {problem}" for problem in found]
        usable += [] if found else [spec]
    tests = [(spec, test) for spec in usable for part in spec.slices.values() for test in part.tests]
    if tests:
        wrong += verify_old_code(repo, old, tests)
    failing = run_suite(repo, [test for _, test in tests])
    wrong += failing
    if failing and tests:
        print("note: the breaks were not tried, because a failing test cannot show that it noticed one.")
    for spec in usable if not failing else []:
        wrong += [f"{spec.folder}: {problem}" for problem in verify_breaks(spec, old)]
    wrong += verify_no_test_is_gone(repo, old, specs)
    if any("coverage" in spec.checks for spec in usable) and not failing:
        wrong += verify_coverage(repo, old, base, [path for path in changed if repo.kind(path) == "production"])
    if not wrong:
        print("checked: " + (", ".join(code) or "no production code changed"))
        print("PASSED")
    for problem in wrong:
        print(f"FAILED: {problem}")
    return 1 if wrong else 0


def verify_breaks(spec: Spec, old: str) -> list[str]:
    """Try every break in tasks.md, whatever the local evidence says, and print those that were noticed."""
    listed = [test for part in spec.slices.values() for test in spec.tests_to_break(part)]
    seen, wrong = set(), []
    for entry in spec.breaks():
        tests = [test for test in listed if test.scenario == entry["scenario"]]
        noticed, problem = try_again(spec.repo, entry, tests, old, "HEAD")
        seen.update(noticed)
        if problem:
            wrong.append(problem)
        else:
            print(f"break of {entry['scenario']} in {entry['file']} ({entry['what']}): noticed by {', '.join(noticed)}")
    return wrong + asks_for_break(list({test.id: test for test in listed}.values()), seen)


def verify_no_test_is_gone(repo: Repo, old: str, specs: list[Spec]) -> list[str]:
    """Tests that ran on the merge base must still run, unless the approved spec lists them, or their file, as removed."""
    if repo.config.get("verify", {}).get("compare") is False:
        print("note: the missing-test check did not run, because the settings switch it off.")
        return []
    result = compare_tests(repo, old, [entry for spec in specs for entry in spec.removed])
    if result.empty:
        print(f"note: changed test files that hold no tests on the merge base: {', '.join(result.empty)}")
    for text in result.excused:
        print(f"accepted, because spec.md lists it: {text}")
    wrong = [f"{path} could not be compared with the merge base, because it does not run there. Whether a test of it "
             "disappeared is not known. If that is accepted, spec.md lists the file under `## Removed tests` with a reason."
             for path in result.broken]
    wrong += [f"{name} ran before this change and is now gone or skipped. If that is intended, spec.md lists it under "
              "`## Removed tests` with a reason." for name in result.missing]
    if specs or repo.config.get("missing_spec", "report") == "block":
        return wrong
    for text in wrong:
        print(f"warning: {text}")
    return []


def verify_coverage(repo: Repo, old: str, base: str, code: list[str]) -> list[str]:
    settings = repo.config.get("coverage", {})
    if not settings.get("command"):
        print(f"note: coverage was skipped, because the settings on {base} name no coverage command.")
        return []
    try:
        result = measure_coverage(repo, old, [path for path in code if repo.path(path).is_file()])
    except GateError as error:
        return [str(error)]
    if result.unmeasured:
        print(f"note: not measured: {', '.join(result.unmeasured)}")
    if not result.total:
        print("coverage: there was nothing to measure")
        return []
    percent, floor = result.covered * 100 // result.total, settings.get("floor", 0)
    print(f"coverage: {result.covered} of {result.total} changed lines covered ({percent}%)")
    for path, numbers in result.uncovered.items():
        print(f"  not covered in {path}: {line_ranges(numbers)}")
    if result.covered * 100 < floor * result.total:
        return [f"coverage of the changed lines is {percent}%, below the floor of {floor}%"]
    return []


def verify_old_code(repo: Repo, old: str, tests: list[tuple[Spec, Test]]) -> list[str]:
    """New tests must not pass on the old code; tests for existing behaviour must."""
    for spec, test in tests:
        try:
            check_listed(repo, [test])
        except GateError as error:
            return [f"{spec.folder}: {error}"]
    pairs = [(test, spec.scenarios[test.scenario] == "preserve") for spec, test in tests]
    states, _ = run_before(repo, pairs, old_code(repo, old, "HEAD"), old)
    wrong = []
    for spec, test in tests:
        state, kind = states[test.id], spec.scenarios[test.scenario]
        if kind == "new" and state not in ("failed", "error"):
            wrong.append(f"{test.scenario}: `{test.id}` does not fail on the old code ({state}), so it proves nothing")
        if kind == "preserve" and state != "passed":
            wrong.append(f"{test.scenario}: `{test.id}` must pass on the old code, but it is: {state}")
    return wrong


# --------------------------------------------------------------------------- main

def main() -> int:
    parser = argparse.ArgumentParser(prog="gate.py", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check-shell", "record-approval", "check-setup", "status"):
        commands.add_parser(name)
    for name in ("brief", "red", "green", "done"):
        commands.add_parser(name).add_argument("slice")
    commands.add_parser("cites").add_argument("file")
    can_fail = commands.add_parser("can-fail")
    can_fail.add_argument("scenario")
    can_fail.add_argument("--file", required=True, help="the production file to break for a moment")
    can_fail.add_argument("--old", required=True, help="text in that file, occurring exactly once")
    can_fail.add_argument("--new", required=True, help="what to put there instead, so that the behaviour is wrong")
    can_fail.add_argument("--what", required=True, help="what is broken, in plain words")
    broken = commands.add_parser("break")
    broken.add_argument("scenario")
    broken.add_argument("--file", required=True, help="the file with the new code to break for a moment")
    broken.add_argument("--old", help="text on lines that this spec changed, occurring exactly once in the file")
    broken.add_argument("--new", help="what to put there instead, so that the result is wrong")
    broken.add_argument("--restore", action="store_true", help="instead of --old and --new: bring back the old "
                        "version of a deleted or changed file")
    broken.add_argument("--what", required=True, help="what is broken, in plain words")
    commands.add_parser("verify").add_argument("--base", required=True, help="the target branch, such as origin/main")
    args = parser.parse_args()
    if args.command == "break" and args.restore != (args.old is None and args.new is None):
        broken.error("give either --old and --new, or --restore")
    if args.command == "break" and not args.restore and (args.old is None or args.new is None):
        broken.error("--old and --new belong together")

    hooks = {"check-shell": check_shell, "record-approval": record_approval}
    if args.command in hooks:
        hooks[args.command](json.load(sys.stdin))
        return 0
    try:
        here = pathlib.Path.cwd().resolve()
        if args.command == "verify":
            return cmd_verify(git_root(here) or here, args.base)
        repo = open_repo(here)
        if not repo:
            raise GateError("This repository is not set up. Type /ctlpnv:setup first.")
        recover(repo)
        actions = {"status": lambda: cmd_status(repo), "check-setup": lambda: cmd_check_setup(repo),
                   "cites": lambda: cmd_cites(repo, args.file),
                   "brief": lambda: cmd_brief(repo, args.slice), "red": lambda: cmd_red(repo, args.slice), "green": lambda: cmd_green(repo, args.slice),
                   "done": lambda: cmd_done(repo, args.slice),
                   "can-fail": lambda: cmd_can_fail(repo, args.scenario, (args.file, args.old, args.new), args.what),
                   "break": lambda: cmd_break(repo, {
                       "scenario": args.scenario, "file": args.file,
                       **({"restore": True} if args.restore else {"old": args.old, "new": args.new}), "what": args.what})}
        print(actions[args.command]())
        return 0
    except GateError as error:
        print(f"ctlpnv: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
