"""Run:  .venv\\Scripts\\python -m unittest discover tests      (needs internet: it creates real speech)"""
import json
import os
import random
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

calls = []


class FakeEleven(BaseHTTPRequestHandler):
    def reply(self):
        body = self.rfile.read(int(self.headers.get("content-length") or 0))
        calls.append((self.command, self.path, len(body)))
        ok = self.headers["xi-api-key"] == "good_key_1234567890"
        out = b"ID3fake" if "text-to-speech" in self.path else json.dumps({"voice_id": "v1"} if ok else {"detail": {"message": "Invalid API key"}}).encode()
        self.send_response(200 if ok else 401)
        self.send_header("content-length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    do_GET = do_POST = do_DELETE = reply
    log_message = lambda *a: None


fake = HTTPServer(("127.0.0.1", 0), FakeEleven)
threading.Thread(target=fake.serve_forever, daemon=True).start()
tmp = tempfile.mkdtemp()
os.environ.pop("ELEVENLABS_API_KEY", None)
os.environ.update(ELEVENLABS_API=f"http://127.0.0.1:{fake.server_port}", VOICE_DATA_DIR=tmp)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import httpx
import imageio_ffmpeg
import uvicorn

import local_app
import voices

server = uvicorn.Server(uvicorn.Config(local_app.app, port=0, log_level="error"))
threading.Thread(target=server.run, daemon=True).start()
while not server.started:
    pass
web = httpx.Client(base_url=f"http://127.0.0.1:{server.servers[0].sockets[0].getsockname()[1]}", timeout=170)

SAY = dict(en="Hello, how are you today?", es="Hola, buenos días.", fr="Bonjour, comment allez-vous ?", de="Guten Morgen, wie geht es Ihnen?", it="Buongiorno, come stai?", pt="Bom dia, tudo bem?",
           ru="Доброе утро, как дела?", ja="おはようございます。", zh="早上好，你好吗？", ko="안녕하세요, 반갑습니다.", hi="नमस्ते, आप कैसे हैं?", ar="صباح الخير، كيف حالك؟", th="สวัสดีครับ สบายดีไหม", vi="Xin chào, bạn khỏe không?",
           id="Selamat pagi, apa kabar?", pl="Dzień dobry, jak się masz?", uk="Доброго ранку, як справи?", he="בוקר טוב, מה שלומך?", tr="Günaydın, nasılsın?", fa="سلام، حال شما چطور است؟", ur="السلام علیکم، آپ کیسے ہیں؟",
           no="God morgen, hvordan går det?", sv="God morgon, hur mår du?", da="Godmorgen, hvordan går det?", nl="Goedemorgen, hoe gaat het?", cs="Dobré ráno, jak se máte?", hu="Jó reggelt, hogy vagy?",
           ro="Bună dimineața, ce mai faci?", el="Καλημέρα, τι κάνεις;", ka="გამარჯობა, როგორ ხარ?", lo="ສະບາຍດີ ເຈົ້າສະບາຍດີບໍ", km="សួស្តី អ្នកសុខសប្បាយទេ")


def make(**data):
    return web.post("/generate", data=data)


class Voices(unittest.TestCase):
    def test_characters_sound_different_and_fit(self):
        seen = {}
        gender = {v["name"]: v["gender"] for v in voices.VOICES}
        for c in voices.CHARACTERS:
            for lang in voices.LANGUAGES:
                v = voices.voice_for(c["id"], lang)
                if c["gender"] != "neutral":
                    self.assertEqual(gender[v["voice"]], c["gender"], (c["name"], lang))
                if lang in c["languages"]:
                    self.assertNotIn((lang, *v.values()), seen, c["name"])
                    seen[lang, *v.values()] = c["name"]
                self.assertLessEqual(abs(v["pitch"]), 50)
            for lang in voices.LANGUAGES:
                self.assertNotRegex(voices.voice_for(c["id"], lang)["voice"], "Ana|Yunxia|zh-HK|liaoning|shaanxi")
        self.assertEqual(voices.voice_for(2, "en")["voice"][:5], "en-GB")


class Splitting(unittest.TestCase):
    def test_nothing_is_lost(self):
        for text in ("A sentence here. " * 400, "x" * 5000, "\u4f60\u597d\u5417\u3002" * 900, "word " * 1500, "Line\n" * 900, "short"):
            parts = local_app.split_text(text)
            self.assertEqual("".join(parts), text)
            self.assertLessEqual(max(map(len, parts)), 900)


class Speech(unittest.TestCase):
    def test_first_half_of_the_languages(self):
        self.assertEqual(set(SAY), set(voices.LANGUAGES))
        self.check(list(SAY)[::2])

    def test_second_half_of_the_languages(self):
        self.check(list(SAY)[1::2])

    def check(self, languages):

        def one(lang):
            c = next((c for c in voices.CHARACTERS if lang in c["languages"]), voices.CHARACTERS[0])
            # the number makes the sentence new: common phrases work even when a voice does not
            r = make(text=f"{SAY[lang]} {random.randint(1000, 9999)}", language=lang, character_id=c["id"])
            return lang, r.status_code, r.json()
        with ThreadPoolExecutor(4) as pool:
            for lang, code, d in pool.map(one, languages):
                with self.subTest(lang):
                    self.assertEqual(code, 200, d)
                    self.assertGreater(d["bytes"], 5000)

    def test_preview(self):
        self.assertEqual({next(x for x in c["languages"] if x in voices.LANGUAGES) for c in voices.CHARACTERS} - set(voices.SAMPLES), set())
        r = web.get("/preview/77")
        self.assertEqual((r.status_code, r.headers["content-type"]), (200, "audio/mpeg"), r.text[:200])
        self.assertGreater(len(r.content), 5000)
        self.assertEqual(web.get("/preview/77").content, r.content)
        self.assertEqual(web.get("/preview/999").status_code, 404)

    def test_speed_changes_length(self):
        short = make(text=SAY["en"], character_id=1).json()
        slow = make(text=SAY["en"], character_id=1, rate=-50, pitch=-50, volume=20).json()
        self.assertGreater(slow["bytes"], short["bytes"] * 1.4)

    def test_long_text_and_history(self):
        long = make(text="This sentence is part of a long text. " * 250, character_id=4).json()
        self.assertGreater(long.get("bytes", 0), 2_500_000, long)
        r = web.get("/audio/" + long["file"])
        self.assertEqual((r.status_code, r.headers["content-type"], len(r.content)), (200, "audio/mpeg", long["bytes"]))
        self.assertIn(long["file"], [i["file"] for i in web.get("/history").json()["items"]])
        web.delete("/audio/" + long["file"])
        self.assertEqual(web.get("/audio/" + long["file"]).status_code, 404)


class Safety(unittest.TestCase):
    def test_bad_requests_are_explained(self):
        for data in (dict(text="", character_id=1), dict(text="  ", character_id=1), dict(text="..!", character_id=1), dict(text="hi", character_id=999), dict(text="hi", character_id=1, language="hy"), dict(text="hi", clone="nope"), dict(text="x" * 100_001, character_id=1)):
            r = make(**data)
            self.assertIn(r.status_code, (400, 404))
            self.assertTrue(r.json()["error"])
        self.assertEqual(make(text="hi", character_id=1, rate=999).status_code, 422)

    def test_other_sites_and_paths_are_refused(self):
        self.assertEqual(web.get("/status", headers={"origin": "https://evil.example"}).status_code, 403)
        self.assertEqual(web.get("/status", headers={"host": "evil.example"}).status_code, 403)
        for p in ("/audio/history.json", "/audio/..%2Fmain.py", "/audio/..%5C.env"):
            self.assertEqual(web.get(p).status_code, 404)
        self.assertIn("Voxora", web.get("/").text)

    def test_cloning(self):
        wav = Path(tmp) / "tone.wav"
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-v", "error", "-f", "lavfi", "-i", "sine=d=5", str(wav)], check=True)
        new = lambda consent, body=wav.read_bytes(): web.post("/clones", data={"name": "Me", "consent": consent}, files={"sample": ("..\\..\\x.wav", body)})
        self.assertIn("permission", new("false").json()["error"])
        self.assertIn("API key", new("true").json()["error"])
        self.assertIn("Invalid API key", web.post("/key", data={"key": "wrong_key_1234567890"}).json()["error"])
        self.assertEqual(web.post("/key", data={"key": "good_key_1234567890"}).status_code, 200)
        self.assertIn("no usable sound", new("true", b"not audio").json()["error"])
        self.assertEqual(new("true").json(), {"id": "v1", "name": "Me"})
        self.assertEqual(make(text="hello", clone="v1").json()["name"], "Me")
        self.assertEqual(web.delete("/clones/v1").status_code, 200)
        self.assertEqual(web.get("/clones").json()["items"], [])
        self.assertEqual([c[:2] for c in calls][-1], ("DELETE", "/voices/v1"))


if __name__ == "__main__":
    unittest.main()
