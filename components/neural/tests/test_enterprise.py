# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
import copy
from datetime import timedelta
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from bci_neural.admission import POLICY, REVIEW, sha, validate_policy
from bci_neural.common import COVERAGE, FEATURES, SCHEMA, canonical, window
from bci_neural.continuous import (
    active_parent, admit, bind_scope, enroll, load_model, metadata, run_candidate,
    stamp, transaction,
)
from bci_neural.model import train
from bci_neural.qualification import APPROVAL_SCHEMA, registry_command


def fixtures(count=48, endpoints=2):
    now = stamp()
    base = now - timedelta(days=2)
    context = 'ctx-test'
    timestamp = lambda seconds: (base + timedelta(seconds=seconds)).isoformat()
    policy = {
        **metadata(), 'schema': POLICY, 'state': 'effective',
        'identity_mode': 'local_operator_fixture', 'organization': 'BCI',
        'tenant': 'synthetic', 'context': context, 'authorization_reference': 'fixture-consent',
        'policy_id': 'fixture', 'effective_from': timestamp(-7200),
        'expires_at': (now + timedelta(days=2)).isoformat(), 'retention_days': 7,
        'window_schema': SCHEMA, 'features': list(FEATURES),
        'uses': ['normal_baseline', 'candidate_evaluation'],
        'endpoints': {f'e{n}': context for n in range(endpoints)},
    }
    original = [window(context, timestamp(n), dict.fromkeys(FEATURES, 10 + n / 10000),
                       'synthetic_demo', COVERAGE) for n in range(80)]
    predecessor = train(original, context, 'synthetic-fixture', epochs=1)
    envelopes, reviews = [], []
    for index in range(count):
        role = ('fit', 'holdout', 'regression')[index % 3]
        row = window(context, timestamp(1000 + index), dict.fromkeys(FEATURES, 10.04 + index / 10000),
                     'synthetic_demo', COVERAGE)
        envelope = {'tenant': policy['tenant'], 'endpoint': f'e{index % endpoints}', 'window': row}
        envelope['sha256'] = sha(envelope)
        envelopes.append(envelope)
        reviews.append({
            **metadata(), 'schema': REVIEW, 'tenant': policy['tenant'],
            'window_sha256': envelope['sha256'], 'reviewed_at': timestamp(3000),
            'classification': 'BENIGN_VERIFIED', 'role': role,
            'reviewer': 'fit-reviewer' if role == 'fit' else 'eval-reviewer',
            'evidence_sha256': sha(['synthetic-independent-oracle', index]),
        })
    return now, policy, predecessor, timestamp(79), envelopes, reviews


class EnterpriseTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'registry.sqlite'
        self.now, self.policy, self.parent, self.cutoff, self.windows, self.reviews = fixtures()
        with transaction(self.path) as db:
            bind_scope(db, self.policy)
            self.parent_hash = enroll(db, self.policy, self.parent, sha(self.parent), 'fixture', self.cutoff)

    def test_authorization_integrity_dedup_and_poison(self):
        for change in ({'state': 'revoked'}, {'expires_at': self.cutoff}):
            with self.assertRaises(ValueError):
                validate_policy({**self.policy, **change}, self.now)
        with transaction(self.path) as db:
            with self.assertRaisesRegex(ValueError, 'context or policy'):
                bind_scope(db, {**self.policy, 'tenant': 'other'})
            with self.assertRaisesRegex(ValueError, 'tenant'):
                admit(db, self.policy, [{**self.windows[0], 'tenant': 'other'}], self.reviews[:1], self.now)
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                tampered = copy.deepcopy(self.windows[0])
                tampered['window']['features'][FEATURES[0]] = 0
                admit(db, self.policy, [tampered], self.reviews[:1], self.now)
            for label in ('INCIDENT_VERIFIED', 'UNRESOLVED', 'QUARANTINED'):
                with self.assertRaisesRegex(ValueError, 'verified benign'):
                    admit(db, self.policy, self.windows[:1],
                          [{**self.reviews[0], 'classification': label}], self.now)
            self.assertEqual(admit(db, self.policy, self.windows, self.reviews, self.now), 48)
            self.assertEqual(admit(db, self.policy, self.windows, self.reviews, self.now), 0)

    def test_interruption_rolls_back_candidate_and_spent_history(self):
        with transaction(self.path) as db:
            admit(db, self.policy, self.windows, self.reviews, self.now)
        with self.assertRaises(KeyboardInterrupt):
            with transaction(self.path) as db, patch(
                    'bci_neural.continuous.append_event', side_effect=KeyboardInterrupt):
                run_candidate(db, self.policy, self.now)
        with transaction(self.path) as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM candidate').fetchone()[0], 0)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM history').fetchone()[0], 0)
            self.assertEqual(run_candidate(db, self.policy, self.now, True)['status'], 'READY')
            with self.assertRaises(sqlite3.OperationalError):
                with transaction(self.path):
                    self.fail('second writer acquired registry')

    def test_process_exit_rolls_back(self):
        code = ("from bci_neural.continuous import transaction; import os,sys\n"
                "with transaction(sys.argv[1]) as db:\n"
                "    db.execute(\"UPDATE scope SET value='interrupted'\")\n"
                "    os._exit(41)\n")
        process = subprocess.run([sys.executable, '-B', '-c', code, str(self.path)], check=False)
        self.assertEqual(process.returncode, 41)
        with transaction(self.path) as db:
            bind_scope(db, self.policy)

    def test_registry_shadow_promotion_and_rollback(self):
        with transaction(self.path) as db:
            admit(db, self.policy, self.windows, self.reviews, self.now)
            report = run_candidate(db, self.policy, self.now)
            self.assertEqual(report['parent_sha256'], self.parent_hash)
            self.assertEqual(report['status'], 'SHADOW_ONLY')
            self.assertEqual(active_parent(db), self.parent_hash)
            self.assertEqual(run_candidate(db, self.policy, self.now)['status'], 'HOLD')
            self.assertTrue(report['evaluation']['qualified'], report['evaluation'])
            approval = {
                **metadata(), 'schema': APPROVAL_SCHEMA, 'mode': 'research_shadow',
                'action': 'promote', 'tenant': self.policy['tenant'], 'context': self.policy['context'],
                'policy_sha256': sha(self.policy), 'from_sha256': self.parent_hash,
                'to_sha256': report['model_sha256'], 'operator': 'independent-owner',
                'reference': 'fixture-change', 'approved_at': self.now.isoformat(),
                'version': 1, 'report_sha256': sha(report),
            }
            path = self.path.parent / 'approval.json'
            path.touch(mode=0o600)
            path.write_text(canonical({**approval, 'mode': 'production'}))
            args = SimpleNamespace(command='promote', approval=path)
            with self.assertRaisesRegex(ValueError, 'shadow approval'):
                registry_command(db, self.policy, args, self.now)
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                db.execute("UPDATE candidate SET report='{}'")
                registry_command(db, self.policy, SimpleNamespace(command='inspect'), self.now)
            db.execute('UPDATE candidate SET report=?', (canonical(report),))
            path.write_text(canonical(approval))
            registry_command(db, self.policy, args, self.now)
            self.assertEqual(active_parent(db), report['model_sha256'])
            path.write_text(canonical({**approval, 'action': 'rollback',
                                       'from_sha256': report['model_sha256'], 'to_sha256': self.parent_hash}))
            registry_command(db, self.policy, SimpleNamespace(command='rollback', approval=path), self.now)
            self.assertEqual(active_parent(db), self.parent_hash)
            self.assertEqual(load_model(db, self.parent_hash), self.parent)
            path.write_text(canonical({**approval, 'action': 'rollback',
                                       'reference': 'attempt-forward-after-rollback'}))
            with self.assertRaisesRegex(ValueError, 'previous verified shadow checkpoint'):
                registry_command(db, self.policy, SimpleNamespace(command='rollback', approval=path), self.now)
            self.assertEqual(active_parent(db), self.parent_hash)

            real_dir = self.path.parent / 'real'
            real_dir.mkdir(mode=0o700)
            alias = self.path.parent / 'alias'
            alias.symlink_to(real_dir, target_is_directory=True)
            output = alias / 'nested' / 'checkpoint.json'
            with self.assertRaisesRegex(ValueError, 'checkpoint output parent'):
                registry_command(db, self.policy, SimpleNamespace(
                    command='restore', hash=self.parent_hash, output=output), self.now)
            self.assertFalse((real_dir / 'nested').exists())

    def test_held_batch_does_not_retry_or_contribute_replay(self):
        with transaction(self.path) as db:
            admit(db, self.policy, self.windows, self.reviews, self.now)
            with patch('bci_neural.qualification.evaluate', return_value={'qualified': False}):
                run_candidate(db, self.policy, self.now)
            state = run_candidate(db, self.policy, self.now)
            self.assertEqual((state['status'], state['new'], state['replay']), ('HOLD', 0, 0))

    def test_later_run_replays_qualified_history_and_excludes_withdrawn_rows(self):
        with transaction(self.path) as db:
            admit(db, self.policy, self.windows, self.reviews, self.now)
            first = run_candidate(db, self.policy, self.now)
            self.assertTrue(first['evaluation']['qualified'])
            _, _, _, _, later, reviews = fixtures(96)
            with patch('bci_neural.continuous.stamp', return_value=self.now):
                admit(db, self.policy, later[48:], reviews[48:], self.now)
            policy = {**self.policy, 'excluded_window_sha256': [self.windows[0]['sha256']]}
            next_time = self.now + timedelta(minutes=16)
            with patch('bci_neural.continuous.stamp', return_value=next_time):
                result = run_candidate(db, policy, next_time, dry_run=True)
            self.assertEqual((result['status'], result['new'], result['replay']), ('READY', 16, 15))

    def test_invalid_checkpoint_hash_holds_before_training(self):
        with transaction(self.path) as db:
            db.execute("UPDATE model SET body='{}' WHERE hash=?", (self.parent_hash,))
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                run_candidate(db, self.policy, self.now)
