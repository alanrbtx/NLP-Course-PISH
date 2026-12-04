"""Read-only инструменты агента ТОиР для хакатона."""

from __future__ import annotations

import math
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "plant.db"
DOCS_DIR = ROOT / "data" / "docs"

_FORBIDDEN = re.compile(
    r"(?is)\b(insert|update|delete|drop|alter|attach|pragma|create|replace|truncate)\b"
)
_DOC_PATHS = sorted(DOCS_DIR.glob("*.md"))
_DOC_TEXTS = [p.read_text(encoding="utf-8") for p in _DOC_PATHS]
_DOC_TOKENS = [re.findall(r"\w+", t.lower().replace("ё", "е")) for t in _DOC_TEXTS]


def _bm25_scores(query_tokens: list[str]) -> list[float]:
    """Упрощённый BM25 без внешней зависимости (достаточно для прототипа)."""
    if not query_tokens:
        return [0.0] * len(_DOC_TEXTS)
    N = len(_DOC_TEXTS)
    avgdl = sum(len(d) for d in _DOC_TOKENS) / max(N, 1)
    k1, b = 1.5, 0.75
    df = {
        t: sum(1 for d in _DOC_TOKENS if t in d)
        for t in set(query_tokens)
    }
    scores = []
    for d in _DOC_TOKENS:
        score = 0.0
        tf_map = {}
        for tok in d:
            tf_map[tok] = tf_map.get(tok, 0) + 1
        dl = len(d)
        for t in query_tokens:
            if t not in tf_map:
                continue
            n_qi = df.get(t, 0)
            idf = math.log(1 + (N - n_qi + 0.5) / (n_qi + 0.5))
            tf = tf_map[t]
            score += idf * (tf * (k1 + 1)) / (tf + k1 * (1 - b + b * dl / avgdl))
        scores.append(score)
    return scores


def sql_query(query: str) -> dict | str:
    """Выполнить SELECT к plant.db в режиме только чтение."""
    if not DB_PATH.exists():
        return "ERROR: нет data/plant.db — сначала запустите python build_db.py"
    q = query.strip().rstrip(";").strip()
    if not re.match(r"(?is)^select\b", q):
        return "ERROR: only SELECT allowed"
    if _FORBIDDEN.search(q):
        return "ERROR: forbidden keyword"
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    try:
        cur = con.execute(q)
        rows = cur.fetchmany(50)
        cols = [d[0] for d in cur.description] if cur.description else []
        return {"columns": cols, "rows": [list(r) for r in rows], "n": len(rows)}
    except Exception as exc:  # noqa: BLE001 — отдаём текст агенту
        return f"ERROR: {type(exc).__name__}: {exc}"
    finally:
        con.close()


def search_docs(query: str, k: int = 3) -> list[dict]:
    """Поиск по markdown-мануалам."""
    if not _DOC_PATHS:
        return []
    tokens = re.findall(r"\w+", query.lower().replace("ё", "е"))
    scores = _bm25_scores(tokens)
    idx = sorted(range(len(scores)), key=lambda i: -scores[i])[: max(1, int(k))]
    out = []
    for i in idx:
        out.append(
            {
                "path": _DOC_PATHS[i].name,
                "text": _DOC_TEXTS[i][:800],
                "score": round(float(scores[i]), 4),
            }
        )
    return out


TOOLS = {
    "sql_query": sql_query,
    "search_docs": search_docs,
}


def tool_schemas() -> str:
    return (
        "sql_query(query: str) — только SELECT к SQLite plant.db\n"
        "search_docs(query: str, k: int = 3) — поиск по data/docs/*.md\n"
        "finish(answer: str) — финальный ответ пользователю"
    )


if __name__ == "__main__":
    print(sql_query("SELECT COUNT(*) AS n FROM machines WHERE failure = 1"))
    print(search_docs("замена фильтра компрессора шаг 2", k=2)[0]["path"])
