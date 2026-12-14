import json, os, sys, tempfile, threading, unittest, urllib.request
from http.server import HTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.flow import SalesFlow
from src.store import Store
from src.webhook_server import Handler
from tests.fake_kipps import FakeKipps


class WebhookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.path.join(tempfile.gettempdir(), "kipps-webhook-test.json")
        if os.path.exists(path):
            os.unlink(path)
        cls.flow = SalesFlow(FakeKipps(), Store(path), campaign_uuid="test-campaign")
        Handler.flow = cls.flow
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def _post(self, payload):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/inbound",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode())

    def test_single_contact_starts_the_flow(self):
        out = self._post({"phone_number": "+919000000201", "name": "Kiran", "message": "catalog chahiye", "language": "hi"})
        self.assertEqual(out["handled"], 1)
        self.assertIn("Namaste", out["results"][0]["reply"])

    def test_contacts_wrapper_is_accepted(self):
        out = self._post({"contacts": [{"phone_number": "+919000000202", "name": "Dev", "message": "hi"}]})
        self.assertEqual(out["handled"], 1)

    def test_missing_phone_is_reported_not_crashed(self):
        out = self._post({"contacts": [{"name": "NoPhone"}]})
        self.assertEqual(out["handled"], 1)
        self.assertIn("error", out["results"][0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
