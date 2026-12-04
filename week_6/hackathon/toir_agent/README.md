# Агент ТОиР — стартовый пакет хакатона

Готовые артефакты под трек **«Агент с инструментами»**: ТЗ, сборка БД из открытого AI4I 2020,
мануалы, `eval_set.jsonl` (≥20), read-only инструменты.

Полное ТЗ: [TZ.md](TZ.md).  
Общие правила дня: [../README.md](../README.md).  
Каркас оценки: [../Хакатон — стартовый ноутбук.ipynb](../Хакатон%20—%20стартовый%20ноутбук.ipynb).

## Быстрый старт

```bash
cd week_6/hackathon/toir_agent
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python build_db.py          # скачает AI4I в data/raw/, соберёт plant.db и eval_set.jsonl
python tools.py             # smoke: SQL + поиск по docs
```

Дальше в стартовом ноутбуке хакатона:

1. загрузить `eval_set.jsonl` вместо демо SberQuAD;
2. `baseline_system` — LLM без инструментов;
3. `my_system` — цикл с `tools.sql_query` / `tools.search_docs` (каркас в `agent_stub.py`).

## Состав

| Путь | Назначение |
|---|---|
| `TZ.md` | техническое задание |
| `build_db.py` | AI4I → SQLite + синтетика нарядов/склада + пересборка eval |
| `data/docs/*.md` | короткие мануалы |
| `data/plant.db` | появляется после `build_db.py` |
| `eval_set.jsonl` | набор проверок (пересобирается вместе с БД) |
| `debug_set.jsonl` | 5 вопросов **не** для финального скоринга |
| `tools.py` | `sql_query`, `search_docs` |
| `agent_stub.py` | минимальный ReAct-цикл под сигнатуру ноутбука |
| `requirements.txt` | зависимости пакета |

## Данные и лицензии

- Станки/сенсоры/отказы: [AI4I 2020, UCI dataset 601](https://archive.ics.uci.edu/dataset/601/ai4i+2020+predictive+maintenance+dataset), в БД — подвыборка 400 машин (`SEED=42`).
- Линии, наряды, склад, мануалы: синтетика курса, `SEED=42`, без персональных данных.

## Что сдать команде

Как в общем README хакатона: репозиторий, ≥20 проверок с хешем, baseline vs система,
latency/cost, разбор ошибок, демо 5+2 минуты.
