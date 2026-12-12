import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import unittest

CLI = str(Path(__file__).with_name("memguard-mac"))


class TestCLI(unittest.TestCase):
    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.env = dict(os.environ, HOME=home.name)

    def call(self, *args, code=0):
        result = sp.run([CLI, *args], env=self.env, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout

    def status(self):
        return json.loads(self.call("status"))

    def hold(self, *options):
        child = sp.Popen([CLI, "run", "--mib", "1", *options, "--", sys.executable,
                          "-c", "print('ready', flush=True); input()"],
                         env=self.env, stdin=sp.PIPE, stdout=sp.PIPE)
        self.addCleanup(child.communicate, b"\n", timeout=5)
        self.assertEqual(child.stdout.readline(), b"ready\n")
        return child

    def test_overlap(self):
        self.hold()
        state = self.status()
        self.assertEqual(state["reserved_mib"], 1)
        self.call("run", "--mib", str(state["available_mib"]), "--", "true")
        self.call("run", "--mib", str(state["capacity_mib"]), "--", "true", code=75)
        self.call("run", "--mib", "1", "--exclusive", "--", "true", code=75)

    def test_exclusive_survives_wrapper_exit(self):
        child = self.hold("--exclusive")
        child.kill()
        child.wait(timeout=5)
        self.assertEqual(self.status()["available_mib"], 0)
        self.call("run", "--mib", "1", "--", "true", code=75)

    def test_exit_and_reclaim(self):
        result = self.call("run", "--mib", "7", "--", "sh", "-c",
                           'echo "$MEMGUARD_MAC_MIB"; exit 9', code=9)
        self.assertEqual(result, b"7\n")
        self.call("run", "--mib", "3", "--", "/missing-executable", code=1)
        self.assertEqual(self.status()["jobs"], 0)

    def test_invalid(self):
        for value in ["-1", "0", "nan"]:
            self.call("run", "--mib", value, "--", "true", code=2)
        self.call("run", "--mib", "1", code=2)

    def test_concurrent_admission(self):
        capacity = str(self.status()["capacity_mib"])
        contenders = []
        for _ in range(6):
            process = sp.Popen([CLI, "run", "--mib", capacity, "--", sys.executable,
                                "-c", "print('in', flush=True); input()"],
                               env=self.env, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.PIPE)
            contenders.append(process)
            self.addCleanup(process.communicate, b"\n", timeout=5)
        self.assertEqual(sum(p.stdout.readline() == b"in\n" for p in contenders), 1)
        self.assertEqual(self.status()["jobs"], 1)
