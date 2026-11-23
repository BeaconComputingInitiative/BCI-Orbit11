# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
"""Transactional, research-only candidate pipeline for one local policy scope."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import resource
import sqlite3
import stat

from .admission import check_record, is_sha, sha, validate_policy
from .common import FEATURES, HEADER, SCHEMA, SEAL, canonical, digest, file_digest, parse_time
from .model import PREPROCESS, SIZES, bounded_replay, continue_training, validate_model

CONTRACT = 'bci.neural.native-continuation.v1'
MIN_NEW = 16
INTERVAL_SECONDS = 900
CAPACITY = 4096
MAX_FRESH = 256

DDL = """
CREATE TABLE IF NOT EXISTS scope (singleton INTEGER PRIMARY KEY CHECK(singleton=1), value TEXT);
CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY, content TEXT UNIQUE NOT NULL, split TEXT NOT NULL,
    role TEXT NOT NULL, payload TEXT NOT NULL, checksum TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS history (id TEXT PRIMARY KEY REFERENCES evidence(id), first_candidate TEXT);
CREATE TABLE IF NOT EXISTS model (hash TEXT PRIMARY KEY, body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS candidate (
    version INTEGER PRIMARY KEY, run TEXT UNIQUE NOT NULL, model_hash TEXT NOT NULL,
    parent TEXT NOT NULL, report TEXT NOT NULL, checksum TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit (
    seq INTEGER PRIMARY KEY, action TEXT NOT NULL, target TEXT NOT NULL,
    payload TEXT NOT NULL, checksum TEXT NOT NULL
);
"""


def stamp():
    return datetime.now(timezone.utc).replace(microsecond=0)


def metadata():
    return {'header': HEADER, 'developer_seal': SEAL}


def read_json(path, limit=2 * 1024 * 1024, expected=None, trusted=False):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError('input file must be regular')
        if trusted and (info.st_uid != os.getuid() or info.st_mode & 0o077):
            raise ValueError('operator input must be private and owned by the caller')
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('input exceeds byte limit')
    if expected is not None and digest(raw) != expected:
        raise ValueError('input file SHA-256 mismatch')
    return json.loads(raw)


@contextmanager
def transaction(state, readonly=False):
    path = Path(state)
    if path.is_symlink() or not path.parent.is_dir() or path.parent.stat().st_mode & 0o077:
        raise ValueError('registry requires an existing private state directory')
    if path.exists() and path.stat().st_mode & 0o077:
        raise ValueError('registry file must be private')
    if readonly:
        if not path.is_file():
            raise ValueError('registry is uninitialized')
        db = sqlite3.connect(path.absolute().as_uri() + '?mode=ro', timeout=0, uri=True)
    else:
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        os.close(fd)
        db = sqlite3.connect(path, timeout=0)
    try:
        db.execute('PRAGMA foreign_keys=ON')
        if not readonly:
            db.execute('PRAGMA synchronous=FULL')
            db.executescript(DDL)
        db.execute('BEGIN' if readonly else 'BEGIN IMMEDIATE')
        yield db
        db.commit()
    finally:
        db.close()


def bind_scope(db, policy, readonly=False):
    scope = canonical([policy[key] for key in ('organization', 'tenant', 'context', 'policy_id')])
    if not readonly:
        db.execute('INSERT OR IGNORE INTO scope VALUES (1,?)', (scope,))
    if db.execute('SELECT value FROM scope').fetchone() != (scope,):
        raise ValueError('registry organization, tenant, context or policy mismatch')


def append_event(db, action, target, detail):
    body = canonical({**metadata(), 'action': action, 'target': target,
                      'at': stamp().isoformat(), 'detail': detail})
    db.execute('INSERT INTO audit(action,target,payload,checksum) VALUES (?,?,?,?)',
               (action, target, body, digest(body.encode())))


def verified_json(body, expected):
    if digest(body.encode()) != expected:
        raise ValueError('registry payload SHA-256 mismatch')
    return json.loads(body)


def admit(db, policy, envelopes, reviews, now):
    validate_policy(policy, now)
    bind_scope(db, policy)
    if not 1 <= len(envelopes) <= 512 or len(reviews) != len(envelopes):
        raise ValueError('invalid admission batch size or review count')
    indexed = {review['window_sha256']: review for review in reviews}
    if len(indexed) != len(reviews):
        raise ValueError('duplicate evidence review')
    count = db.execute('SELECT COUNT(*) FROM evidence').fetchone()[0]
    inserted = 0
    for envelope in envelopes:
        record = check_record(policy, envelope, indexed[envelope['sha256']], now)
        role = record['review']['role']
        body = canonical(record)
        prior = db.execute('SELECT payload,checksum FROM evidence WHERE id=?', (record['id'],)).fetchone()
        if prior:
            verified_json(*prior)
            if prior[0] != body:
                raise ValueError('conflicting duplicate observation')
            continue
        if count + inserted >= CAPACITY:
            raise ValueError('registry capacity reached; records reserved for forensic retention')
        if db.execute('SELECT 1 FROM evidence WHERE split=? AND role<>?',
                      (record['split_sha256'], role)).fetchone():
            raise ValueError('feature duplicate crosses evaluation splits')
        db.execute('INSERT INTO evidence VALUES (?,?,?,?,?,?)',
                   (record['id'], record['content_sha256'], record['split_sha256'],
                    role, body, digest(body.encode())))
        inserted += 1
    if inserted:
        append_event(db, 'admit', sha(envelopes), {'count': inserted, 'policy_sha256': sha(policy)})
    return inserted


def save_model(db, model):
    body = canonical(model)
    model_hash = digest(body.encode())
    db.execute('INSERT OR IGNORE INTO model VALUES (?,?)', (model_hash, body))
    load_model(db, model_hash)
    return model_hash


def load_model(db, model_hash):
    row = db.execute('SELECT body FROM model WHERE hash=?', (model_hash,)).fetchone()
    if row is None:
        raise ValueError('unknown checkpoint')
    model = verified_json(row[0], model_hash)
    validate_model(model)
    return model


def enroll(db, policy, model, source_hash, approval_reference, baseline_through):
    validate_policy(policy, stamp())
    bind_scope(db, policy)
    validate_model(model)
    if model['context'] != policy['context'] or model.get('preprocess') != PREPROCESS:
        raise ValueError('incompatible legacy checkpoint')
    if not is_sha(source_hash) or not approval_reference.strip():
        raise ValueError('missing checkpoint pin or compatibility attestation')
    if db.execute("SELECT 1 FROM audit WHERE action='enroll'").fetchone():
        raise ValueError('predecessor already enrolled')
    cutoff = parse_time(baseline_through).isoformat()
    model_hash = save_model(db, model)
    append_event(db, 'enroll', model_hash, {'source_file_sha256': source_hash,
                 'contract': CONTRACT, 'model_code_sha256': code_hashes()['model.py'], 'approval_reference': approval_reference, 'baseline_through': cutoff})
    return model_hash


def active_parent(db):
    row = db.execute("""
        SELECT target,payload,checksum FROM audit
        WHERE action IN ('enroll','promote','rollback') ORDER BY seq DESC LIMIT 1
    """).fetchone()
    if row is None:
        raise ValueError('no independently pinned predecessor')
    target, body, expected = row
    event = verified_json(body, expected)
    if event['target'] != target or (event['detail']['contract'], event['detail']['model_code_sha256']) != (
            CONTRACT, code_hashes()['model.py']):
        raise ValueError('checkpoint lineage or compatibility mismatch')
    return target


def eligible(db, policy, now):
    rows = []
    for key, content, split, role, body, checksum, seen in db.execute("""
        SELECT e.*, CASE WHEN h.id IS NULL THEN NULL ELSE COALESCE(h.first_candidate,'held') END FROM evidence e LEFT JOIN history h ON e.id=h.id
        ORDER BY e.id
    """):
        record = verified_json(body, checksum)
        # Expiry and policy narrowing are scope changes, so the row is archived.
        if (datetime.fromisoformat(record['timestamp']).timestamp() <
                now.timestamp() - policy['retention_days'] * 86400 or
                policy['endpoints'].get(record['endpoint']) != policy['context'] or
                record['envelope']['sha256'] in policy.get('excluded_window_sha256', [])):
            continue
        rebuilt = check_record(policy, record['envelope'], record['review'], now)
        if (record != rebuilt or (key, content, split, role) !=
                (record['id'], record['content_sha256'], record['split_sha256'], record['review']['role'])):
            raise ValueError('registry evidence index mismatch')
        record['seen'] = seen
        rows.append(record)
    return rows


def code_hashes():
    return {path.name: file_digest(path) for path in sorted(Path(__file__).parent.glob('*.py'))}


def run_candidate(db, policy, now, dry_run=False):
    from .qualification import evaluate

    validate_policy(policy, now)
    bind_scope(db, policy, readonly=True)
    parent_hash = active_parent(db)
    parent = load_model(db, parent_hash)
    rows = eligible(db, policy, now)
    fresh = [r for r in rows if r['review']['role'] == 'fit' and r['seen'] is None][:MAX_FRESH]
    enrollment = db.execute("SELECT payload,checksum FROM audit WHERE action='enroll'").fetchone()
    cutoff = verified_json(*enrollment)['detail']['baseline_through']
    evaluation_rows = [r for r in rows if r['timestamp'] > cutoff]
    holdout = [r for r in evaluation_rows if r['review']['role'] == 'holdout'][:256]
    regression = [r for r in evaluation_rows if r['review']['role'] == 'regression'][:256]
    replay = bounded_replay((r for r in rows if r['review']['role'] == 'fit' and r['seen'] not in (None, 'held')),
                            {r['content_sha256'] for r in fresh})
    fit_reviewers = {r['review']['reviewer'] for r in fresh + replay}
    evaluation_reviewers = {r['review']['reviewer'] for r in holdout + regression}
    last = db.execute('SELECT report,checksum FROM candidate ORDER BY version DESC LIMIT 1').fetchone()
    manifest = {
        **metadata(), 'schema': 'bci.neural.continuous-dataset.v1',
        'policy_sha256': sha(policy), 'window_schema': SCHEMA, 'features': list(FEATURES),
        'fresh': [sha(r) for r in fresh], 'replay': [sha(r) for r in replay],
        'holdout': [sha(r) for r in holdout], 'regression': [sha(r) for r in regression],
    }
    config = {'seed': 440, 'epochs': 12, 'learning_rate': 0.002}
    code = code_hashes()
    run = sha([parent_hash, sha(manifest), code, config])
    reason = None
    if len(fresh) < MIN_NEW:
        reason = 'insufficient new verified benign observations'
    elif last and (now - datetime.fromisoformat(verified_json(*last)['completed_at'])).total_seconds() < INTERVAL_SECONDS:
        reason = 'minimum interval has not elapsed'
    elif fit_reviewers & evaluation_reviewers:
        reason = 'evaluation reviewers must be independent of fit reviewers'
    elif any(sum(r['review']['classification'] == 'BENIGN_VERIFIED' for r in split) < 16
             for split in (holdout, regression)):
        reason = 'independent evaluation sets lack verified benign coverage'
    if reason or dry_run:
        return {**metadata(), 'status': 'HOLD' if reason else 'READY', 'reason': reason,
                'parent_sha256': parent_hash, 'new': len(fresh), 'replay': len(replay),
                'holdout': len(holdout), 'regression': len(regression), 'run': run}
    started = stamp().isoformat()
    model = continue_training(parent, parent_hash, policy['context'],
                              [r['envelope']['window'] for r in fresh + replay], **config)
    model['approval_sha256'] = sha(policy)
    model['dataset_sha256'] = sha(manifest)
    model_hash = save_model(db, model)
    metrics = evaluate(parent, model, holdout, regression)
    completed = stamp()
    validate_policy(policy, completed)
    for record in fresh + replay + holdout + regression:
        check_record(policy, record['envelope'], record['review'], completed)
    report = {**metadata(), 'status': 'SHADOW_ONLY', 'contract': CONTRACT,
              'run': run, 'parent_sha256': parent_hash, 'model_sha256': model_hash,
              'dataset': manifest, 'dataset_sha256': sha(manifest), 'code_sha256': code,
              'config': config, 'architecture': list(SIZES), 'preprocess': PREPROCESS,
              'started_at': started, 'completed_at': completed.isoformat(), 'evaluation': metrics,
              'observation_ranges': {key: [min(r['timestamp'] for r in group),
                                          max(r['timestamp'] for r in group)] if group else []
                                     for key, group in (('fit', fresh + replay), ('holdout', holdout),
                                                        ('regression', regression))}}
    db.execute('INSERT INTO candidate(run,model_hash,parent,report,checksum) VALUES (?,?,?,?,?)',
               (run, model_hash, parent_hash, canonical(report), sha(report)))
    # Only independently qualified candidates contribute replay-eligible history.
    if metrics['qualified']:
        db.executemany('INSERT INTO history VALUES (?,?)', ((r['id'], run) for r in fresh))
    else:
        db.executemany('INSERT INTO history VALUES (?,NULL)', ((r['id'],) for r in fresh))
    append_event(db, 'candidate', model_hash, {'run': run, 'report_sha256': sha(report)})
    return report


def limits():
    for kind, cap in ((resource.RLIMIT_CPU, 30), (resource.RLIMIT_AS, 512 * 1024 * 1024)):
        _, hard = resource.getrlimit(kind)
        cap = min(cap, hard) if hard != resource.RLIM_INFINITY else cap
        resource.setrlimit(kind, (cap, cap))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--state', required=True)
    parser.add_argument('--policy', required=True)
    commands = parser.add_subparsers(dest='command', required=True)
    admission = commands.add_parser('admit')
    admission.add_argument('windows')
    admission.add_argument('reviews')
    enrollment = commands.add_parser('enroll')
    enrollment.add_argument('checkpoint')
    enrollment.add_argument('source_sha256')
    enrollment.add_argument('attestation')
    enrollment.add_argument('baseline_through')
    for name in ('run', 'dry-run', 'inspect'):
        commands.add_parser(name)
    for name in ('promote', 'rollback'):
        command = commands.add_parser(name)
        command.add_argument('approval')
    restore = commands.add_parser('restore')
    restore.add_argument('hash')
    restore.add_argument('output')
    args = parser.parse_args(argv)
    limits()
    import signal
    signal.alarm(60)
    try:
        now = stamp()
        policy = read_json(args.policy, trusted=True)
        validate_policy(policy, now)
        readonly = args.command in ('inspect', 'dry-run', 'restore')
        with transaction(args.state, readonly) as db:
            bind_scope(db, policy, readonly)
            if args.command == 'admit':
                result = {'admitted': admit(db, policy, read_json(args.windows), read_json(args.reviews, trusted=True), now)}
            elif args.command == 'enroll':
                result = {'model_sha256': enroll(db, policy,
                          read_json(args.checkpoint, expected=args.source_sha256),
                          args.source_sha256, args.attestation, args.baseline_through)}
            elif args.command in ('run', 'dry-run'):
                result = run_candidate(db, policy, now, args.command == 'dry-run')
            else:
                from .qualification import registry_command
                result = registry_command(db, policy, args, now)
            if not readonly:
                current_policy = read_json(args.policy, trusted=True)
                validate_policy(current_policy, stamp())
                if sha(current_policy) != sha(policy):
                    raise ValueError('policy changed during transaction')
        print(canonical({**metadata(), **result}))
        return 0
    except (ValueError, TypeError, KeyError, OverflowError, AttributeError, OSError, sqlite3.Error) as exc:
        parser.exit(3, f'HOLD: {exc}\n')
    finally:
        signal.alarm(0)


if __name__ == '__main__':
    main()
