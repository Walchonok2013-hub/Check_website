
import requests
import json
import time
from datetime import datetime
import pandas as pd
import sys
import os

# Конфигурация
CHECK_INTERVAL = 60  # Интервал проверки в секундах
HISTORY_FILE = 'status_history.json'
CHANGES_LOG = 'status_changes.log'
MONITORING_DATA = 'monitoring_data.csv'

def load_status_history():
    """Загружает историю статусов. Если файла нет или он битый — возвращает пустой словарь."""
    try:
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if not isinstance(data, dict):
                print(f"⚠️ Предупреждение: {HISTORY_FILE} поврежден (не словарь). Создаю новый.")
                return {}
            return data
    except FileNotFoundError:
        print(f"📄 Файл {HISTORY_FILE} не найден. Начнем историю с нуля.")
        return {}
    except json.JSONDecodeError:
        print(f"⚠️ Ошибка чтения JSON в {HISTORY_FILE}. Создаю новый файл.")
        return {}

def save_status_history(history):
    """Сохраняет историю статусов в JSON."""
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

def log_status_change(url, old_status, new_status):
    """Логирует изменение статуса в консоль и файл."""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    message = f"[{timestamp}] ALERT: Status of {url} changed from {old_status} to {new_status}"
    
    print(message)  # Вывод в консоль
    
    with open(CHANGES_LOG, 'a', encoding='utf-8') as f:
        f.write(message + '\n')

def check_website(url):
    """Проверяет сайт и возвращает словарь с результатами."""
    try:
        response = requests.get(url, timeout=5)
        status_code = response.status_code
        response_time = response.elapsed.total_seconds() * 1000
        
        if response.status_code == 200:
            status = 'UP'
            error = ''
        else:
            status = 'DOWN'
            error = f'HTTP {status_code}'
    except requests.exceptions.RequestException as e:
        status = 'DOWN'
        status_code = 'N/A'
        response_time = 5000
        error = str(e)

    return {
        'url': url,
        'status_code': status_code,
        'response_time': response_time,
        'status': status,
        'error': error,
        'timestamp': datetime.now().isoformat()
    }

def monitor_websites(urls_file):
    """Основной цикл мониторинга (бесконечный)."""
    # 1. Загружаем историю ДО начала цикла
    status_history = load_status_history()
    
    print("🚀 Мониторинг запущен. Ожидание следующей проверки...")

    while True:
        results = []
        
        # Читаем URL из файла
        try:
            with open(urls_file, 'r', encoding='utf-8') as f:
                urls = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(f"❌ Ошибка: файл {urls_file} не найден!")
            time.sleep(10)
            continue

        for url in urls:
            result = check_website(url)
            current_status = result['status']
            
            # Получаем предыдущий статус безопасно
            prev_data = status_history.get(url, {})
            previous_status = prev_data.get('status') if isinstance(prev_data, dict) else None
            
            # Если статус изменился (и был предыдущий статус) -> логируем
            if previous_status is not None and current_status != previous_status:
                log_status_change(url, previous_status, current_status)
            
            # Обновляем историю для этого URL
            status_history[url] = {
                'status': current_status,
                'last_checked': result['timestamp'],
                'response_time': result['response_time'],
                'error': result['error']
            }
            
            results.append(result)
            print(f"✅ {url} | Status: {current_status} | Time: {result['response_time']:.2f}ms")

        # Сохраняем данные в CSV
        df = pd.DataFrame(results)
        file_exists = os.path.isfile(MONITORING_DATA)
        df.to_csv(MONITORING_DATA, mode='a', header=not file_exists, index=False)

        # Сохраняем историю в JSON
        save_status_history(status_history)
        
        print(f"\n⏳ Следующая проверка через {CHECK_INTERVAL} сек...\n")
        time.sleep(CHECK_INTERVAL)




if __name__ == '__main__':
    # Проверяем, что передано ровно 2 аргумента: имя скрипта и имя файла с URL
    if len(sys.argv) != 2:
        print("❌ Ошибка: Вы не указали файл с URL.")
        print("✅ Правильное использование: python checker.py urls.txt")
        sys.exit(1)

    # Берём второй элемент списка (индекс 1) — это строка 'urls.txt'
    file_name = sys.argv[1]

    # Отладочная проверка: выводим тип и значение переменной
    print(f"🔍 DEBUG: file_name (тип: {type(file_name)}) = {file_name}")

    # Убеждаемся, что получили строку
    if not isinstance(file_name, str):
        print("❌ Фундаментальная ошибка: file_name не является строкой!")
        sys.exit(1)

    print(f"🚀 Запуск мониторинга для файла: {file_name}")
    monitor_websites(file_name)

# import requests
# import csv
# import argparse
# import json
# from datetime import datetime
# import os
# import pandas as pd
# from datetime import datetime

# def read_urls_from_file(filename):
#     """Читает URL из файла, каждый URL на отдельной строке."""
#     try:
#         with open(filename, 'r', encoding='utf-8') as file:
#             urls = [line.strip() for line in file if line.strip()]
#         return urls
#     except FileNotFoundError:
#         print(f"Файл {filename} не найден.")
#         return []


# def check_website(url, timeout):
#     """Проверяет доступность сайта и возвращает информацию о статусе."""
#     timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
#     try:
#         # Сначала пробуем HEAD-запрос, если не работает — GET
#         try:
#             response = requests.head(url, timeout=timeout, allow_redirects=True)
#         except requests.exceptions.RequestException:
#             response = requests.get(url, timeout=timeout, allow_redirects=True)

#         status_code = response.status_code
#         response_time_ms = round(response.elapsed.total_seconds() * 1000, 2)

#         if 200 <= status_code < 300:
#             status = "UP"
#         else:
#             status = "DOWN"

#         return {
#             'url': url,
#             'status_code': status_code,
#             'response_time_ms': response_time_ms,
#             'status': status,
#             'timestamp': timestamp,
#             'error': ''  # Гарантируем наличие поля error
#         }

#     except requests.exceptions.Timeout:
#         return {
#             'url': url,
#             'status_code': None,
#             'response_time_ms': timeout * 1000,
#             'status': "DOWN",
#             'timestamp': timestamp,
#             'error': "Timeout"
#         }
#     except requests.exceptions.ConnectionError:
#         return {
#             'url': url,
#             'status_code': None,
#             'response_time_ms': timeout * 1000,
#             'status': "DOWN",
#             'timestamp': timestamp,
#             'error': "Connection error"
#         }
#     except requests.exceptions.RequestException as e:
#         return {
#             'url': url,
#             'status_code': None,
#             'response_time_ms': timeout * 1000,
#             'status': "DOWN",
#             'timestamp': timestamp,
#             'error': str(e)
#         }

# def write_to_csv(results, log_file):
#     """Записывает результаты в CSV-файл с русскими заголовками."""
#     file_exists = os.path.isfile(log_file)
#     with open(log_file, 'a', newline='', encoding='utf-8') as csvfile:
#         fieldnames = ['URL', 'Код состояния', 'Время отклика (мс)', 'Статус', 'Время проверки', 'Ошибка']
#         writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

#         if not file_exists:
#             writer.writeheader()

#         for result in results:
#             # Создаём строку для CSV с русскими именами полей
#             row = {
#                 'URL': result['url'],
#                 'Код состояния': result.get('status_code', 'N/A'),
#                 'Время отклика (мс)': result['response_time_ms'],
#                 'Статус': result['status'],
#                 'Время проверки': result['timestamp'],
#                 'Ошибка': result.get('error', '')
#             }
#             writer.writerow(row)

# def load_status_history(history_file):
#     """Загружает историю статусов из JSON-файла."""
#     if os.path.isfile(history_file):
#         with open(history_file, 'r', encoding='utf-8') as f:
#             return json.load(f)
#     return {}

# def save_status_history(history, history_file):
#     """Сохраняет историю статусов в JSON-файл."""
#     with open(history_file, 'w', encoding='utf-8') as f:
#         json.dump(history, f, ensure_ascii=False, indent=2)

# def check_status_changes(current_results, history, changes_log):
#     """Проверяет изменения статуса и записывает оповещения."""
#     alerts = []
#     for result in current_results:
#         url = result['url']
#         current_status = result['status']
#         previous_status = history.get(url)

#         if previous_status and previous_status != current_status:
#             alert_msg = f"[{result['timestamp']}] ALERT: Status of {url} changed from {previous_status} to {current_status}"
#             alerts.append(alert_msg)
#             print(alert_msg)  # Вывод в консоль

#             # Запись в файл изменений
#             with open(changes_log, 'a', encoding='utf-8') as f:
#                 f.write(alert_msg + '\n')

#         # Обновляем историю
#         history[url] = current_status

#     return alerts

# def main():
#     parser = argparse.ArgumentParser(description='Проверка доступности веб-сайтов')
#     parser.add_argument('urls', nargs='*', help='Список URL для проверки')
#     parser.add_argument('--file', '-f', help='Файл с URL (каждый URL на новой строке)')
#     parser.add_argument('--timeout', '-t', type=int, default=5, help='Таймаут в секундах (по умолчанию: 5)')
#     parser.add_argument('--log-file', '-l', default='availability_log.csv', help='Имя CSV-файла для логов (по умолчанию: availability_log.csv)')
#     parser.add_argument('--history-file', default='status_history.json', help='JSON-файл для хранения истории статусов')
#     parser.add_argument('--changes-log', default='status_changes.log', help='Лог-файл для оповещений об изменении статуса')
#     parser.add_argument('--interval', '-i', type=int, help='Интервал проверки в минутах (для периодической проверки)')

#     args = parser.parse_args()

#     # Получаем URL из аргументов или файла
#     urls = args.urls
#     if args.file:
#         urls.extend(read_urls_from_file(args.file))

#     if not urls:
#         print("Не указаны URL для проверки. Используйте аргументы командной строки или файл.")
#         return

#     while True:
#         results = []
#         for url in urls:
#             result = check_website(url, args.timeout)
#             results.append(result)

#             # Вывод в консоль
#             status_code_str = str(result['status_code']) if result['status_code'] is not None else 'N/A'
#             error_msg = f" (Error: {result['error']})" if 'error' in result else ""
#             print(f"{url} - Status: {status_code_str}, Time: {result['response_time_ms']}ms, Status: {result['status']}{error_msg}")

#         # Записываем в CSV
#         write_to_csv(results, args.log_file)

#         # Проверяем изменения статуса
#         history = load_status_history(args.history_file)
#         check_status_changes(results, history, args.changes_log)
#         save_status_history(history, args.history_file)

#         # Если не задан интервал, завершаем после одной проверки
#         if args.interval is None:
#             break
#         else:
#             import time
#             time.sleep(args.interval * 60)  # Переводим минуты в секунды

# if __name__ == '__main__':
#     main()
    
    
 


# Читаем CSV
df = pd.read_csv('monitoring_data.csv')

# Преобразуем Timestamp в datetime
df['Timestamp'] = pd.to_datetime(df['Timestamp'])

# Общая статистика
print("Общая статистика:")
print(df.groupby('URL')['Status'].value_counts())

# Среднее время ответа по сайтам
print("\nСреднее время ответа (мс):")
print(df[df['Status'] == 'UP'].groupby('URL')['ResponseTimeMs'].mean())

# Количество ошибок
print("\nКоличество ошибок:")
print(df['Error'].value_counts())   