"""Offline tests for the optional Ubuntu deployment."""
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from deploy import chat_id


class DeploymentTests(unittest.TestCase):
    def lookup(self, messages):
        with patch.object(chat_id, "HTTPSConnection") as connect:
            response = connect.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps({
                "ok": True, "result": [{"message": m} for m in messages]
            }).encode()
            result = chat_id.lookup("1:demo", "match")
            connect.assert_called_once_with("api.telegram.org", timeout=15)
            connect.return_value.request.assert_called_once_with("GET", "/bot1:demo/getUpdates")
            return result

    def test_only_matching_private_chat(self):
        self.assertEqual(self.lookup([
            {"text": "other", "chat": {"type": "private", "id": 1}},
            {"text": "match", "chat": {"type": "group", "id": 2}},
            {"text": "match", "chat": {"type": "private", "id": 3}},
        ]), 3)

    def test_ambiguous_chat(self):
        self.assertIsNone(self.lookup([
            {"text": "match", "chat": {"type": "private", "id": n}} for n in (1, 2)
        ]))

    def test_invalid_input_never_sent(self):
        with patch.object(chat_id, "HTTPSConnection") as connect:
            self.assertIsNone(chat_id.lookup("bad/path", "code"))
            connect.assert_not_called()

    @unittest.skipUnless(sys.platform == "linux", "Linux service wrapper")
    def test_marker_only_on_success(self):
        wrapper = Path(__file__).resolve().parent / "deploy/watch.sh"
        with TemporaryDirectory() as folder:
            root = Path(folder)
            python = root / ".venv/bin/python"
            python.parent.mkdir(parents=True)
            python.symlink_to(sys.executable)
            for status in (2, 0):
                (root / "qfx.py").write_text(
                    'import sys\nassert sys.argv[1:] == ["watch", "--id", "9", "--telegram"]\n'
                    f'raise SystemExit({status})\n', encoding="utf-8")
                run = subprocess.run(["/bin/sh", str(wrapper), "--id", "9", "--telegram"],
                                     cwd=root, env={"STATE_DIRECTORY": folder, "PATH": os.defpath})
                self.assertEqual(run.returncode, status)
                self.assertEqual((root / "sent").exists(), status == 0)
