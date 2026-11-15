#!/usr/bin/env python3
"""Conservative, project-scoped skill installer. Defaults to preview (no writes)."""
from __future__ import annotations
import argparse
import shutil
import sys
from pathlib import Path
try:
    from scripts.validate_skills import validate_skill
except ModuleNotFoundError:
    from validate_skills import validate_skill

PROJECT_DIRS = {'codex': '.agents/skills', 'claude': '.claude/skills', 'cursor': '.cursor/skills'}
ROOT = Path(__file__).resolve().parents[1]


def install(project: Path, agent: str, skills: list[str], *, apply: bool = False) -> list[str]:
    if agent not in PROJECT_DIRS:
        raise ValueError(f'Unknown agent: {agent}')
    if not project.is_dir():
        raise ValueError(f'Project directory does not exist: {project}')
    base = project / PROJECT_DIRS[agent]
    if any(x.is_symlink() for x in (project, base.parent, base)):
        raise ValueError('Refusing to install through symlinked destination')
    if not skills:
        raise ValueError('Choose at least one skill')
    decisions = []
    for name in skills:
        if name != Path(name).name or not name or name.startswith('.'):
            raise ValueError(f'Invalid skill name: {name}')
        source = ROOT / 'skills' / name
        if not source.is_dir() or source.is_symlink():
            raise ValueError(f'Unknown or unsafe skill: {name}')
        issues = validate_skill(source)
        if issues:
            raise ValueError(f'Invalid skill {name}: {issues}')
        if any(item.is_symlink() for item in source.rglob('*')):
            raise ValueError(f'Unsafe symbolic link inside skill {name}')
        target = base / name
        if target.exists() or target.is_symlink():
            raise ValueError(f'Destination already exists; will not overwrite: {target}')
        decisions.append(f'{source} -> {target}')
    if apply:
        base.mkdir(parents=True, exist_ok=True)
        for name in skills:
            shutil.copytree(ROOT / 'skills' / name, base / name, symlinks=False)
    return decisions


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--agent', required=True, choices=tuple(PROJECT_DIRS))
    parser.add_argument('--project', type=Path, required=True, help='Existing project path')
    parser.add_argument('--skill', action='append', required=True, dest='skills', help='May repeat for multiple skills')
    parser.add_argument('--apply', action='store_true', help='Copy files; without this, show plan only')
    args = parser.parse_args(argv)
    try:
        decisions = install(args.project, args.agent, args.skills, apply=args.apply)
        print('INSTALLED:' if args.apply else 'DRY RUN:')
        for item in decisions:
            print('  '+item)
    except (ValueError, OSError) as exc:
        print(f'Installation error: {exc}', file=sys.stderr)
        return 2
    return 0


if __name__=='__main__':
    raise SystemExit(main())
