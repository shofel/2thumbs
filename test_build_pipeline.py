#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
import os
from pathlib import Path
import tempfile
import unittest

from build_pipeline import Cache, fingerprint


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'input'
        self.source.mkdir()
        self.file = self.source / 'a'
        self.file.write_text('one')
        self.output = self.root / 'output'
        self.cache = Cache(self.root / 'cache')
        self.calls = 0

    def action(self):
        self.calls += 1
        self.output.write_text(fingerprint([self.source]))

    def stage(self, action=None):
        return self.cache.run('test', [self.source], [self.output], action or self.action)

    def test_unchanged_is_skipped(self):
        self.assertTrue(self.stage())
        self.assertFalse(self.stage())
        self.assertEqual(self.calls, 1)

    def test_content_not_timestamp(self):
        self.stage()
        stat = self.file.stat()
        self.file.write_text('two')
        os.utime(self.file, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        self.assertTrue(self.stage())
        os.utime(self.file, None)
        self.assertFalse(self.stage())

    def test_add_delete_and_rename(self):
        self.stage()
        extra = self.source / 'extra'
        extra.write_text('new')
        self.assertTrue(self.stage())
        extra.rename(self.source / 'renamed')
        self.assertTrue(self.stage())
        (self.source / 'renamed').unlink()
        self.assertTrue(self.stage())

    def test_missing_or_corrupt_output(self):
        self.stage()
        self.output.unlink()
        self.assertTrue(self.stage())
        self.output.write_text('corrupt')
        self.assertTrue(self.stage())

    def test_corrupt_stamp(self):
        self.stage()
        (self.cache.directory / 'test.json').write_text('{')
        self.assertTrue(self.stage())

    def test_failure_is_not_cached(self):
        self.stage()
        self.file.write_text('changed')
        def fail():
            self.output.write_text('partial')
            raise RuntimeError('interrupted')
        with self.assertRaises(RuntimeError):
            self.stage(fail)
        self.assertFalse((self.cache.directory / 'test.json').exists())
        self.assertTrue(self.stage())

    def test_nested_directory_changes(self):
        nested = self.source / 'nested'
        nested.mkdir()
        self.stage()
        (nested / 'child').write_text('x')
        self.assertTrue(self.stage())

    def test_absent_output_cannot_be_success(self):
        with self.assertRaisesRegex(RuntimeError, 'missing output'):
            self.stage(lambda: None)
        self.assertFalse((self.cache.directory / 'test.json').exists())

    def test_unchanged_generated_input_keeps_downstream_cached(self):
        self.stage()
        downstream = self.root / 'downstream'
        def generate():
            downstream.write_text(self.output.read_text())
        self.assertTrue(self.cache.run('next', [self.output], [downstream], generate))
        self.output.unlink()
        self.stage()
        self.assertFalse(self.cache.run('next', [self.output], [downstream], generate))


if __name__ == '__main__':
    unittest.main()
