"""Gives every character a real Microsoft neural voice, and its own pitch and speed when voices have to be shared."""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHILDREN = {"en-US-AnaNeural", "zh-CN-YunxiaNeural"}  # every character is an adult
# Chinese is Mandarin here: the Hong Kong voices would read it in Cantonese, and two others speak regional dialects.
NOT_MANDARIN = ("zh-HK", "zh-CN-liaoning", "zh-CN-shaanxi")
VOICES = [v for v in json.loads((ROOT / "voices.json").read_text("utf-8")) if v["name"] not in CHILDREN and not v["locale"].startswith(NOT_MANDARIN)]
_data = json.loads((ROOT / "characters.json").read_text("utf-8"))
CHARACTERS = _data["characters"]
BY_ID = {c["id"]: c for c in CHARACTERS}

PREFIX = {"no": "nb"}  # Microsoft lists Norwegian as Bokmal
VOICE_NAMES = {v["name"] for v in VOICES}


def pool(language, locales=(), gender=None):
    prefix = PREFIX.get(language, language) + "-"
    found = [v for v in VOICES if v["locale"].startswith(prefix)]
    for test in (lambda v: v["locale"] in locales, lambda v: v["gender"] == gender):
        found = [v for v in found if test(v)] or found
    return [v["name"] for v in found]


# Languages without any voice (Armenian) are left out instead of failing later.
LANGUAGES = {code: name for code, name in _data["languages"].items() if pool(code)}

ACCENT = {
    "american": ["en-US"], "british": ["en-GB"], "australian": ["en-AU"], "canadian": ["en-CA"], "indian": ["en-IN"], "indian_english": ["en-IN"],
    "south_african": ["en-ZA"], "irish": ["en-IE"], "scottish": ["en-GB"], "urdu": ["en-IN", "ur-PK"], "spanish": ["es-ES"], "castilian": ["es-ES"],
    "latin_american": ["es-MX", "es-CO", "es-AR"], "portuguese": ["pt-BR"], "portuguese_br": ["pt-BR"], "portuguese_pt": ["pt-PT"],
    "french": ["fr-FR"], "french_elder": ["fr-FR"], "german": ["de-DE"], "german_formal": ["de-DE"], "mandarin": ["zh-CN"], "mandarin_formal": ["zh-CN"],
    "arabic": ["ar-SA"], "egyptian": ["ar-EG"], "gulf_arabic": ["ar-AE", "ar-KW", "ar-QA"],
}
OLD, YOUNG = {"senior", "seniors", "elder"}, {"young", "young adult"}
STEPS = [0, 10, -10, 20, -20, 30, -30, 40, -40, 5, -5, 15, -15, 25, -25, 35, -35]  # Hz


SAMPLES = {  # spoken when you listen to a voice before choosing it
    "en": "Hello! This is how my voice sounds.", "es": "¡Hola! Así suena mi voz.", "fr": "Bonjour ! Voici à quoi ressemble ma voix.", "de": "Hallo! So klingt meine Stimme.",
    "it": "Ciao! Ecco come suona la mia voce.", "pt": "Olá! É assim que a minha voz soa.", "ru": "Здравствуйте! Вот так звучит мой голос.", "ja": "こんにちは。これが私の声です。",
    "zh": "你好！这就是我的声音。", "ko": "안녕하세요! 제 목소리는 이렇습니다.", "hi": "नमस्ते! मेरी आवाज़ ऐसी है।", "ar": "مرحبا! هكذا يبدو صوتي.", "th": "สวัสดี นี่คือเสียงของฉัน",
    "id": "Halo! Beginilah suara saya.", "pl": "Cześć! Tak brzmi mój głos.", "uk": "Вітаю! Ось так звучить мій голос.", "he": "שלום! כך נשמע הקול שלי.", "tr": "Merhaba! Sesim böyle.",
    "fa": "سلام! صدای من این‌طور است.", "ur": "السلام علیکم! میری آواز ایسی ہے۔", "no": "Hei! Slik høres stemmen min ut.", "sv": "Hej! Så här låter min röst.", "cs": "Dobrý den! Takhle zní můj hlas.",
    "hu": "Üdvözlöm! Így szól a hangom.", "el": "Γεια σας! Έτσι ακούγεται η φωνή μου.", "ka": "გამარჯობა! ასე ჟღერს ჩემი ხმა.", "lo": "ສະບາຍດີ ນີ້ແມ່ນສຽງຂອງຂ້ອຍ", "km": "សួស្តី នេះជាសំឡេងរបស់ខ្ញុំ",
    "da": "Hej! Sådan lyder min stemme.", "nl": "Hallo! Zo klinkt mijn stem.", "ro": "Bună! Așa sună vocea mea.", "vi": "Xin chào! Giọng của tôi nghe như thế này.",
}


def _assign():
    chosen, used, taken = {}, Counter(), set()
    own = [(c, x) for c in CHARACTERS for x in c["languages"] if x in LANGUAGES]
    other = [(c, x) for c in CHARACTERS for x in LANGUAGES if x not in c["languages"]]
    for c, language in own + other:  # native speakers choose first, so they stay the most distinct
        options = pool(language, ACCENT.get(c["accent"], []), c["gender"])
        voice = min(options, key=lambda v: (used[language, v], "Multilingual" in v))
        used[language, voice] += 1
        base = -8 if c["age"] in OLD else 4 if c["age"] in YOUNG else 0
        rate = -12 if c["age"] in OLD else 4 if c["age"] in YOUNG else 0
        pitch = next((base + s for s in STEPS if (language, voice, base + s, rate) not in taken), base)
        taken.add((language, voice, pitch, rate))
        chosen[c["id"], language] = {"voice": voice, "pitch": pitch, "rate": rate}
    return chosen


CHARACTERS.sort(key=lambda c: c["id"])
ASSIGNED = _assign()


def backup_voices(voice, language):
    """Other voices for the same language, same gender first, for when Microsoft's service refuses one."""
    gender = next(v["gender"] for v in VOICES if v["name"] == voice)
    rest = [v for v in VOICES if v["name"] in pool(language) and v["name"] != voice]
    same_locale = voice.rsplit("-", 1)[0]
    rest.sort(key=lambda v: (v["gender"] != gender, v["locale"] != same_locale))
    return [v["name"] for v in rest[:2]]


def voice_for(character_id, language):
    return ASSIGNED[character_id, language]
