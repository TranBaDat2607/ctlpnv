"""verify measures how much of the changed code the tests run through."""
import json
import sys

import conftest as c

MORE = "".join(f"line_{number} = {number}\n" for number in range(1, 11))
HALF = {number: int(number <= 6) for number in range(1, 11)}
SHOP = {"shop.py": {1: 1, 2: 1}}  # its changed lines are not in the report, so they do not count


def report(files):
    classes = "".join(f'<class filename="{name}"><lines>'
                      + "".join(f'<line number="{number}" hits="{hits}"/>' for number, hits in lines.items())
                      + "</lines></class>" for name, lines in files.items())
    return ("<coverage><sources><source>src</source></sources><packages><package><classes>"
            f"{classes}</classes></package></packages></coverage>")


def coverage(text, **more):
    """Settings with a command that writes a fixed report."""
    script = "import sys\nif sys.argv[2]: open(sys.argv[1], 'w').write(sys.argv[2])"
    return {"command": [sys.executable, "-c", script, "{report}", text], **more}


def finished(project, settings, files):
    """A finished change with coverage switched on, and further changed files."""
    project.settings(coverage=settings)
    project.write(f"{project.spec}/spec.md", c.spec_with("coverage"))
    for path, text in files.items():
        project.write(path, text)
    return project.to_done()


def test_reports_covered_changed_lines(project):
    marks = project.root.parent / "marks"
    project.on_main({"tests/test_far.py": f"def test_far():\n    open({str(marks)!r}, 'a').write('suite\\n')\n"})
    settings = coverage(report({**SHOP, "more.py": HALF}))
    settings["command"][2] += f"\nopen({str(marks)!r}, 'a').write('coverage\\n')"
    finished(project, settings, {"src/more.py": MORE})
    marks.write_text("")
    out = project.verify(ok=True)
    assert "6 of 10 changed lines covered (60%)" in out and "src/more.py: 7-10" in out
    assert marks.read_text().split() == ["suite", "coverage"]


def test_floor_fails(project):
    finished(project, coverage(report({**SHOP, "more.py": HALF}), floor=80), {"src/more.py": MORE})
    out = project.verify(ok=False)
    assert "60%" in out and "floor of 80%" in out


def test_blank_lines_and_comments_do_not_count(project):
    finished(project, coverage(report({**SHOP, "more.py": {2: 1, 4: 0}})), {"src/more.py": "# note\nx = 1\n\ny = 2\n"})
    assert "1 of 2 changed lines covered (50%)" in project.verify(ok=True)


def test_unchanged_files_do_not_count(project):
    project.on_main({"src/same.py": "x = 1\n"})
    finished(project, coverage(report({**SHOP, "same.py": {1: 0}, "more.py": HALF})), {"src/more.py": MORE})
    out = project.verify(ok=True)
    assert "6 of 10 changed lines covered" in out and "same.py" not in out


def test_code_file_missing_from_the_report_is_uncovered(project):
    finished(project, coverage(report(SHOP)), {"src/more.py": "a = 1\nb = 2\n\nc = 3\nd = 4\n"})
    out = project.verify(ok=True)
    assert "0 of 4 changed lines covered (0%)" in out and "src/more.py: 1-2, 4-5" in out


def test_missing_report_fails(project):
    finished(project, coverage(""), {})
    out = project.verify(ok=False)
    assert "coverage report is missing" in out and "0%" not in out


def test_other_kinds_of_files_are_only_named(project):
    finished(project, coverage(report({**SHOP, "more.py": HALF})), {"src/more.py": MORE, "src/q.sql": "select 1;\n"})
    out = project.verify(ok=True)
    assert "6 of 10 changed lines covered (60%)" in out
    assert "not measured: src/q.sql" in out


def test_nothing_to_measure_passes(project):
    finished(project, coverage(report(SHOP), floor=80), {})
    assert "nothing to measure" in project.verify(ok=True)


def test_floor_comes_from_the_target_branch(project):
    text = report({**SHOP, "more.py": HALF})
    finished(project, coverage(text, floor=80), {"src/more.py": MORE})
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, coverage=coverage(text, floor=0))))
    assert "floor of 80%" in project.verify(ok=False)


def test_done_leaves_coverage_to_review(project):
    marks = project.root.parent / "marks"
    settings = {"command": [sys.executable, "-c", f"open({str(marks)!r}, 'w')", "{report}"]}
    assert "coverage is measured at review" in finished(project, settings, {}).stdout
    assert not marks.exists()


def test_coverage_is_skipped_without_a_command_on_the_target(project):
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, coverage=coverage(report(SHOP)))))
    project.write(f"{project.spec}/spec.md", c.spec_with("coverage"))
    project.to_done()
    assert "coverage was skipped" in project.verify(ok=True)
