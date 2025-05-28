import os
import time
import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

# Загрузка .env
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
http_proxy = os.getenv("HTTP_PROXY")
https_proxy = os.getenv("HTTPS_PROXY")

# Установка прокси в системные переменные
if http_proxy: os.environ["HTTP_PROXY"] = http_proxy
if https_proxy: os.environ["HTTPS_PROXY"] = https_proxy

# OpenAI клиент
client = OpenAI(api_key=api_key)

# Загрузка таблицы
input_file = "Анатомические Области.xlsx"
df = pd.read_excel(input_file)

# Отбор только не переведённых
terms = df[df["eng"].isna() & df["lat"].isna()]["ru"].tolist()

# Поделим на батчи
batch_size = 20
batches = [terms[i:i + batch_size] for i in range(0, len(terms), batch_size)]

# ===== Начальный батч для продолжения работы =====
start_batch = 196  # ← с какого батча начинать (индексация с нуля)

def build_prompt(terms):
    items = "\n".join(f"- {t}" for t in terms)
    return (
        "Переведи следующие анатомические термины с русского языка на английский и латинский. "
        "Сохрани точность терминологии. Верни таблицу строго в формате:\n"
        "русский | английский | латинский\n\n" + items
    )

# Результаты
results = []

# Обработка батчей (начиная с start_batch)
for idx, batch in enumerate(batches[start_batch:], start=start_batch):
    prompt = build_prompt(batch)
    try:
        print(f"🔄 Перевод batch {idx + 1}/{len(batches)}...")
        response = client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        text = response.choices[0].message.content.strip()
        print(text)
        lines = [line.strip() for line in text.split("\n") if "|" in line]
        for line in lines:
            parts = [p.strip() for p in line.split("|") if p.strip()]
            # Пропуск заголовков и разделителей
            if "русский" in line.lower() or "---" in line or len(parts) != 3:
                continue
            results.append(parts)
        time.sleep(2)  # защита от rate limit
    except Exception as e:
        print(f"❌ Ошибка batch {idx + 1}: {e}")
        time.sleep(5)

# Преобразуем в DataFrame
translated_df = pd.DataFrame(results, columns=["ru", "eng", "lat"])

# Объединяем с оригинальной таблицей
df_final = df.set_index("ru").combine_first(translated_df.set_index("ru")).reset_index()

# Сохраняем
df_final.to_excel("Анатомические Области — переведено2.xlsx", index=False)
print("✅ Перевод завершён и сохранён в 'Анатомические Области — переведено.xlsx'")
