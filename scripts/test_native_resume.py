"""Resume checks without allocating a GPU or starting Blender."""

import fcntl
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import native_resume as runner


class Worker(unittest.TestCase):
    def shutdown_batch(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name).resolve()
        folder = out / "batches/7-7-100"
        folder.mkdir(parents=True)
        log = folder / "blender.log"
        log.write_text(
            f"RENDER {folder / '7.png'} 121.70\nBlender quit\n{runner.TRAILER}\n"
        )
        (folder / "status.json").write_text(
            json.dumps({"first": 7, "last": 7, "samples": 72, "exit": 0})
        )
        return out, log, RuntimeError("inspect " + str(log)), {"ranges": [[5, 7]]}

    def test_retry_never_publishes_the_rejected_batch(self):
        out, log, error, plan = self.shutdown_batch()
        original = log.read_bytes()
        opts = SimpleNamespace(first_batch=False)
        with patch.object(runner.core, "run", side_effect=[error, None]) as run:
            runner.render_missing(opts, out, plan)
            self.assertEqual(run.call_count, 2)
        self.assertEqual(original, log.read_bytes())
        self.assertFalse((out / "7.png").exists())
        with patch.object(runner.core, "run", side_effect=error) as run:
            with self.assertRaises(RuntimeError):
                runner.render_missing(opts, out, plan)
            self.assertEqual(run.call_count, 2)
        opts.first_batch = True
        with patch.object(runner.core, "run", side_effect=error) as run:
            with self.assertRaises(RuntimeError):
                runner.render_missing(opts, out, plan)
            self.assertEqual(run.call_count, 1)

    def test_dont_retry_wrong_take_oom_or_denoiser_failure(self):
        out, log, error, plan = self.shutdown_batch()
        self.assertEqual(runner.retry_frame(error, out, plan), 7)
        self.assertIsNone(runner.retry_frame(error, out, {"ranges": [[1, 5]]}))
        self.assertIsNone(runner.retry_frame(error, out.parent, plan))
        text = log.read_text()
        for bad in (
            "OIDN error",
            "CUDA error",
            "out of memory",
            "Traceback (most recent call last)",
        ):
            log.write_text(bad + "\n" + text)
            self.assertIsNone(runner.retry_frame(error, out, plan))
        log.write_text(text.replace("7.png", "8.png"))
        self.assertIsNone(runner.retry_frame(error, out, plan))
        log.write_text(text)
        status = log.with_name("status.json")
        data = json.loads(status.read_text())
        for key, value in [("first", 6), ("last", 8), ("samples", 32), ("exit", 1)]:
            status.write_text(json.dumps({**data, key: value}))
            self.assertIsNone(runner.retry_frame(error, out, plan))

    def test_temp_survives_the_path_only_handoff(self):
        with tempfile.TemporaryDirectory(prefix="render ' 76 ") as work:
            root = Path(work).resolve()
            binary = root / "test program"
            binary.write_text('#!/bin/sh\nprintf "%s\\n" "$TMPDIR" "$@"\n')
            binary.chmod(0o700)
            start = dict(os.environ)
            env = runner.disk_environment(root, binary)
            self.assertEqual(start, dict(os.environ))
            args = ["-b", "scene ' 76", "--", "1; exit 2"]
            result = subprocess.check_output(
                ["blender", *args], env={"PATH": env["PATH"]}, text=True
            )
            self.assertEqual(result.splitlines(), [str(root / "tmp"), *args])
            self.assertTrue(Path(env["TMPDIR"]).is_dir())
            with self.assertRaises(FileExistsError):
                runner.disk_environment(root, binary)

    def switch(self, old, new, first, *, mismatched=False):
        jobs = runner.native_pass
        recipe = {"ranges": [[5, 7]]}
        with tempfile.TemporaryDirectory(dir=".") as work:
            root = Path(work)
            (root / "source.json").write_text(json.dumps({} if mismatched else recipe))
            with (
                patch.object(jobs, "folder", return_value=root),
                patch.object(jobs, "recipe", return_value=recipe),
                patch.object(jobs, "validate", side_effect=[old, new]),
                patch.object(jobs, "check_trial") as check,
                patch.object(runner.core, "run") as run,
            ):
                runner.resume(17, first)
                check.assert_called_once_with(17, old)
                if len(old) == 3:
                    run.assert_not_called()
                    return
                opts, dst, plan = run.call_args.args
                self.assertIs(plan, recipe)
                self.assertEqual(dst, root.resolve())
                self.assertEqual((opts.batch, opts.threads), (1, 4))
                self.assertEqual((opts.swap, opts.ram), ("6100M", "11000M"))
                self.assertIs(first, opts.first_batch)
                self.assertFalse(opts.direct)

    def test_first_missing_frame_or_remainder(self):
        one = {"5": "a"}
        two = {**one, "7": "c"}
        full = {**two, "6": "b"}
        self.switch(one, two, True)
        self.switch(one, full, False)
        self.switch(full, full, True)
        self.switch(full, full, False)

    def test_never_replace_a_frame_or_mix_a_recipe(self):
        with self.assertRaises(AssertionError):
            self.switch({"5": "a"}, {"5": "b", "6": "x"}, True)
        with self.assertRaises(AssertionError):
            self.switch({"5": "a"}, {"5": "a", "6": "x"}, False)
        with self.assertRaises(ValueError):
            self.switch({}, {}, False, mismatched=True)

    def test_busy_worker_does_not_start_another_render(self):
        with tempfile.TemporaryDirectory(dir=".") as work:
            root = Path(work)
            with (
                (root / ".lock").open("a+") as occupied,
                patch.object(runner.native_pass, "folder", return_value=root),
                patch.object(runner.native_pass, "recipe") as plan,
                patch.object(runner.core, "run") as run,
            ):
                fcntl.flock(occupied, fcntl.LOCK_EX | fcntl.LOCK_NB)
                with self.assertRaises(BlockingIOError):
                    runner.resume(17, False)
                plan.assert_not_called()
                run.assert_not_called()
            self.assertEqual([p.name for p in root.iterdir()], [".lock"])


if __name__ == "__main__":
    unittest.main()
