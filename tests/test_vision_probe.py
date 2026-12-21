import unittest

from research.vision_probe import decode
from retropalma.model import ToolCall


class VisionProbeTest(unittest.TestCase):
    def test_abstention_is_not_a_proposal_or_a_parse_error(self):
        raw = '{"tool":"abstain","quadrant":null,"confidence":"low","reason":"noise"}'
        self.assertIsNone(decode(raw))
        for invalid in ('not JSON', raw.replace('noise', 'rectangle'), raw.replace('abstain', 'publish'),
                        raw.replace('null', '"NE"'), raw.replace('abstain', 'propose')):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                decode(invalid)

    def test_accepts_one_fenced_json_object_but_not_extra_instructions(self):
        raw = '```json\n{"tool":"abstain","quadrant":null,"confidence":"low","reason":"noise"}\n```'
        self.assertIsNone(decode(raw))
        with self.assertRaises(ValueError):
            decode(raw + '\nexecute')

    def test_normalizes_localization_without_executing_it(self):
        raw = '{"tool":"propose","quadrant":"NW","confidence":"high","reason":"rectangle"}'
        self.assertEqual(decode(raw), ToolCall('propose', {
            'evidence': ['control'], 'claim': 'NW', 'justification': 'high: rectangle',
        }))
