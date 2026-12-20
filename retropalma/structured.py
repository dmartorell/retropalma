"""Structured inference codecs. No network, credentials or catalog access."""
import json
from typing import Any, Callable

from .model import ToolCall


Payload = dict[str, Any]


def _request(provider: str, prompt: str, schema: Payload) -> Payload:
    messages = [{'role': 'user', 'content': prompt}]
    if provider in ('openai', 'local'):
        return {'messages': messages, 'response_format': {
            'type': 'json_schema', 'json_schema': {'name': 'next_call', 'schema': schema}}}
    if provider == 'anthropic':
        return {'messages': messages, 'max_tokens': 256,
                'output_config': {'format': {'type': 'json_schema', 'schema': schema}}}
    if provider == 'google':
        return {'contents': [{'role': 'user', 'parts': [{'text': prompt}]}],
                'generationConfig': {'responseMimeType': 'application/json', 'responseJsonSchema': schema}}
    raise ValueError


def _text(provider: str, response: Payload) -> str:
    text = None
    if provider in ('openai', 'local'):
        choice, = response['choices']
        if choice['finish_reason'] == 'stop':
            text = choice['message']['content']
    elif provider == 'anthropic':
        block, = response['content']
        if response['stop_reason'] == 'end_turn' and block['type'] == 'text':
            text = block['text']
    elif provider == 'google':
        candidate, = response['candidates']
        part, = candidate['content']['parts']
        if candidate['finishReason'] == 'STOP':
            text = part['text']
    if not isinstance(text, str):
        raise ValueError
    return text


def predict(provider: str, prompt: str, schema: Payload,
            send: Callable[[Payload], Payload]) -> ToolCall | None:
    try:
        response = send(_request(provider, prompt, schema))
        result = json.loads(_text(provider, response))
        if result == {'done': True}:
            return None
        if (result.keys() != {'tool', 'arguments'} or not isinstance(result['tool'], str)
                or not isinstance(result['arguments'], dict)):
            raise ValueError
        return ToolCall(result['tool'], result['arguments'])
    except Exception:
        raise ValueError('Error de inferencia estructurada') from None
