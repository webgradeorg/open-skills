"""ASTRA local file-based handoff and independent-review gate.

No LLM/provider invocation and no execution of untrusted repo commands.
Evidence is human/evaluator supplied and must not be represented as authenticated.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1
PHASES = ('baseline', 'plan', 'submission', 'evaluation', 'approval')
WEIGHTS = {'functional': 35, 'security': 20, 'testing': 20, 'maintainability': 15, 'operations': 10}
IDENTIFIER = re.compile(r'^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}$')
ALLOWED_KINDS = {'positive', 'negative', 'boundary', 'regression'}
MAX_BYTES = 1_000_000


class HandoffError(ValueError):
    pass


def _digest(value: Any) -> str:
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def _load(path: Path) -> Any:
    if path.is_symlink() or not path.is_file():
        raise HandoffError(f'Not a regular file: {path}')
    if path.stat().st_size > MAX_BYTES:
        raise HandoffError(f'File too large: {path}')
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise HandoffError(f'Invalid JSON in {path}: {exc}') from exc


def _read_text(path: Path) -> str:
    if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise HandoffError(f'Missing, unsafe, or oversized requirements file: {path}')
    text = path.read_text(encoding='utf-8')
    if not text.strip():
        raise HandoffError('Requirements must not be empty')
    return text


def _require_id(value: Any, what: str) -> str:
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise HandoffError(f'{what} must be an ID of 1-80 characters (alphanumerics, _, ., -)')
    return value


def _assert(condition: bool, message: str) -> None:
    if not condition:
        raise HandoffError(message)


def _session(directory: Path, task_id: str) -> Path:
    return directory / _require_id(task_id, 'task ID')


def _read_stage(session: Path, phase: str, previous: str | None) -> tuple[dict, str]:
    data = _load(session / f'{phase}.json')
    _assert(isinstance(data, dict) and set(data) == {'payload', 'previous_sha256', 'sha256', 'schema_version'}, f'{phase}: invalid envelope')
    _assert(data['schema_version'] == SCHEMA_VERSION, f'{phase}: unknown schema')
    _assert(data['previous_sha256'] == previous, f'{phase}: chain mismatch (previous hash)')
    actual = _digest({'phase': phase, 'schema_version': SCHEMA_VERSION, 'previous_sha256': previous, 'payload': data['payload']})
    _assert(data['sha256'] == actual, f'{phase}: altered or corrupt payload')
    _assert(isinstance(data['payload'], dict), f'{phase}: payload must be an object')
    return data['payload'], actual


def _verify(session: Path) -> tuple[dict[str, dict], str | None]:
    _assert(session.is_dir() and not session.is_symlink(), 'Task does not exist or is unsafe')
    stages: dict[str, dict] = {}
    previous = None
    gap = False
    for phase in PHASES:
        path = session / f'{phase}.json'
        if not path.exists():
            gap = True
            continue
        _assert(not gap, f'Out-of-order stage: {phase}')
        stages[phase], previous = _read_stage(session, phase, previous)
    _assert('baseline' in stages, 'Task is missing baseline')
    return stages, previous


def _write_stage(session: Path, phase: str, payload: dict, previous: str | None) -> None:
    _assert((session / f'{phase}.json').exists() is False, f'{phase} already exists (immutable stage)')
    envelope = {'schema_version': SCHEMA_VERSION, 'payload': payload, 'previous_sha256': previous}
    envelope['sha256'] = _digest({'phase': phase, **envelope})
    fd, temp_path = tempfile.mkstemp(prefix='.pending-', dir=session)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            json.dump(envelope, out, indent=2, sort_keys=True, ensure_ascii=False)
            out.write('\n')
            out.flush()
            os.fsync(out.fileno())
        if (session / f'{phase}.json').exists():
            raise HandoffError(f'{phase} already exists')
        os.replace(temp_path, session / f'{phase}.json')
    finally:
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def _validate_criteria(criteria: Any) -> None:
    _assert(isinstance(criteria, list) and len(criteria) > 0, 'Criteria must be a nonempty list')
    ids = set()
    for c in criteria:
        _assert(isinstance(c, dict) and set(c) == {'id', 'text', 'mandatory'}, 'Each criterion needs id, text, mandatory')
        name = _require_id(c['id'], 'criterion ID')
        _assert(name not in ids, f'Duplicate criterion ID: {name}')
        ids.add(name)
        _assert(isinstance(c['text'], str) and c['text'].strip(), f'{name}: empty text')
        _assert(type(c['mandatory']) is bool, f'{name}: mandatory must be boolean')


def _validate_plan(plan: dict, baseline: dict) -> None:
    _assert(plan.get('evaluator_id') == baseline['evaluator_id'], 'Plan evaluator must match baseline')
    _require_id(plan.get('agent_session'), 'evaluator agent_session')
    tests = plan.get('tests')
    _assert(isinstance(tests, list) and len(tests) >= 3, 'Plan requires at least 3 evaluator-authored tests')
    allowed_criteria = {c['id'] for c in baseline['criteria']}
    seen = set()
    kinds = set()
    for case in tests:
        _assert(isinstance(case, dict) and set(case) == {'id','criterion_id','kind','description','method'}, 'Test must have id, criterion_id, kind, description and method')
        tid = _require_id(case['id'], 'test ID')
        _assert(tid not in seen, f'Duplicate test ID: {tid}')
        seen.add(tid)
        _assert(case['criterion_id'] in allowed_criteria, f'{tid}: unknown acceptance criterion')
        _assert(case['kind'] in ALLOWED_KINDS, f'{tid}: unknown test type')
        kinds.add(case['kind'])
        for field in ('description', 'method'):
            _assert(isinstance(case[field], str) and case[field].strip(), f'{tid}: missing {field}')
    _assert({'negative', 'regression'} <= kinds, 'Independent test plan needs negative and regression tests')
    for item in baseline['criteria']:
        if item['mandatory']:
            _assert(any(t['criterion_id'] == item['id'] for t in tests), f"Mandatory criterion has no tests: {item['id']}")


def _validate_submission(sub: dict, baseline: dict, plan: dict) -> None:
    _assert(sub.get('implementer_id') == baseline['implementer_id'], 'Submission author mismatch')
    session = _require_id(sub.get('agent_session'), 'implementer agent_session')
    _assert(session != plan['agent_session'], 'Implementer and evaluator cannot declare the same session')
    _assert(isinstance(sub.get('revision'), str) and sub['revision'].strip(), 'Missing repository revision')
    files = sub.get('changed_files')
    _assert(isinstance(files, list) and all(isinstance(f, str) and f.strip() for f in files), 'changed_files must be a list of paths')
    _assert(isinstance(sub.get('summary'), str) and sub['summary'].strip(), 'Missing change summary')


def calculate_grade(evaluation: dict, stages: dict[str, dict]) -> dict:
    baseline, plan, sub = (stages[p] for p in ('baseline', 'plan', 'submission'))
    _assert(evaluation.get('evaluator_id') == baseline['evaluator_id'], 'Evaluation author mismatch')
    _assert(evaluation.get('agent_session') == plan['agent_session'], 'Evaluation session must match frozen plan')
    _assert(evaluation['agent_session'] != sub['agent_session'], 'Cannot evaluate own implementation in the same session')
    _assert(evaluation.get('reviewed_revision') == sub['revision'], 'Reviewed revision differs from submitted revision')
    results = evaluation.get('test_results')
    _assert(isinstance(results, list), 'test_results must be a list')
    planned = {t['id']: t for t in plan['tests']}
    _assert({r.get('id') for r in results if isinstance(r, dict)} == set(planned) and len(results) == len(planned), 'Results must cover each frozen test exactly once')
    statuses = {}
    for r in results:
        _assert(isinstance(r, dict) and set(r) == {'id', 'status', 'evidence'}, 'Each test result needs id, status, evidence')
        _assert(r['status'] in {'PASS','FAIL','SKIP'}, f"{r['id']}: invalid status")
        _assert(isinstance(r['evidence'], str) and r['evidence'].strip(), f"{r['id']}: empty evidence")
        statuses[r['id']] = r['status']
    dimensions = evaluation.get('dimensions')
    _assert(isinstance(dimensions, dict) and set(dimensions) == set(WEIGHTS), 'All five fixed rubric dimensions are required')
    scores = {}
    unassessed = []
    for key in WEIGHTS:
        item = dimensions[key]
        _assert(isinstance(item, dict) and set(item) == {'score', 'evidence'}, f'{key}: expected score and evidence')
        _assert(isinstance(item['evidence'], str) and item['evidence'].strip(), f'{key}: missing evidence')
        score = item['score']
        _assert(score is None or (type(score) is int and 0 <= score <= 4), f'{key}: score must be integer 0-4 or null')
        if score is None:
            unassessed.append(key)
        else:
            scores[key] = score
    blockers = evaluation.get('blockers')
    _assert(isinstance(blockers, list) and all(isinstance(v, str) and v.strip() for v in blockers), 'blockers must be a list of nonempty strings')
    isolation = evaluation.get('isolation')
    _assert(isinstance(isolation, dict) and set(isolation) == {'fresh_checkout', 'separate_context', 'independent_test_authorship'}, 'Missing isolation attestations')
    _assert(all(type(v) is bool for v in isolation.values()), 'Isolation attestations must be boolean')
    _assert(isinstance(evaluation.get('review_notes'), str) and evaluation['review_notes'].strip(), 'Review notes required')
    mandatory = {c['id'] for c in baseline['criteria'] if c['mandatory']}
    mandatory_failed = any(t['criterion_id'] in mandatory and statuses[t['id']] != 'PASS' for t in plan['tests'])
    any_failed = any(status == 'FAIL' for status in statuses.values())
    skipped = any(status == 'SKIP' for status in statuses.values())
    score = None if unassessed else round(sum(WEIGHTS[k] * v / 4 for k, v in scores.items()), 2)
    if blockers or mandatory_failed or (score is not None and score < 75) or any_failed:
        decision = 'FAIL'
    elif skipped or unassessed:
        decision = 'INCONCLUSIVE'
    elif not all(isolation.values()):
        decision = 'CONDITIONAL'
    elif score is not None and score >= 90:
        decision = 'PASS'
    else:
        decision = 'CONDITIONAL'
    return {
        'decision': decision, 'score': score, 'blockers': blockers,
        'mandatory_failed': mandatory_failed, 'skipped': skipped, 'unassessed': unassessed,
        'independence': 'attested-only; not cryptographically verified',
        'release_authorized': False,
    }


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs-dir', type=Path, default=Path('.astra-runs'), help='Local task records (never upload secrets)')
    commands = parser.add_subparsers(dest='command', required=True)
    init = commands.add_parser('init', help='Freeze requirements and acceptance criteria')
    init.add_argument('task_id'); init.add_argument('--requirements', required=True, type=Path)
    init.add_argument('--criteria', required=True, type=Path)
    init.add_argument('--implementer', required=True); init.add_argument('--evaluator', required=True)
    init.add_argument('--repo-revision', required=True)
    for phase in ('plan', 'submit', 'grade'):
        cmd = commands.add_parser(phase)
        cmd.add_argument('task_id'); cmd.add_argument('--input', type=Path, required=True)
    approve = commands.add_parser('approve', help='Record human approval; does NOT deploy')
    approve.add_argument('task_id'); approve.add_argument('--by', required=True)
    approve.add_argument('--decision', choices=('approve', 'reject'), required=True)
    approve.add_argument('--reason', required=True)
    approve.add_argument('--accept-conditions', action='store_true')
    status = commands.add_parser('status'); status.add_argument('task_id')
    args = parser.parse_args(argv)
    try:
        session = _session(args.runs_dir.resolve(), args.task_id)
        if args.command == 'init':
            _require_id(args.implementer, 'implementer'); _require_id(args.evaluator, 'evaluator')
            _assert(args.implementer != args.evaluator, 'Implementer and evaluator must have distinct IDs')
            criteria = _load(args.criteria)
            _validate_criteria(criteria)
            requirements_text = _read_text(args.requirements)
            _assert(not session.exists(), 'Task ID already exists: baseline cannot be replaced')
            session.mkdir(parents=True, exist_ok=False)
            baseline = {
                'task_id': args.task_id, 'created_utc': _now(),
                'requirements': requirements_text, 'criteria': criteria,
                'implementer_id': args.implementer, 'evaluator_id': args.evaluator,
                'repository_baseline': args.repo_revision,
            }
            _write_stage(session, 'baseline', baseline, None)
            result = {'task_id': args.task_id, 'next': 'plan', 'baseline_sha256': _verify(session)[1]}
        elif args.command == 'status':
            stages, digest = _verify(session)
            result = {'task_id': args.task_id, 'stages': list(stages), 'last_sha256': digest,
                      'next': next((p for p in PHASES if p not in stages), 'complete')}
            if 'evaluation' in stages:
                result['grade'] = calculate_grade(stages['evaluation'], stages)
        else:
            stages, prev = _verify(session)
            stage = {'plan': 'plan', 'submit': 'submission', 'grade': 'evaluation', 'approve': 'approval'}[args.command]
            idx = PHASES.index(stage)
            _assert(set(stages) == set(PHASES[:idx]), f'{stage}: expected exactly stages {PHASES[:idx]}')
            if args.command in {'plan', 'submit', 'grade'}:
                payload = _load(args.input)
                _assert(isinstance(payload, dict), 'Input must be a JSON object')
            if args.command == 'plan':
                _validate_plan(payload, stages['baseline'])
            elif args.command == 'submit':
                _validate_submission(payload, stages['baseline'], stages['plan'])
            elif args.command == 'grade':
                decision = calculate_grade(payload, stages)
            else:
                _require_id(args.by, 'approver ID')
                _assert(args.by not in (stages['baseline']['implementer_id'], stages['baseline']['evaluator_id']), 'Human approver must not equal declared agent IDs')
                grade = calculate_grade(stages['evaluation'], stages)
                if args.decision == 'approve':
                    _assert(grade['decision'] in ('PASS', 'CONDITIONAL'), 'Cannot approve failed or inconclusive evaluation')
                    _assert(grade['decision'] != 'CONDITIONAL' or args.accept_conditions, 'Conditional grade needs explicit --accept-conditions')
                payload = {'human_approver': args.by, 'decision': args.decision, 'reason': args.reason, 'recorded_utc': _now(), 'release_executed': False}
            _write_stage(session, stage, payload, prev)
            result = {'task_id': args.task_id, 'recorded': stage, 'sha256': _verify(session)[1]}
            if args.command == 'grade':
                result['grade'] = decision
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (HandoffError, OSError, UnicodeError) as exc:
        print(f'ASTRA ERROR: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(cli())
