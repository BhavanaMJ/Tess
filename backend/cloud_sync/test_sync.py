import os
import unittest
from unittest.mock import AsyncMock,patch
from fastapi.testclient import TestClient
from app import app

class TestSync(unittest.TestCase):
    def setUp(self):
        self.client=TestClient(app)
        self.env=patch.dict(os.environ,{
            "SUPABASE_URL":"https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY":"sb_publishable_test"
        })
        self.env.start()
        self.addCleanup(self.env.stop)
        self.headers={"Authorization":"Bearer test.token.signature"}
        self.change={"collection":"transactions","record_id":"abc",
            "operation_id":"1a9d9e42-874a-47c6-96c0-590f350a97e3",
            "expected_revision":0,"payload":{"amount":"12.00"}}

    def test_health(self):
        self.assertEqual(self.client.get("/health").json()["scope"],"sync-only")

    def test_unauthenticated(self):
        self.assertEqual(self.client.post("/api/v1/sync/piggy/push",json=self.change).status_code,401)
        self.assertEqual(self.client.get("/api/v1/sync/piggy/pull").status_code,401)

    def test_push(self):
        mock=AsyncMock(return_value={"status":"accepted","record":{"revision":1}})
        with patch("app.rpc",mock):
            r=self.client.post("/api/v1/sync/piggy/push",json=self.change,headers=self.headers)
            self.assertEqual(r.status_code,200)
            args=mock.await_args.args
            self.assertEqual(args[1],"tess_sync_push_v1")
            self.assertEqual(args[2]["p_module"],"piggy")
            self.assertEqual(args[2]["p_payload"],{"amount":"12.00"})

    def test_conflict(self):
        with patch("app.rpc",AsyncMock(return_value={"status":"conflict","record":{"revision":2}})):
            self.assertEqual(self.client.post("/api/v1/sync/piggy/push",json=self.change,headers=self.headers).status_code,409)

    def test_pull(self):
        mock=AsyncMock(return_value={"records":[],"next_cursor":3})
        with patch("app.rpc",mock):
            self.assertEqual(self.client.get("/api/v1/sync/orna/pull?after=3",headers=self.headers).json()["next_cursor"],3)
            self.assertEqual(mock.await_args.args[2],{"p_module":"orna","p_after":3,"p_limit":100})

    def test_limits(self):
        for patch_data in [{"expected_revision":-1},{"deleted":True},{"payload":{"big":"a"*100000}}]:
            data=dict(self.change,**patch_data)
            r=self.client.post("/api/v1/sync/piggy/push",json=data,headers=self.headers)
            self.assertIn(r.status_code,(413,422))

    def test_service_role_rejected(self):
        with patch.dict(os.environ,{"SUPABASE_PUBLISHABLE_KEY":"sb_secret_test"}):
            self.assertEqual(self.client.get("/health").status_code,503)

if __name__=="__main__":
    unittest.main()
