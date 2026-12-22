"""Everything that runs the project's tests or replaces its code for a moment.

Standard library only. This is the lower layer: gate.py builds on it, and it never imports gate.py.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import pathlib
import posixpath
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ElementTree

CONFIG = "specs/config.json"
STATE = "specs/.gate"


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

    def mode(self, revision: str, path: str) -> str | None:
        """How Git kept a path in an earlier state, such as 100755 for a program, 040000 for a folder."""
        out = self.git("ls-tree", "-z", revision, "--", path, check=False)
        return out[:6].decode() if out else None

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
                shutil.copy2(current, index)  # with its time, or Git misses a change of the same size in the same second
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


def target_base(repo: Repo) -> str | None:
    return repo.merge_base(repo.config.get("target", "main"))


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fingerprint(path: pathlib.Path) -> str | None:
    """Independent of line endings, which Git may change between machines."""
    return sha(path.read_bytes().replace(b"\r\n", b"\n")) if path.is_file() else None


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
                        "mode": file.stat().st_mode & 0o777 if old is not None else None,
                        "time": file.stat().st_mtime_ns if old is not None else None})
    parents = {parent for path, data in new.items() if data is not None for parent in pathlib.PurePosixPath(path).parents}
    folders = [str(folder) for folder in parents if not repo.path(folder).exists() and repo.path(folder.parent).exists()]
    temporary = state / "restore.tmp"
    temporary.write_text(json.dumps({"pid": os.getpid(), "files": entries, "folders": folders}))
    temporary.replace(state / "restore.json")


def write_files(repo: Repo, new: dict[str, bytes | None], modes: dict[str, int | None] | None = None,
                times: dict[str, int | None] | None = None) -> None:
    """Compiled files are often reused when time (in seconds) and size match, so every version gets a later second.

    That second may lie slightly in the future; waiting for it would make every check slower. `times` holds the earlier
    times (in nanoseconds) of files that may have been deleted since.
    """
    second = 10 ** 9
    for path, data in new.items():
        file = repo.path(path)
        latest = max(file.stat().st_mtime_ns if file.exists() else 0, (times or {}).get(path) or 0)
        if data is None:
            file.unlink(missing_ok=True)
            continue
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
        if modes and modes.get(path) is not None:
            file.chmod(modes[path])
        written = max(time.time_ns(), (latest // second + 1) * second)
        os.utime(file, ns=(written, written))


def restore(repo: Repo) -> None:
    state = repo.path(STATE)
    saved = json.loads((state / "restore.json").read_text())
    entries, old, modes, times = saved["files"], {}, {}, {}
    for entry in entries:
        path = entry["path"]
        if digest(content(repo.path(path))) not in (entry["old"], entry["new"]):
            raise GateError(f"{path} was changed while a check had replaced it. Its original is "
                            f"{STATE}/originals/{entry['original']}. Keep the version you want, then delete {STATE}.")
        old[path] = None if entry["old"] is None else (state / "originals" / entry["original"]).read_bytes()
        modes[path], times[path] = entry["mode"], entry.get("time")  # an older version of the gate saved no time
    write_files(repo, old, modes, times)
    for entry in entries:
        if digest(content(repo.path(entry["path"]))) != entry["old"]:
            raise GateError(f"{entry['path']} could not be restored. Its original is in {STATE}/originals.")
    for folder in saved.get("folders", []):
        remove_folder(repo, folder)
    shutil.rmtree(state)


def remove_folder(repo: Repo, folder: str) -> None:
    """Remove a folder that a check made, with compiled files in it, but never a file that somebody may want to keep."""
    if repo.path(folder).is_dir() and not repo.git("ls-files", "-o", "--exclude-standard", "--", f":(literal){folder}"):
        shutil.rmtree(repo.path(folder))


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
def replaced(repo: Repo, new: dict[str, bytes | None], base: str | None = None):
    """`base` is the earlier state the files come from, if they do; they then get their file mode from there as well."""
    if not new:
        yield
        return
    kept = {path: repo.mode(base, path) for path, data in new.items() if base and data is not None}
    modes = {path: {"100755": 0o755, "100644": 0o644}.get(mode) for path, mode in kept.items()}
    save_for_restore(repo, new)
    try:
        write_files(repo, new, modes)
        yield
    finally:
        restore(repo)


def old_code(repo: Repo, old: str, new: str) -> dict[str, bytes | None]:
    """What has to be put back to get the old code, with today's tests and specs left in place."""
    names = [path for path in repo.changed(old, new) if repo.kind(path) in ("production", "dependencies")]
    return {path: repo.at(old, path) for path in names if replaceable(repo, old, path)}


def replaceable(repo: Repo, old: str, path: str) -> bool:
    """Links, folders and submodules hold no text to put back, and nothing fits into a folder that is a file now."""
    file = repo.path(path)
    return not (file.is_symlink() or file.is_dir() or repo.mode(old, path) in ("040000", "160000")
                or any(repo.path(parent).is_file() for parent in pathlib.PurePosixPath(path).parents))


def break_once(repo: Repo, path: str, old: str, new: str) -> dict[str, bytes | None]:
    """The content of a production file with one piece of text replaced."""
    if repo.kind(path) != "production" or not repo.path(path).is_file() or ".." in path or repo.path(path).is_symlink():
        raise GateError(f"can-fail may only change existing production code, not {path}")
    return replace_once(repo, path, old, new)


def replace_once(repo: Repo, path: str, old: str, new: str) -> dict[str, bytes | None]:
    text = repo.path(path).read_bytes()
    found = text.count(old.encode()) if old else 0
    if found != 1:
        raise GateError(f"The text to replace occurs {found} times in {path}. It must occur exactly once.")
    return {path: text.replace(old.encode(), new.encode())}


# ------------------------------------------------------------- breaks of the new code

def changed_lines(repo: Repo, base: str, tree: str, path: str, beside_deletions: bool = True) -> set[int]:
    """The lines this change added or modified, and if wanted those directly before and after a deletion.

    Everything that a personal Git setting could change is fixed here, so that every machine and CI agree.
    """
    diff = repo.git("diff", "-U0", "--inter-hunk-context=0", "--diff-algorithm=myers", "--indent-heuristic", "--no-color",
                    "--text", "--no-ext-diff", "--no-textconv", "--no-renames", base, tree, "--", f":(literal){path}")
    lines: set[int] = set()
    for hunk in re.finditer(rb"^@@ -\S+ \+(\d+)(?:,(\d+))? @@", diff, flags=re.M):
        first, count = int(hunk[1]), int(hunk[2] or 1)
        lines.update(range(first, first + count) if count else (first, first + 1) if beside_deletions else ())
    return lines


def broken_code(repo: Repo, base: str, tree: str, entry: dict) -> dict[str, bytes | None]:
    """What a break puts in place of the new code. `tree` is the current state of the working copy."""
    path = entry["file"]
    file = repo.path(path)
    if (repo.kind(path) not in ("production", "dependencies") or file.is_symlink()
            or path != posixpath.normpath(path) or path.startswith(("/", "../"))):
        raise GateError(f"A break may only change production and dependency files of this project, not {path}")
    if entry.get("restore"):
        old = repo.at(base, path)
        if old is None or path not in repo.changed(base, tree):
            raise GateError(f"{path} is not a file that this spec deleted or changed, so it cannot be brought back")
        if not replaceable(repo, base, path):
            raise GateError(f"{path} cannot be brought back, because a folder, a link or a file is in its place now")
        return {path: old}
    if not file.is_file():
        raise GateError(f"{path} does not exist. If this spec deleted it, use `--restore` in place of `--old` and `--new`")
    broken = replace_once(repo, path, entry["old"], entry["new"])
    text, old = content(file), entry["old"].encode()
    first = text[:text.index(old)].count(b"\n") + 1
    last = first + old.removesuffix(b"\n").count(b"\n")
    unchanged = sorted(set(range(first, last + 1)) - changed_lines(repo, base, tree, path))
    if unchanged:
        raise GateError("A break may only replace what this spec changed, but these lines were there before: "
                        + ", ".join(f"line {number} of {path}" for number in unchanged))
    return broken


def run_broken(repo: Repo, broken: dict[str, bytes | None], tests: list[Test],
               base: str | None) -> tuple[dict[str, str], Results]:
    """`base` is given if the break brings an old version back."""
    with replaced(repo, broken, base):
        results = run_tests(repo, "slice", test_files(tests))
    return {test.id: results.status(test) for test in tests}, results


def fails_anyway(repo: Repo, tests: list[Test]) -> str:
    """What is wrong if a test does not pass on the code as it is; that it fails under a break then proves nothing."""
    if not tests:
        return ""
    results = run_tests(repo, "slice", test_files(tests))
    failing = [test.id for test in tests if results.status(test) != "passed"]
    return (f"{', '.join(failing)} does not pass on the unbroken code, so a break proves nothing.\n{results.tail()}"
            if failing else "")


# ------------------------------------------------------------------ running tests

# One part between `::`. Inside brackets, `::` belongs to the name, as in `test_x[a::b]` or `handles [a::b] well`.
NAME_PART = re.compile(r"""(?:^|::)((?:
    \[(?:[^\[\]]|\[[^\[\]]*\])*\] | \((?:[^()]|\([^()]*\))*\)   # brackets that are closed again
    | (?<=[^\s:])(?:\[.*?\]|\(.*?\))(?=::|$)                    # a case with a single bracket in it, `test_x[a[::b]`
    | (?!::).
    )*)""", flags=re.X)


class Test:
    """One test of one scenario, as listed in tasks.md: `path/to/file::test name`, perhaps `file::TestClass::test name`."""

    def __init__(self, scenario: str, identifier: str):
        self.scenario, self.id = scenario, identifier
        self.file, _, rest = identifier.partition("::")
        parts = NAME_PART.findall(rest)
        self.group = parts[0] if len(parts) > 1 else ""
        self.name = parts[-1]


class Results:
    def __init__(self, cases: list, code: int, output: str, readable: bool):
        self.cases, self.code, self.output = cases, code, output
        self.readable = readable  # a report was written, even if it names no tests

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


def run_with_report(repo: Repo, parts: list[str], pattern: str | None, missing: str, lists: dict[str, list[str]],
                    read) -> tuple[list, int, str]:
    """Run a command and read the XML files it writes. `lists` are placeholders that stand for several arguments."""
    command, stems = [], ",".join(pathlib.PurePosixPath(file).stem for file in lists.get("{files}", []))
    with tempfile.TemporaryDirectory() as folder:
        report = pathlib.Path(folder, "report.xml")
        for part in parts:
            command += lists[part] if part in lists else [part.replace("{report}", str(report)).replace("{stems}", stems)]
        if not pattern and not any("{report}" in part for part in parts):
            raise GateError(f"{CONFIG}: {missing}")
        before = {file: file.stat().st_mtime_ns for file in repo.root.glob(pattern)} if pattern else {}
        code, output = run(repo, command)
        if pattern:  # only reports written by this run
            reports = [file for file in repo.root.glob(pattern) if before.get(file) != file.stat().st_mtime_ns]
        else:
            reports = sorted(report.rglob("*.xml")) if report.is_dir() else [report] if report.is_file() else []
        return [read(file) for file in reports], code, output


def run_tests(repo: Repo, which: str, files: list[str] = (), changed: list[str] = ()) -> Results:
    """Run the project's own test command and read its JUnit XML report. Of deleted files, only the folders are used."""
    settings, parents = repo.config["tests"], {pathlib.PurePosixPath(file).parent for file in files}
    folders = sorted(f"./{folder}" for folder in parents if repo.path(folder).is_dir())
    files = [file for file in files if repo.path(file).is_file()]
    found, code, output = run_with_report(
        repo, settings[which], settings.get("report"),
        "the test command needs `{report}`, or `tests.report` must name the XML files",
        {"{files}": files, "{dirs}": folders, "{changed}": list(changed)}, read_report)
    return Results([case for cases in found for case in cases or []], code, output, bool(found) and None not in found)


def read_report(file: pathlib.Path) -> list[dict] | None:
    try:
        tree = ElementTree.parse(file)
    except ElementTree.ParseError:
        return None
    cases = []
    for case in tree.iter("testcase"):
        tags = {child.tag for child in case}
        status = ("error" if "error" in tags else "failed" if "failure" in tags
                  else "skipped" if "skipped" in tags else "passed")
        cases.append({"name": case.get("name", ""), "status": status,
                      "class": case.get("classname", ""), "file": case.get("file", "").replace("\\", "/"),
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
    return wrong + run_linter(repo)


def run_linter(repo: Repo) -> list[str]:
    code, output = run(repo, repo.config["lint"]) if repo.config.get("lint") else (0, "")
    return ["the linter reports:\n" + "\n".join(output.strip().splitlines()[-25:])] if code != 0 else []


def run_near(repo: Repo, tests: list[Test], base: str) -> tuple[list[str], str]:
    """The tests of a slice, the project's command for tests near the change, and the linter. What is wrong, and a note."""
    own, note = run_tests(repo, "slice", test_files(tests)), ""
    wrong = [f"`{test.id}` did not pass ({own.status(test)})\n{own.tail()}" for test in tests if own.status(test) != "passed"]
    changed = [path for path in repo.changed(base, repo.snapshot())
               if repo.kind(path) in ("production", "dependencies", "tests") and repo.path(path).is_file()]
    near = run_tests(repo, "near", changed=changed)
    if near.failing():
        wrong.append("failing nearby tests: " + ", ".join(near.failing()) + "\n" + near.tail())
    elif not near.readable:
        wrong.append(f"the command for nearby tests ended with code {near.code}, and its report is missing or cannot be "
                     f"read\n{near.tail()}")
    elif not near.cases:
        note = "there are no nearby tests" if near.code == 0 else (
            f"the command for nearby tests reported no tests and ended with code {near.code}:\n{near.tail()}")
    elif near.code != 0:
        wrong.append(f"the command for nearby tests ended with code {near.code}:\n{near.tail()}")
    return wrong + run_linter(repo), note


def run_again(repo: Repo, tests: list[Test], times: int) -> dict[str, str]:
    """Tests that passed once and do not pass every time, with how often they passed."""
    passed = {test.id: 1 for test in tests}
    for _ in range(times):
        results = run_tests(repo, "slice", test_files(tests))
        for test in {test.id: test for test in tests}.values():
            passed[test.id] += results.status(test) == "passed"
    return {name: f"{count} of {times + 1}" for name, count in passed.items() if count <= times}


def without_new_tests(repo: Repo, tests: list[tuple[Test, bool]]) -> dict[str, bytes | None]:
    """Test files that only hold tests for new behaviour, in their old version.

    They may not compile until the new code exists, and would stop all other tests as well.
    """
    shared = {test.file for test, must_pass in tests if must_pass}
    base = target_base(repo) or "HEAD"
    return {test.file: repo.at(base, test.file) for test, must_pass in tests
            if not must_pass and test.file not in shared and repo.path(test.file).is_file()}


def run_before(repo: Repo, tests: list[tuple[Test, bool]], start: dict[str, bytes | None],
               base: str) -> tuple[dict, str]:
    """Run tests against the code before the change, `start`, which comes from `base`. `True` marks a test that must pass."""
    states, output = {}, []
    for wanted in (False, True):
        group = [test for test, must_pass in tests if must_pass == wanted]
        if not group:
            continue
        with replaced(repo, {**start, **(without_new_tests(repo, tests) if wanted else {})}, base):
            results = run_tests(repo, "slice", test_files(group))
        states.update({test.id: results.status(test) for test in group})
        output.append(results.tail())
    return states, "\n".join(output)


# --------------------------------------------- tests that disappear or are skipped

class Comparison:
    """The changed test files on the merge base and now."""

    def __init__(self):
        self.missing: list[str] = []  # ran on the merge base, and is gone or skipped now
        self.broken: list[str] = []  # files that could not be run on the merge base
        self.excused: list[str] = []  # either of these, but the spec lists it with a reason
        self.empty: list[str] = []  # files without tests, such as helpers


def compare_tests(repo: Repo, old: str, removed: list[tuple[Test, str]]) -> Comparison:
    """Run the test files that this change modified or deleted, in their old and in their new version."""
    result, changed = Comparison(), [path for path in repo.changed(old, "HEAD") if not path.startswith("specs/")]
    before = {path: repo.at(old, path) for path in changed if replaceable(repo, old, path)}
    tests = [path for path in changed if repo.kind(path) == "tests" and repo.mode(old, path) in ("100644", "100755")]
    files = [path for path in tests if path in before]
    with replaced(repo, before if files else {}, old):
        ran, broken, result.empty = run_files(repo, files)
    now, _, _ = run_files(repo, files)
    for path in [*broken, *(path for path in tests if path not in before)]:
        reason = next((reason for entry, reason in removed if entry.id == path), None)
        if reason is None:
            result.broken.append(path)
        else:
            result.excused.append(f"{path} - {reason}")
    alive = {identity(case) for case in now if case["status"] != "skipped"}
    gone = {identity(case): case for case in ran if case["status"] != "skipped" and identity(case) not in alive}
    for (group, name), case in gone.items():
        reason = next((reason for entry, reason in removed if excuses(entry, case, files, list(gone))), None)
        shown = f"{group}::{name}" if group else name
        if reason is None:
            result.missing.append(shown)
        else:
            result.excused.append(f"{shown} - {reason}")
    return result


def identity(case: dict) -> tuple[str, str]:
    return case["class"], case["name"]


def run_files(repo: Repo, files: list[str]) -> tuple[list[dict], list[str], list[str]]:
    """The tests in these files, the files that could not be run, and those without tests.

    Together if possible. One file that cannot be loaded may stop all others, or be left out of the report of a run that
    ends with an error, so then each file runs alone. A command that runs folders does so for deleted files as well.
    """
    folders = "{dirs}" in repo.config["tests"]["slice"]
    files = [path for path in files if (repo.path(path).parent.is_dir() if folders else repo.path(path).is_file())]
    if not files:
        return [], [], []
    results = run_tests(repo, "slice", files)
    cases = [case for case in results.cases if not not_loaded(case, files)]
    seen = [path for path in files if any(shows(case, path) or names_file(case, [path]) for case in cases)]
    complete = len(cases) == len(results.cases) and (results.code == 0 or len(seen) == len(files))
    if results.readable and cases and complete:
        return cases, [], [path for path in files if path not in seen] if seen else []
    cases, broken, empty = [], [], []
    for path in files:
        results = run_tests(repo, "slice", [path])
        own = [case for case in results.cases if not not_loaded(case, [path])]
        cases += own
        if not results.readable or len(own) < len(results.cases):
            broken.append(path)
        elif not own:
            empty.append(path)
    return cases, broken, empty


def not_loaded(case: dict, files: list[str]) -> bool:
    """Tools report a file that they could not load as if it were a failing test."""
    return case["status"] in ("failed", "error") and names_file(case, files)


def names_file(case: dict, files: list[str]) -> bool:
    """Whether the name of a test is the path of one of these files. Some tools report every file as one test."""
    name = case["name"].replace("\\", "/")
    return any(name in (path, dotted(path)) or name.endswith("/" + path) or path.endswith("/" + name) for path in files)


def dotted(path: str) -> str:
    return str(pathlib.PurePosixPath(path).with_suffix("")).replace("/", ".")


def shows(case: dict, path: str) -> bool:
    """Whether the report places a test in this file, by its file or by a class name such as `tests.test_orders.TestX`."""
    if case["file"]:
        return case["file"] == path or case["file"].endswith("/" + path) or path.endswith("/" + case["file"])
    group, parts = re.sub(r"[\\/]", ".", case["class"]), pathlib.PurePosixPath(path).with_suffix("").parts
    ends = [".".join(parts[start:]) for start in range(len(parts))]
    return any(re.match(re.escape(end) + r"(?![\w-])", group) for end in ends) or f".{ends[0]}." in f".{group}."


def excuses(entry: Test, case: dict, files: list[str], gone: list[tuple[str, str]]) -> bool:
    """Whether an entry of the spec means this test. It never covers a test of the same name in another file."""
    def same_name(name: str) -> bool:
        return name == entry.name or name.startswith((entry.name + "[", entry.name + "("))

    if not entry.name:
        return names_file(case, [entry.file])
    if not same_name(case["name"]):
        return False
    if shows(case, entry.file):
        return entry.group in case["class"]
    if any(shows(case, path) for path in files):
        return False
    return len({re.split(r"[\[(]", name)[0] + group for group, name in gone if same_name(name)}) == 1


# ------------------------------------------------------- coverage of the changed lines

class Coverage:
    def __init__(self):
        self.total, self.covered = 0, 0
        self.uncovered: dict[str, list[int]] = {}
        self.unmeasured: list[str] = []


def run_coverage(repo: Repo) -> dict[str, dict[int, bool] | None]:
    """Run the coverage command. For each file of the project in its report: the executable lines, and whether they ran.

    None stands for a file whose lines cannot be told from those of a file with the same name.
    """
    settings = repo.config["coverage"]
    found, code, output = run_with_report(repo, settings["command"], settings.get("report"), "the coverage command needs "
                                          "`{report}`, or `coverage.report` must name the XML files", {}, read_coverage)
    ended = f"The coverage command ended with code {code}:\n" + "\n".join(output.strip().splitlines()[-25:])
    if not found or None in found:
        raise GateError(f"the coverage report is missing or cannot be read, so the coverage is not known. {ended}")
    lines: dict[str, dict[int, bool]] = {}
    unclear: set[str] = set()
    for entries in found:
        named: dict[tuple[str, ...], list[dict[int, bool]]] = {}
        for sources, name, hits in entries:
            named.setdefault(tuple(resolve_source(repo, sources, name)), []).append(hits)
        for paths, parts in named.items():
            for path, hits in zip(which_files(repo, paths, parts), parts):
                if path:
                    known = lines.setdefault(path, {})  # also for a file without executable lines
                    known.update({number: hit or known.get(number, False) for number, hit in hits.items()})
                else:
                    unclear.update(paths)
    if not any(lines.values()) and not unclear:
        raise GateError(f"the coverage report names no file of this project, so the coverage is not known. {ended}")
    return {**lines, **dict.fromkeys(unclear)}


def which_files(repo: Repo, paths: tuple[str, ...], parts: list[dict[int, bool]]) -> list[str | None]:
    """The file that each part of a report means, if all of them have the same name; None if that is not clear.

    A part means the only file that has all its lines, or the only one left after the other parts are settled. The
    latter needs one part per file at most: some tools report a file in several parts.
    """
    if len(paths) < 2:
        return [paths[0] if paths else None] * len(parts)
    texts = {path: repo.path(path).read_bytes().split(b"\n") for path in paths}
    fits = [{path for path, text in texts.items()
             if all(0 < number <= len(text) and text[number - 1].strip() for number in hits)} for hits in parts]
    settled: set[str] = set()
    while len(parts) <= len(paths):
        new = {next(iter(fit)) for fit in fits if len(fit) == 1} - settled
        if not new:
            break
        settled |= new
        fits = [fit if len(fit) == 1 else fit - settled for fit in fits]
    return [next(iter(fit)) if len(fit) == 1 else None for fit in fits]


def measure_coverage(repo: Repo, base: str, code: list[str]) -> Coverage:
    """How many changed lines of these files the tests run through."""
    lines = run_coverage(repo)
    result, endings = Coverage(), {pathlib.PurePosixPath(path).suffix for path in lines}
    for path in code:
        changed = changed_lines(repo, base, "HEAD", path, beside_deletions=False)
        if path in lines and lines[path] is None:
            result.unmeasured.append(path)
            continue
        if path in lines:
            hits = {number: hit for number, hit in lines[path].items() if number in changed}
        elif pathlib.PurePosixPath(path).suffix in endings:
            text = repo.path(path).read_bytes().split(b"\n")
            hits = {number: False for number in changed if text[number - 1].strip()}
        else:
            result.unmeasured.append(path)
            continue
        result.total += len(hits)
        result.covered += sum(hits.values())
        if not all(hits.values()):
            result.uncovered[path] = sorted(number for number, hit in hits.items() if not hit)
    return result


def read_coverage(file: pathlib.Path) -> list[tuple[list[str], str, dict[int, bool]]] | None:
    """The files in a Cobertura XML report: where they may lie, their name, and whether each line ran."""
    try:
        root = ElementTree.parse(file).getroot()
        if root.tag != "coverage":
            return None
        sources, entries = [source.text or "" for source in root.iter("source")], []
        for part in root.iter("class"):
            hits: dict[int, bool] = {}
            for line in part.iter("line"):
                number = int(line.get("number", ""))
                hits[number] = hits.get(number, False) or int(line.get("hits", "0")) > 0
            entries.append((sources, part.get("filename", ""), hits))
        return entries
    except (ElementTree.ParseError, ValueError):
        return None


def resolve_source(repo: Repo, sources: list[str], name: str) -> list[str]:
    """The files of the project with this name in the source folders, or else in the project's own folder."""
    root = repo.root.resolve()
    for folders in (sources, [""]):
        files = [(root / folder / name).resolve() for folder in folders]
        found = {file.relative_to(root).as_posix() for file in files if file.is_file() and root in file.parents}
        if found:
            return sorted(found)
    return []


def line_ranges(numbers: list[int]) -> str:
    """7, 8, 9, 12 becomes `7-9, 12`."""
    ranges: list[list[int]] = []
    for number in numbers:
        if ranges and ranges[-1][1] == number - 1:
            ranges[-1][1] = number
        else:
            ranges.append([number, number])
    return ", ".join(str(first) if first == last else f"{first}-{last}" for first, last in ranges)
