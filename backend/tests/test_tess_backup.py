import importlib.util
from pathlib import Path
import sqlite3
import zipfile

import pytest

spec = importlib.util.spec_from_file_location(
    'tess_backup', Path(__file__).parents[1] / 'scripts' / 'tess_backup.py'
)
backup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(backup)


def test_backup_copies_sqlite_and_media_without_clobbering(tmp_path):
    root = tmp_path / 'root'
    (root / 'data').mkdir(parents=True)
    (root / 'app/media').mkdir(parents=True)
    with sqlite3.connect(root / 'data/records.sqlite3') as db:
        db.execute('CREATE TABLE records (id INTEGER)')
        db.execute('INSERT INTO records VALUES (7)')
    (root / 'app/media/photo.jpg').write_bytes(b'photo')
    target = tmp_path / 'backup.zip'
    backup.backup(root, target)
    backup.verify(target)
    with zipfile.ZipFile(target) as archive:
        restored = tmp_path / 'restored.sqlite3'
        restored.write_bytes(archive.read('data/records.sqlite3'))
        assert archive.read('app/media/photo.jpg') == b'photo'
    with sqlite3.connect(restored) as db:
        assert db.execute('SELECT id FROM records').fetchall() == [(7,)]
    with pytest.raises(FileExistsError):
        backup.backup(root, target)
