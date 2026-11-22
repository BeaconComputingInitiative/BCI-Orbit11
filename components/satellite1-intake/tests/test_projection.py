# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: recorded in components/satellite1-intake/SHA256SUMS
import hashlib
import json
import sys
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orbit11_receiver import IntakeDatabase, ValidationError, init_state
from projection import projection_bytes, write_preview


def event(kind='GEOLOCATION', facts=None, eid=None, timestamp=None):
    obj = {'initiative': 'BEACON COMPUTING INITIATIVE',
           'developer_seal': 'CJB-DEV-2026', 'schema': 'satellite1.telemetry.v1-candidate',
           'event_id': eid or str(uuid4()), 'timestamp_utc': timestamp or datetime.now(timezone.utc).isoformat(),
           'kind': kind, 'facts': facts if facts is not None else {'test_only': True}}
    base = json.dumps(obj, separators=(',', ':'), ensure_ascii=False).encode()
    obj['record_sha256'] = hashlib.sha256(base).hexdigest()
    return json.dumps(obj, separators=(',', ':'), ensure_ascii=False).encode() + b'\n'

class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name)/'q'
        with redirect_stdout(StringIO()): init_state(self.state)
        self.db = IntakeDatabase(self.state)
    def accept(self, *lines):
        data = b''.join(lines)
        return self.db.accept(data, hashlib.sha256(data).hexdigest())

    def test_redacts_sensitive_location_and_cell_identifiers(self):
        self.accept(event(facts={'latitude': 37.770000, 'longitude': -122.420000,
                                 'cell_id': 'CELL_PRIVATE_SECRET_9321', 'ssid': 'PRIVATE_WIFI_SENTINEL'}))
        data = projection_bytes(self.state)
        self.assertIn(b'QUARANTINED_UNCORROBORATED', data)
        for secret in (b'37.77', b'-122.42', b'CELL_PRIVATE', b'PRIVATE_WIFI'):
            self.assertNotIn(secret, data)
        item = json.loads(data)
        self.assertFalse(item['approved_for_training'])
        self.assertFalse(item['response_authorized'])
        self.assertEqual(item['parallax']['correlation_status'], 'UNVERIFIED')

    def test_assessment_is_not_a_confirmed_attack(self):
        self.accept(event('CELL_RISK_ASSESSMENT', facts={
            'classification': 'SUSPECTED_ROGUE_CELL', 'risk_score': 5,
            'reason_codes': ['LTE_NR_TO_2G_DOWNGRADE', 'MADE_UP_REASON', 'SIM_HOME_PLMN_DISAGREEMENT'],
            'home_plmn': 'PRIVATE_PLNM'}))
        item = json.loads(projection_bytes(self.state))
        assessment = item['parallax']['assessment']
        self.assertEqual(assessment['classification'], 'SUSPECTED_ROGUE_CELL')
        self.assertNotIn('MADE_UP_REASON', str(assessment))
        self.assertNotIn('PRIVATE_PLNM', str(item))
        self.assertEqual(item['apogee']['severity'], 'info')
        self.assertEqual(item['trust'], 'QUARANTINED_UNCORROBORATED')

    def test_rejects_tampered_stored_digest(self):
        self.accept(event())
        with self.db._db() as con:
            con.execute('UPDATE quarantine_events SET record_hash=?', ('f'*64,))
        with self.assertRaisesRegex(ValidationError, 'digest mismatch'):
            projection_bytes(self.state)

    def test_preview_writes_exclusive_file_no_overwrite(self):
        self.accept(event())
        target = Path(self.temp.name)/'review.jsonl'
        count, digest = write_preview(self.state, target)
        self.assertEqual(count, 1)
        self.assertEqual(hashlib.sha256(target.read_bytes()).hexdigest(), digest)
        with self.assertRaises(FileExistsError): write_preview(self.state, target)

    def test_unrecognized_classification_stays_unverified(self):
        self.accept(event('CELL_RISK_ASSESSMENT', facts={'classification':'KNOWN_EVIL','risk_score':999}))
        obj = json.loads(projection_bytes(self.state))
        self.assertEqual(obj['parallax']['assessment']['classification'], 'NOT_ASSESSED')
        self.assertIsNone(obj['parallax']['assessment']['score'])

    def test_verified_telemetry_sample_wire_format(self):
        self.accept(event('CELL_SERVING_CHANGED', facts={'source':'android','cell_id':'SENSITIVE'}))
        self.assertEqual(json.loads(projection_bytes(self.state))['source_kind'],'CELL_SERVING_CHANGED')

if __name__ == '__main__':unittest.main()
