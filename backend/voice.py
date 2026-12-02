import base64
import os
from pathlib import Path
from typing import Optional

import requests
from dotenv import load_dotenv


load_dotenv(Path(__file__).with_name(".env"))


GEMINI_MODEL = "gemini-2.5-flash"
HEYGEN_VOICE_MODEL = "heygen/heygen-voice-1-turbo:free"


def speech_to_text(audio_bytes: bytes, mime_type: str = "audio/webm") -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not configured")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )
    payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": base64.b64encode(audio_bytes).decode("ascii"),
                        }
                    },
                    {
                        "text": (
                            "Convert this farmer's speech to text. "
                            "Preserve Telugu, Hindi, or English. "
                            "Return only the transcript."
                        )
                    },
                ],
            }
        ]
    }
    response = requests.post(
        url,
        params={"key": api_key},
        json=payload,
        timeout=60,
    )
    response.raise_for_status()
    candidates = response.json().get("candidates", [])
    if not candidates:
        raise RuntimeError("Gemini did not return a transcript")

    parts = candidates[0].get("content", {}).get("parts", [])
    transcript = "".join(part.get("text", "") for part in parts).strip()
    if not transcript:
        raise RuntimeError("Gemini returned an empty transcript")
    return transcript


def text_to_speech(text: str, voice: Optional[str] = None) -> Optional[dict]:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is not configured")

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": os.getenv("APP_URL", "http://localhost:8000"),
            "X-Title": "MandiMitra AI",
        },
        json={
            "model": HEYGEN_VOICE_MODEL,
            "messages": [
                {
                    "role": "system",
                    "content": "Convert the following response into natural Telugu speech.",
                },
                {"role": "user", "content": text},
            ],
            "modalities": ["audio"],
        },
        timeout=60,
    )
    response.raise_for_status()
    result = response.json()
    choice = result.get("choices", [{}])[0]
    message = choice.get("message", {})

    audio = message.get("audio")
    if isinstance(audio, dict):
        data = audio.get("data")
        if data:
            return {
                "audio_base64": data,
                "mime_type": audio.get("mime_type", "audio/mpeg"),
            }

    content = message.get("content")
    if isinstance(content, str) and content.startswith("data:audio/"):
        header, encoded = content.split(",", 1)
        mime_type = header.split(";")[0].replace("data:", "")
        return {"audio_base64": encoded, "mime_type": mime_type}

    return None
