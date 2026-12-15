import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.fernet import Fernet

import security_utils


class SecurityUtilsTests(unittest.TestCase):
    def test_encrypt_decrypt_round_trip(self):
        key = Fernet.generate_key().decode('ascii')
        payload = b'ChapAlma isolated regression fixture'
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'source.bin'
            encrypted = Path(tmp) / 'source.bin.enc'
            restored = Path(tmp) / 'restored.bin'
            source.write_bytes(payload)
            with patch.dict(os.environ, {'BACKUP_ENCRYPTION_KEY': key}):
                security_utils.encrypt_file(source, encrypted)
                self.assertNotEqual(encrypted.read_bytes(), payload)
                security_utils.decrypt_file(encrypted, restored)
            self.assertEqual(restored.read_bytes(), payload)

    def test_missing_key_fails_closed(self):
        with patch.dict(os.environ, {'BACKUP_ENCRYPTION_KEY': ''}):
            with self.assertRaises(RuntimeError):
                security_utils._cipher()


if __name__ == '__main__':
    unittest.main()
