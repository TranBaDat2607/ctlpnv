"""The file times the gate gives when it replaces code for a moment. Runs without tests, so only the gate is measured."""
import importlib.util
import os
import time

import conftest as c

SECOND = 10 ** 9


def load_proof():
    spec = importlib.util.spec_from_file_location("proof", c.ROOT / "scripts" / "proof.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


proof = load_proof()


def test_every_version_gets_a_later_time_without_waiting(project):
    repo, shop = proof.Repo(project.root), project.root / "src/shop.py"
    broken = c.SHOP.replace("sum", "max")
    times, taken = [shop.stat().st_mtime_ns], 0
    for _ in range(5):
        start = time.time_ns()
        with proof.replaced(repo, {"src/shop.py": broken.encode()}):
            replaced = time.time_ns()
            times.append(shop.stat().st_mtime_ns)
            assert project.read("src/shop.py") == broken
            assert times[-1] >= start
            before_restore = time.time_ns()
        taken += replaced - start + time.time_ns() - before_restore
        times.append(shop.stat().st_mtime_ns)
        assert project.read("src/shop.py") == c.SHOP
        assert times[-1] >= before_restore
    seconds = [moment // SECOND for moment in times]
    assert all(later > earlier for earlier, later in zip(seconds, seconds[1:])), seconds
    assert taken < 4 * SECOND


def test_file_that_was_deleted_for_a_moment_returns_with_a_later_time(project):
    repo, shop = proof.Repo(project.root), project.root / "src/shop.py"
    ahead = time.time_ns() + 3 * SECOND
    os.utime(shop, ns=(ahead, ahead))
    start = time.monotonic()
    with proof.replaced(repo, {"src/shop.py": None}):
        assert not shop.exists()
    assert time.monotonic() - start < 1
    assert project.read("src/shop.py") == c.SHOP
    assert shop.stat().st_mtime_ns // SECOND > ahead // SECOND
