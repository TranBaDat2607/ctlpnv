"""`done` does not call it a success when the command for nearby tests ran nothing."""
import sys

import conftest as c

SCRIPT = """import sys
open(sys.argv[1], 'w').write('<testsuites><testsuite name="near" tests="0"/></testsuites>')
print('unknown option --nearby')
sys.exit(4)
"""


def test_failed_command_without_tests_is_shown(project):
    project.settings(tests=dict(c.CONFIG["tests"], near=[sys.executable, "-c", SCRIPT, "{report}"]))
    project.to_green()
    project.break_code(ok=True)
    out = project.gate("done", "S1", ok=True).stdout
    assert "code 4" in out and "unknown option --nearby" in out
    assert "nearby tests passed" not in out
