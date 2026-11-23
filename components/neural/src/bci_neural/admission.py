# BEACON COMPUTING INITIATIVE | Developer Seal: CJB-DEV-2026
"""Local trusted-operator policy and independently reviewed evidence."""
import re
from datetime import datetime, timedelta, timezone

from .common import COVERAGE, FEATURES, HEADER, SCHEMA, SEAL, canonical, digest, parse_time, validate_window

POLICY = 'bci.neural.enterprise-policy.v1'
REVIEW = 'bci.neural.evidence-review.v1'
CLASSES = {'BENIGN_VERIFIED', 'INCIDENT_VERIFIED', 'UNRESOLVED', 'QUARANTINED'}
ROLES = {'fit', 'holdout', 'regression'}


def sha(value):
    return digest(canonical(value).encode())


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_.-]{1,150}', value)


def is_sha(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value)


def signed_shape(obj, schema):
    return obj.get('schema') == schema and obj.get('header') == HEADER and obj.get('developer_seal') == SEAL


def validate_policy(policy, now):
    if not signed_shape(policy, POLICY) or policy.get('state') != 'effective':
        raise ValueError('policy missing, invalid or revoked')
    for key in ('organization', 'tenant', 'context', 'authorization_reference', 'policy_id'):
        if not identifier(policy.get(key)):
            raise ValueError('invalid policy identity or context')
    if not parse_time(policy['effective_from']) <= now < parse_expiry(policy['expires_at']):
        raise ValueError('policy outside effective interval')
    if policy.get('identity_mode') != 'local_operator_fixture':
        raise ValueError('unsupported identity mode')
    if policy.get('features') != list(FEATURES) or policy.get('window_schema') != SCHEMA:
        raise ValueError('policy must authorize the ordered native feature schema')
    if policy.get('uses') != ['normal_baseline', 'candidate_evaluation']:
        raise ValueError('policy must authorize both pipeline uses')
    endpoints = policy.get('endpoints')
    if not isinstance(endpoints, dict) or not 1 <= len(endpoints) <= 500:
        raise ValueError('missing or oversized endpoint mapping')
    if any(not identifier(endpoint) or not identifier(context) for endpoint, context in endpoints.items()):
        raise ValueError('invalid endpoint mapping')
    exclusions = policy.get('excluded_window_sha256', [])
    if (not isinstance(exclusions, list) or len(exclusions) > 4096 or
            any(not is_sha(value) for value in exclusions)):
        raise ValueError('invalid policy evidence exclusion list')
    days = policy.get('retention_days')
    if type(days) is not int or not 1 <= days <= 365:
        raise ValueError('invalid retention period')


def parse_expiry(value):
    stamp = datetime.fromisoformat(value)
    if stamp.tzinfo is None:
        raise ValueError('expiry requires an offset')
    return stamp.astimezone(timezone.utc)


def check_record(policy, envelope, review, now):
    if set(envelope) != {'tenant', 'endpoint', 'window', 'sha256'}:
        raise ValueError('invalid envelope schema')
    window = envelope['window']
    if set(window) != {'header', 'developer_seal', 'schema', 'ts', 'context',
                       'features', 'trust', 'coverage', 'gaps', 'source'}:
        raise ValueError('unexpected window fields')
    if not identifier(window['source']):
        raise ValueError('invalid window source identifier')
    timestamp = validate_window(window)
    endpoint = envelope.get('endpoint')
    if (envelope.get('tenant') != policy['tenant'] or not identifier(endpoint) or
            policy['endpoints'].get(endpoint) != window['context'] or
            window['context'] != policy['context']):
        raise ValueError('tenant, endpoint or context mismatch')
    if timestamp < now - timedelta(days=policy['retention_days']):
        raise ValueError('window outside authorized retention')
    payload = {key: envelope[key] for key in ('tenant', 'endpoint', 'window')}
    actual = sha(payload)
    if actual in policy.get('excluded_window_sha256', []):
        raise ValueError('policy has withdrawn this evidence')
    if envelope.get('sha256') != actual or review.get('window_sha256') != actual:
        raise ValueError('evidence SHA-256 mismatch')
    if set(review) != {'header', 'developer_seal', 'schema', 'tenant', 'window_sha256',
                       'reviewed_at', 'classification', 'role', 'reviewer', 'evidence_sha256'}:
        raise ValueError('unexpected review fields')
    if not signed_shape(review, REVIEW) or review.get('tenant') != policy['tenant']:
        raise ValueError('invalid review provenance')
    if not identifier(review.get('reviewer')) or not is_sha(review.get('evidence_sha256')):
        raise ValueError('missing independent evidence reference')
    if not timestamp <= parse_time(review['reviewed_at']) <= now:
        raise ValueError('invalid review chronology')
    classification, role = review.get('classification'), review.get('role')
    if classification not in CLASSES or role not in ROLES:
        raise ValueError('invalid evidence classification or dataset role')
    if window['trust'] not in {'approved_candidate', 'synthetic_demo'}:
        raise ValueError('window has no approved provenance')
    if classification == 'BENIGN_VERIFIED' and (set(window['coverage']) != COVERAGE or window['gaps']):
        raise ValueError('incomplete benign observation')
    if classification != 'BENIGN_VERIFIED' and role == 'fit':
        raise ValueError('fit requires independently verified benign evidence')
    return {
        'id': sha([policy['tenant'], endpoint, timestamp.isoformat()]),
        'content_sha256': sha([window['context'], timestamp.isoformat(), window['features']]),
        'split_sha256': sha([float(window['features'][feature]) for feature in FEATURES]),
        'endpoint': endpoint,
        'timestamp': timestamp.isoformat(),
        'envelope': envelope,
        'review': review,
    }
