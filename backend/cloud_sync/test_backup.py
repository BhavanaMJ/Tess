import hashlib
import unittest
import tempfile
from pathlib import Path
import base64
import json
from uuid import uuid4
import httpx
from cryptography.exceptions import InvalidTag
from backup import export_cloud, encode_export, decode_export, recover_offline

class BackupTests(unittest.TestCase):
    def test_records_and_photo_roundtrip(self):
        uid = str(uuid4())
        photo=b"sample-photo"
        def handler(req):
            import json
            path=req.url.path
            body=json.loads(req.content) if req.content else {}
            if path=="/auth/v1/user":
                return httpx.Response(200,json={"id":uid})
            if path.endswith("tess_sync_pull_v1"):
                if body["p_module"]=="piggy" and body["p_after"]==0:
                    return httpx.Response(200,json={"records":[{"revision":1,"payload":{"amount":"5.00"}}],"next_cursor":1})
                return httpx.Response(200,json={"records":[],"next_cursor":body["p_after"]})
            if "/object/list/" in path:
                if body["prefix"].endswith("/orna") and body["offset"]==0:
                    return httpx.Response(200,json=[{"name":"sample.png","id":"item"}])
                return httpx.Response(200,json=[])
            if "/object/authenticated/" in path:
                return httpx.Response(200,content=photo)
            return httpx.Response(404)
        with httpx.Client(base_url="https://example.supabase.co",transport=httpx.MockTransport(handler)) as client:
            data=export_cloud(client)
        self.assertEqual(len(data["records"]["piggy"]),1)
        self.assertEqual(data["media"][0]["sha256"],hashlib.sha256(photo).hexdigest())
        archive=encode_export(data,"a long test passphrase")
        self.assertNotIn(b"5.00",archive)
        self.assertEqual(decode_export(archive,"a long test passphrase"),data)
        with self.assertRaises(InvalidTag):
            decode_export(archive,"incorrect password")
        with self.assertRaises(InvalidTag):
            decode_export(archive[:-1]+bytes([archive[-1]^1]),"a long test passphrase")

    def test_offline_recovery_and_no_overwrite(self):
        uid = str(uuid4())
        b = b"test media"
        data = {"format":"tess-cloud-sync-v1","owner_id":uid,"created_at":"2026-12-31",
                "records":{"piggy":[{"revision":1}],"attire":[],"orna":[]},
                "media":[{"path":uid+"/orna/photo.png","base64":base64.b64encode(b).decode(),
                          "sha256":hashlib.sha256(b).hexdigest()}]}
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp)/"recovery"
            recover_offline(data, dest)
            self.assertEqual((dest/"orna/media/photo.png").read_bytes(), b)
            self.assertEqual(json.loads((dest/"piggy/records.json").read_text()), [{"revision":1}])
            with self.assertRaises(FileExistsError):
                recover_offline(data, dest)
            data["media"][0]["path"] = uid+"/orna/.."
            with self.assertRaises(ValueError):
                recover_offline(data, Path(temp)/"unsafe")
            self.assertFalse((Path(temp)/"unsafe").exists())

    def test_cloud_failure_stops_export(self):
        with httpx.Client(base_url="https://example.supabase.co",transport=httpx.MockTransport(lambda _:httpx.Response(503))) as client:
            with self.assertRaises(RuntimeError):
                export_cloud(client)

if __name__=="__main__":
    unittest.main()
