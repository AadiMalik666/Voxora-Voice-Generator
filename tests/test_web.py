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

    def test_every_page_and_link_works(self):
        import re

        seen, todo = set(), ["/", "/robots.txt", "/sitemap.xml", "/og.png"]
        anchors = []
        while todo:
            path = todo.pop()
            if path in seen:
                continue
            seen.add(path)
            r = web.get(path)
            self.assertEqual(r.status_code, 200, path)
            if "text/html" in r.headers["content-type"] and path != "/studio":
                self.assertNotIn("{{", r.text, path)
                self.assertEqual(r.text.count("<h1"), 1, path)
                for link in re.findall(r'(?:href|src)="(/[^"]*)"', r.text):
                    page, _, anchor = link.partition("#")
                    todo.append(page.split("?")[0])
                    if anchor:
                        anchors.append((page, anchor))
        for page, anchor in anchors:
            self.assertIn(f'id="{anchor}"', web.get(page).text)
        self.assertLessEqual({"/", "/studio", "/voices", "/guide", "/about", "/privacy"}, seen)
        missing = web.get("/nope", headers={"accept": "text/html"})
        self.assertEqual((missing.status_code, "Nothing to hear" in missing.text), (404, True))
        self.assertEqual(web.get("/nope").json(), {"error": "Not Found"})

    def test_every_language_has_a_hello(self):
        self.assertEqual(set(main.LANGUAGES) - set(main.SAMPLES), set())
        for language in ("nl", "vi"):  # no character is native in these
            self.assertGreater(len(web.get("/hello/" + language).content), 5000)

    def test_private_things_are_not_there(self):
        self.assertTrue(web.get("/status").json()["web"])
        for path in ("/history", "/clones", "/audio/x.mp3", "/.env", "/site/home.html", "/layout.html", "/main.py", "/docs", "/openapi.json"):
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
