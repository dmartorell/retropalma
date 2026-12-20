import json
import unittest
from unittest.mock import Mock

from retropalma.model import ToolCall
from retropalma.structured import predict


class ModelContract(unittest.TestCase):
    def test_protocol_errors_and_failures_do_not_echo_content(self) -> None:
        for provider in ('openai', 'anthropic', 'google', 'local'):
            for send in (Mock(return_value={'error': 'private-content'}),
                         Mock(side_effect=RuntimeError('private-content'))):
                with self.subTest(provider=provider):
                    with self.assertRaisesRegex(ValueError, '^Error de inferencia estructurada$'):
                        predict(provider, 'Consulta', {}, send)

    def test_structured_tool_and_completion_across_protocols(self) -> None:
        for provider in ('openai', 'anthropic', 'google', 'local'):
            for payload, expected in [({'tool': 'list_evidence', 'arguments': {}},
                                       ToolCall('list_evidence', {})), ({'done': True}, None)]:
                with self.subTest(provider=provider, payload=payload):
                    text = json.dumps(payload)
                    responses = {
                        'openai': {'choices': [{'finish_reason': 'stop', 'message': {'content': text}}]},
                        'anthropic': {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': text}]},
                        'google': {'candidates': [{'finishReason': 'STOP', 'content': {'parts': [{'text': text}]}}]},
                        'local': {'choices': [{'finish_reason': 'stop', 'message': {'content': text}}]},
                    }
                    send = Mock(return_value=responses[provider])
                    schema = {'type': 'object', 'properties': {'done': {'type': 'boolean'}}} if expected is None else {
                        'type': 'object', 'properties': {'tool': {'const': 'list_evidence'},
                                                         'arguments': {'type': 'object'}}}
                    self.assertEqual(predict(provider, 'Consulta', schema, send), expected)
                    request = send.call_args.args[0]
                    if provider == 'google':
                        self.assertEqual(request['generationConfig']['responseJsonSchema'], schema)
                        self.assertEqual(request['contents'][0]['parts'][0]['text'], 'Consulta')
                    else:
                        self.assertEqual(request['messages'][-1]['content'], 'Consulta')
                        if provider == 'anthropic':
                            self.assertEqual(request['output_config']['format']['schema'], schema)
                        else:
                            self.assertEqual(request['response_format']['json_schema']['schema'], schema)
