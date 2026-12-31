from pathlib import Path
import soundfile as sf
from kokoro import KPipeline

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
OUT.mkdir(parents=True, exist_ok=True)
AUDIO_PATH = OUT / "voice-smoke.wav"

# Short test line only. This validates model loading, voice synthesis and WAV output.
TEXT = "This is ALFAxNBA. Every great story has a moment that changes everything."

pipeline = KPipeline(lang_code="a")
chunks = []
for _, _, audio in pipeline(
    TEXT,
    voice="am_michael",
    speed=1.0,
    split_pattern=r"\\n+",
):
    chunks.append(audio)

if not chunks:
    raise RuntimeError("Kokoro returned no audio chunks.")

import numpy as np
audio = np.concatenate([np.asarray(chunk) for chunk in chunks])
sf.write(AUDIO_PATH, audio, 24000)

info = sf.info(AUDIO_PATH)
if info.frames == 0 or info.duration < 1:
    raise RuntimeError(f"Invalid voice output: {info}")
print(f"Voice smoke test passed: {AUDIO_PATH}")
print(f"Duration: {info.duration:.2f}s | Sample rate: {info.samplerate} Hz | Channels: {info.channels}")
