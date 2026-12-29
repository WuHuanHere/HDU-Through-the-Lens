"""Check live status without a real renderer, systemd manager or graphics device."""

import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from production_report import running, status


class RenderStatus(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.base = Path(work.name)
        self.batch = self.base / "batches/57681-57682-100"
        self.batch.mkdir(parents=True)
        (self.base / "source.json").write_text(
            json.dumps(
                {
                    "revision": "xiasha72",
                    "width": 3840,
                    "height": 2160,
                    "ranges": [[57681, 57682]],
                    "shots": [{"first": 57681, "last": 57682}],
                }
            )
        )

    def report(self):
        dst = io.StringIO()
        with redirect_stdout(dst):
            status(self.base)
        return dst.getvalue()

    @patch("production_report.subprocess.run")
    def test_active_worker_even_at_zero_gpu_load(self, run):
        run.return_value.stdout = "MainPID=317\nActiveState=active\n"
        self.assertIn("317", self.report())
        (self.batch / "blender.log").write_text("RENDER /test/57681.png 3.4\n")
        (self.batch / "telemetry.jsonl").write_text(
            '{"time":"2026-12-17T14:57:18+00:00","gpu_percent":0}\n{"time":'
        )
        result = self.report()
        self.assertIn("已登记 0 / 2", result)
        self.assertIn("本批已写 1 张", result)
        self.assertIn("Blender 正在运行", result)

    @patch("production_report.subprocess.run")
    def test_worker_gone(self, run):
        run.return_value.stdout = ""
        self.assertIn("未发现", self.report())
        (self.batch / "status.json").write_text('{"exit":1}')
        self.assertIn("异常退出", self.report())
        run.side_effect = [
            subprocess.CompletedProcess([], 0, "ActiveState=inactive"),
            subprocess.CompletedProcess(
                [], 0, "309 " + str(self.base / ".lock") + "\n"
            ),
        ]
        self.assertIn("切换批次", self.report())

    @patch("production_report.subprocess.run", side_effect=FileNotFoundError)
    def test_portable(self, _):
        self.assertIn("无法确认", running(self.base, self.batch))
        (self.base / "frames.json").write_text(
            '{"57681":{"seconds":3},"57682":{"seconds":4}}'
        )
        self.assertIn("已登记全部 2 帧", self.report())


if __name__ == "__main__":
    unittest.main()
