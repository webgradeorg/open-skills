#!/usr/bin/env python3
"""Offline skill-response benchmark scorer. Does not invoke agents or execute fixtures.

Workflow:
  1. `compose <case>` prints the exact prompt to give an agent (SKILL.md + fixture prompt).
  2. Run each composed prompt on the agent yourself, in a fresh context, and save the raw
     response as `<raw-dir>/<case_id>.txt`.
  3. `collect --raw-dir DIR --out answers.json` extracts each response's JSON findings.
  4. `score --answers answers.json` reports per-case and overall precision, recall and F1.

This tool never makes network calls, never runs a model and never executes fixture code.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / 'evaluation' / 'fixtures'
SKILLS = ROOT / 'skills'

SKILL_PREAMBLE = (
    'The following agent skill is loaded for this task. Follow it.\n'
    'Answer from the scenario text only. Do not use tools, read files or access the network.\n\n'
    '<skill name="{name}">\n{skill}\n</skill>\n\n'
)


def catalog(root: Path = FIXTURES) -> dict:
    """Load fixtures and check that each one is internally consistent."""
    cases = {}
    for f in sorted(root.glob('*/expected.json')):
        case = json.loads(f.read_text(encoding='utf-8'))
        key = case['case_id']
        if key in cases:
            raise ValueError(f'Duplicate case ID {key}')
        if key != f.parent.name:
            raise ValueError(f'{f.parent.name}: case_id must match its directory name')
        if not (f.parent / 'prompt.md').is_file():
            raise ValueError(f'Missing prompt for {f.parent.name}')
        if not set(case['expected_ids']) <= set(case['candidate_ids']):
            raise ValueError(f'{key}: expected_ids must be a subset of candidate_ids')
        cases[key] = case
    return cases


def _ratios(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return round(precision, 4), round(recall, 4), round(f1, 4)


def score(answers: dict, cases: dict | None = None) -> dict:
    cases = catalog() if cases is None else cases
    if not isinstance(answers, dict):
        raise ValueError('Answers must be a JSON object keyed by case ID')
    unknown = set(answers) - set(cases)
    if unknown:
        raise ValueError(f'Unknown case IDs: {sorted(unknown)}')
    report = []
    total_tp = total_fp = total_fn = 0
    for key, case in cases.items():
        response = answers.get(key, {'findings': []})
        if not isinstance(response, dict) or not isinstance(response.get('findings'), list):
            raise ValueError(f'{key}: expected object containing findings array')
        observed = []
        for finding in response['findings']:
            if not isinstance(finding, dict) or not isinstance(finding.get('id'), str) or not isinstance(finding.get('evidence'), str) or not finding['evidence'].strip():
                raise ValueError(f'{key}: every finding needs string id and nonempty evidence')
            observed.append(finding['id'])
        if len(set(observed)) != len(observed):
            raise ValueError(f'{key}: duplicate finding IDs')
        expected = set(case['expected_ids'])
        observed_set = set(observed)
        tp = len(expected & observed_set)
        fp = len(observed_set - expected)
        fn = len(expected - observed_set)
        total_tp += tp
        total_fp += fp
        total_fn += fn
        precision, recall, f1 = _ratios(tp, fp, fn)
        report.append({
            'case_id': key, 'skill': case['skill'], 'kind': case.get('kind', 'detection'),
            'matched': tp, 'false_positives': fp, 'missed': fn,
            'precision': precision, 'recall': recall, 'f1': f1,
            'false_positive_ids': sorted(observed_set - expected),
            'missed_ids': sorted(expected - observed_set),
            'out_of_contract_ids': sorted(observed_set - set(case['candidate_ids'])),
            'status': 'PASS' if not fp and not fn else 'FAIL', 'not_run': key not in answers,
        })
    precision, recall, f1 = _ratios(total_tp, total_fp, total_fn)
    return {'cases': len(cases), 'answered': sum(k in answers for k in cases),
            'precision': precision, 'recall': recall, 'f1': f1, 'results': report,
            'warning': 'Synthetic ID matching only; no agent was invoked by this tool, and finding evidence is not semantically verified.'}


def compose(case_id: str, cases: dict, *, with_skill: bool = True) -> str:
    """Build the exact agent prompt for one case. Never includes expected.json."""
    prompt = (FIXTURES / case_id / 'prompt.md').read_text(encoding='utf-8')
    if not with_skill:
        return prompt
    name = cases[case_id]['skill']
    skill = (SKILLS / name / 'SKILL.md').read_text(encoding='utf-8').strip()
    return SKILL_PREAMBLE.format(name=name, skill=skill) + prompt


def extract_findings(raw: str) -> dict:
    """Return the last JSON object with a findings array in a raw agent response.

    Accepts fenced ```json blocks, a whole-response object, or a bare object embedded in prose.
    """
    decoder = json.JSONDecoder()
    found = None
    for match in re.finditer(r'\{', raw):
        try:
            data, _ = decoder.raw_decode(raw, match.start())
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and isinstance(data.get('findings'), list):
            found = data
    if found is None:
        raise ValueError('no JSON object with a "findings" array found')
    return {'findings': found['findings']}


def collect(raw_dir: Path, cases: dict) -> tuple[dict, dict]:
    answers, failures = {}, {}
    for key in cases:
        path = raw_dir / f'{key}.txt'
        if not path.is_file():
            continue
        try:
            answers[key] = extract_findings(path.read_text(encoding='utf-8'))
        except ValueError as exc:
            failures[key] = str(exc)
    return answers, failures


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    subs = p.add_subparsers(dest='action', required=True)
    subs.add_parser('list')
    show = subs.add_parser('show', help='print the fixture prompt only')
    show.add_argument('case_id')
    comp = subs.add_parser('compose', help='print SKILL.md + fixture prompt for an agent run')
    comp.add_argument('case_id')
    comp.add_argument('--no-skill', action='store_true', help='omit the skill (ablation baseline)')
    coll = subs.add_parser('collect', help='extract findings JSON from raw responses')
    coll.add_argument('--raw-dir', required=True, type=Path)
    coll.add_argument('--out', required=True, type=Path)
    run = subs.add_parser('score')
    run.add_argument('--answers', required=True, type=Path)
    args = p.parse_args(argv)
    try:
        cases = catalog()
        if args.action in ('show', 'compose') and args.case_id not in cases:
            raise ValueError('Unknown case ID')
        if args.action == 'list':
            for key, val in cases.items():
                print(key, val['skill'], val.get('kind', 'detection'))
        elif args.action == 'show':
            print((FIXTURES / args.case_id / 'prompt.md').read_text(encoding='utf-8'))
        elif args.action == 'compose':
            print(compose(args.case_id, cases, with_skill=not args.no_skill))
        elif args.action == 'collect':
            answers, failures = collect(args.raw_dir, cases)
            args.out.write_text(json.dumps(answers, indent=2) + '\n', encoding='utf-8')
            print(f'collected {len(answers)} of {len(cases)} cases into {args.out}')
            for key, why in failures.items():
                print(f'unparsed {key}: {why}', file=sys.stderr)
            return 1 if failures else 0
        else:
            data = json.loads(args.answers.read_text(encoding='utf-8'))
            report = score(data, cases)
            print(json.dumps(report, indent=2))
            return 0 if report['answered'] == report['cases'] and all(r['status'] == 'PASS' for r in report['results']) else 1
    except (ValueError, OSError) as exc:
        print(f'Benchmark error: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
