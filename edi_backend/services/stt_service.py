"""
services/stt_service.py — Speech-to-Text using Faster-Whisper

DEFINITIVE FIX for Windows WebM corruption:
  - Feed audio bytes directly into ffmpeg via STDIN pipe (no temp file for input)
  - Only the OUTPUT wav uses a temp file (which ffmpeg writes, then we read)
  - Bypasses ALL Windows file locking issues entirely
  - Works with any format browser sends: webm, ogg, mp4
"""

import os
import tempfile
import subprocess
import logging
import numpy as np

from faster_whisper import WhisperModel
from config import WHISPER_MODEL_SIZE

logger = logging.getLogger(__name__)

logger.info(f"Loading Whisper model: {WHISPER_MODEL_SIZE} ...")
try:
    _whisper_model = WhisperModel(WHISPER_MODEL_SIZE, device="cpu", compute_type="int8")
    logger.info("Whisper model loaded.")
except Exception as e:
    logger.error(f"Failed to load Whisper model: {e}")
    _whisper_model = None


def _check_ffmpeg() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def _convert_via_pipe(audio_bytes: bytes) -> str | None:
    """
    Feed audio bytes into ffmpeg via STDIN pipe.
    ffmpeg reads from pipe (no input file = no Windows lock issue).
    Writes clean 16kHz mono WAV to a temp output file.
    Returns path to WAV file, or None on failure.
    """
    # Create output temp file — close it immediately so ffmpeg can write to it
    fd, tmp_wav = tempfile.mkstemp(suffix=".wav")
    os.close(fd)

    try:
        result = subprocess.run(
            [
                "ffmpeg",
                "-y",                    # overwrite output
                "-i", "pipe:0",          # READ FROM STDIN — no input file needed
                "-ar", "16000",          # 16kHz
                "-ac", "1",              # mono
                "-f", "wav",             # wav output
                tmp_wav                  # output file
            ],
            input=audio_bytes,           # pipe audio bytes directly into ffmpeg stdin
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30
        )

        if result.returncode != 0:
            err = result.stderr.decode("utf-8", errors="replace")
            logger.error(f"ffmpeg pipe failed (exit {result.returncode}): {err[-800:]}")
            os.unlink(tmp_wav)
            return None

        # Verify output file has content
        if os.path.getsize(tmp_wav) < 100:
            logger.error("ffmpeg produced empty output file")
            os.unlink(tmp_wav)
            return None

        return tmp_wav

    except subprocess.TimeoutExpired:
        logger.error("ffmpeg timed out after 30s")
        if os.path.exists(tmp_wav):
            os.unlink(tmp_wav)
        return None
    except Exception as e:
        logger.error(f"ffmpeg pipe exception: {e}")
        if os.path.exists(tmp_wav):
            os.unlink(tmp_wav)
        return None


def transcribe_audio(audio_bytes: bytes, language: str = "en") -> dict:
    """
    Transcribe audio bytes from browser (WebM/OGG/MP4/WAV).
    Uses ffmpeg stdin pipe — no file locking, works on Windows.
    """
    if _whisper_model is None:
        return {"success": False, "transcript": "", "error": "Whisper model not loaded."}

    if not audio_bytes or len(audio_bytes) < 200:
        return {
            "success": False, "transcript": "",
            "error": f"Audio too small ({len(audio_bytes)} bytes) — recording may be empty. Hold the button for at least 2 seconds."
        }

    if not _check_ffmpeg():
        return {
            "success": False, "transcript": "",
            "error": "ffmpeg not found. Install: winget install ffmpeg  OR  choco install ffmpeg  OR download from ffmpeg.org"
        }

    logger.info(f"Received {len(audio_bytes)} bytes of audio, lang={language}")

    # Check if already WAV — skip conversion
    if audio_bytes[:4] == b"RIFF":
        logger.info("Input is WAV — skipping ffmpeg conversion")
        fd, tmp_wav = tempfile.mkstemp(suffix=".wav")
        try:
            os.write(fd, audio_bytes)
        finally:
            os.close(fd)
        wav_path = tmp_wav
        cleanup_input = True
    else:
        # Convert via pipe — THE KEY FIX
        wav_path = _convert_via_pipe(audio_bytes)
        cleanup_input = True
        if wav_path is None:
            return {
                "success": False, "transcript": "",
                "error": (
                    "Audio conversion failed. The recording may be corrupted or too short. "
                    "Try: hold the button, wait 1 second, then speak, then release."
                )
            }

    try:
        logger.info(f"Transcribing WAV: {wav_path} ({os.path.getsize(wav_path)} bytes)")

        # initial_prompt biases Whisper toward domain vocabulary,
        # reducing garbling of scheme names, document terms, and portal names.
        _DOMAIN_PROMPT = (
            "PM Kisan, Ladki Bahin, MahaDBT, Aadhaar, bank passbook, "
            "documents, upload, installment, subsidy, registration, eligibility, "
            "nari.maharashtra.gov.in, pmkisan.gov.in"
        )

        segments, info = _whisper_model.transcribe(
            wav_path,
            language=language,
            beam_size=6,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=500),
            initial_prompt=_DOMAIN_PROMPT,
        )

        transcript = " ".join(seg.text.strip() for seg in segments).strip()
        logger.info(f"Transcript: '{transcript}'")

        if not transcript:
            return {
                "success": False, "transcript": "",
                "error": "No speech detected. Speak clearly and closer to the microphone."
            }

        return {"success": True, "transcript": transcript, "error": None}

    except Exception as e:
        logger.exception("Whisper transcription failed")
        return {"success": False, "transcript": "", "error": f"Transcription error: {e}"}

    finally:
        if cleanup_input and wav_path and os.path.exists(wav_path):
            try:
                os.unlink(wav_path)
            except OSError:
                pass
