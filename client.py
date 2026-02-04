import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class ChatClient:
    def __init__(self, model):
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY"),
        )
        self.model = model

    def chat(self, messages):
        completion = self.client.chat.completions.create(
            model=self.model, messages=messages
        )
        return completion.choices[0].message.content
