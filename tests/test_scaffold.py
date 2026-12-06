import concurrent.futures
import fcntl
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from video import FixtureCache, transient


ROOT = Path(__file__).resolve().parents[1]


class Scaffold(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.cache = self.base / "disk"
        self.source = ROOT / "examples/youtube.json"

    def run_fixture(self, name, source=None):
        out = self.base / name
        transient(source or self.source, out, self.cache)
        result = json.loads((out / "manifest.json").read_text())
        return out, result

    def test_cold_warm_same_hash(self):
        a, cold = self.run_fixture("cold")
        b, warm = self.run_fixture("warm")
        self.assertEqual(len(cold["assets"]), 6)
        self.assertFalse(cold["live_evidence"])
        for scene, record in cold["assets"].items():
            self.assertFalse(record["hit"])
            self.assertTrue(warm["assets"][scene]["hit"])
            self.assertEqual(record["sha256"], warm["assets"][scene]["sha256"])
            self.assertEqual((a / "svg" / (scene + ".svg")).read_bytes(),
                             (b / "svg" / (scene + ".svg")).read_bytes())
        self.assertEqual(list(self.base.glob(".work-*")), [])

    def test_invalidation_one_scene(self):
        self.run_fixture("cold")
        new = json.loads(self.source.read_text())
        new["scenes"][0]["label"] += " & <illustrative>"
        src = self.base / "new.json"
        src.write_text(json.dumps(new))
        out, r = self.run_fixture("changed", src)
        self.assertEqual([k for k, v in r["assets"].items() if not v["hit"]], ["workload"])
        svg = ET.parse(out / "svg/workload.svg")
        self.assertIn("& <illustrative>", list(svg.getroot())[-1].text)

    def test_corruption_becomes_miss(self):
        _, r = self.run_fixture("cold")
        key = r["assets"]["workload"]["key"]
        (self.cache / "fixture-v1" / (key + ".json")).write_text("{}")
        _, r = self.run_fixture("after")
        self.assertFalse(r["assets"]["workload"]["hit"])
        self.assertTrue(r["assets"]["abr"]["hit"])

    def test_one_writer(self):
        cache = FixtureCache(self.cache)
        def get():
            return cache.get_or_build("x", {"id": 1}, lambda: ["stable"])
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            result = list(pool.map(lambda _: get(), range(16)))
        self.assertEqual(sum(not r[1]["hit"] for r in result), 1)
        self.assertTrue(all(r[0] == ["stable"] for r in result))

    def test_preserves_existing_output_and_lock(self):
        self.run_fixture("existing")
        with self.assertRaises(FileExistsError):
            self.run_fixture("existing")
        self.assertTrue((self.base / ".existing.publish.lock").exists())
        path = self.base / ".busy.publish.lock"
        with path.open("a") as other:
            fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(FileExistsError, "another publisher"):
                self.run_fixture("busy")
            self.assertEqual(path.stat().st_ino, os.fstat(other.fileno()).st_ino)
        self.run_fixture("busy")

    def test_abrupt_publisher_death_releases_lease(self):
        out = self.base / "crash"
        script = """
import sys, time
from unittest.mock import patch
from video import transient

def interrupted(*args, **kwargs):
    print("lease-held", flush=True)
    time.sleep(60)

with patch("video.subprocess.run", side_effect=interrupted):
    transient(*sys.argv[1:])
"""
        child = subprocess.Popen([sys.executable, "-B", "-c", script,
                                  str(self.source), str(out), str(self.cache)],
                                 cwd=ROOT, stdout=subprocess.PIPE, text=True)
        try:
            with selectors.DefaultSelector() as events:
                events.register(child.stdout, selectors.EVENT_READ)
                self.assertTrue(events.select(5), "publisher did not acquire lease")
                self.assertEqual(child.stdout.readline().strip(), "lease-held")
            path = self.base / ".crash.publish.lock"
            inode = path.stat().st_ino
            with self.assertRaisesRegex(FileExistsError, "another publisher"):
                self.run_fixture("crash")
        finally:
            child.kill()
            child.wait(timeout=5)
            child.stdout.close()
        self.assertFalse(out.exists())
        self.run_fixture("crash")
        self.assertEqual(path.stat().st_ino, inode)

    def test_orphaned_worker_retains_lease_until_exit(self):
        out = self.base / "orphan"
        script = """
import subprocess, sys
from unittest.mock import patch
from video import transient

def delayed_worker(*args, **kwargs):
    with subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"],
                          pass_fds=kwargs.get("pass_fds", ())) as worker:
        print("worker-started", flush=True)
        worker.wait()

with patch("video.subprocess.run", side_effect=delayed_worker):
    transient(*sys.argv[1:])
"""
        owner = subprocess.Popen([sys.executable, "-B", "-c", script,
                                  str(self.source), str(out), str(self.cache)],
                                 cwd=ROOT, stdout=subprocess.PIPE, text=True,
                                 start_new_session=True)
        try:
            with selectors.DefaultSelector() as events:
                events.register(owner.stdout, selectors.EVENT_READ)
                self.assertTrue(events.select(5), "fixture worker did not start")
                self.assertEqual(owner.stdout.readline().strip(), "worker-started")
            owner.kill()
            owner.wait(timeout=5)
            with self.assertRaisesRegex(FileExistsError, "another publisher"):
                self.run_fixture("orphan")
        finally:
            try:
                os.killpg(owner.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            owner.wait(timeout=5)
            owner.stdout.close()
        deadline = time.monotonic() + 5
        while True:
            try:
                self.run_fixture("orphan")
            except FileExistsError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.01)
            else:
                break

    def test_clean_on_failure(self):
        with patch("video.subprocess.run", side_effect=TimeoutError("synthetic")):
            with self.assertRaises(TimeoutError):
                self.run_fixture("failed")
        self.assertFalse((self.base / "failed").exists())
        self.assertEqual(list(self.base.glob(".work-*")), [])
        self.assertTrue((self.base / ".failed.publish.lock").exists())
        self.run_fixture("failed")

    def test_unrelated(self):
        _, r = self.run_fixture("rotation", ROOT / "examples/unrelated.json")
        self.assertEqual(set(r["assets"]), {"keys"})

    def test_reject_nested_cache(self):
        out = self.base / "output"
        with self.assertRaises(ValueError):
            transient(self.source, out, out / "cache")


if __name__ == "__main__":
    unittest.main()
