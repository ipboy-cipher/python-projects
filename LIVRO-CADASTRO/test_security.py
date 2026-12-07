"""Testes automatizados de segurança do Livro de Cadastro.
Executar: python -m unittest -v test_security.py
"""
import json
import os
import tempfile
import unittest
import zipfile

from cadastro import _password_record, _verify_password, _recovery_digest, _verify_recovery_code, _sha256_bytes, _validate_backup_archive

class AuthenticationTests(unittest.TestCase):
    def test_password_hash_accepts_correct_password(self):
        self.assertTrue(_verify_password("Senha-Forte-123", _password_record("Senha-Forte-123")))

    def test_password_hash_rejects_wrong_password(self):
        self.assertFalse(_verify_password("errada", _password_record("Senha-Forte-123")))

    def test_legacy_plain_password_can_be_verified_for_migration(self):
        self.assertTrue(_verify_password("Admin123", "Admin123"))
        self.assertFalse(_verify_password("errada", "Admin123"))

    def test_recovery_code_is_case_insensitive_and_rotatable(self):
        old_hash = _recovery_digest("A1B2C3D4")
        self.assertTrue(_verify_recovery_code("a1b2c3d4", old_hash))
        self.assertFalse(_verify_recovery_code("FFFFFFFF", old_hash))
        new_hash = _recovery_digest("9A8B7C6D")
        self.assertFalse(_verify_recovery_code("A1B2C3D4", new_hash))
        self.assertTrue(_verify_recovery_code("9A8B7C6D", new_hash))

class BackupIntegrityTests(unittest.TestCase):
    def _make_backup(self, path, data, history, checksum_data=None):
        manifest = {"format":"livro-cadastro-backup-v1","sha256":{"dados.json":_sha256_bytes(data if checksum_data is None else checksum_data),"historico.json":_sha256_bytes(history)}}
        with zipfile.ZipFile(path,"w",compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("dados.json",data)
            archive.writestr("historico.json",history)
            archive.writestr("manifest.json",json.dumps(manifest).encode("utf-8"))

    def test_valid_backup_passes_checksum_validation(self):
        data=json.dumps({"pessoas":[{"nome":"Teste","processo":"123"}]}).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            path=os.path.join(directory,"valid.zip"); self._make_backup(path,data,b"[]")
            records, history, verified = _validate_backup_archive(path)
            self.assertEqual(len(records["pessoas"]),1); self.assertEqual(history,[]); self.assertTrue(verified)

    def test_backup_with_mismatched_checksum_is_rejected(self):
        expected=json.dumps({"pessoas":[]}).encode("utf-8")
        altered=json.dumps({"pessoas":[{"nome":"alterado","processo":"999"}]}).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            path=os.path.join(directory,"tampered.zip"); self._make_backup(path,altered,b"[]",checksum_data=expected)
            with self.assertRaisesRegex(ValueError,"checksum"): _validate_backup_archive(path)

    def test_backup_with_invalid_json_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=os.path.join(directory,"invalid.zip")
            with zipfile.ZipFile(path,"w") as archive:
                archive.writestr("dados.json",b"not-json"); archive.writestr("historico.json",b"[]")
            with self.assertRaises(Exception): _validate_backup_archive(path)

if __name__ == "__main__": unittest.main(verbosity=2)
