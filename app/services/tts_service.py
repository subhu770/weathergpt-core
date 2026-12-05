"""
WeatherGPT - Text-to-Speech (TTS) Service (gTTS In-Memory Engine)
Ministry of Earth Sciences (MoES / SIH26068)

Synthesizes MP3 audio streams in-memory using gTTS (HTTP-based, Vercel-safe):
- Odia (or / odia): gTTS(lang="or", lang_check=False)
- Hindi (hi / hindi): gTTS(lang="hi", slow=False)
- English (en / english): gTTS(lang="en", tld="co.in", slow=False)

Caches generated MP3 bytes in memory keyed by district + language + content hash
so repeated playback avoids external TTS roundtrips and works on read-only filesystems.
"""

import io
import os
import re
import hashlib
import tempfile
import asyncio
import logging
from typing import Dict, Optional

from gtts import gTTS

logger = logging.getLogger("WeatherGPT.TTSService")

# Emoji & special symbol pattern to strip before TTS synthesis
_TTS_STRIP_PATTERN = re.compile(
    r"[•|━─═⚠️🌾⚓📍🌡️💨🌧️☁️🚨📌🚦💧🟢🟡🟠🔴📞💬🔔🚀✅❌]+|"
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF]+",
    flags=re.UNICODE,
)


class NeuralTTSService:
    """In-memory HTTP-based TTS synthesizer (gTTS) for WeatherGPT bulletins and IVR."""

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
            return "gTTS (or - Odia)"
        if norm == "hi":
            return "gTTS (hi - Hindi)"
        return "gTTS (en-IN - Indian English)"

    @staticmethod
    def clean_text_for_tts(text: str) -> str:
        """Strip emojis, box-drawing characters, and markdown symbols for natural speech."""
        cleaned = _TTS_STRIP_PATTERN.sub(" ", text or "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def _synthesize_gtts_sync(self, clean_text: str, lang_code: str) -> bytes:
        """Synchronous gTTS synthesis into an in-memory BytesIO buffer."""
        buf = io.BytesIO()
        if lang_code == "or":
            tts = gTTS(text=clean_text, lang="or", lang_check=False, slow=False)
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
        Generate or retrieve cached MP3 bytes in memory for the given advisory text.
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

        logger.info(f"Synthesizing gTTS ({lang_code}) for district={district}")
        audio_bytes = await asyncio.to_thread(self._synthesize_gtts_sync, clean_text, lang_code)

        # Keep in-memory cache bounded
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
