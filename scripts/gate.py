#!/usr/bin/env python3
"""ctlpnv gate: decides what is allowed, runs the tests itself and records the result.

Standard library only. The same file runs in the hooks, on the command line and in CI.
Design and reasons: docs/architecture/SAD.md, sections 5.4, 6 and 8.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime
import hashlib
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ElementTree

CONFIG = "specs/config.json"
STATE = "specs/.gate"
CONSTITUTION = ".specify/memory/constitution.md"
GATE = shlex.quote(str(pathlib.Path(__file__).resolve()))  # in full, so that an agent can run what a message says


class GateError(Exception):
    """Something the developer or the agent has to resolve. The text says what and how."""


# ---------------------------------------------------------------- files and Git

class Repo:
    """A Git repository that has been set up for the plugin."""

    def __init__(self, root: pathlib.Path, config_text: str | None = None):
        self.root = root
        text = config_text if config_text is not None else (root / CONFIG).read_text(encoding="utf-8")
        try:
            self.config = json.loads(text)
            self.files = self.config["files"]
            self.files["tests"]
            self.config["tests"]["slice"], self.config["tests"]["all"]
        except (ValueError, KeyError, TypeError) as error:
            raise GateError(f"{CONFIG} cannot be used: {type(error).__name__} {error}") from error

    def path(self, relative: str) -> pathlib.Path:
        return self.root / relative

    def git(self, *args: str, check: bool = True, env: dict | None = None) -> bytes | None:
        run = subprocess.run(["git", *args], cwd=self.root, capture_output=True, env={**os.environ, **(env or {})})
        if run.returncode != 0:
            if check:
                raise GateError(f"git {args[0]} failed: {run.stderr.decode(errors='replace').strip()}")
            return None
        return run.stdout

    def at(self, revision: str, path: str) -> bytes | None:
        """Content of a file in an earlier state, or None if it did not exist."""
        return self.git("cat-file", "--filters", f"{revision}:{path}", check=False)

    def matches(self, path: str, kind: str) -> bool:
        return any(glob(pattern).fullmatch(path) for pattern in self.files.get(kind, []))

    def kind(self, path: str) -> str:
        if path.startswith("specs/"):
            return "specs"
        for kind in ("exempt", "dependencies", "tests"):
            if self.matches(path, kind):
                return kind
        return "production"

    def snapshot(self) -> str:
        """The whole working copy as a Git tree, without touching the index or any branch."""
        with tempfile.TemporaryDirectory() as folder:
            index = pathlib.Path(folder, "index")
            current = self.root / self.git("rev-parse", "--git-path", "index").decode().strip()
            if current.exists():
                shutil.copy(current, index)
            env = {"GIT_INDEX_FILE": str(index)}
            self.git("add", "-A", env=env)
            return self.git("write-tree", env=env).decode().strip()

    def changed(self, old: str, new: str) -> list[str]:
        names = self.git("diff", "--name-only", "--no-renames", "-z", old, new).decode().split("\0")
        return [name for name in names if name]

    def merge_base(self, target: str) -> str | None:
        out = self.git("merge-base", target, "HEAD", check=False)
        return out.decode().strip() if out else None


def glob(pattern: str) -> re.Pattern:
    """`*` stays within a folder, `**` crosses folders, a pattern without `/` matches in any folder."""
    if "/" not in pattern:
        pattern = "**/" + pattern
    parts = re.split(r"(\*\*/|\*\*|\*|\?)", pattern)
    table = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    return re.compile("".join(table.get(part) or re.escape(part) for part in parts))


def git_root(start: pathlib.Path) -> pathlib.Path | None:
    for folder in (start, *start.parents):
        if (folder / ".git").exists():
            return folder
    return None


def open_repo(start: pathlib.Path) -> Repo | None:
    """None when the repository has not been set up; the plugin then stays silent."""
    root = git_root(start)
    return Repo(root) if root and (root / CONFIG).is_file() else None


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(path: pathlib.Path) -> str | None:
    """Independent of line endings, which Git may change between machines."""
    return sha(path.read_bytes().replace(b"\r\n", b"\n")) if path.is_file() else None


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------- replace code and restore it

def content(path: pathlib.Path) -> bytes | None:
    return path.read_bytes() if path.is_file() else None


def digest(data: bytes | None) -> str | None:
    return None if data is None else sha(data)


def save_for_restore(repo: Repo, new: dict[str, bytes | None]) -> None:
    """Keep the originals on disk first, so that an interruption at any point can be repaired."""
    state = repo.path(STATE)
    (state / "originals").mkdir(parents=True, exist_ok=True)
    (state / ".gitignore").write_text("*\n")
    entries = []
    for number, (path, data) in enumerate(sorted(new.items())):
        file, old = repo.path(path), content(repo.path(path))
        if old is not None:
            (state / "originals" / str(number)).write_bytes(old)
        entries.append({"path": path, "old": digest(old), "new": digest(data), "original": str(number),
                        "mode": file.stat().st_mode & 0o777 if old is not None else None})
    temporary = state / "restore.tmp"
    temporary.write_text(json.dumps({"pid": os.getpid(), "files": entries}))
    temporary.replace(state / "restore.json")


def write_files(repo: Repo, new: dict[str, bytes | None], modes: dict[str, int | None] | None = None) -> None:
    """Compiled files are often reused when time (in seconds) and size match, so the time must move on."""
    files = {repo.path(path): data for path, data in new.items()}
    latest = max((int(file.stat().st_mtime) for file in files if file.exists()), default=0)
    while latest - 5 < int(time.time()) <= latest:
        time.sleep(0.05)
    for path, data in new.items():
        file = repo.path(path)
        if data is None:
            file.unlink(missing_ok=True)
            continue
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        if modes and modes.get(path) is not None:
            file.chmod(modes[path])


def restore(repo: Repo) -> None:
    state = repo.path(STATE)
    entries = json.loads((state / "restore.json").read_text())["files"]
    old, modes = {}, {}
    for entry in entries:
        path = entry["path"]
        if digest(content(repo.path(path))) not in (entry["old"], entry["new"]):
            raise GateError(f"{path} was changed while a check had replaced it. Its original is "
                            f"{STATE}/originals/{entry['original']}. Keep the version you want, then delete {STATE}.")
        old[path] = None if entry["old"] is None else (state / "originals" / entry["original"]).read_bytes()
        modes[path] = entry["mode"]
    write_files(repo, old, modes)
    for entry in entries:
        if digest(content(repo.path(entry["path"]))) != entry["old"]:
            raise GateError(f"{entry['path']} could not be restored. Its original is in {STATE}/originals.")
    shutil.rmtree(state)


def running(pid: int) -> bool:
    if os.name == "nt":  # no harmless way to ask with the standard library; Windows is not supported yet
        return True
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def recover(repo: Repo) -> None:
    """Repair what an interrupted check left behind. Runs before every command."""
    file = repo.path(STATE) / "restore.json"
    if not file.exists():
        return
    if running(json.loads(file.read_text())["pid"]):
        raise GateError("A check is running and has replaced code for a moment. Try again when it has finished.")
    restore(repo)


@contextlib.contextmanager
def replaced(repo: Repo, new: dict[str, bytes | None]):
    if not new:
        yield
        return
    save_for_restore(repo, new)
    try:
        write_files(repo, new)
        yield
    finally:
        restore(repo)


# ------------------------------------------------------------------ spec folders

class Test:
    """One test of one scenario, as listed in tasks.md: `path/to/file::test name`."""

    def __init__(self, scenario: str, identifier: str):
        self.scenario, self.id = scenario, identifier
        self.file, *middle = identifier.split("::")
        self.group = middle[0] if len(middle) > 1 else ""
        self.name = middle[-1] if middle else ""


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
        self._read_tasks(self.text("tasks.md"))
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

    def problems(self, old: str | None) -> list[str]:
        """Everything that stands in the way of an approval."""
        if not self.file("spec.md").is_file():
            return [f"{self.relative('spec.md')} is missing"]
        found = []
        for name in ("spec.md", "plan.md", "tasks.md"):
            text = self.text(name)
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
        if not self.slices:
            found.append("tasks.md is missing or has no slices (`## S1 - name`)")
            return found
        tests = [test for part in self.slices.values() for test in part.tests]
        tested = {test.scenario for test in tests}
        found += [f"scenario {name} has no test in tasks.md" for name in self.scenarios if name not in tested]
        found += [f"tasks.md names the unknown scenario {name}" for name in sorted(tested - set(self.scenarios))]
        found += [f"test `{test.id}` is not written as `file::name`" for test in tests if not test.name]
        return found


def all_specs(repo: Repo) -> list[Spec]:
    folders = sorted(path.name for path in repo.path("specs").iterdir()
                     if path.is_dir() and re.match(r"\d+-", path.name))
    return [Spec(repo, name) for name in folders]


NEW_CHANGE = ("A new change starts with an interview: use the skill ctlpnv:grill now, before writing any code or tests. "
              "The developer can also type /ctlpnv:grill.")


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
    changed = active[0].changed_since_approval()
    if changed:
        raise GateError(f"{' and '.join(changed)} of {active[0].folder} changed after the approval. The developer "
                        f"approves again by typing /ctlpnv:approve {active[0].number}")
    return active[0]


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


# ------------------------------------------------------------------ running tests

class Results:
    def __init__(self, cases: list, code: int, output: str):
        self.cases, self.code, self.output = cases, code, output

    def status(self, test: Test) -> str:
        """passed, failed, error (could not run), skipped or missing"""
        found = [case for case in self.cases if case["name"] == test.name
                 or case["name"].startswith((test.name + "[", test.name + "("))]
        for hint in (pathlib.PurePosixPath(test.file).stem, test.group):
            found = [case for case in found if hint and hint in case["where"]] or found
        states = {case["status"] for case in found}
        for state in ("failed", "error", "passed", "skipped"):
            if state in states:
                return state
        return "error" if self.code != 0 else "missing"

    def failing(self) -> list[str]:
        return [case["name"] for case in self.cases if case["status"] in ("failed", "error")]

    def tail(self) -> str:
        return "\n".join(self.output.strip().splitlines()[-25:])


def run(repo: Repo, command: list[str]) -> tuple[int, str]:
    program = shutil.which(command[0], path=os.environ.get("PATH")) or command[0]
    try:
        done = subprocess.run([program, *command[1:]], cwd=repo.root, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    except OSError as error:
        raise GateError(f"`{command[0]}` cannot be started ({error.strerror}). Check {CONFIG}.") from error
    return done.returncode, done.stdout.decode(errors="replace")


def run_tests(repo: Repo, which: str, files: list[str] = ()) -> Results:
    """Run the project's own test command and read its JUnit XML report."""
    settings = repo.config["tests"]
    pattern = settings.get("report")
    command = []
    folders = sorted({"./" + str(pathlib.PurePosixPath(file).parent) for file in files})
    stems = ",".join(pathlib.PurePosixPath(file).stem for file in files)
    with tempfile.TemporaryDirectory() as folder:
        report = pathlib.Path(folder, "report.xml")
        for part in settings[which]:
            if part in ("{files}", "{dirs}"):
                command += files if part == "{files}" else folders
            else:
                command.append(part.replace("{report}", str(report)).replace("{stems}", stems))
        if not pattern and not any("{report}" in part for part in settings[which]):
            raise GateError(f"{CONFIG}: the test command needs `{{report}}`, or `tests.report` must name the XML files")
        before = {file: file.stat().st_mtime_ns for file in repo.root.glob(pattern)} if pattern else {}
        code, output = run(repo, command)
        if pattern:  # only reports written by this run
            reports = [file for file in repo.root.glob(pattern) if before.get(file) != file.stat().st_mtime_ns]
        else:
            reports = sorted(report.rglob("*.xml")) if report.is_dir() else [report] if report.is_file() else []
        return Results([case for file in reports for case in read_report(file)], code, output)


def read_report(file: pathlib.Path) -> list[dict]:
    try:
        tree = ElementTree.parse(file)
    except ElementTree.ParseError:
        return []
    cases = []
    for case in tree.iter("testcase"):
        tags = {child.tag for child in case}
        status = ("error" if "error" in tags else "failed" if "failure" in tags
                  else "skipped" if "skipped" in tags else "passed")
        cases.append({"name": case.get("name", ""), "status": status,
                      "where": f"{case.get('classname', '')} {case.get('file', '')}"})
    return cases


def test_files(tests: list[Test]) -> list[str]:
    return sorted({test.file for test in tests})


def check_listed(repo: Repo, tests: list[Test]) -> None:
    """A name that stands nowhere in its file is a typing mistake, not a failing test."""
    for test in tests:
        data = content(repo.path(test.file))
        if data is None or test.name not in data.decode(errors="replace"):
            raise GateError(f"tasks.md names `{test.id}`, but that test does not exist. Write it first.")


def run_suite(repo: Repo, tests: list[Test], results: Results | None = None) -> list[str]:
    """The full suite and the linter. Returns what is wrong."""
    results, wrong = results or run_tests(repo, "all"), []
    if results.failing():
        wrong.append("failing tests: " + ", ".join(results.failing()) + "\n" + results.tail())
    elif results.code != 0:
        wrong.append(f"the test command ended with code {results.code}:\n{results.tail()}")
    elif not results.cases:
        wrong.append("the full test command reported no tests")
    wrong += [f"`{test.id}` did not pass in the full run ({results.status(test)})"
              for test in tests if results.status(test) != "passed" and not results.failing()]
    if repo.config.get("lint"):
        code, output = run(repo, repo.config["lint"])
        if code != 0:
            wrong.append("the linter reports:\n" + "\n".join(output.strip().splitlines()[-25:]))
    return wrong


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


def old_code(repo: Repo, old: str, new: str) -> dict[str, bytes | None]:
    """What has to be put back to get the old code, with today's tests and specs left in place."""
    names = [path for path in repo.changed(old, new) if repo.kind(path) in ("production", "dependencies")]
    return {path: repo.at(old, path) for path in names if not repo.path(path).is_symlink()}


def without_new_tests(repo: Repo, tests: list[tuple[Test, bool]]) -> dict[str, bytes | None]:
    """Test files that only hold tests for new behaviour, in their old version.

    They may not compile until the new code exists, and would stop all other tests as well.
    """
    shared = {test.file for test, must_pass in tests if must_pass}
    base = target_base(repo) or "HEAD"
    return {test.file: repo.at(base, test.file) for test, must_pass in tests
            if not must_pass and test.file not in shared and repo.path(test.file).is_file()}


def run_before(repo: Repo, tests: list[tuple[Test, bool]], start: dict[str, bytes | None]) -> tuple[dict, str]:
    """Run tests against the code before the change. `True` marks a test that must pass there."""
    states, output = {}, []
    for wanted in (False, True):
        group = [test for test, must_pass in tests if must_pass == wanted]
        if not group:
            continue
        with replaced(repo, {**start, **(without_new_tests(repo, tests) if wanted else {})}):
            results = run_tests(repo, "slice", test_files(group))
        states.update({test.id: results.status(test) for test in group})
        output.append(results.tail())
    return states, "\n".join(output)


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
    states, output = run_before(repo, [(test, spec.must_pass_before(part, test)) for test in part.tests], start)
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
    return f"green {slice_id} recorded. Next: tidy up if needed, then `{GATE} done {slice_id}`"


def cmd_done(repo: Repo, slice_id: str) -> str:
    spec = active_spec(repo)
    part = get_slice(spec, slice_id)
    same_tests(spec, part)
    if spec.last(slice_id, "green")[0] < spec.last(slice_id, "red")[0]:
        raise GateError(f"No green is recorded after red. Run `{GATE} green {slice_id}` first.")
    wrong = run_suite(repo, part.tests)
    if wrong:
        raise GateError(f"{slice_id} is not done:\n" + "\n".join(wrong))
    spec.record("done", slice=slice_id)
    return f"{slice_id} is done: full suite passed, {'linter passed' if repo.config.get('lint') else 'no linter is set up'}.\n{next_step(spec)}"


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


def break_once(repo: Repo, path: str, old: str, new: str) -> dict[str, bytes | None]:
    """The content of a production file with one piece of text replaced."""
    if repo.kind(path) != "production" or not repo.path(path).is_file() or ".." in path or repo.path(path).is_symlink():
        raise GateError(f"can-fail may only change existing production code, not {path}")
    text = repo.path(path).read_bytes()
    found = text.count(old.encode()) if old else 0
    if found != 1:
        raise GateError(f"The text to replace occurs {found} times in {path}. It must occur exactly once.")
    return {path: text.replace(old.encode(), new.encode())}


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
    name = spec.next_slice()
    if not name:
        return "Next: add slices to tasks.md"
    if spec.open_slice():
        green = spec.last(name, "green")[0] > spec.last(name, "red")[0]
        return f"Next: `{GATE} done {name}`" if green else f"Next: write the code, then `{GATE} green {name}`"
    unproven = spec.unproven(spec.slices[name])
    if unproven:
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
    shown = shown or specs[-1:]
    for spec in shown:
        lines.append(f"{spec.folder} ({spec.lane or 'no'} lane)")
        if spec.approval:
            lines.append(f"  approved by {spec.approval['by']} on {spec.approval['at']}")
        else:
            lines += [f"  before approval: {problem}" for problem in spec.problems(target_base(repo))]
        for name in spec.slices:
            events = [event for event in ("red", "green", "done") if spec.last(name, event)[1]]
            lines.append(f"  {name}: {events[-1] if events else 'not started'}")
        lines.append("  " + next_step(spec))
    return "\n".join(lines)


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
    for kind in ("production", "tests", "dependencies", "exempt"):
        names = kinds.get(kind, [])
        lines.append(f"{kind}: {len(names)} files, such as {', '.join(names[:8])}" if names else f"{kind}: none")
    return "\n".join(lines)


def target_base(repo: Repo) -> str | None:
    return repo.merge_base(repo.config.get("target", "main"))


def cmd_cites(repo: Repo, file: str) -> str:
    broken = broken_citations(repo, pathlib.Path(file).read_text(encoding="utf-8"), target_base(repo))
    if broken:
        raise GateError(f"Citations in {file} that do not resolve: {', '.join(broken)}")
    return f"All citations in {file} resolve."


# -------------------------------------------------------------------------- hooks

def check_edit(event: dict) -> None:
    """PreToolUse hook. Prints a decision, or nothing for "no opinion". Rules: SAD 8.1."""
    inputs = event["tool_input"]
    file = pathlib.Path(os.path.realpath(inputs.get("file_path") or inputs["notebook_path"]))
    try:
        repo = open_repo(file.parent)
        if not repo:
            return
        recover(repo)
        decision, reason = judge(repo, file.relative_to(repo.root).as_posix())
    except GateError as error:
        decision, reason = "deny", str(error)
    if decision:
        decide(decision, reason)


def decide(decision: str, reason: str) -> None:
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": decision,
                                             "permissionDecisionReason": f"ctlpnv: {reason}"}}))


def check_shell(event: dict) -> None:
    """PreToolUse hook for shell commands that mention the approval. Stops shortcuts, not a determined attacker."""
    command = event["tool_input"].get("command", "")
    starts = re.search(r"(gate\.py|hook\.sh)\W+record-approval|\bclaude\b.*ctlpnv:approve", command, flags=re.S)
    if starts and git_root(pathlib.Path(os.path.realpath(event["cwd"]))):
        decide("deny", "Only the developer approves, by typing /ctlpnv:approve with the number of the spec.")


def judge(repo: Repo, path: str) -> tuple[str | None, str]:
    if re.fullmatch(r"specs/[^/]+/(approval\.json|evidence\.jsonl)", path) or path.startswith(STATE + "/"):
        return "deny", f"{path} is written by the gate only."
    if path in (CONFIG, CONSTITUTION):
        return "ask", f"{path} defines the rules of this project."
    kind = repo.kind(path)
    if kind in ("specs", "exempt"):
        return None, ""
    spec = active_spec(repo)
    if kind == "dependencies":
        return "ask", f"{path} lists the project's libraries. Should this dependency change?"
    if kind == "tests":
        if spec.open_slice():
            return "ask", f"{path} is a test and red is already recorded. Changing it now can hide a mistake."
        return None, ""
    if not spec.open_slice():
        return "deny", f"Production code waits for a failing test. {next_step(spec)}"
    return None, ""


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
    problems = spec.problems(target_base(repo))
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
    wrong += run_suite(repo, [test for _, test in tests])
    if not wrong:
        print("checked: " + (", ".join(code) or "no production code changed"))
        print("PASSED")
    for problem in wrong:
        print(f"FAILED: {problem}")
    return 1 if wrong else 0


def verify_old_code(repo: Repo, old: str, tests: list[tuple[Spec, Test]]) -> list[str]:
    """New tests must not pass on the old code; tests for existing behaviour must."""
    for spec, test in tests:
        try:
            check_listed(repo, [test])
        except GateError as error:
            return [f"{spec.folder}: {error}"]
    pairs = [(test, spec.scenarios[test.scenario] == "preserve") for spec, test in tests]
    states, _ = run_before(repo, pairs, old_code(repo, old, "HEAD"))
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
    for name in ("check-edit", "check-shell", "record-approval", "check-setup", "status"):
        commands.add_parser(name)
    for name in ("red", "green", "done"):
        commands.add_parser(name).add_argument("slice")
    commands.add_parser("cites").add_argument("file")
    can_fail = commands.add_parser("can-fail")
    can_fail.add_argument("scenario")
    can_fail.add_argument("--file", required=True, help="the production file to break for a moment")
    can_fail.add_argument("--old", required=True, help="text in that file, occurring exactly once")
    can_fail.add_argument("--new", required=True, help="what to put there instead, so that the behaviour is wrong")
    can_fail.add_argument("--what", required=True, help="what is broken, in plain words")
    commands.add_parser("verify").add_argument("--base", required=True, help="the target branch, such as origin/main")
    args = parser.parse_args()

    hooks = {"check-edit": check_edit, "check-shell": check_shell, "record-approval": record_approval}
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
                   "red": lambda: cmd_red(repo, args.slice), "green": lambda: cmd_green(repo, args.slice),
                   "done": lambda: cmd_done(repo, args.slice),
                   "can-fail": lambda: cmd_can_fail(repo, args.scenario, (args.file, args.old, args.new), args.what)}
        print(actions[args.command]())
        return 0
    except GateError as error:
        print(f"ctlpnv: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
