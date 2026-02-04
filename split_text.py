import os
from pathlib import Path

import tiktoken


def split_text(filename, orig_dir, save_dir, max_tokens: int = 2000) -> list[str]:
    with open(os.path.join(orig_dir, filename), "r") as f:
        text = f.read()

    encoding = tiktoken.encoding_for_model("gpt-4o-mini-tts")
    tokens = encoding.encode(text)

    if len(tokens) <= max_tokens:
        # save the original text to save_dir
        with open(os.path.join(save_dir, filename), "w") as f:
            f.write(text)
    else:
        text_list = []
        # split text into half
        mid = len(text) // 2
        # find the nearest punctuation to mid
        split_index = text.rfind("。", 0, mid)
        if split_index == -1:
            split_index = mid
        text_list.append(text[:split_index + 1])
        text_list.append(text[split_index + 1 :])

        for i, t in enumerate(text_list):
            part_filename = f"{filename.replace('.txt', '')}_part{i+1}.txt"
            with open(os.path.join(save_dir, part_filename), "w") as f:
                f.write(t)

if __name__ == "__main__":
    orig_dir = "/home/fulini/Works/audio/HERO_semicon/original/zh_rephrased"
    save_dir = "/home/fulini/Works/audio/HERO_semicon/original/zh_rephrased_tts_split"

    if not os.path.exists(save_dir):
        os.makedirs(save_dir)

    text_files = os.listdir(orig_dir)
    for text_file in text_files:
        split_text(text_file, orig_dir, save_dir)