import os
from pathlib import Path
import yaml
from dotenv import load_dotenv
from openai import OpenAI
from openai.types.chat import ChatCompletionMessageParam

# Загрузка .env
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
http_proxy = os.getenv("HTTP_PROXY")
https_proxy = os.getenv("HTTPS_PROXY")

# Создаём клиент OpenAI с прокси
os.environ["HTTP_PROXY"] = http_proxy
os.environ["HTTPS_PROXY"] = https_proxy

client = OpenAI(
    api_key=api_key,
    base_url="https://api.openai.com/v1"
)

SOURCE_DIR = "content"
OUTPUT_DIR = "translated"
FROM_LANG = "Russian"
TO_LANG = "English"

def translate_text(text: str, from_lang=FROM_LANG, to_lang=TO_LANG) -> str:
    prompt = f"Translate the following Markdown text from {from_lang} to {to_lang}, preserving all formatting:\n\n{text}"
    try:
        messages: list[ChatCompletionMessageParam] = [
            {"role": "user", "content": prompt}
        ]
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages,
            temperature=0.3,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"❌ Ошибка при переводе: {e}")
        return text

def split_front_matter(content: str):
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            return parts[1].strip(), parts[2].strip()
    return None, content

def process_file(src_path, out_path):
    with open(src_path, "r", encoding="utf-8") as f:
        content = f.read()

    front_matter, body = split_front_matter(content)

    if front_matter:
        try:
            fm_data = yaml.safe_load(front_matter)
            fm_translated = {
                k: translate_text(v) if isinstance(v, str) else v
                for k, v in fm_data.items()
            }
            front = "---\n" + yaml.dump(fm_translated, allow_unicode=True) + "---\n\n"
        except Exception as e:
            print(f"Ошибка в YAML front matter: {e}")
            front = ""
    else:
        front = ""

    translated_body = translate_text(body)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(front + translated_body)

def main():
    for root, _, files in os.walk(SOURCE_DIR):
        for filename in files:
            if filename.endswith(".md"):
                src_path = Path(root) / filename
                rel_path = src_path.relative_to(SOURCE_DIR)
                out_path = Path(OUTPUT_DIR) / rel_path
                out_path.parent.mkdir(parents=True, exist_ok=True)
                print(f"📄 Перевод: {rel_path}")
                process_file(src_path, out_path)

console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
console.setFormatter(formatter)
logging.getLogger("").addHandler(console)

if __name__ == "__main__":
    main()
