import tempfile
import unittest
from pathlib import Path
from nexus_toolkit.backup import BackupError, create_manifest, sha256_file, validate_remote_path

class BackupSafetyTests(unittest.TestCase):
    def test_shared_storage_allowed(self):
        self.assertEqual(validate_remote_path("/sdcard/DCIM"), "/sdcard/DCIM")
    def test_private_paths_rejected(self):
        for path in ("/data/data/app", "/system", "/"):
            with self.subTest(path=path), self.assertRaises(BackupError):
                validate_remote_path(path)
    def test_parent_traversal_rejected(self):
        with self.assertRaises(BackupError):
            validate_remote_path("/sdcard/../data")
    def test_manifest_hashes_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            item = root / "photo.txt"
            item.write_text("test", encoding="utf-8")
            self.assertEqual(len(sha256_file(item)), 64)
            manifest = create_manifest(root, "/sdcard/DCIM")
            self.assertIn("photo.txt", manifest.read_text(encoding="utf-8"))

if __name__ == "__main__":
    unittest.main()
