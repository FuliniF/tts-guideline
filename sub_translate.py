import os

from client import ChatClient

client = ChatClient(model="openai/gpt-5-mini")


def get_translation(subtitle_text, target_language="Traditional Chinese"):
    system_prompt = f"You are a professional translator. Translate English transcripts into {target_language} transcripts. Use accurate and standard terminology for semiconductor and electronic engineering contexts."
    user_prompt = f"{subtitle_text}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    translation = client.chat(messages)
    return translation


def get_rephrase(subtitle_text):
    system_prompt = "你是一位專精於半導體製程、元件與電路的台灣大學教授，熟悉台灣學界與產業常用的專業術語與說法。\
請你檢查並修改以下的中文逐字稿，目標如下：\
將半導體相關術語改為台灣慣用且標準的專業用語；\
維持課堂講授的口語風格，但不失學術專業的準確性；\
保持內容的完整及正確。直接回覆修改後的完整逐字稿，不要加入其他說明。"
    user_prompt = f"{subtitle_text}"

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    rephrased_text = client.chat(messages)
    return rephrased_text


if __name__ == "__main__":
    subtitle_dir = "/home/fulini/Works/audio/HERO_semicon/original/"
    original_text_paths = os.listdir(os.path.join(subtitle_dir, "zh_translations"))
    translated_dir = os.path.join(subtitle_dir, "zh_translations")
    rephrased_dir = os.path.join(subtitle_dir, "zh_rephrased")
    os.makedirs(translated_dir, exist_ok=True)
    os.makedirs(rephrased_dir, exist_ok=True)

    already_translated = set(os.listdir(translated_dir))

    for text_path in original_text_paths:
        filename = os.path.splitext(text_path)[0].split(".")[0]

        if f"{filename}.txt" in already_translated:
            print(f"Already translated: {filename}.txt")
            continue

        with open(
            os.path.join(subtitle_dir, "zh_translations", text_path),
            "r",
            encoding="utf-8",
        ) as file:
            subtitle_text = file.read()

        output = get_translation(subtitle_text, target_language="Traditional Chinese")

        with open(
            os.path.join(translated_dir, f"{filename}.txt"), "w", encoding="utf-8"
        ) as out_file:
            out_file.write(output)

    already_rephrased = set(os.listdir(rephrased_dir))

    for text_path in os.listdir(translated_dir):
        filename = os.path.splitext(text_path)[0].split(".")[0]

        if f"{filename}.txt" in already_rephrased:
            print(f"Already outputed: {filename}.txt")
            continue

        with open(
            os.path.join(subtitle_dir, "zh_translations", text_path),
            "r",
            encoding="utf-8",
        ) as file:
            subtitle_text = file.read()

        output = get_rephrase(subtitle_text)

        with open(
            os.path.join(rephrased_dir, f"{filename}.txt"), "w", encoding="utf-8"
        ) as out_file:
            out_file.write(output)
