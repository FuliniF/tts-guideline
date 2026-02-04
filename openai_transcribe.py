import os
from pathlib import Path

import dotenv
from openai import OpenAI

dotenv.load_dotenv()

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
client = OpenAI()

def transcribe_from_openai(file_path: Path, response_format: str = "srt") -> str:
    audio_file = open(file_path, "rb")
    transcript = client.audio.transcriptions.create(
    model="whisper-1",
    file=audio_file,
    response_format=response_format,
    )
    return str(transcript)

if __name__ == "__main__":
    # walk the directory
    audio_dir = Path("audio/marin")
    subtitle_dir = Path("subtitle/marin")
    subtitle_dir.mkdir(parents=True, exist_ok=True)

    for audio_file in audio_dir.glob("*.mp3"):
        transcription = transcribe_from_openai(audio_file)
        
        # save to subtitles directory
        subtitle_file = subtitle_dir / (audio_file.stem + ".srt")
        with open(subtitle_file, "w", encoding="utf-8") as f:
            f.write(transcription)