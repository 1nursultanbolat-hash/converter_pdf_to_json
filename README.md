# PDF → JSON | Standard Life

## Установка

```bash
pip install -r requirements.txt
```

## Запуск

```bash
python app.py
```

Открыть в браузере: http://localhost:5000

## Использование

1. Загрузите заполненный PDF (SAQTAU KZT или SAQTAU SENIM)
2. Нажмите «Конвертировать в JSON»
3. Скачается готовый .json файл

## REST API

```
POST /convert
Content-Type: multipart/form-data
Body: file=<pdf файл>

Response: application/json (файл для скачивания)
```
