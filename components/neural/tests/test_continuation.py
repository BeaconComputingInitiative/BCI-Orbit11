# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
import copy
import unittest
from unittest.mock import patch

from bci_neural.common import FEATURES, COVERAGE, canonical, digest, window
from bci_neural.model import bounded_replay, continue_training, train


def observation(context='ctx-test'):
    return window(context, '2025-01-01T00:00:00Z', dict.fromkeys(FEATURES, 1),
                  'synthetic_demo', COVERAGE)


class ContinuationTests(unittest.TestCase):
    def test_starts_at_parent_and_preserves_statistics(self):
        row = observation()
        parent = train([row] * 80, row['context'], 'fixture', epochs=1)
        pinned = digest(canonical(parent).encode())
        layers = copy.deepcopy(parent['layers'])
        with patch('bci_neural.model.learn') as learn:
            candidate = continue_training(parent, pinned, row['context'], [row], epochs=1)
        self.assertEqual(learn.call_args.args[0], layers)
        self.assertIsNot(learn.call_args.args[0], parent['layers'])
        self.assertEqual(candidate['means'], parent['means'])
        self.assertEqual(candidate['stds'], parent['stds'])
        self.assertEqual(parent['layers'], layers)
        with self.assertRaisesRegex(ValueError, 'context'):
            continue_training(parent, pinned, row['context'], [observation('ctx-other')])
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            continue_training(parent, '0' * 64, row['context'], [row])

    def test_bounded_replay_excludes_and_deduplicates(self):
        rows = [{'content_sha256': f'{n:064x}'} for n in range(200)]
        sample = bounded_replay(rows + rows, {rows[0]['content_sha256']})
        self.assertEqual(sample, rows[1:129])
