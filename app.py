"""
PDF → JSON обработчик заявлений SAQTAU KZT / SAQTAU SENIM
Standard Life | Запуск: python app.py
"""

from flask import Flask, request, jsonify, send_file, render_template_string
from pypdf import PdfReader
import json, io, os

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB

# ─────────────────────────────────────────────
# Маппинг полей PDF → структурированный JSON
# ─────────────────────────────────────────────
def extract_fields(reader: PdfReader) -> dict:
    fields = reader.get_fields() or {}
    raw = {}
    for name, field in fields.items():
        val = field.get("/V", "")
        ft  = field.get("/FT", "")
        if ft == "/Btn":
            raw[name] = val not in ("", "/Off", None)
        else:
            raw[name] = val.strip() if isinstance(val, str) else (val or "")

    def g(key):
        return raw.get(key, "")

    data = {
        "номер_заявления": g("Номер заявления"),
        "агент": {
            "фио":            g("Агент ФИО"),
            "регион":         g("Агент Регион"),
            "код_сотрудника": g("Агент Код сотрудника"),
            "фио_сотрудника": g("фио сотрудника"),
            "номер_дирекции": g("номер дирекции"),
        },
        "страхователь": {
            "фио":           g("Страхователь АутентификацияФИО"),
            "дата_рождения": g("Страхователь АутентификацияДР"),
            "пол":           g("Страхователь АутентификацияПол"),
            "место_рождения":g("Страхователь Место рождения"),
            "ИИН":           g("Страхователь ИИН"),
            "резидент_РК":   g("Страхователь АутентификацияРезидентство"),
            "документ": {
                "вид":        g("Страхователь ДокументВид"),
                "серия":      g("Страхователь ДокументСерия"),
                "номер":      g("Страхователь ДокументНомер"),
                "кем_выдан":  g("Страхователь ДокументКем выдан"),
                "дата_выдачи":g("Страхователь ДокументДата"),
            },
            "адрес":                    g("Страхователь КонтактыАдрес"),
            "место_работы":             g("Страхователь РаботаОрганизация"),
            "должность":                g("Страхователь РаботаДолжность"),
            "обязанности":              g("Страхователь РаботаЗанятие"),
            "телефон":                  g("Страхователь КонтактыТелефон"),
            "email":                    g("Страхователь КонтактыЕmail"),
            "доп_контакты":             g("Страхователь КонтактыДополнительные"),
            "публичное_лицо":           g("Страхователь Публичность"),
            "родство_с_застрахованным": g("Страхователь Родство"),
            "налоговое_резиденство_США":g("налоговое резиденствоСтрах"),
            "уведомлять":               g("Страхователь Уведомлять"),
            "дата_приложения":          g("Дата Приложения Страхователя"),
        },
        "застрахованный": {
            "фио":           g("Застрахованный Аутентификация ФИО"),
            "дата_рождения": g("Застрахованный Аутентификаця ДР"),
            "пол":           g("Застрахованный Аутентификаця Пол"),
            "место_рождения":g("Застрахованный Место рождения"),
            "ИИН":           g("Застрахованный ИИН"),
            "резидент_РК":   g("Застрахованный АутентификацияРезидентство"),
            "документ": {
                "вид":        g("Застрахованный Документ Вид"),
                "серия":      g("Застрахованный Документ Серия"),
                "номер":      g("Застрахованный Документ Номер"),
                "кем_выдан":  g("Застрахованный Документ Кем выдан"),
                "дата_выдачи":g("Застрахованный Документ Дата выдачи"),
            },
            "адрес":          g("Застрахованный контакты Адрес местожительства"),
            "место_работы":   g("Застрахованный Работа Организация"),
            "должность":      g("Застрахованный РаботаДолжность"),
            "обязанности":    g("Застрахованный РаботаЗанятие"),
            "телефон":        g("Застрахованный КонтактыТелефон"),
            "email":          g("Застрахованный КонтактыЕmail"),
            "доп_контакты":   g("Застрахованный КонтактыДополнительные"),
            "дата_декларации":          g("Дата Декларации Застрах"),
            "дата_декларции_страницы":  g("Дата Декларции Застрахованного"),
        },
        "доп_застрахованный": {
            "фио":           g("ЗастрахДоп Аутентификация ФИО"),
            "дата_рождения": g("ЗастрахДоп Аутентификация ДР"),
            "пол":           g("ЗастрахДоп Аутентификация Пол"),
            "место_рождения":g("ЗастрахДоп Место рождения"),
            "ИИН":           g("ЗастрахДоп ИИН"),
            "резидент_РК":   g("ЗастрахДоп АутентификацияРезидентство"),
            "документ": {
                "вид":        g("ЗастрахДоп Документ Вид"),
                "серия":      g("ЗастрахДоп Документ Серия"),
                "номер":      g("ЗастрахДоп Документ Номер"),
                "кем_выдан":  g("ЗастрахДоп Документ Кем выдан"),
                "дата_выдачи":g("ЗастрахДоп Дата выдачи документа"),
            },
            "адрес":          g("ЗастрахДоп КонтактыАдрес"),
            "место_работы":   g("ЗастрахДоп РаботаОрагнизация"),
            "должность":      g("ЗастрахДоп РаботаДолжность"),
            "обязанности":    g("ЗастрахДоп РаботаЗанятие"),
            "телефон":        g("ЗастрахДоп КонтактыТелефон"),
            "email":          g("ЗастрахДоп КонтактыЕmail"),
            "доп_контакты":   g("ЗастрахДоп КонтактыДопополнительные"),
            "дата_декларации":g("Дата Декларации Доп Застрах"),
        },
        "выгодоприобретатель_смерть": {
            "фио":           g("ВП смерть АутентификацияФИО"),
            "дата_рождения": g("ВП смерть АутентификацияДР"),
            "ИИН":           g("ВП смерть ИИН"),
            "резидент_РК":   g("ВП смерть АутентификацияРезидентство"),
            "документ": {
                "вид":        g("ВП смерть ДокументВид"),
                "серия":      g("ВП смерть ДокументСерия"),
                "номер":      g("ВП смерть ДокументНомер"),
                "кем_выдан":  g("ВП смерть ДокументКем выдан"),
                "дата_выдачи":g("ВП смерть ДокументДата"),
            },
            "адрес":                  g("ВП смерть КонтактыАдрес"),
            "телефон":                g("ВП смерть КонтактыТелефон"),
            "email":                  g("ВП смерть КонтактыЕmail"),
            "размер_выплат_процент":  g("ВП смерть Размер выплат"),
        },
        "выгодоприобретатель_дожитие": {
            "фио":           g("ВП дожитие АутентификацияФИО"),
            "дата_рождения": g("ВП дожитие АутентификацияДР"),
            "ИИН":           g("ВП дожитие ИИН"),
            "резидент_РК":   g("ВП дожитие Резидентство"),
            "документ": {
                "вид":        g("ВП дожитие ДокументВид"),
                "серия":      g("ВП дожитие ДокументСерия"),
                "номер":      g("ВП дожитие ДокументНомер"),
                "кем_выдан":  g("ВП дожитие ДокументКем выдан"),
                "дата_выдачи":g("ВП дожитие ДокументДата"),
            },
            "адрес":                 g("ВП дожитие КонтактыАдрес"),
            "телефон":               g("ВП дожитие КонтактыТелефон"),
            "email":                 g("ВП дожитие КонтактыЕmail"),
            "размер_выплат_процент": g("ВП дожитие Размер выплат"),
        },
        "приложение_1_вп_смерть": {
            "выгодоприобретатель_1": {
                "фио":    g("ВП смерть АутентификацияФИО1"),
                "адрес":  g("ВП смерть КонтактыАдрес1"),
                "ИИН":    g("ВП смерть ИИН1"),
                "резидент_РК": g("ВП смерть АутентификацияРезидентство1") if "ВП смерть АутентификацияРезидентство1" in raw else False,
                "документ": {
                    "вид":        g("ВП смерть ДокументВид1"),
                    "серия":      g("ВП смерть ДокументСерия1"),
                    "номер":      g("ВП смерть ДокументНомер1"),
                    "кем_выдан":  g("ВП смерть ДокументКем выдан1"),
                    "дата_выдачи":g("ВП смерть ДокументДата1"),
                },
                "размер_выплат_процент": g("ВП смерть Размер выплат1"),
            },
            "выгодоприобретатель_2": {
                "фио":    g("ВП смерть АутентификацияФИО11"),
                "адрес":  g("ВП смерть КонтактыАдрес11"),
                "ИИН":    g("ВП смерть ИИН11"),
                "резидент_РК": g("ВП смерть АутентификацияРезидентство11") if "ВП смерть АутентификацияРезидентство11" in raw else False,
                "документ": {
                    "вид":        g("ВП смерть ДокументВид11"),
                    "серия":      g("ВП смерть ДокументСерия11"),
                    "номер":      g("ВП смерть ДокументНомер11"),
                    "кем_выдан":  g("ВП смерть ДокументКем выдан11"),
                    "дата_выдачи":g("ВП смерть ДокументДата11"),
                },
                "размер_выплат_процент": g("ВП смерть Размер выплат11"),
            },
            "выгодоприобретатель_3": {
                "фио":    g("ВП смерть АутентификацияФИО111"),
                "адрес":  g("ВП смерть КонтактыАдрес111"),
                "ИИН":    g("ВП смерть ИИН111"),
                "резидент_РК": g("ВП смерть АутентификацияРезидентство111") if "ВП смерть АутентификацияРезидентство111" in raw else False,
                "документ": {
                    "вид":        g("ВП смерть ДокументВид111"),
                    "серия":      g("ВП смерть ДокументСерия111"),
                    "номер":      g("ВП смерть ДокументНомер111"),
                    "кем_выдан":  g("ВП смерть ДокументКем выдан111"),
                    "дата_выдачи":g("ВП смерть ДокументДата111"),
                },
                "размер_выплат_процент": g("ВП смерть Размер выплат111"),
            },
        },
        "приложение_2_вп_дожитие": {
            "выгодоприобретатель_1": {
                "фио":    g("ВП дожитие АутентификацияФИО1"),
                "адрес":  g("ВП дожитие КонтактыАдрес1"),
                "ИИН":    g("ВП дожитие ИИН1"),
                "резидент_РК": raw.get("ВП дожитие АутентификацияРезидентство1", False),
                "документ": {
                    "вид":        g("ВП дожитие ДокументВид1"),
                    "серия":      g("ВП дожитие ДокументСерия1"),
                    "номер":      g("ВП дожитие ДокументНомер1"),
                    "кем_выдан":  g("ВП дожитие ДокументКем выдан1"),
                    "дата_выдачи":g("ВП дожитиеДокументДата1"),
                },
                "размер_выплат_процент": g("ВП дожитие Размер выплат1"),
            },
            "выгодоприобретатель_2": {
                "фио":    g("ВП дожитие АутентификацияФИО11"),
                "адрес":  g("ВП дожитие КонтактыАдрес11"),
                "ИИН":    g("ВП дожитие ИИН11"),
                "резидент_РК": raw.get("ВП дожитие АутентификацияРезидентство11", False),
                "документ": {
                    "вид":        g("ВП дожитие ДокументВид11"),
                    "серия":      g("ВП дожитие ДокументСерия11"),
                    "номер":      g("ВП дожитие ДокументНомер11"),
                    "кем_выдан":  g("ВП дожитие ДокументКем выдан11"),
                    "дата_выдачи":g("ВП дожитие ДокументДата11"),
                },
                "размер_выплат_процент": g("ВП дожитие Размер выплат11"),
            },
            "выгодоприобретатель_3": {
                "фио":    g("ВП дожитие АутентификацияФИО111"),
                "адрес":  g("ВП дожитие КонтактыАдрес111"),
                "ИИН":    g("ВП дожитие ИИН111"),
                "резидент_РК": raw.get("ВП дожитие АутентификацияРезидентство111", False),
                "документ": {
                    "вид":        g("ВП дожитие ДокументВид111"),
                    "серия":      g("ВП дожитие ДокументСерия111"),
                    "номер":      g("ВП дожитие ДокументНомер111"),
                    "кем_выдан":  g("ВП дожитие ДокументКем выдан111"),
                    "дата_выдачи":g("ВП дожитие ДокументДата111"),
                },
                "размер_выплат_процент": g("ВП дожитие Размер выплат111"),
            },
        },
        "страховая_защита": {
            "период_накопления_лет":  g("СТРАХОВАЯ ЗАЩИТА период накопления"),
            "страховой_взнос_тенге":  g("СТРАХОВАЯ ЗАЩИТА Размер СП"),
            "периодичность_оплаты":   g("Dropdown2"),
            "защита_по_риску_смерти": g("22048"),
            "индексация":             g("345541"),
            "причина_смерти_покрытие":g("НОВАЯ"),
            "доп_покрытия": {
                "смерть_НС":               g("ДопикиСМЕРТЬ"),
                "инвалидность":            g("ДопикиИНВАЛИДНОСТЬ"),
                "ТТ_основной_застрах_тенге":g("Допики ТТ 1"),
                "ТТ_доп_застрах_тенге":    g("Допики ТТ ДопЗастрах 1"),
                "ВУТ_тенге":               g("ДопикиВУТ"),
                "госпитализация":          g("Допики Госпит"),
                "критическая_болезнь":     g("Допики Критичка 1"),
            },
            "период_страховых_выплат": {
                "тип":              g("СТРАХОВАЯ ЗАЩИТА Период страховых выплат"),
                "срок_аннуитет":    g("СТРАХОВАЯ ЗАЩИТА Период страховых выплат Срок аннуитетные выплаты"),
                "гарантированный_срок": g("СТРАХОВАЯ ЗАЩИТА Период страховых выплат из них гарантированный срок"),
            },
        },
        "опросник_застрахованный": {
            "лечение_лекарства":  g("Опросник Лечение и таблетки Застрах"),
            "причина_лечения":    g("Опросник Причина лечения и таблеток Застрах"),
            "беременность":       g("Опросник Застрахованный Беременны ли Вы"),
            "срок_беременности":  g("Опросник Застрахованный Срок беременности"),
            "рост":               g("Опросник Застрахованный Рост"),
            "вес":                g("Опросник Застрахованный Вес"),
            "инвалидность":       g("Опросник Застрахованный Вы инвалид"),
            "группа_инвалидности":g("Опросник Группа инвалидности"),
            "операция":           g("Опросник Будет операция"),
            "опасный_спорт":      g("Опросник Спортик"),
            "опасная_работа":     g("Опросник Опасная работа"),
            "описание_1":         g("Опросник Описание 1"),
            "описание_2":         g("Опросник Описание 2"),
            "описание_спорта":    g("Опросник Описание спорта"),
            "заболевания": {
                "нет":                              g("toggle_1_3"),
                "нарушение_слуха":                  g("toggle_2_3"),
                "сахарный_диабет":                  g("toggle_3_3"),
                "иное":                             g("toggle_4_3"),
                "ибс_болезни_сердца":               g("toggle_5_3"),
                "последствия_травм":                g("toggle_6_3"),
                "болезни_глаз":                     g("toggle_7_3"),
                "болезни_легких":                   g("toggle_8_2"),
                "артериальная_гипертония":          g("toggle_9"),
                "болезни_почек":                    g("toggle_10"),
                "нарушение_мозгового_кровообращения":g("toggle_11"),
                "онкологические_заболевания":       g("toggle_12"),
                "болезни_печени":                   g("toggle_13"),
            },
        },
        "опросник_доп_застрахованный": {
            "лечение_лекарства":  g("Опросник ДопЗастрах Лечитесь"),
            "причина_лечения":    g("Опросник ДопЗастрах Причина лечения"),
            "беременность":       g("Опросник ДопЗастрах Беременны ли Вы"),
            "срок_беременности":  g("Опросник ДопЗастрах Срок беременности"),
            "рост":               g("Опросник ДопЗастрах Рост"),
            "вес":                g("Опросник ДопЗастрах Вес"),
            "инвалидность":       g("Опросник ДопЗастрах Вы инвалид"),
            "группа_инвалидности":g("Опросник ДопЗастрах Группа инвалидности"),
            "операция":           g("Опросник ДопЗастрах Будет операция"),
            "опасный_спорт":      g("Опросник ДопЗастрах Спортик"),
            "опасная_работа":     g("Опросник ДопЗастрах Опасная работа"),
            "описание_1":         g("Опросник ДопЗастрах Описание 1"),
            "описание_2":         g("Опросник ДопЗастрах Описание 2"),
            "описание_спорта":    g("Опросник ДопЗастрах Описание спорта"),
            "заболевания": {
                "нет":                              g("toggle_14"),
                "онкологические_заболевания":       g("toggle_15"),
                "нарушение_мозгового_кровообращения":g("toggle_16"),
                "иное":                             g("toggle_17"),
                "последствия_травм":                g("toggle_18"),
            },
        },
    }
    return data


# ─────────────────────────────────────────────
# HTML интерфейс
# ─────────────────────────────────────────────
HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>PDF → JSON | Standard Life</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Geologica:wght@300;400;600;700&display=swap');

  :root {
    --navy: #0a1628;
    --blue: #1a3a6b;
    --accent: #2e7d9f;
    --gold: #c9a84c;
    --light: #f0f4f8;
    --white: #ffffff;
    --success: #2d8f6f;
    --error: #c0392b;
    --border: #d0dae6;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'Geologica', sans-serif;
    background: var(--navy);
    min-height: 100vh;
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 2rem;
  }

  .card {
    background: var(--white);
    border-radius: 16px;
    width: 100%;
    max-width: 560px;
    overflow: hidden;
    box-shadow: 0 24px 80px rgba(0,0,0,0.4);
  }

  .card-header {
    background: var(--blue);
    padding: 2rem 2.5rem;
    border-bottom: 3px solid var(--gold);
  }

  .logo {
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.15em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: 0.5rem;
  }

  .card-header h1 {
    color: var(--white);
    font-size: 1.4rem;
    font-weight: 700;
    line-height: 1.3;
  }

  .card-header p {
    color: rgba(255,255,255,0.6);
    font-size: 0.82rem;
    margin-top: 0.4rem;
    font-weight: 300;
  }

  .card-body { padding: 2.5rem; }

  .drop-zone {
    border: 2px dashed var(--border);
    border-radius: 12px;
    padding: 2.5rem 1.5rem;
    text-align: center;
    cursor: pointer;
    transition: all 0.2s;
    background: var(--light);
    position: relative;
  }

  .drop-zone:hover, .drop-zone.drag-over {
    border-color: var(--accent);
    background: #e8f4fa;
  }

  .drop-zone input[type=file] {
    position: absolute; inset: 0;
    opacity: 0; cursor: pointer; width: 100%; height: 100%;
  }

  .drop-icon {
    font-size: 2.5rem;
    margin-bottom: 0.75rem;
    display: block;
  }

  .drop-zone h3 {
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--navy);
    margin-bottom: 0.3rem;
  }

  .drop-zone p {
    font-size: 0.78rem;
    color: #6b7a8d;
  }

  .file-name {
    margin-top: 1rem;
    font-size: 0.82rem;
    color: var(--accent);
    font-weight: 600;
    min-height: 1.2em;
  }

  .btn {
    width: 100%;
    padding: 0.9rem;
    margin-top: 1.5rem;
    background: var(--blue);
    color: var(--white);
    border: none;
    border-radius: 10px;
    font-family: 'Geologica', sans-serif;
    font-size: 0.95rem;
    font-weight: 600;
    cursor: pointer;
    letter-spacing: 0.03em;
    transition: background 0.2s, transform 0.1s;
  }

  .btn:hover { background: var(--accent); }
  .btn:active { transform: scale(0.98); }
  .btn:disabled { background: #a0aab4; cursor: not-allowed; }

  .status {
    margin-top: 1.2rem;
    padding: 0.85rem 1rem;
    border-radius: 8px;
    font-size: 0.85rem;
    font-weight: 500;
    display: none;
  }

  .status.success { background: #e8f5f0; color: var(--success); border: 1px solid #b0dece; display: block; }
  .status.error   { background: #fdecea; color: var(--error);   border: 1px solid #f5c0bb; display: block; }
  .status.loading { background: #e8f0fa; color: var(--blue);    border: 1px solid #b0c8e8; display: block; }

  .divider { border: none; border-top: 1px solid var(--border); margin: 1.5rem 0; }

  .info-row {
    display: flex;
    gap: 1rem;
    font-size: 0.78rem;
    color: #8a99ab;
    text-align: center;
  }

  .info-row div { flex: 1; }
  .info-row strong { display: block; color: var(--navy); font-size: 0.85rem; margin-bottom: 0.2rem; }

  .spinner {
    display: inline-block;
    width: 14px; height: 14px;
    border: 2px solid rgba(26,58,107,0.3);
    border-top-color: var(--blue);
    border-radius: 50%;
    animation: spin 0.7s linear infinite;
    vertical-align: middle;
    margin-right: 6px;
  }

  @keyframes spin { to { transform: rotate(360deg); } }
</style>
</head>
<body>
<div class="card">
  <div class="card-header">
    <div class="logo">АО «КСЖ «Standard Life»</div>
    <h1>Конвертация заявления PDF → JSON</h1>
    <p>Загрузите заполненное заявление SAQTAU KZT или SAQTAU SENIM</p>
  </div>
  <div class="card-body">
    <div class="drop-zone" id="dropZone">
      <input type="file" id="fileInput" accept=".pdf">
      <span class="drop-icon">📄</span>
      <h3>Перетащите PDF сюда</h3>
      <p>или нажмите для выбора файла</p>
    </div>
    <div class="file-name" id="fileName"></div>

    <button class="btn" id="convertBtn" disabled onclick="convert()">
      Конвертировать в JSON
    </button>

    <div class="status" id="status"></div>

    <hr class="divider">
    <div class="info-row">
      <div><strong>214+</strong> полей формы</div>
      <div><strong>UTF-8</strong> кодировка</div>
      <div><strong>Instant</strong> обработка</div>
    </div>
  </div>
</div>

<script>
const dropZone = document.getElementById('dropZone');
const fileInput = document.getElementById('fileInput');
const fileName  = document.getElementById('fileName');
const convertBtn = document.getElementById('convertBtn');
const status    = document.getElementById('status');

fileInput.addEventListener('change', () => {
  if (fileInput.files[0]) {
    fileName.textContent = '📎 ' + fileInput.files[0].name;
    convertBtn.disabled = false;
    status.className = 'status';
  }
});

dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag-over'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag-over'));
dropZone.addEventListener('drop', e => {
  e.preventDefault();
  dropZone.classList.remove('drag-over');
  const f = e.dataTransfer.files[0];
  if (f && f.name.endsWith('.pdf')) {
    fileInput.files = e.dataTransfer.files;
    fileName.textContent = '📎 ' + f.name;
    convertBtn.disabled = false;
    status.className = 'status';
  }
});

async function convert() {
  const file = fileInput.files[0];
  if (!file) return;

  convertBtn.disabled = true;
  status.className = 'status loading';
  status.innerHTML = '<span class="spinner"></span> Обрабатываем файл...';

  const form = new FormData();
  form.append('file', file);

  try {
    const resp = await fetch('/convert', { method: 'POST', body: form });
    if (!resp.ok) {
      const err = await resp.json();
      throw new Error(err.error || 'Ошибка сервера');
    }
    const blob = await resp.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = file.name.replace('.pdf', '.json');
    a.click();
    URL.revokeObjectURL(url);

    status.className = 'status success';
    status.innerHTML = '✅ Готово! JSON скачан.';
  } catch(e) {
    status.className = 'status error';
    status.innerHTML = '❌ ' + e.message;
  } finally {
    convertBtn.disabled = false;
  }
}
</script>
</body>
</html>"""


# ─────────────────────────────────────────────
# Роуты
# ─────────────────────────────────────────────
@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/convert", methods=["POST"])
def convert():
    if "file" not in request.files:
        return jsonify({"error": "Файл не передан"}), 400

    f = request.files["file"]
    if not f.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Нужен PDF файл"}), 400

    try:
        reader = PdfReader(io.BytesIO(f.read()))
        data   = extract_fields(reader)
        output = json.dumps(data, ensure_ascii=False, indent=2)

        return send_file(
            io.BytesIO(output.encode("utf-8")),
            mimetype="application/json",
            as_attachment=True,
            download_name=f.filename.replace(".pdf", ".json"),
        )
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    print("✅ Сервер запущен: http://localhost:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
