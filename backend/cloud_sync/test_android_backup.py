import sqlite3
from pathlib import Path
import tempfile
import unittest
from cryptography.exceptions import InvalidTag
from android_backup import APPS, consolidate, seal, unseal

class AndroidBackupTests(unittest.TestCase):
    def test_wal_consolidation_and_encrypted_recovery(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/"test.db"
            conn = sqlite3.connect(path)
            conn.execute("pragma journal_mode=wal")
            conn.execute("pragma wal_autocheckpoint=0")
            conn.execute("create table test (name text)")
            conn.execute("insert into test values ('private test')")
            conn.commit()
            clean = consolidate({"":path.read_bytes(), "-wal":Path(str(path)+"-wal").read_bytes()})
            conn.close()
            recovered = Path(temp)/"recovered.db"
            recovered.write_bytes(clean)
            with sqlite3.connect(recovered) as db:
                self.assertEqual(db.execute("select name from test").fetchall(), [("private test",)])
            records = {name:clean for name in APPS}
            archive = seal(records, "dummy backup passphrase")
            self.assertNotIn(b"private test", archive)
            self.assertEqual(unseal(archive, "dummy backup passphrase"), records)
            with self.assertRaises(InvalidTag):
                unseal(archive, "wrong password")
    def test_corrupt_or_partial_backups_rejected(self):
        with self.assertRaises(sqlite3.DatabaseError):
            consolidate({"":b"not a database"})
        with self.assertRaises(ValueError):
            seal({"piggy":b"partial"}, "dummy backup passphrase")
