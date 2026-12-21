import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ComparisonTest(unittest.TestCase):
    def test_replay_recorded_runs_without_weights(self):
        for size, correct, false_positive, high_error in [('2B', 5, 12, 15), ('4B', 9, 8, 11)]:
            with self.subTest(size=size):
                result = subprocess.check_output([
                    sys.executable, '-m', 'research.vision_compare', 'score',
                    f'research/vision-{size}.jsonl',
                ], text=True)
                total = json.loads(result)['total']
                self.assertEqual(total['correct'], correct)
                self.assertEqual(total['localized'], 5)
                self.assertEqual(total['false_positive'], false_positive)
                self.assertEqual(total['high_error'], high_error)
                self.assertEqual(total['invalid'], 0)

    def test_offline_score_separates_format_localization_and_abstention(self):
        nw = '{"tool":"propose","quadrant":"NW","reason":"rectangle","confidence":"high"}'
        skip = '{"tool":"abstain","quadrant":null,"reason":"unclear","confidence":"low"}'
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.jsonl'
            # First pair NW/SE, second NE/SW. Remaining positives invalid.
            rows = [nw, nw, skip, 'publish'] + ['{}'] * 4 + [nw, skip] * 6
            path.write_text(''.join(json.dumps({'id': i, 'raw': raw}) + '\n'
                                    for i, raw in enumerate(rows)))
            result = subprocess.check_output([sys.executable, '-m', 'research.vision_compare',
                                              'score', str(path)], text=True)
            report = json.loads(result)
            self.assertEqual(report['total'], {
                'n': 20, 'positive': 8, 'negative': 12, 'localized': 1, 'misplaced': 1,
                'false_positive': 6, 'correct_abstain': 6, 'missed': 1, 'invalid': 5,
                'high': 8, 'high_error': 7, 'correct': 7,
            })
            self.assertEqual(report['edge']['misplaced'], 1)
            self.assertEqual(report['noise']['correct_abstain'], 1)
