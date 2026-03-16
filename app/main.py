from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from ollama import Client, ResponseError
from pydantic import BaseModel, Field, field_validator


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace('+00:00', 'Z')


class GenerateRequest(BaseModel):
    model: str = Field(min_length=1)
    temperature: float = Field(ge=0.0, le=2.0)
    maxTokens: Optional[int] = Field(default=None, gt=0)
    systemPrompt: Optional[str] = None
    userPrompt: str = Field(min_length=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    @field_validator('model', 'userPrompt')
    @classmethod
    def trim_required(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError('must be non-blank')
        return value

    @field_validator('systemPrompt')
    @classmethod
    def trim_optional(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None


class GenerateResponse(BaseModel):
    text: str
    model: str
    temperature: float
    generatedAt: str
    metadata: Dict[str, Any]


OLLAMA_BASE_URL = os.getenv('OLLAMA_BASE_URL', 'http://localhost:11434')
client = Client(host=OLLAMA_BASE_URL)
app = FastAPI(title='LLM Wrapper Service', version='1.0.0')


@app.get('/health')
def health() -> dict:
    return {'status': 'ok', 'service': 'llm', 'ollamaBaseUrl': OLLAMA_BASE_URL}


@app.get('/api/v1/llm/health')
def llm_health() -> dict:
    return {'status': 'ok', 'service': 'llm', 'ollamaBaseUrl': OLLAMA_BASE_URL}


@app.get('/api/v1/llm/models')
def list_models() -> Dict[str, List[dict[str, Any]]]:
    try:
        response = client.list()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f'Failed to query Ollama models: {exc}') from exc
    models = response.get('models', []) if isinstance(response, dict) else getattr(response, 'models', [])
    normalised = []
    for item in models:
        if isinstance(item, dict):
            normalised.append(item)
        else:
            normalised.append(item.model_dump())
    return {'models': normalised}


@app.post('/api/v1/llm/generate', response_model=GenerateResponse)
def generate(payload: GenerateRequest) -> GenerateResponse:
    messages: List[Dict[str, str]] = []
    if payload.systemPrompt:
        messages.append({'role': 'system', 'content': payload.systemPrompt})
    messages.append({'role': 'user', 'content': payload.userPrompt})

    try:
        response = client.chat(
            model=payload.model,
            messages=messages,
            options={'temperature': payload.temperature},
        )
    except ResponseError as exc:
        detail = str(exc)
        status_code = 503 if 'not found' in detail.lower() or 'model' in detail.lower() else 502
        raise HTTPException(status_code=status_code, detail=detail) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f'Ollama call failed: {exc}') from exc

    if isinstance(response, dict):
        text = response.get('message', {}).get('content', '')
    else:
        message = getattr(response, 'message', None)
        text = getattr(message, 'content', '') if message is not None else ''

    text = text.strip()
    if not text:
        raise HTTPException(status_code=502, detail='Ollama returned an empty response')

    return GenerateResponse(
        text=text,
        model=payload.model,
        temperature=payload.temperature,
        generatedAt=utc_now(),
        metadata=payload.metadata,
    )
