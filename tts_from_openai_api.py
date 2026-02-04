import os
from pathlib import Path

import dotenv
import tiktoken
from openai import OpenAI
from tqdm import tqdm

dotenv.load_dotenv()

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
audio_dir = Path(__file__).parent / "audio"

def get_tts(text: str, voice: str = "marin", output_path: Path = None) -> bytes:
    assert output_path is not None, "output_path must be provided"

    # check how many tokens in text
    text_list = []
    encoding = tiktoken.encoding_for_model("gpt-4o-mini-tts")
    tokens = encoding.encode(text)
    if len(tokens) > 2000:
        print(f"{output_path.name}: Text too long ({len(tokens)} tokens), splitting...")
        # split text into half
        mid = len(text) // 2
        # find the nearest punctuation to mid
        split_index = text.rfind("。", 0, mid)
        if split_index == -1:
            split_index = mid
        text_list.append(text[:split_index + 1])
        text_list.append(text[split_index + 1 :])
    else:
        text_list.append(text)
    
    for i, t in enumerate(text_list):
        if len(text_list) > 1:
            part_output_path = output_path.with_name(f"{output_path.stem}_part{i+1}{output_path.suffix}")
        else:
            part_output_path = output_path
        with client.audio.speech.with_streaming_response.create(
                model="gpt-4o-mini-tts",
                voice=voice,
                input=t,
                # instructions="Speak in a cheerful and positive tone.",
            ) as response:
            response.stream_to_file(part_output_path)

if __name__ == "__main__":
    text_dir = "/home/fulini/Works/audio/HERO_semicon/original/zh_rephrased"
    text_files = os.listdir(text_dir)
    voice = "marin"

    for text_file in tqdm(text_files, desc="Processing"):
        output_filename = f"{text_file.replace('.txt', '.mp3')}"
        output_path = audio_dir / voice / output_filename

        # if output_filename exists, skip
        if os.path.exists(output_path):
            print(f"{output_filename} exists, skip")
            continue

        with open(f"{text_dir}/{text_file}", "r") as f:
            text = f.read()
        get_tts(text, voice=voice, output_path=output_path)
        # break