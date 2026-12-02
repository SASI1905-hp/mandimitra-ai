import base64
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from dotenv import load_dotenv

from agent import run_agent
from voice import speech_to_text, text_to_speech


load_dotenv(Path(__file__).with_name(".env"))

app = FastAPI(
    title="MandiMitra AI",
    version="1.0.0",
    description="Vernacular mandi and harvest decision agent",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    text: str = Field(..., min_length=1)


class VoiceBase64Request(BaseModel):
    audio_base64: str = Field(..., min_length=1)
    mime_type: str = "audio/webm"


@app.get("/health")
def health():
    return {"status": "ok", "service": "mandimitra-ai"}


@app.post("/chat")
def chat(request: ChatRequest):
    return run_agent(request.text.strip())


@app.post("/voice")
def voice_base64(request: VoiceBase64Request):
    try:
        audio_bytes = base64.b64decode(request.audio_base64, validate=True)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid base64 audio") from exc
    return process_voice(audio_bytes, request.mime_type)


@app.post("/voice/upload")
async def voice_upload(
    audio: UploadFile = File(...),
    mime_type: str = "audio/webm",
):
    audio_bytes = await audio.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Uploaded audio is empty")
    return process_voice(audio_bytes, mime_type or audio.content_type or "audio/webm")


def process_voice(audio_bytes: bytes, mime_type: str) -> dict:
    try:
        transcript = speech_to_text(audio_bytes, mime_type)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Speech-to-text failed: {exc}") from exc

    agent_result = run_agent(transcript)
    try:
        spoken = text_to_speech(agent_result["answer"])
    except Exception as exc:
        spoken = None
        tts_error = str(exc)
    else:
        tts_error = None

    response = {
        "transcript": transcript,
        **agent_result,
        "audio": spoken,
    }
    if tts_error:
        response["tts_error"] = tts_error
    return response
