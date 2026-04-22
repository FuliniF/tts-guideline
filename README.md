# A Simple Translation and Text-To-Speech Guideline
This is a pipeline which uses OpenAI APIs to generate Taiwanese Mandarin audio and subtitle data from English or other languages.

## Quick Start
1. Initialize the environment.\
`conda env create -f environment.yml`\
`conda activate tts`
3. Create a file named `.env` and put your API keys in it.
   - `OPENAI_API_KEY`: For audio generation only since OpenRouter doesn't support audio models.
   - `OPENROUTER_API_KEY`: For other text generation tasks. If you don't use OpenRouter, you can also use OpenAI API key only, just remember to change some names in the files.
4. Enter `main.ipynb`, and run all the blocks using the provided example text.
