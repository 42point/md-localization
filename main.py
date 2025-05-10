import os
from pathlib import Path

import openai
import yaml

openai.api_key = os.getenv("OPENAI_API_KEY")  # или напрямую: openai.api_key = "sk-..."

SOURCE_DIR = "content"         # Каталог с оригинальными .md
OUTPUT_DIR = "translated"      # Куда сохранять переведённые файлы
FROM_LANG = "Russian"
TO_LANG = "English"

def translate_text(text, from_lang=FROM_LANG, to_lang=TO_LANG):
    prompt = f"Translate the following Markdown text from {from_lang} to {to_lang}, keeping formatting:\n\n{text}"
    response = openai.ChatCompletion.create(
        model="gpt-4",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3
    )
    return response.choices[0].message.content.strip()

def split_front_matter(content):
    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            front_matter = parts[1]
            body = parts[2]
            return front_matter.strip(), body.strip()
    return None, content

def process_file(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        content = f.read()

    front_matter, body = split_front_matter(content)

    if front_matter:
        fm_data = yaml.safe_load(front_matter)
        fm_translated = {
            key: translate_text(str(value)) if isinstance(value, str) else value
            for key, value in fm_data.items()
        }
        front = "---\n" + yaml.dump(fm_translated, allow_unicode=True) + "---\n\n"
    else:
        front = ""

    translated_body = translate_text(body)
    return front + translated_body

def main():
    for root, _, files in os.walk(SOURCE_DIR):
        for filename in files:
            if filename.endswith(".md"):
                src_path = Path(root) / filename
                rel_path = src_path.relative_to(SOURCE_DIR)
                out_path = Path(OUTPUT_DIR) / rel_path
                out_path.parent.mkdir(parents=True, exist_ok=True)

                print(f"Translating {rel_path}...")
                translated = process_file(src_path)
                with open(out_path, "w", encoding="utf-8") as f:
                    f.write(translated)


if __name__ == "__main__":
    main()