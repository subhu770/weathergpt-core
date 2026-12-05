"""
WeatherGPT - Neural Text-to-Speech (TTS) Service via Microsoft Edge TTS
Ministry of Earth Sciences (MoES / SIH26068)

Synthesizes natural neural speech MP3 files using edge-tts:
- Odia (or / odia): or-IN-SubhasiniNeural
- Hindi (hi / hindi): hi-IN-SwaraNeural
- English (en / english): en-IN-NeerjaNeural

Caches generated MP3s in a writable temporary directory keyed by district + language + alert hash
so repeated playback and Twilio <Play> requests are served with near-zero latency.
"""

import os
import hashlib
import tempfile
import logging
from typing import Optional

import edge_tts

logger = logging.getLogger("WeatherGPT.TTSService")

# Neural voice mapping for Indian languages
NEURAL_VOICE_MAP = {
    "or": "or-IN-SubhasiniNeural",
    "or-in": "or-IN-SubhasiniNeural",
    "odia": "or-IN-SubhasiniNeural",
    "oriya": "or-IN-SubhasiniNeural",
    "hi": "hi-IN-SwaraNeural",
    "hi-in": "hi-IN-SwaraNeural",
    "hindi": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
    "en-in": "en-IN-NeerjaNeural",
    "english": "en-IN-NeerjaNeural",
}


class NeuralTTSService:
    """Async neural TTS synthesizer with disk caching for WeatherGPT bulletins and IVR."""

    def __init__(self):
        # Prefer /tmp/weathergpt_tts on Linux/Vercel, or OS temp dir on Windows
        base_tmp = "/tmp" if os.path.exists("/tmp") and os.access("/tmp", os.W_OK) else tempfile.gettempdir()
        self.cache_dir = os.path.join(base_tmp, "weathergpt_tts")
        os.makedirs(self.cache_dir, exist_ok=True)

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
        """Return the edge-tts neural voice name for the given language."""
        raw = (lang or "en").strip().lower()
        return NEURAL_VOICE_MAP.get(raw, "en-IN-NeerjaNeural")

    def _build_cache_path(self, district: str, lang_code: str, alert_hash: str) -> str:
        """Build deterministic cache filepath keyed by district, language, and content hash."""
        safe_dist = "".join(c if c.isalnum() else "_" for c in district.lower()).strip("_") or "district"
        filename = f"{safe_dist}_{lang_code}_{alert_hash}.mp3"
        return os.path.join(self.cache_dir, filename)

    async def synthesize_to_mp3(
        self,
        text: str,
        district: str = "Khordha",
        lang: str = "en",
        alert_level: str = "GREEN",
        force_refresh: bool = False
    ) -> str:
        """
        Generate or retrieve a cached MP3 file for the given advisory text.
        Strictly enforces or-IN-SubhasiniNeural for Odia without silent English fallback.
        Returns the absolute path to the generated MP3 file.
        """
        if not text or not text.strip():
            raise ValueError("TTS text cannot be empty.")

        lang_code = self.normalize_lang(lang)
        voice = "or-IN-SubhasiniNeural" if lang_code == "or" else self.get_voice_for_language(lang_code)

        # Hash alert_level + text + voice so any telemetry/alert change invalidates the cache automatically
        digest_input = f"{voice}|{alert_level}|{text.strip()}".encode("utf-8")
        alert_hash = hashlib.sha256(digest_input).hexdigest()[:16]
        mp3_path = self._build_cache_path(district, lang_code, alert_hash)

        if not force_refresh and os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0:
            logger.debug(f"TTS cache hit: {mp3_path}")
            return mp3_path

        os.makedirs(self.cache_dir, exist_ok=True)
        tmp_path = f"{mp3_path}.tmp"

        logger.info(f"Synthesizing Neural TTS ({voice}) for district={district}, lang={lang_code}")
        communicate = edge_tts.Communicate(text=text.strip(), voice=voice)
        await communicate.save(tmp_path)

        if not os.path.exists(tmp_path) or os.path.getsize(tmp_path) == 0:
            raise RuntimeError(f"edge-tts produced empty audio output for voice {voice}")

        os.replace(tmp_path, mp3_path)
        return mp3_path


# Global singleton instance
tts_service = NeuralTTSService()
