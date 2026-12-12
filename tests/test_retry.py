"""Archil's connection drops now and then: the client tries again, and never makes a branch twice."""
import types
import unittest

import archil
import httpx

from santa.archil_client import WAITS, ArchilClient, ArchilUnavailable


def dropped():
    return httpx.RemoteProtocolError("ConnectionTerminated")


class FakeDisk:
    """Fails the first `drops` calls of each method, like a dropped connection."""

    def __init__(self, drops=0, create_lands=False):
        self.drops, self.create_lands = drops, create_lands
        self.calls, self.made = {}, {}

    def _call(self, name):
        self.calls[name] = self.calls.get(name, 0) + 1
        if self.calls[name] <= self.drops:
            raise dropped()

    def get_object(self, key):
        self._call("get")
        return b"data"

    def put_object(self, key, body):
        self._call("put")

    def object_exists(self, key):
        self._call("exists")
        return True

    def exec(self, cmd):
        self._call("exec")
        return types.SimpleNamespace(stdout="ok", stderr="", exit_code=0)

    def list_branches(self):
        return list(self.made.values())

    def create_branch(self, name, checkpoint):
        self.calls["create"] = self.calls.get("create", 0) + 1
        if self.calls["create"] <= self.drops:
            if self.create_lands:  # the branch was made, but the answer never came back
                self.made[name] = types.SimpleNamespace(branch_name=name, filesystem_id=f"id-{len(self.made)}")
            raise dropped()
        self.made[name] = types.SimpleNamespace(branch_name=name, filesystem_id=f"id-{len(self.made)}")
        return self.made[name]


class Retry(unittest.TestCase):
    def client(self, disk):
        self.waits = []
        return ArchilClient(disk=disk, sleep=self.waits.append)

    def test_drops_then_works(self):
        disk = FakeDisk(drops=2)
        c = self.client(disk)
        self.assertEqual(c.read("k"), b"data")
        self.assertEqual(c.run("echo").stdout, "ok")
        self.assertEqual(disk.calls["get"], 3)
        self.assertEqual(self.waits[:2], list(WAITS[:2]))

    def test_gives_up_with_a_clear_error(self):
        c = self.client(FakeDisk(drops=99))
        with self.assertRaises(ArchilUnavailable) as e:
            c.read("result.json")
        self.assertIn("send the sleigh again", str(e.exception))
        self.assertIsInstance(e.exception.__cause__, httpx.RemoteProtocolError)
        self.assertEqual(self.waits, list(WAITS))

    def test_real_errors_are_not_retried(self):
        class Missing(FakeDisk):
            def get_object(self, key):
                self._call("get")
                raise archil.ArchilError("not found", 404)

        disk = Missing()
        with self.assertRaises(archil.ArchilError):
            self.client(disk).read("nope")
        self.assertEqual(disk.calls["get"], 1)
        self.assertEqual(self.waits, [])

    def test_busy_server_is_retried(self):
        class Busy(FakeDisk):
            def object_exists(self, key):
                self._call("exists")
                if self.calls["exists"] == 1:
                    raise archil.ArchilError("busy", 503)
                return True

        self.assertTrue(self.client(Busy()).exists("k"))

    def test_branch_made_once_when_the_answer_was_lost(self):
        disk = FakeDisk(drops=1, create_lands=True)
        b, made = self.client(disk).branch("run-fork", "cp-run", {})
        self.assertTrue(made)
        self.assertEqual(disk.calls["create"], 1)  # found on the retry, not made again
        self.assertEqual(list(disk.made), ["run-fork"])
        self.assertEqual(b.branch_name, "run-fork")

    def test_branch_made_after_a_clean_drop(self):
        disk = FakeDisk(drops=1)
        b, made = self.client(disk).branch("run-fork", "cp-run", {})
        self.assertEqual(disk.calls["create"], 2)
        self.assertEqual(list(disk.made), ["run-fork"])

    def test_existing_branch_is_reused(self):
        disk = FakeDisk()
        old = disk.create_branch("run-fork", "cp-run")
        b, made = self.client(disk).branch("run-fork", "cp-run")
        self.assertIs(b, old)
        self.assertFalse(made)
        self.assertEqual(disk.calls["create"], 1)


if __name__ == "__main__":
    unittest.main()
