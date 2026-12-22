"""What the tests workflow starts for a pull request and for a push to main."""
import collections
import functools
import itertools
import os
import re
import shlex
import subprocess
import sys

import yaml

import conftest as c

WORKFLOW = c.ROOT / ".github" / "workflows" / "tests.yml"
SPEED_TEST = "tests/test_edit.py::test_answer_is_fast"
PULL_REQUEST = {"event_name": "pull_request", "workflow": "tests", "ref": "refs/pull/7/merge", "run_id": 100,
                "event": {"pull_request": {"number": 7}}}
PUSH_TO_MAIN = {"event_name": "push", "workflow": "tests", "ref": "refs/heads/main", "run_id": 200, "event": {}}


class Context(dict):
    """A context of a GitHub expression. A name that does not exist counts as false, as on GitHub."""

    def __getattr__(self, name):
        value = self.get(name, {})
        return Context(value) if isinstance(value, dict) else value


def evaluate(value, **contexts):
    """The value of a workflow entry. Knows names, texts, numbers, comparisons, `&&` and `||`."""
    def one(match):
        expression = match[1].strip().replace("&&", " and ").replace("||", " or ")
        return eval(expression, {}, {name: Context(context) for name, context in contexts.items()})

    if not isinstance(value, str):
        return value
    pattern = r"\$\{\{(.*?)\}\}"
    whole = re.fullmatch(pattern, value)
    return one(whole) if whole else re.sub(pattern, lambda match: str(one(match)), value)


def load():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def jobs(github):
    """(system, Python version, pytest commands) of every job that an event starts."""
    started = []
    for job in load()["jobs"].values():
        axes = dict(job["strategy"]["matrix"])
        excluded = [{key: evaluate(value, github=github) for key, value in entry.items()}
                    for entry in axes.pop("exclude", [])]
        for values in itertools.product(*axes.values()):
            matrix = dict(zip(axes, values))
            if any(all(matrix[key] == value for key, value in entry.items()) for entry in excluded):
                continue
            names = {"github": github, "matrix": matrix}
            system = evaluate(job["runs-on"], **names).split("-")[0]
            python, commands = None, []
            for step in job["steps"]:
                condition = str(step.get("if", "true")).removeprefix("${{").removesuffix("}}")
                if condition != "true" and not evaluate("${{" + condition + "}}", **names):
                    continue
                python = evaluate(step.get("with", {}).get("python-version"), **names) or python
                lines = evaluate(step.get("run", ""), **names).splitlines()
                commands += [shlex.split(line) for line in lines if "-m pytest" in line]
            started.append((system, python, commands))
    return started


def option(command, name):
    """The value of `--name value`, or None."""
    return command[command.index(name) + 1] if name in command else None


def is_speed_test(command):
    return SPEED_TEST in command and option(command, "--deselect") != SPEED_TEST


def assert_parts(github, expected):
    parts = collections.defaultdict(list)
    for system, python, commands in jobs(github):
        suite = [command for command in commands if not is_speed_test(command)]
        assert len(suite) == 1, f"{system} {python} runs the suite {len(suite)} times in one job"
        assert option(suite[0], "--group"), f"{system} {python} does not split the suite"
        group = int(option(suite[0], "--group"))
        parts[system, python].append((group, int(option(suite[0], "--splits"))))
        assert option(suite[0], "-n") == "auto"
        assert option(suite[0], "--durations-path") == "tests/durations.json"
        assert option(suite[0], "--deselect") == SPEED_TEST
        alone = [command for command in commands if is_speed_test(command)]
        assert len(alone) == (1 if group == 1 else 0), "The speed test runs in part 1 only"
        assert all("-n" not in command for command in alone)
    assert {key: sorted(value) for key, value in parts.items()} == expected


def test_suite_runs_in_parallel_parts():
    six = [(1, 6), (2, 6), (3, 6), (4, 6), (5, 6), (6, 6)]
    four = [(1, 4), (2, 4), (3, 4), (4, 4)]
    events = load()[True]  # YAML reads the key `on` as true
    assert "pull_request" in events and events["push"] == {"branches": ["main"]}
    assert_parts(PULL_REQUEST, {("ubuntu", "3.10"): six, ("ubuntu", "3.13"): six, ("macos", "3.13"): four})
    assert_parts(PUSH_TO_MAIN, {("ubuntu", "3.10"): six, ("ubuntu", "3.13"): six,
                                ("macos", "3.10"): four, ("macos", "3.13"): four})
    assert (c.ROOT / "tests" / "durations.json").is_file()


def test_only_runs_of_the_same_pull_request_cancel_each_other():
    concurrency = load().get("concurrency")
    assert concurrency, "Nothing cancels an older run"

    def group(github, **changes):
        return evaluate(concurrency["group"], github={**github, **changes})

    first = group(PULL_REQUEST)
    assert group(PULL_REQUEST, run_id=101) == first
    assert evaluate(concurrency["cancel-in-progress"], github=PULL_REQUEST) is True
    other = group(PULL_REQUEST, run_id=102, ref="refs/pull/8/merge", event={"pull_request": {"number": 8}})
    pushes = [group(PUSH_TO_MAIN), group(PUSH_TO_MAIN, run_id=201)]
    assert len({first, other, *pushes}) == 4


@functools.lru_cache(maxsize=None)
def listed(command):
    """The tests that a pytest command would run."""
    environment = {key: value for key, value in os.environ.items() if not key.startswith("PYTEST")}
    run = subprocess.run([sys.executable, *command[1:], "--collect-only", "--verbosity=-1"], cwd=c.ROOT,
                         capture_output=True, text=True, env=environment)
    assert run.returncode == 0, run.stdout + run.stderr
    return [line for line in run.stdout.splitlines() if re.match(r"tests/\S+\.py::", line)]


def test_parts_hold_every_test_exactly_once():
    suite = collections.Counter(listed(("python3", "-m", "pytest", "tests")))
    assert suite[SPEED_TEST] == 1
    for github in (PULL_REQUEST, PUSH_TO_MAIN):
        found, commands_seen = collections.defaultdict(collections.Counter), collections.Counter()
        for system, python, commands in jobs(github):
            commands_seen[system, python] += 1
            for command in commands:
                found[system, python].update(listed(tuple(command)))
        assert found and all(count > 1 for count in commands_seen.values()), "The suite is not split"
        for combination, tests in found.items():
            assert tests == suite, combination
