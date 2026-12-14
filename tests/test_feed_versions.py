"""check-feed-versions.py rejects same-EVR RPM payload drift without a Release bump."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('feed_versions', ROOT / 'scripts/check-feed-versions.py')
feed_versions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(feed_versions)


class FeedVersionPayloadDriftTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.old = self.root / 'old'
        self.new = self.root / 'new'
        self.old.mkdir()
        self.new.mkdir()

    def test_same_evr_changed_payload_detected(self):
        old_rpm = self.old / 'kernel-aurora-core-7.3.0-61.fc45.aurora.aarch64.rpm'
        new_rpm = self.new / 'kernel-aurora-core-7.3.0-61.fc45.aurora.aarch64.rpm'
        old_rpm.write_bytes(b'old payload')
        new_rpm.write_bytes(b'new payload')
        evr_map = {
            str(old_rpm): 'kernel-aurora-core\taarch64\t0\t7.3.0\t61.fc45.aurora',
            str(new_rpm): 'kernel-aurora-core\taarch64\t0\t7.3.0\t61.fc45.aurora',
        }
        with (
            patch.object(feed_versions.subprocess, 'check_output', side_effect=lambda cmd, **kw: evr_map[cmd[-1]]),
            patch.object(feed_versions, 'rpm_payload_digest', side_effect=lambda p: feed_versions.lib.sha256_file(p)),
        ):
            drift = feed_versions.same_version_payload_drift(self.old, self.new)
        self.assertEqual(len(drift), 1)
        self.assertEqual(drift[0][0], 'kernel-aurora-core.aarch64')
        self.assertEqual(drift[0][1], ('0', '7.3.0', '61.fc45.aurora'))

    def test_same_evr_identical_payload_passes(self):
        old_rpm = self.old / 'mesa-27.0-5.fc45.aurora.aarch64.rpm'
        new_rpm = self.new / 'mesa-27.0-5.fc45.aurora.aarch64.rpm'
        old_rpm.write_bytes(b'same payload')
        new_rpm.write_bytes(b'same payload')
        evr_map = {
            str(old_rpm): 'mesa-aurora\taarch64\t0\t27.0\t5.fc45.aurora',
            str(new_rpm): 'mesa-aurora\taarch64\t0\t27.0\t5.fc45.aurora',
        }
        with (
            patch.object(feed_versions.subprocess, 'check_output', side_effect=lambda cmd, **kw: evr_map[cmd[-1]]),
            patch.object(feed_versions, 'rpm_payload_digest', side_effect=lambda p: feed_versions.lib.sha256_file(p)),
        ):
            self.assertEqual(feed_versions.same_version_payload_drift(self.old, self.new), [])

    def test_bumped_evr_changed_payload_passes(self):
        old_rpm = self.old / 'kernel-61.rpm'
        new_rpm = self.new / 'kernel-62.rpm'
        old_rpm.write_bytes(b'old payload')
        new_rpm.write_bytes(b'new payload')
        evr_map = {
            str(old_rpm): 'kernel-aurora-core\taarch64\t0\t7.3.0\t61.fc45.aurora',
            str(new_rpm): 'kernel-aurora-core\taarch64\t0\t7.3.0\t62.fc45.aurora',
        }
        with (
            patch.object(feed_versions.subprocess, 'check_output', side_effect=lambda cmd, **kw: evr_map[cmd[-1]]),
            patch.object(feed_versions, 'rpm_payload_digest', side_effect=lambda p: feed_versions.lib.sha256_file(p)),
        ):
            self.assertEqual(feed_versions.same_version_payload_drift(self.old, self.new), [])


if __name__ == '__main__':
    unittest.main()
