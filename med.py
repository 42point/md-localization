import os
import time
import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI
import logging
from tqdm import tqdm
from pathlib import Path

# === Настройки ===
INPUT_FILE = "Анатомические Области.xlsx"
OUTPUT_FILE = "Анатомические Области — финальный.xlsx"
LOG_FILE = "progress.log"
RESULTS_CSV = "results_log.csv"
BATCH_SIZE = 20

# === Логгирование ===
logging.basicConfig(
    filename="translate.log",
    filemode="a",
    format="%(asctime)s [%(levelname)s] %(message)s",
    level=logging.INFO,
)
console = logging.StreamHandler()
console.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
console.setFormatter(formatter)
logging.getLogger("").addHandler(console)

# === Загрузка .env и OpenAI client ===
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY")
http_proxy = os.getenv("HTTP_PROXY")
https_proxy = os.getenv("HTTPS_PROXY")

if http_proxy:
    os.environ["HTTP_PROXY"] = http_proxy
if https_proxy:
    os.environ["HTTPS_PROXY"] = https_proxy

client = OpenAI(api_key=api_key)

# === Загрузка данных ===
df = pd.read_excel(INPUT_FILE)
terms = df[df["eng"].isna() & df["lat"].isna()]["ru"].tolist()
batches = [terms[i:i + BATCH_SIZE] for i in range(0, len(terms), BATCH_SIZE)]

# === Продолжение с последнего батча ===
start_batch = 196  # Можешь задать вручную
if Path(LOG_FILE).exists():
    with open(LOG_FILE, "r") as f:
        try:
            start_batch = int(f.read().strip()) + 1
        except ValueError:
            pass

# === Подготовка CSV ===
if not os.path.exists(RESULTS_CSV):
    with open(RESULTS_CSV, "w", encoding="utf-8") as f:
        f.write("ru,eng,lat\n")

def build_prompt(terms):
    joined = "\n".join(f"- {t}" for t in terms)
    return (
        "Переведи следующие анатомические термины с русского на английский и латинский. "
        "Сохрани точную медицинскую терминологию. Верни результат строго в формате таблицы:\n"
        "русский | английский | латинский\n\n" + joined
    )

# === Основной цикл с прогрессбаром и retry ===
for idx, batch in tqdm(list(enumerate(batches[start_batch:], start=start_batch)), desc="Перевод батчей"):
    logging.info(f"🔄 Перевод batch {idx + 1}/{len(batches)}")
    prompt = build_prompt(batch)

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model="gpt-4-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
            )
            text = response.choices[0].message.content.strip()
            lines = [line.strip() for line in text.split("\n") if "|" in line]

            with open(RESULTS_CSV, "a", encoding="utf-8") as f:
                for line in lines:
                    try:
                        # Пропуск заголовков и разделителей Markdown
                        if "русский" in line.lower() or "---" in line or line.count("|") < 2:
                            continue
                        # Убираем пустые колонки по краям таблицы
                        parts = [p.strip() for p in line.split("|") if p.strip()]
                        if len(parts) != 3:
                            raise ValueError(f"Неверное количество колонок: {len(parts)}")
                        f.write(f"{parts[0]},{parts[1]},{parts[2]}\n")
                    except Exception as parse_error:
                        logging.warning(f"⚠️ Не удалось распарсить: {line} — {parse_error}")

            with open(LOG_FILE, "w") as f:
                f.write(str(idx))

            time.sleep(2)
            break  # Успех
        except Exception as e:
            logging.error(f"❌ Ошибка batch {idx} (попытка {attempt + 1}): {e}")
            time.sleep(5)
    else:
        logging.critical(f"⛔ Batch {idx} не удался после 3 попыток — остановка")
        break

# === Объединение с оригинальной таблицей ===
if os.path.exists(RESULTS_CSV):
    translated_df = pd.read_csv(RESULTS_CSV)
    df_final = df.set_index("ru").combine_first(translated_df.set_index("ru")).reset_index()
    df_final.to_excel(OUTPUT_FILE, index=False)
    logging.info(f"✅ Перевод завершён. Результат сохранён в {OUTPUT_FILE}")
else:
    logging.info("⚠️ Нет новых переводов для объединения.")
