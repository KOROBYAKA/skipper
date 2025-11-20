import csv
import os
import time
import requests
import json

# --- Global settings ---
CSV_FILE = "block_data_skipped.csv"
COLUMN_TO_FILTER = "Skipped"
VALUE_TO_MATCH = "Yes"

# ИСПРАВЛЕНО: API URL для получения самых свежих 50 блоков (без фильтров по слотам)
LINK = "https://solanacompass.com/blocks/query?sort=&page=1&per_page=50"

# Определяем порядок заголовков и соответствие JSON-ключам
# Это необходимо, так как JSON не гарантирует порядок полей, а CSV - гарантирует.
JSON_TO_CSV_MAP = {
    "Block": "slot",
    "Txns": "txns",
    "Votes": "votes",
    "Skipped": "skipped",
    "Success": "success",
    "Failed": "failed",
    "CU": "cu",
    "Success CU": "success_cu",
    "Failed CU": "failed_cu",
    "Rewards": "rewards",
    "Epoch": "epoch",
    "Block Time": "block_time",
    "Leader": "leader_leader",
    "Fees Count": "fees_count",
    "Fees %": "fees_percentage",
    "Fees Average": "fees_average",
    "Fees Total": "fees_total",
    "Fees Max": "fees_max",
}
CSV_HEADERS = list(JSON_TO_CSV_MAP.keys())
FILTER_KEY = JSON_TO_CSV_MAP[COLUMN_TO_FILTER]  # 'skipped'


# -----------------


def download_data(json_file_to_save):
    """
    Скачивает данные из API в формате JSON.
    """
    url = LINK

    try:
        # Добавляем User-Agent для успешного запроса
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'application/json'  # Явно запрашиваем JSON
        }

        # Скачиваем JSON
        with requests.get(url, headers=headers, timeout=15) as r:
            r.raise_for_status()

            data = r.json()

            # Записываем JSON в файл
            with open(json_file_to_save, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4)

            return True

    except requests.exceptions.RequestException as e:
        print(f"Ошибка скачивания JSON с {url}: {e}")
    except IOError as e:
        print(f"Ошибка записи файла '{json_file_to_save}': {e}")
    except json.JSONDecodeError:
        print("Ошибка: API вернул недействительный JSON.")

    return False


def parse_json_data_with_filter(json_file):
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # Данные блоков находятся в ключе 'data'
        blocks = data.get('data', [])

        if not blocks:
            print(f"Предупреждение: В {json_file} не найдено блоков в ключе 'data'.")
            return

        file_exists = os.path.exists(CSV_FILE)
        file_is_empty = (os.path.getsize(CSV_FILE) == 0) if file_exists else True
        write_headers = not file_exists or file_is_empty

        rows_written = 0

        with open(CSV_FILE, 'a', newline='', encoding='utf-8') as csv_file:
            writer = csv.writer(csv_file)

            if write_headers:
                writer.writerow(CSV_HEADERS)
                print("Creating and writing headers...")
            else:
                print(f"File '{CSV_FILE}' found. Updating data ...")

            print(f"Filtering enabled by column: '{COLUMN_TO_FILTER}' (JSON key: '{FILTER_KEY}')")

            for block in blocks:
                # Фильтр: Skipped > 0 означает 'Yes'
                if block.get(FILTER_KEY, 0) > 0:
                    row_data = []
                    for csv_header in CSV_HEADERS:
                        json_key = JSON_TO_CSV_MAP[csv_header]
                        value = block.get(json_key, '')

                        # Специальная обработка для столбца "Skipped" (преобразование числа в 'Yes')
                        if csv_header == COLUMN_TO_FILTER:
                            row_data.append(VALUE_TO_MATCH)
                        elif isinstance(value, dict):
                            # Если значение - словарь (например, fees), берем 'total' или пустую строку
                            row_data.append(value.get('total', ''))
                        else:
                            row_data.append(value)

                    writer.writerow(row_data)
                    rows_written += 1

        print(f"Parsing is done.")
        print(f"Added {rows_written} lines, where '{COLUMN_TO_FILTER}' == '{VALUE_TO_MATCH}'.")
        print(f"Data saved in {CSV_FILE}")

        # После успешного парсинга удаляем JSON-файл
        try:
            os.remove(json_file)
            print(f"Processed and removed: {json_file}")
        except OSError as e:
            print(f"Could not remove {json_file}: {e}")


    except FileNotFoundError:
        print(f"Ошибка: Файл {json_file} не найден (возможно, не был скачан).")
    except json.JSONDecodeError:
        print(f"Ошибка: Файл {json_file} недействителен (JSON).")
    except Exception as e:
        print(f"Произошла ошибка: {e}")


def main():
    while True:
        timestamp = time.gmtime()
        # Использование - вместо : для безопасного имени файла
        name = f"{timestamp.tm_hour:02}-{timestamp.tm_min:02}|{timestamp.tm_mday:02}.{timestamp.tm_mon:02}"
        print(f"TIME:: {name}")

        # Имя файла теперь .json
        json_file = f"data_{name}.json"

        if download_data(json_file):
            print(f"File {json_file} downloaded.")
            parse_json_data_with_filter(json_file)
            print("File parsed.")
        else:
            print(f"Failed to download data for timestamp {name}.")

        print(f"Waiting 120 seconds...")
        time.sleep(120)


if __name__ == "__main__":
    main()