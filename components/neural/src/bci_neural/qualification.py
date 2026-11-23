# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
"""Independent reconstruction, drift and research registry gates."""
from pathlib import Path
import statistics

from .admission import is_sha, sha, signed_shape
from .common import parse_time, write_hashed
from .model import loss_and_contrib, standardized, vector
from .continuous import (CONTRACT, active_parent, append_event, code_hashes, eligible,
                         load_model, metadata, read_json, verified_json)

APPROVAL_SCHEMA = 'bci.neural.registry-approval.v1'
BOUNDS = {'relative_mse': 1.05, 'alert_rate_delta': 0.05, 'mean_feature_drift': 2,
          'incident_recall_drop': 0}


def measurements(model, records):
    errors = []
    incidents = []
    predicted = []
    for record in records:
        classification = record['review']['classification']
        if classification not in ('BENIGN_VERIFIED', 'INCIDENT_VERIFIED'):
            continue
        values = standardized(vector(record['envelope']['window']), model['means'], model['stds'])
        mse, _ = loss_and_contrib(model['layers'], values)
        alert = mse >= model['anomaly_threshold']
        incident = classification == 'INCIDENT_VERIFIED'
        incidents.append(incident)
        predicted.append(alert)
        if not incident:
            errors.append(mse)
    false_alerts = sum(alert and not incident for alert, incident in zip(predicted, incidents))
    result = {'benign': len(errors), 'incident': sum(incidents),
              'benign_mse': statistics.mean(errors), 'benign_alert_rate': false_alerts / len(errors)}
    if sum(incidents) >= 16:
        tp = sum(alert and incident for alert, incident in zip(predicted, incidents))
        result.update(incident_recall=tp / sum(incidents),
                      incident_precision=tp / sum(predicted) if sum(predicted) else None)
    return result


def evaluate(parent, candidate, holdout, regression):
    results = {}
    failures = []
    for role, rows in (('holdout', holdout), ('regression', regression)):
        baseline, proposed = (measurements(model, rows) for model in (parent, candidate))
        benign = [vector(r['envelope']['window']) for r in rows
                  if r['review']['classification'] == 'BENIGN_VERIFIED']
        drift = max(abs(statistics.mean(column) - mean) / std
                    for column, mean, std in zip(zip(*benign), parent['means'], parent['stds']))
        delta = proposed['benign_mse'] - baseline['benign_mse']
        results[role] = {'parent': baseline, 'candidate': proposed, 'benign_mse_delta': delta,
                         'max_mean_feature_drift_stddev': drift, 'reviewed': len(rows),
                         'distinct_endpoints': len({r['endpoint'] for r in rows}),
                         'full_coverage_benign': len(benign)}
        if (proposed['benign_mse'] > baseline['benign_mse'] * BOUNDS['relative_mse'] + 1e-12 or
                proposed['benign_alert_rate'] > baseline['benign_alert_rate'] + BOUNDS['alert_rate_delta'] or
                drift > BOUNDS['mean_feature_drift'] or
                proposed.get('incident_recall', 0) < baseline.get('incident_recall', 0)):
            failures.append(role + ' exceeded regression or drift bounds')
    if results['holdout']['benign_mse_delta'] >= -1e-9:
        failures.append('holdout reconstruction did not improve')
    return {'qualified': not failures, 'failures': failures, 'bounds': BOUNDS, **results}


def registry_candidate(db, version, expected):
    row = db.execute('SELECT model_hash,parent,report,checksum FROM candidate WHERE version=?',
                     (version,)).fetchone()
    if not row:
        raise ValueError('unknown candidate version')
    target, parent, body, checksum = row
    if checksum != expected:
        raise ValueError('candidate report differs from approval pin')
    report = verified_json(body, checksum)
    checkpoint = load_model(db, target)
    if (report['model_sha256'] != target or report['parent_sha256'] != parent or
            checkpoint['parent_sha256'] != parent or report['contract'] != CONTRACT or
            sha(report['dataset']) != report['dataset_sha256'] or
            checkpoint['dataset_sha256'] != report['dataset_sha256']):
        raise ValueError('candidate lineage mismatch')
    return report


def check_approval(approval, policy, action, current, now):
    if (not signed_shape(approval, APPROVAL_SCHEMA) or approval.get('action') != action or
            approval.get('tenant') != policy['tenant'] or approval.get('context') != policy['context'] or
            approval.get('policy_sha256') != sha(policy) or approval.get('from_sha256') != current or
            approval.get('mode') != 'research_shadow' or not is_sha(approval.get('to_sha256')) or
            not isinstance(approval.get('operator'), str) or not approval['operator'].strip() or
            not isinstance(approval.get('reference'), str) or not approval['reference'].strip()):
        raise ValueError('invalid or out-of-scope shadow approval')
    age = (now - parse_time(approval['approved_at'])).total_seconds()
    if not 0 <= age <= 86400:
        raise ValueError('approval outside its 24-hour validity')


def registry_command(db, policy, args, now):
    current = active_parent(db)
    current_model = load_model(db, current)
    if args.command == 'inspect':
        candidates = []
        for version, checksum in db.execute('SELECT version,checksum FROM candidate ORDER BY version'):
            report = registry_candidate(db, version, checksum)
            candidates.append({'version': version, 'report_sha256': checksum,
                               'model_sha256': report['model_sha256'], 'parent_sha256': report['parent_sha256'],
                               'qualified': report['evaluation']['qualified'], 'status': 'SHADOW_ONLY'})
        counts = {}
        for record in eligible(db, policy, now):
            label = record['review']['classification']
            counts[label] = counts.get(label, 0) + 1
        return {'shadow_parent_sha256': current, 'eligible_classifications': counts, 'candidates': candidates}
    if args.command == 'restore':
        model = load_model(db, args.hash)
        output = Path(args.output)
        if output.parent.absolute() != output.parent.resolve():
            raise ValueError('refusing symlink or non-canonical checkpoint output parent')
        return {'checkpoint_file_sha256': write_hashed(output, model), 'model_sha256': args.hash}

    approval = read_json(args.approval, trusted=True)
    check_approval(approval, policy, args.command, current, now)
    target = approval['to_sha256']
    if target == current:
        raise ValueError('shadow pointer already at target')
    if db.execute("SELECT 1 FROM audit WHERE json_extract(payload,'$.detail.approval_sha256')=?",
                  (sha(approval),)).fetchone():
        raise ValueError('approval already consumed')
    load_model(db, target)
    if args.command == 'promote':
        report = registry_candidate(db, approval['version'], approval['report_sha256'])
        if (report['model_sha256'] != target or report['parent_sha256'] != current or
                report['code_sha256'] != code_hashes() or not report['evaluation']['qualified'] or
                report['dataset']['policy_sha256'] != sha(policy)):
            raise ValueError('candidate qualification, policy, code or rollback pin mismatch')
        observed = set()
        reviewers = set()
        for record in eligible(db, policy, now):
            record.pop('seen')
            observed.add(sha({**record, 'seen': None}))
            first = db.execute('SELECT first_candidate FROM history WHERE id=?', (record['id'],)).fetchone()
            if first and first[0]:
                observed.add(sha({**record, 'seen': first[0]}))
            reviewers.add(record['review']['reviewer'])
        if approval['operator'] in reviewers:
            raise ValueError('promotion operator must be independent of evidence reviewers')
        if any(not set(report['dataset'][k]) <= observed for k in ('fresh','replay','holdout','regression')):
            raise ValueError('dataset authorization or retention changed')
    else:
        previous = db.execute("""
            SELECT target,payload,checksum FROM audit
            WHERE action IN ('enroll','promote','rollback') ORDER BY seq DESC LIMIT 1 OFFSET 1
        """).fetchone()
        if (target != current_model.get('parent_sha256') or previous is None or
                previous[0] != target or verified_json(*previous[1:])['target'] != target):
            raise ValueError('rollback requires the previous verified shadow checkpoint')
    append_event(db, args.command, target, {'contract': CONTRACT, 'model_code_sha256': code_hashes()['model.py'],
                 'from_sha256': current,
                 'approval_sha256': sha(approval), 'approval': approval})
    return {**metadata(), 'status': 'SHADOW_ONLY', 'shadow_parent_sha256': target}
