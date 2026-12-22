import json
import shutil
import sys

import pytest

import conftest as c


def verify(project, ok):
    project.commit()
    run = project.gate("verify", "--base", "main", ok=ok)
    assert project.git("status", "--porcelain") == ""
    return run.stdout + run.stderr


def test_finished_change_passes(project):
    project.to_done()
    assert "src/shop.py" in verify(project, ok=True)


def test_verify_does_not_trust_local_evidence(project):
    project.to_done()
    (project.root / project.spec / "evidence.jsonl").unlink()
    verify(project, ok=True)


def test_test_that_passes_on_the_old_code(project):
    project.to_done()
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_discount():\n    assert True\n")
    out = verify(project, ok=False)
    assert "test_discount" in out and "old code" in out


def test_preserve_test_that_fails_on_the_old_code(project):
    project.to_done()
    project.write("tests/test_shop.py", c.TESTS_NEW.replace("shop.total([1, 2]) == 3", "shop.discount(100) == 90"))
    assert "US1/AC2" in verify(project, ok=False)


def test_spec_changed_after_approval(project):
    project.to_done()
    project.write("specs/007-discount/spec.md", c.SPEC + "\nMore.\n")
    assert "spec.md" in verify(project, ok=False)


def test_scenario_without_test(project):
    project.to_done()
    project.write("specs/007-discount/tasks.md", c.TASKS.replace("- [ ] US1/AC1: `tests/test_shop.py::test_discount`\n", ""))
    assert "US1/AC1" in verify(project, ok=False)


def test_failing_suite(project):
    project.to_done()
    project.write("src/shop.py", c.SHOP_DONE.replace("0.9", "0.8"))
    assert "test_discount" in verify(project, ok=False)


def test_code_without_spec_is_reported_or_blocked(project):
    shutil.rmtree(project.root / project.spec)
    project.write("src/shop.py", c.SHOP_DONE)
    assert "no approved spec" in verify(project, ok=True)
    project.git("checkout", "-q", "main")
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, missing_spec="block")))
    project.commit()
    project.git("checkout", "-q", "discount")
    project.git("merge", "-q", "main")
    assert "no approved spec" in project.gate("verify", "--base", "main", ok=False).stdout


def test_configuration_comes_from_the_target_branch(project):
    project.to_done()
    fake = {"slice": [sys.executable, "-c", "pass"], "all": [sys.executable, "-c", "pass"]}
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, tests=fake)))
    out = verify(project, ok=True)
    assert "specs/config.json" in out


def test_citation_into_code_that_the_change_removed(project):
    long = c.SHOP + "\n# old note\n"
    project.git("checkout", "-q", "main")
    project.write("src/shop.py", long)
    project.git("add", "src/shop.py")
    project.git("commit", "-q", "-m", "note")
    project.git("checkout", "-q", "discount")
    project.git("merge", "-q", "main")
    project.write("specs/007-discount/spec.md", c.SPEC.replace("shop.py:1", "shop.py:4"))
    project.approve()
    project.write("src/shop.py", "def total(prices):\n    return sum(prices)\ndiscount = lambda p: p * 0.9\n")
    project.write("tests/test_shop.py", c.TESTS_NEW)
    entry = {"scenario": "US1/AC1", "file": "src/shop.py", "old": "p * 0.9", "new": "p * 0.8", "what": "wrong discount"}
    project.write("specs/007-discount/tasks.md", f"{c.TASKS}\n## Breaks\n\n- {json.dumps(entry)}\n")
    verify(project, ok=True)


def test_dependency_changes_are_listed(project):
    project.to_done()
    project.write("requirements.txt", "requests\n")
    assert "requirements.txt" in verify(project, ok=True)


def test_branch_that_introduces_the_plugin(bare):
    bare.git("checkout", "-q", "-b", "setup")
    bare.write("specs/config.json", json.dumps(c.CONFIG))
    bare.commit()
    assert "not set up" in bare.gate("verify", "--base", "main", ok=True).stdout


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_same_path_in_javascript(tmp_path):
    """The plugin claims to be independent of the language, so the whole path runs in a second one."""
    p = c.create(tmp_path / "repo")
    node = ["node", "--test", "--test-reporter=junit", "--test-reporter-destination={report}"]
    p.write("specs/config.json", json.dumps({
        "tests": {"slice": node + ["{files}"], "all": node},
        "files": {"tests": ["test/**"], "exempt": ["*.md"], "dependencies": ["package.json"]}, "target": "main"}))
    p.write("package.json", '{"type": "module"}')
    total = "export function total(prices) {\n  return prices.reduce((a, b) => a + b, 0);\n}\n"
    head = "import test from 'node:test';\nimport assert from 'node:assert';\n"
    p.write("src/shop.js", total)
    p.commit("set up")
    p.git("checkout", "-q", "-b", "discount")
    p.write(f"{p.spec}/spec.md", c.SPEC.replace("shop.py", "shop.js"))
    p.write(f"{p.spec}/plan.md", c.PLAN)
    p.write(f"{p.spec}/tasks.md", "## S1 - Discount\n\n- US1/AC1: `test/discount.test.js::a discount lowers the price`\n"
                                  "- US1/AC2: `test/total.test.js::sums all prices`\n")
    p.approve()
    p.write("test/total.test.js", head + "import { total } from '../src/shop.js';\n"
            "test('sums all prices', () => assert.equal(total([1, 2]), 3));\n")
    p.write("test/discount.test.js", head + "import { discount } from '../src/shop.js';\n"
            "test('a discount lowers the price', () => assert.equal(discount(100), 90));\n")
    p.can_fail(("src/shop.js", "a + b", "a - b"), ok=True)
    p.gate("red", "S1", ok=True)
    p.write("src/shop.js", total + "export function discount(price) {\n  return price * 0.9;\n}\n")
    p.gate("green", "S1", ok=True)
    p.record_break(("src/shop.js", "price * 0.9", "price * 0.8"))
    p.gate("done", "S1", ok=True)
    verify(p, ok=True)
