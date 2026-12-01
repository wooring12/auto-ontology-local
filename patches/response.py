# SPDX-FileCopyrightText: Copyright (c) 2026, NVIDIA CORPORATION & AFFILIATES.
# All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Calculation Response Agent

Formats SQL generation results into user-friendly markdown, assembles the
final response dict (with DB result, sql_code, custom analyses, etc.),
and stores it in ``path_state["final_response"]``.

Combines the responsibilities of the former SQLResponseFormattingAgent and
ResponseAgent into a single graph node.
"""

import logging
from typing import Dict, Any

from langchain_core.messages import AIMessage
from auto_ontology.retrieval.text_to_sql.base import BaseAgent
from auto_ontology.retrieval.text_to_sql.state import AgentState
from auto_ontology.retrieval.data_access.response_formatting import format_response

# [local patch 2026-11-10] 실행 결과 행을 읽어 질문 언어로 직접 답하는 요약을 앞에 붙인다.
import json as _json
import os as _os
import re as _re

_ANSWER_PROMPT = """You answer a business user's data question using the SQL result below.
Write the answer in the SAME LANGUAGE as the question (Korean question -> natural Korean).
Rules:
- Start with the direct answer in 1-3 sentences, quoting the key numbers/names from the result.
- If the result has several rows, add a short markdown table of the most important rows (at most 12).
- Format numbers with thousands separators; keep 2 decimals for money.
- Use only values present in the result. If the result is empty, say no matching data was found.
- Do not show SQL. Do not explain your reasoning.

Question: {question}

How it was calculated: {explanation}

SQL result (JSON, may be truncated):
{rows}
"""


def _result_text(raw, limit=6000):
    try:
        if isinstance(raw, list) and raw and isinstance(raw[0], str):
            raw = [_json.loads(x) for x in raw]
        txt = _json.dumps(raw, ensure_ascii=False, default=str)
    except Exception:
        txt = str(raw)
    return txt[:limit]


def _answer_from_rows(question, explanation, raw):
    if _os.environ.get("AO_RESULT_ANSWER", "1") != "1" or raw is None or not question:
        return None
    try:
        from auto_ontology.utils.llm_invoke import get_non_reasoning_llm_client, invoke_text
        llm = get_non_reasoning_llm_client(max_tokens=1500)
        out = invoke_text(llm, _ANSWER_PROMPT.format(
            question=question, explanation=explanation or "", rows=_result_text(raw)))
        out = _re.sub(r"<think>.*?</think>", "", out or "", flags=_re.S).strip()
        return out or None
    except Exception as exc:  # 요약 실패 시 기존 설명만 돌려준다
        logger.warning("result answer generation failed: %s", str(exc)[:200])
        return None

logger = logging.getLogger(__name__)


class ResponseAgent(BaseAgent):
    """
    Final-step agent: format SQL results into markdown, attach DB output,
    and set ``path_state["final_response"]``.

    Input Requirements:
    - path_state["sql_generation_result"]: SQLGenerationModel
    - path_state["sql_response_from_db"]: DB execution result (optional)
    - path_state["relevant_tables"]: table dicts
    - path_state["candidates"]: semantic candidates

    Output:
    - path_state["final_response"]: complete response dict
    - messages: appended AIMessage with formatted text
    """

    def __init__(self):
        super().__init__("calculation_response")

    def validate_input(self, state: AgentState) -> bool:
        path_state = state.get("path_state", {})
        llm_response = path_state.get("sql_generation_result")
        if not llm_response:
            self.logger.warning("No LLM response found for calculation response")
            return False
        return True

    def execute(self, state: AgentState) -> Dict[str, Any]:
        path_state = state.get("path_state", {})
        llm_response = path_state.get("sql_generation_result")

        sql_code = getattr(llm_response, "sql_code", "")
        response_explanation = getattr(llm_response, "response", "")
        candidates_with_entities = path_state.get("candidates", [])
        candidates = [
            item["candidate"]
            if isinstance(item, dict) and "candidate" in item
            else item
            for item in candidates_with_entities
        ]

        formatted_response = format_response(
            candidates=candidates,
            response=response_explanation,
        )
        _q = state.get("initial_question") or state.get("question") or ""
        _ans = _answer_from_rows(_q, response_explanation, path_state.get("sql_response_from_db"))
        if _ans:
            formatted_response = _ans + "\n\n---\n**계산 방식**\n\n" + formatted_response

        # --- final dict assembly ---
        sql_columns = path_state.get("sql_columns", [])
        sql_response_from_db = path_state.get("sql_response_from_db")

        response = {
            "response": formatted_response,
            "sql_code": sql_code,
            "sql_columns": sql_columns,
            "custom_analyses_used": [],
            "sql_response_from_db": sql_response_from_db,
        }

        self.logger.info("Calculation response prepared and returned")

        return {
            "messages": state["messages"] + [AIMessage(content=formatted_response)],
            "path_state": {
                **path_state,
                "formatted_response": formatted_response,
                "final_response": response,
            },
        }
