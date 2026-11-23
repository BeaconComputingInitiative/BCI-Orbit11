# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
"""Exercise the public continuous-learning CLI with sealed synthetic fixtures."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from bci_neural.common import canonical, write_hashed
from bci_neural.admission import sha
from bci_neural.qualification import APPROVAL_SCHEMA
from bci_neural.continuous import metadata
from test_enterprise import fixtures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--endpoints', type=int, choices=(50, 100, 150, 200), default=50)
    args = parser.parse_args()
    root = args.output
    root.mkdir(mode=0o700)
    now, policy, parent, cutoff, windows, reviews = fixtures(args.endpoints * 2, args.endpoints)
    artifacts = {'policy': policy, 'parent': parent, 'windows': windows, 'reviews': reviews}
    pins = {name: write_hashed(root / f'{name}.json', value) for name, value in artifacts.items()}

    def command(*params):
        output = subprocess.check_output([
            sys.executable, '-B', '-m', 'bci_neural.continuous', '--state', str(root / 'registry.sqlite'),
            '--policy', str(root / 'policy.json'), *map(str, params),
        ], text=True)
        return json.loads(output)

    enrollment = command('enroll', root / 'parent.json', pins['parent'], 'synthetic-oracle', cutoff)
    admission = command('admit', root / 'windows.json', root / 'reviews.json')
    ready = command('dry-run')
    candidate = command('run')
    state = command('inspect')
    restore = command('restore', candidate['model_sha256'], root / 'candidate.json')
    approval = {
        **metadata(), 'schema': APPROVAL_SCHEMA, 'mode': 'research_shadow',
        'action': 'promote', 'tenant': policy['tenant'], 'context': policy['context'],
        'policy_sha256': sha(policy), 'from_sha256': enrollment['model_sha256'],
        'to_sha256': candidate['model_sha256'], 'operator': 'independent-fixture-owner',
        'reference': 'synthetic-exercise', 'approved_at': now.isoformat(),
        'version': 1, 'report_sha256': sha(candidate),
    }
    if candidate['evaluation']['qualified']:
        write_hashed(root / 'promotion.json', approval)
        promoted = command('promote', root / 'promotion.json')
        write_hashed(root / 'rollback.json', {
            **approval, 'action': 'rollback', 'from_sha256': promoted['shadow_parent_sha256'],
            'to_sha256': enrollment['model_sha256'],
        })
        rolled_back = command('rollback', root / 'rollback.json')
    else:
        promoted = rolled_back = None
    assert state['shadow_parent_sha256'] == enrollment['model_sha256']
    result = {**metadata(), 'synthetic_endpoints': args.endpoints,
              'input_file_sha256': pins, 'enrollment': enrollment, 'admission': admission,
              'dry_run': ready, 'candidate': candidate, 'registry': state,
              'restore': restore, 'promoted': promoted, 'rolled_back': rolled_back}
    print(canonical({**metadata(), 'summary_sha256': write_hashed(root / 'summary.json', result),
                     'parent_sha256': enrollment['model_sha256'],
                     'model_sha256': candidate['model_sha256'],
                     'dataset_sha256': candidate['dataset_sha256'],
                     'qualified': candidate['evaluation']['qualified']}))


if __name__ == '__main__':
    main()
