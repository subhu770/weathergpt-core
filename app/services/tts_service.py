"""
WeatherGPT - Two-Tier Text-to-Speech (TTS) Service
Ministry of Earth Sciences (MoES / SIH26068)

Pipeline:
1. Primary Odia Neural TTS (Bhashini / AI4Bharat IndicTTS API):
   - When lang == "odia" ("or") and Bhashini credentials are configured, calls
     Bhashini ULCA (`ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4`, sourceLanguage="or",
     gender="female") with a strict 4-second timeout.
2. Guaranteed Zero-Key Fallback for Odia (Odia-to-Devanagari Phonetic Mapping + gTTS lang="hi"):
   - Transliterates Odia Unicode (\u0B00-\u0B7F) into Devanagari (\u0900-\u097F)
     so gTTS(lang="hi", slow=False) speaks natural Indian-accented Odia with zero API keys
     and zero WebSocket 1007 / Unsupported language 'or' errors.
3. Hindi (lang="hi") & Indian English (lang="en", tld="co.in") via gTTS.
"""

import io
import os
import re
import base64
import hashlib
import tempfile
import asyncio
import logging
from typing import Dict, Optional

import httpx
from gtts import gTTS

from app.config import settings

logger = logging.getLogger("WeatherGPT.TTSService")

# Emoji & special symbol pattern to strip before TTS synthesis
_TTS_STRIP_PATTERN = re.compile(
    r"[•|━─═⚠️🌾⚓📍🌡️💨🌧️☁️🚨📌🚦💧🟢🟡🟠🔴📞💬🔔🚀✅❌]+|"
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF]+",
    flags=re.UNICODE,
)

# Ordered pre-transliteration Odia phonetic word & cluster overrides (longest phrases first)
_ODIA_PHONETIC_WORD_OVERRIDES = [
    ("ଶୁଖିଲା ପାଗ", "सुखिला पाग"),
    ("ସତର୍କ ସୂଚନା", "सतर्क सूचना"),
    ("ମତ୍ସ୍ୟଜୀବୀଙ୍କ", "मत्स्यजीबींक"),
    ("କେନ୍ଦ୍ରାପଡ଼ା", "केन्द्रापड़ा"),
    ("କରାଯାଇଛି", "कराजाइछि"),
    ("ପାଣିପାଗ", "पाणिपाग"),
    ("ଖୋର୍ଦ୍ଧା", "खोर्द्धा"),
    ("ଓଡ଼ିଶା", "ओड़िशा"),
    ("କୌଣସି", "कउणसि"),
    ("କାର୍ଯ୍ୟ", "कार्ज्य"),
    ("ରହିଛି", "रहिछि"),
    ("ହୋଇଛି", "होइछि"),
    ("ଗଞ୍ଜାମ", "गंजाम"),
    ("ବର୍ଷା", "बर्षा"),
    ("ପାଇଁ", "पाइँ"),
    ("ପୁରୀ", "पुरी"),
    ("କଟକ", "कटक"),
]

# Explicit overrides for Odia characters that do not map 1:1 via -0x0200 offset
_ODIA_TO_DEVANAGARI_OVERRIDES: Dict[str, str] = {
    "\u0B05": "\u0905",  # ଅ -> अ
    "\u0B0F": "\u090F",  # ଏ -> ए
    "\u0B10": "\u0910",  # ଐ -> ऐ
    "\u0B13": "\u0913",  # ଓ -> ओ
    "\u0B14": "\u0914",  # ଔ -> औ
    "\u0B33": "\u0933",  # ଳ -> ळ
    "\u0B47": "\u0947",  # େ -> े
    "\u0B48": "\u0948",  # ୈ -> ै
    "\u0B4B": "\u094B",  # ୋ -> ो
    "\u0B4C": "\u094C",  # ୌ -> ौ
    "\u0B56": "",        # Odia AI length mark
    "\u0B57": "",        # Odia AU length mark
    "\u0B5C": "\u095C",  # ଡ଼ -> ड़
    "\u0B5D": "\u095D",  # ଢ଼ -> ढ़
    "\u0B5F": "\u092F",  # ୟ -> य
    "\u0B71": "\u0935",  # ୱ -> व
    "\u0B70": "",        # Odia Isshar
}


def odia_to_devanagari(text: str) -> str:
    """
    Transliterate Odia Unicode (\u0B00-\u0B7F) into Devanagari (\u0900-\u097F)
    using pre-transliteration phonetic word overrides followed by character-level
    Unicode offset mapping and clean sentence punctuation for gTTS.
    """
    working = text or ""
    for odia_word, dev_word in _ODIA_PHONETIC_WORD_OVERRIDES:
        working = working.replace(odia_word, dev_word)

    # Collapse decomposed Odia RRA (ଡ଼) and RHA (ଢ଼) into precomposed codepoints before char mapping
    working = working.replace("\u0B21\u0B3C", "\u0B5C").replace("\u0B22\u0B3C", "\u0B5D")

    out = []
    for ch in working:
        if ch in _ODIA_TO_DEVANAGARI_OVERRIDES:
            out.append(_ODIA_TO_DEVANAGARI_OVERRIDES[ch])
        elif "\u0B00" <= ch <= "\u0B7F":
            mapped_ord = ord(ch) - 0x0200
            if 0x0900 <= mapped_ord <= 0x097F:
                out.append(chr(mapped_ord))
            else:
                out.append(ch)
        else:
            out.append(ch)

    result = "".join(out)
    # Replace Devanagari/Odia danda with clean period + space for natural gTTS pauses
    result = result.replace("।", ". ")
    result = re.sub(r"\s+", " ", result).strip()
    return result


class NeuralTTSService:
    """Two-tier HTTP-based TTS synthesizer (Bhashini Odia + gTTS) for WeatherGPT."""

    def __init__(self):
        base_tmp = "/tmp" if os.path.exists("/tmp") and os.access("/tmp", os.W_OK) else tempfile.gettempdir()
        self.cache_dir = os.path.join(base_tmp, "weathergpt_tts")
        self._memory_cache: Dict[str, bytes] = {}

    @staticmethod
    def normalize_lang(lang: Optional[str]) -> str:
        """Normalize language string to canonical code ('or', 'hi', or 'en')."""
        raw = (lang or "en").strip().lower()
        if raw in ("or", "or-in", "odia", "oriya"):
            return "or"
        if raw in ("hi", "hi-in", "hindi"):
            return "hi"
        return "en"

    @classmethod
    def get_voice_for_language(cls, lang: Optional[str]) -> str:
        """Return descriptive TTS voice profile label for the given language."""
        norm = cls.normalize_lang(lang)
        if norm == "or":
            return "Bhashini/IndicTTS + Phonetic gTTS (or)"
        if norm == "hi":
            return "gTTS (hi - Hindi)"
        return "gTTS (en-IN - Indian English)"

    @staticmethod
    def clean_text_for_tts(text: str) -> str:
        """Strip emojis, box-drawing characters, and markdown symbols for natural speech."""
        cleaned = _TTS_STRIP_PATTERN.sub(" ", text or "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    async def _try_bhashini_odia_tts(self, clean_text: str) -> Optional[bytes]:
        """
        Attempt primary Odia Neural TTS via Bhashini / AI4Bharat IndicTTS API
        with a strict 4-second timeout so Vercel serverless functions never hang.
        """
        api_key = getattr(settings, "bhashini_api_key", "") or os.getenv("BHASHINI_API_KEY", "")
        user_id = getattr(settings, "bhashini_user_id", "") or os.getenv("BHASHINI_USER_ID", "")
        if not api_key or not user_id:
            return None

        payload = {
            "pipelineTasks": [
                {
                    "taskType": "tts",
                    "config": {
                        "language": {"sourceLanguage": "or"},
                        "serviceId": "ai4bharat/indic-tts-coqui-indo_aryan-gpu--t4",
                        "gender": "female",
                        "samplingRate": 22050,
                    },
                }
            ],
            "inputData": {
                "input": [{"source": clean_text}]
            },
        }
        headers = {
            "Authorization": api_key,
            "userID": user_id,
            "Content-Type": "application/json",
        }
        url = getattr(
            settings,
            "bhashini_inference_url",
            "https://dhruva-api.bhashini.gov.in/services/inference/pipeline",
        )

        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                res = await client.post(url, json=payload, headers=headers)
                res.raise_for_status()
                data = res.json()
                audio_b64 = (
                    data.get("pipelineResponse", [{}])[0]
                    .get("audio", [{}])[0]
                    .get("audioContent")
                )
                if audio_b64:
                    return base64.b64decode(audio_b64)
        except Exception as exc:
            logger.warning(f"Bhashini Odia TTS unavailable ({exc}); activating Devanagari-phonetic gTTS fallback.")
        return None

    def _synthesize_gtts_sync(self, clean_text: str, lang_code: str) -> bytes:
        """Synchronous gTTS synthesis into an in-memory BytesIO buffer."""
        buf = io.BytesIO()
        if lang_code == "or":
            devanagari_text = odia_to_devanagari(clean_text)
            tts = gTTS(text=devanagari_text, lang="hi", slow=False)
        elif lang_code == "hi":
            tts = gTTS(text=clean_text, lang="hi", slow=False)
        else:
            tts = gTTS(text=clean_text, lang="en", tld="co.in", slow=False)

        tts.write_to_fp(buf)
        audio_bytes = buf.getvalue()
        if not audio_bytes:
            raise RuntimeError(f"gTTS produced empty audio output for lang={lang_code}")
        return audio_bytes

    async def synthesize_to_bytes(
        self,
        text: str,
        district: str = "Khordha",
        lang: str = "en",
        alert_level: str = "GREEN",
        force_refresh: bool = False,
    ) -> bytes:
        """
        Generate or retrieve cached audio bytes in memory for the given advisory text.
        """
        clean_text = self.clean_text_for_tts(text)
        if not clean_text:
            raise ValueError("TTS text cannot be empty after sanitization.")

        lang_code = self.normalize_lang(lang)
        digest_input = f"{lang_code}|{alert_level}|{clean_text}".encode("utf-8")
        cache_key = f"{district.lower()}_{lang_code}_{hashlib.sha256(digest_input).hexdigest()[:16]}"

        if not force_refresh and cache_key in self._memory_cache:
            logger.debug(f"TTS memory cache hit: {cache_key}")
            return self._memory_cache[cache_key]

        audio_bytes: Optional[bytes] = None
        if lang_code == "or":
            audio_bytes = await self._try_bhashini_odia_tts(clean_text)

        if not audio_bytes:
            logger.info(f"Synthesizing gTTS ({lang_code}) for district={district}")
            audio_bytes = await asyncio.to_thread(self._synthesize_gtts_sync, clean_text, lang_code)

        if len(self._memory_cache) >= 64:
            self._memory_cache.clear()
        self._memory_cache[cache_key] = audio_bytes
        return audio_bytes

    async def synthesize_to_mp3(
        self,
        text: str,
        district: str = "Khordha",
        lang: str = "en",
        alert_level: str = "GREEN",
        force_refresh: bool = False,
    ) -> str:
        """
        Generate MP3 bytes and write to /tmp/weathergpt_tts for file-based callers.
        """
        audio_bytes = await self.synthesize_to_bytes(
            text=text,
            district=district,
            lang=lang,
            alert_level=alert_level,
            force_refresh=force_refresh,
        )
        lang_code = self.normalize_lang(lang)
        digest = hashlib.sha256(audio_bytes).hexdigest()[:16]
        safe_dist = "".join(c if c.isalnum() else "_" for c in district.lower()).strip("_") or "district"
        os.makedirs(self.cache_dir, exist_ok=True)
        mp3_path = os.path.join(self.cache_dir, f"{safe_dist}_{lang_code}_{digest}.mp3")
        with open(mp3_path, "wb") as f:
            f.write(audio_bytes)
        return mp3_path


# Global singleton instance
tts_service = NeuralTTSService()
