# BEACON COMPUTING INITIATIVE
# Developer Seal: CJB-DEV-2026
# SHA-256: recorded in components/satellite1-intake/SHA256SUMS
import hashlib
import sys
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orbit11_receiver import IntakeDatabase, init_state
from projection import projection_bytes
from test_projection import event
from bridge import bridge, Hold, CONFIRM_PHRASE

class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name)/'state'
        self.host = Path(self.temp.name)/'host'
        with redirect_stdout(StringIO()): init_state(self.state)
        self.db = IntakeDatabase(self.state)
        msg = event('CELL_SERVING_CHANGED',facts={'cell_id':'SECRET_ID'})
        self.db.accept(msg,hashlib.sha256(msg).hexdigest())
        self.digest = hashlib.sha256(projection_bytes(self.state)).hexdigest()

    def test_requires_approval_and_digest(self):
        r=bridge(self.state,self.host,'','',False)
        self.assertEqual(r['status'],'DRY_RUN')
        self.assertFalse(self.host.exists())
        with self.assertRaises(Hold): bridge(self.state,self.host,'00'*32,CONFIRM_PHRASE,True)
        with self.assertRaises(Hold): bridge(self.state,self.host,self.digest,'BAD',True)

    def test_atomic_dedup_with_chain_integrity(self):
        first=bridge(self.state,self.host,self.digest,CONFIRM_PHRASE,True)
        self.assertEqual(first['imported'],1)
        second=bridge(self.state,self.host,self.digest,CONFIRM_PHRASE,True)
        self.assertEqual(second['imported'],0)
        self.assertEqual(second['duplicates'],1)
        from bci_orbital.store import Store
        s=Store(self.host)
        try:
            verified, count, bad=s.verify_chain()
            self.assertTrue(verified,(count,bad))
            self.assertEqual(count,1)
            entry=s.recent(1)[0]
            self.assertNotIn('SECRET_ID',entry['data'])
            self.assertEqual(entry['severity'],'info')
            self.assertEqual(entry['kind'],'satellite1-review-metadata')
        finally:s.close()

    def test_armed_host_is_denied(self):
        from bci_orbital.store import Store
        s=Store(self.host);s.set_control('response_mode','armed');s.close()
        with self.assertRaisesRegex(Hold,'response_mode'):
            bridge(self.state,self.host,self.digest,CONFIRM_PHRASE,True)

    def test_preexisting_corrupt_chain_denied(self):
        from bci_orbital.store import Store
        s=Store(self.host);s.event('ctx-test','test','info',{'ok':True})
        s.con.execute("UPDATE events SET entry_hash=?", ('b'*64,));s.con.commit();s.close()
        with self.assertRaisesRegex(Hold,'chain failed'):
            bridge(self.state,self.host,self.digest,CONFIRM_PHRASE,True)

if __name__ == '__main__':unittest.main()
