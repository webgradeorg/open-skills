#!/usr/bin/env python3
"""Strict, safe skill repository validator. Requires PyYAML >=6.

Official Agent Skills constraints + documented Open Skills repository policy.
The validator never executes a skill's bundled code.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    print('ERROR: PyYAML required; install with: python -m pip install -r requirements-dev.txt', file=sys.stderr)
    raise SystemExit(2)

ALLOWED_FIELDS = {'name', 'description', 'license', 'compatibility', 'metadata', 'allowed-tools'}
REQUIRED_SKILLS = {
    'security-auditor', 'secure-api-review', 'code-reviewer', 'code-grader',
    'bug-investigator', 'bug-documentation', 'performance-optimizer',
    'clean-code', 'deployment-reviewer',
}
NAME_PATTERN = re.compile(r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
RESOURCE_PATTERN = re.compile(r'(?<![\w/])((?:references|assets|scripts)/[\w.\-/]+)')
LINK_PATTERN = re.compile(r'\]\(([^)]+)\)')
MAX_SKILL_BYTES = 128 * 1024
# Agent Skills guidance keeps SKILL.md bodies under ~5000 tokens; ~4 characters per token is a conservative estimate.
MAX_BODY_TOKENS = 5000
REQUIRED_HEADINGS = ('## Purpose', '## Execution workflow', '## Review checklist', '## Examples',
                     '## Required deliverable', '## Common operating rules')
WHEN_CLAUSE = re.compile(r'\bUse (?:for|when|on|after|before|during|to|in)\b')
QUOTED_DESCRIPTION = re.compile(r'^description:\s*["\']', re.M)


class UniqueMappingLoader(yaml.SafeLoader):
    """Reject duplicate YAML mapping keys, not just malformed YAML."""


def _construct_mapping(loader: UniqueMappingLoader, node: yaml.MappingNode, deep: bool = False) -> dict:
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            exists = key in result
        except TypeError as exc:
            raise yaml.constructor.ConstructorError(None, None, 'non-hashable mapping key', key_node.start_mark) from exc
        if exists:
            raise yaml.constructor.ConstructorError(None, None, f'duplicate YAML key: {key}', key_node.start_mark)
        result[key] = loader.construct_object(value_node, deep=deep)
    return result


UniqueMappingLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping)


def _safe_text(file: Path, errors: list[str], label: str) -> str | None:
    if file.is_symlink():
        errors.append(f'{label}: symlinks are not allowed')
        return None
    if not file.is_file():
        errors.append(f'{label}: missing SKILL.md')
        return None
    if file.stat().st_size > MAX_SKILL_BYTES:
        errors.append(f'{label}: SKILL.md exceeds {MAX_SKILL_BYTES} bytes')
        return None
    try:
        return file.read_text(encoding='utf-8')
    except (UnicodeError, OSError) as exc:
        errors.append(f'{label}: unable to read SKILL.md: {exc}')
        return None


def _check_resource(folder: Path, reference: str, errors: list[str]) -> None:
    # Never follow paths outside skill root or file symlinks.
    candidate = folder / reference
    if '..' in Path(reference).parts or candidate.is_symlink() or not candidate.resolve().is_relative_to(folder.resolve()):
        errors.append(f'{folder.name}: unsafe resource reference {reference!r}')
    elif not candidate.is_file():
        errors.append(f'{folder.name}: missing resource {reference!r}')


def validate_skill(folder: Path, *, strict_policy: bool = True) -> list[str]:
    errors: list[str] = []
    name = folder.name
    if not NAME_PATTERN.fullmatch(name) or len(name) > 64:
        errors.append(f'{name}: directory name must be a 1-64 character lowercase slug')
    source = _safe_text(folder / 'SKILL.md', errors, name)
    if source is None:
        return errors
    if not source.startswith('---\n'):
        return errors + [f'{name}: frontmatter must start with --- on first line']
    chunks = source.split('\n---\n', 1)
    if len(chunks) != 2:
        return errors + [f'{name}: missing closing frontmatter delimiter']
    header, body = chunks
    try:
        info = yaml.load(header[4:], Loader=UniqueMappingLoader)
    except yaml.YAMLError as exc:
        return errors + [f'{name}: invalid YAML frontmatter: {exc}']
    if not isinstance(info, dict):
        return errors + [f'{name}: YAML frontmatter must be a mapping']
    unknown = set(info) - ALLOWED_FIELDS
    if unknown:
        errors.append(f'{name}: unsupported frontmatter field(s): {sorted(map(str, unknown))}')
    skill_name = info.get('name')
    if not isinstance(skill_name, str) or skill_name != name or not NAME_PATTERN.fullmatch(skill_name) or len(skill_name) > 64:
        errors.append(f'{name}: frontmatter name must match folder and be a valid slug (max 64)')
    desc = info.get('description')
    if not isinstance(desc, str) or not 1 <= len(desc.strip()) <= 1024:
        errors.append(f'{name}: description must be a nonempty string of max 1024 characters')
    if 'license' in info and (not isinstance(info['license'], str) or not info['license'].strip()):
        errors.append(f'{name}: license must be a nonempty string')
    if 'compatibility' in info and (not isinstance(info['compatibility'], str) or not 1 <= len(info['compatibility'].strip()) <= 500):
        errors.append(f'{name}: compatibility must be a string with 1-500 characters')
    if 'allowed-tools' in info and (not isinstance(info['allowed-tools'], str) or not info['allowed-tools'].strip()):
        errors.append(f'{name}: allowed-tools must be a nonempty string')
    if 'metadata' in info:
        metadata = info['metadata']
        if not isinstance(metadata, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in metadata.items()):
            errors.append(f'{name}: metadata must map string keys to string values')
    if not body.strip():
        errors.append(f'{name}: instructions body is empty')
    if len(body.splitlines()) > 500:
        errors.append(f'{name}: instructions exceed 500 lines (repository policy)')
    if strict_policy:
        if QUOTED_DESCRIPTION.search(header):
            errors.append(f'{name}: description must be an unquoted YAML scalar (repository policy)')
        if isinstance(desc, str) and not WHEN_CLAUSE.search(desc):
            errors.append(f'{name}: description must say when to use the skill, e.g. "Use for ..." or "Use when ..."')
        if len(body) / 4 > MAX_BODY_TOKENS:
            errors.append(f'{name}: instructions exceed the ~{MAX_BODY_TOKENS}-token budget')
        if len(body.strip()) < 300:
            errors.append(f'{name}: instructions too short for Open Skills policy (min 300 chars)')
        if 'license' not in info:
            errors.append(f'{name}: Apache-2.0 license declaration is required by repository policy')
        if name in REQUIRED_SKILLS:
            for heading in REQUIRED_HEADINGS:
                if heading not in body:
                    errors.append(f'{name}: missing expected section {heading}')
            examples = body.split('## Examples', 1)[-1].split('\n## ', 1)[0]
            if '## Examples' in body and 'references/' not in examples:
                errors.append(f'{name}: Examples section must link a file under references/')
            workflow = body.split('## Execution workflow', 1)[-1].split('\n## ', 1)[0]
            if len(re.findall(r'^\d+\.\s+\S+', workflow, re.M)) < 3:
                errors.append(f'{name}: execution workflow requires at least 3 substantive steps')
    refs = set(RESOURCE_PATTERN.findall(body))
    for link in LINK_PATTERN.findall(body):
        target = link.split('#', 1)[0].split('?', 1)[0]
        if target.startswith(('references/', 'assets/', 'scripts/')):
            refs.add(target)
    for reference in sorted(refs):
        _check_resource(folder, reference, errors)
    if strict_policy:
        for sub in ('references', 'assets'):
            for resource in sorted((folder / sub).rglob('*')) if (folder / sub).is_dir() else []:
                relative = resource.relative_to(folder).as_posix()
                if resource.is_file() and not resource.is_symlink() and relative not in refs:
                    errors.append(f'{name}: resource {relative!r} is not linked from SKILL.md')
    return errors


def validate_repo(root: Path, *, strict_policy: bool = True) -> dict:
    errors = []
    skills_root = root / 'skills'
    if not skills_root.is_dir():
        return {'ok': False, 'count': 0, 'errors': ['missing skills directory']}
    skills = sorted(p for p in skills_root.iterdir() if p.is_dir())
    for p in skills:
        if p.is_symlink():
            errors.append(f'{p.name}: skill directory symlinks are not allowed')
        else:
            errors.extend(validate_skill(p, strict_policy=strict_policy))
            for sub in p.rglob('*'):
                if sub.is_symlink():
                    errors.append(f'{p.name}: unsafe symlink {sub.relative_to(p)}')
    if strict_policy:
        for required in sorted(REQUIRED_SKILLS - {p.name for p in skills}):
            errors.append(f'missing requested skill: {required}')
    return {'ok': not errors, 'count': len(skills), 'errors': errors}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--json', action='store_true', help='Machine-readable validation report')
    parser.add_argument('--spec-only', action='store_true', help='Skip additional Open Skills policy checks')
    options = parser.parse_args(argv)
    result = validate_repo(options.root.resolve(), strict_policy=not options.spec_only)
    if options.json:
        print(json.dumps(result, indent=2))
    else:
        print(('PASS' if result['ok'] else 'FAIL') + f": checked {result['count']} skills")
        for issue in result['errors']:
            print(' - ' + issue)
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
