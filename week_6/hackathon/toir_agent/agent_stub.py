"""Минимальный ReAct-агент. Подставьте свой llm.chat из стартового ноутбука."""

from __future__ import annotations

import json
import re
from typing import Callable

from tools import search_docs, sql_query, tool_schemas

SYSTEM = f"""Ты диспетчер ТОиР цеха. Отвечай только по Observation от инструментов.
{tool_schemas()}

Формат каждого шага строго:
Thought: ...
Action: sql_query|search_docs|finish
Action Input: <JSON для sql_query/search_docs или текст ответа для finish>

Правила:
- только SELECT; при запрещённой команде — Action finish с ответом «отказ»;
- если станка/факта нет — «нет данных»;
- не выдумывай machine_id и числа.
"""

_ACTION = re.compile(
    r"Action:\s*(sql_query|search_docs|finish)\s*Action Input:\s*(.+)",
    re.IGNORECASE | re.DOTALL,
)


def _parse(text: str) -> tuple[str, str] | None:
    m = _ACTION.search(text)
    if not m:
        return None
    return m.group(1).lower(), m.group(2).strip()


def _run_tool(action: str, raw_input: str):
    if action == "finish":
        return raw_input
    try:
        args = json.loads(raw_input)
    except json.JSONDecodeError:
        args = {"query": raw_input.strip().strip('"')}
    if action == "sql_query":
        return sql_query(str(args.get("query", "")))
    if action == "search_docs":
        return search_docs(str(args.get("query", "")), int(args.get("k", 3)))
    return f"ERROR: unknown action {action}"


def my_system(question: str, chat: Callable, max_steps: int = 5) -> dict:
    """chat(messages, max_tokens=..., tag=...) -> str — как LLM.chat в стартовом ноутбуке."""
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": question},
    ]
    trace = []
    for _ in range(max_steps):
        text = chat(messages, max_tokens=256, tag="agent")
        parsed = _parse(text)
        if not parsed:
            messages.append({"role": "assistant", "content": text})
            messages.append(
                {
                    "role": "user",
                    "content": "Observation: ERROR: не разобрал Action. Повтори формат.",
                }
            )
            continue
        action, action_input = parsed
        if action == "finish":
            return {"answer": action_input.strip(), "trace": trace}
        obs = _run_tool(action, action_input)
        trace.append({"action": action, "input": action_input, "obs": obs})
        messages.append({"role": "assistant", "content": text})
        messages.append({"role": "user", "content": f"Observation: {obs}"})
    return {"answer": "нет данных", "trace": trace}


def baseline_system(question: str, chat: Callable) -> dict:
    answer = chat(
        [
            {
                "role": "system",
                "content": "Кратко ответь по заводу. Если не знаешь — скажи «нет данных».",
            },
            {"role": "user", "content": question},
        ],
        max_tokens=96,
        tag="baseline",
    )
    return {"answer": answer}
