"""Abstraksi provider LLM (Gemini default)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Protocol

from google import genai
from google.genai import types


@dataclass
class ToolCall:
    name: str
    args: dict[str, Any]
    call_id: str | None = None


@dataclass
class LLMReply:
    text: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: object | None = None


class LLMProvider(Protocol):
    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMReply: ...


_TYPE_MAP = {
    "object": types.Type.OBJECT,
    "string": types.Type.STRING,
    "integer": types.Type.INTEGER,
    "number": types.Type.NUMBER,
    "boolean": types.Type.BOOLEAN,
    "array": types.Type.ARRAY,
}


def _schema(spec: dict[str, Any]) -> types.Schema:
    kwargs: dict[str, Any] = {"type": _TYPE_MAP[spec["type"]]}
    if "description" in spec:
        kwargs["description"] = spec["description"]
    if "enum" in spec:
        kwargs["enum"] = [str(value) for value in spec["enum"]]
    if "minimum" in spec:
        kwargs["minimum"] = float(spec["minimum"])
    if "maximum" in spec:
        kwargs["maximum"] = float(spec["maximum"])
    if "properties" in spec:
        kwargs["properties"] = {name: _schema(child) for name, child in spec["properties"].items()}
    if "required" in spec:
        kwargs["required"] = spec["required"]
    if "items" in spec:
        kwargs["items"] = _schema(spec["items"])
    return types.Schema(**kwargs)


class GeminiProvider:
    """Provider Gemini dengan function calling."""

    def __init__(self, api_key: str, model: str) -> None:
        self._model = model
        self._client = genai.Client(api_key=api_key)

    def _contents(self, messages: list[dict]) -> list[types.Content]:
        contents: list[types.Content] = []
        index = 0
        while index < len(messages):
            message = messages[index]
            role = message.get("role")
            index += 1
            if role == "system":
                continue
            if message.get("raw") is not None:
                contents.append(message["raw"])
                continue
            if role == "user":
                contents.append(
                    types.Content(
                        role="user",
                        parts=[types.Part.from_text(text=str(message.get("content", "")))],
                    )
                )
            elif role == "assistant":
                parts: list[types.Part] = []
                if message.get("content"):
                    parts.append(types.Part.from_text(text=str(message["content"])))
                for call in message.get("tool_calls", []):
                    parts.append(
                        types.Part.from_function_call(
                            name=call["name"], args=call.get("args") or {}
                        )
                    )
                if parts:
                    contents.append(types.Content(role="model", parts=parts))
            elif role == "tool":
                parts = []
                while True:
                    parts.append(
                        types.Part.from_function_response(
                            name=message["name"],
                            response={"result": message.get("result")},
                            id=message.get("call_id"),
                        )
                    )
                    if index >= len(messages) or messages[index].get("role") != "tool":
                        break
                    message = messages[index]
                    index += 1
                contents.append(types.Content(role="user", parts=parts))
        return contents

    def chat(self, messages: list[dict], tools: list[dict] | None = None) -> LLMReply:
        system = next(
            (str(m.get("content", "")) for m in messages if m.get("role") == "system"),
            None,
        )
        declarations = [
            types.FunctionDeclaration(
                name=tool["name"],
                description=tool.get("description", ""),
                parameters=_schema(tool["parameters"]),
            )
            for tool in (tools or [])
        ]
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=0.2,
            tools=[types.Tool(function_declarations=declarations)] if declarations else None,
            http_options=types.HttpOptions(timeout=60_000),
        )

        response = self._client.models.generate_content(
            model=self._model,
            contents=self._contents(messages),
            config=config,
        )

        try:
            raw = response.candidates[0].content
        except (AttributeError, IndexError, TypeError):
            raw = None

        # Baca teks dari parts mentah agar tidak kena warning "non-text parts".
        text = "".join(
            part.text for part in (raw.parts or []) if part.text and not part.thought
        )
        calls = response.function_calls or []
        if calls:
            return LLMReply(
                text=text or None,
                tool_calls=[
                    ToolCall(
                        name=call.name or "",
                        args=dict(call.args or {}),
                        call_id=call.id,
                    )
                    for call in calls
                ],
                raw=raw,
            )

        return LLMReply(text=text, raw=raw)


def _setting(key: str, default: str | None = None) -> str | None:
    """Ambil nilai dari st.secrets, fallback ke environment variable (Docker)."""
    import streamlit as st

    try:
        value = st.secrets.get(key)
    except Exception:
        value = None
    if value in (None, ""):
        value = os.environ.get(key)
    return value if value not in (None, "") else default


def provider_from_secrets() -> tuple[LLMProvider | None, str | None]:
    """Bangun provider dari st.secrets/env; kembalikan pesan jika belum siap."""
    provider = _setting("LLM_PROVIDER", "gemini")

    if provider == "gemini":
        api_key = _setting("GEMINI_API_KEY")
        if not api_key:
            return None, (
                "Chatbot belum dikonfigurasi. Isi `GEMINI_API_KEY` di `.streamlit/secrets.toml` "
                "atau environment variable."
            )
        model = _setting("GEMINI_MODEL", "gemini-3.5-flash-lite")
        try:
            return GeminiProvider(api_key=api_key, model=str(model)), None
        except Exception:
            return None, "Gagal menyiapkan client Gemini. Periksa API key."

    if provider == "nemo":
        return None, "Provider NeMo belum diaktifkan (opsional)."
    return None, f"LLM_PROVIDER tidak dikenal: {provider}"
