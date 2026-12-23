"""The web version, started the way Vercel starts it: any attempt to write a file fails."""
import os
import sys
import threading
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import httpx
import uvicorn

written = []


def read_only(event, args):
    if event in ("os.mkdir", "os.remove", "os.rename") or event == "open" and isinstance(args[1], str) and set(args[1]) & set("wax+"):
        written.append((event, str(args[0])))
        raise OSError(30, "Read-only file system")


sys.addaudithook(read_only)
import main

server = uvicorn.Server(uvicorn.Config(main.app, port=0, log_level="error"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    pass
web = httpx.Client(base_url=f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}", timeout=90)


class Web(unittest.TestCase):
    def test_speaks_without_storing_anything(self):
        r = web.post("/speak", data={"text": "Hello from the web version.", "character_id": 1})
        self.assertEqual((r.status_code, r.headers["content-type"]), (200, "audio/mpeg"), r.text[:200])
        self.assertGreater(len(r.content), 5000)
        again = web.post("/speak", data={"text": "The next part.", "character_id": 1, "voice": r.headers["x-voice"]})
        self.assertEqual(again.headers["x-voice"], r.headers["x-voice"])
        self.assertIn("s-maxage", web.get("/preview/77").headers["cache-control"])
        self.assertEqual(written, [])

    def test_private_things_are_not_there(self):
        self.assertTrue(web.get("/status").json()["web"])
        for path in ("/history", "/clones", "/audio/x.mp3", "/.env", "/main.py", "/docs", "/openapi.json"):
            self.assertEqual(web.get(path).status_code, 404, path)
        self.assertEqual(web.post("/key", data={"key": "x" * 20}).status_code, 404)

    def test_bad_requests_and_limits(self):
        for data in ({"text": ""}, {"text": "x" * 1001}, {"text": "hi", "language": "hy"}, {"text": "hi", "voice": "de-DE-JanNeural"}):
            self.assertEqual(web.post("/speak", data={"character_id": 1, **data}).status_code, 400, data)
        self.assertEqual(web.post("/speak", data={"text": "hi", "character_id": 1}, headers={"origin": "https://other.example"}).status_code, 403)
        main.recent["9.9.9.9"].extend([main.time.monotonic()] * main.PER_MINUTE)
        self.assertEqual(web.post("/speak", data={"text": "hi", "character_id": 1}, headers={"x-forwarded-for": "9.9.9.9"}).status_code, 429)


if __name__ == "__main__":
    unittest.main()
