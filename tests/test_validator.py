import importlib.util
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.validate_skills import validate_skill, validate_repo

ROOT = Path(__file__).resolve().parents[1]


class ValidatorAdversarialTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.dir = Path(self.temp.name) / 'code-grader'
        shutil.copytree(ROOT / 'skills/code-grader', self.dir)
        self.file = self.dir / 'SKILL.md'

    def mutate(self, find, replacement):
        before = self.file.read_text(encoding='utf-8')
        self.assertIn(find, before)
        self.file.write_text(before.replace(find, replacement, 1), encoding='utf-8')
        return validate_skill(self.dir)

    def assert_error(self, errors, needle):
        self.assertTrue(any(needle in e for e in errors), errors)

    def test_valid_original(self):
        self.assertEqual(validate_skill(self.dir), [])

    def test_bad_yaml_mapping(self):
        self.assert_error(self.mutate('name: code-grader', 'name: [oops'), 'invalid YAML')

    def test_duplicate_key(self):
        self.assert_error(self.mutate('name: code-grader', 'name: code-grader\nname: malicious'), 'duplicate YAML key')

    def test_long_skill_folder(self):
        new_folder = self.dir.parent / ('a' * 65)
        self.dir.rename(new_folder)
        self.assert_error(validate_skill(new_folder), '1-64')

    def test_missing_name(self):
        self.assert_error(self.mutate('name: code-grader\n', ''), 'frontmatter name')

    def test_wrong_name(self):
        self.assert_error(self.mutate('name: code-grader', 'name: code-reviewer'), 'frontmatter name')

    def test_wrong_description_type(self):
        self.assert_error(self.mutate('description: Independently', 'description: [Independently'), 'invalid YAML')

    def test_metadata_not_string_values(self):
        self.assert_error(self.mutate('version: "0.4.0"', 'version: 0.2'), 'metadata must map')

    def test_unknown_top_level_version(self):
        self.assert_error(self.mutate('license: Apache-2.0', 'version: "0.3"\nlicense: Apache-2.0'), 'unsupported frontmatter')

    def test_missing_closing_delimiter(self):
        self.assert_error(self.mutate('---\n\n# Code Grader', '___\n\n# Code Grader'), 'closing frontmatter')

    def test_empty_body(self):
        head = self.file.read_text(encoding='utf-8').split('\n---\n', 1)[0]
        self.file.write_text(head+'\n---\n', encoding='utf-8')
        self.assert_error(validate_skill(self.dir), 'empty')

    def test_truncated_workflow(self):
        source = self.file.read_text()
        start = source.index('## Execution workflow')
        end = source.index('## Review checklist')
        self.file.write_text(source[:start] + '## Execution workflow\n1. Review.\n' + source[end:])
        self.assert_error(validate_skill(self.dir), 'at least 3')

    def test_missing_deliverable_heading(self):
        self.assert_error(self.mutate('## Required deliverable', '## Deliverable'), 'missing expected section')

    def test_missing_resource(self):
        self.assert_error(self.mutate('references/RUBRIC.md', 'references/MISSING.md'), 'missing resource')

    def test_unsafe_link_escape(self):
        self.assert_error(self.mutate('references/RUBRIC.md', 'references/../../secret.md'), 'unsafe resource')

    def test_file_symlink(self):
        self.file.unlink()
        (self.dir / 'original.md').write_text('hi')
        self.file.symlink_to(self.dir / 'original.md')
        self.assert_error(validate_skill(self.dir), 'symlinks')

    def test_repo_required_nine(self):
        broken = Path(self.temp.name) / 'skills'
        broken.mkdir()
        (broken / 'code-grader').mkdir()
        shutil.copy2(self.file, broken / 'code-grader' / 'SKILL.md')
        report = validate_repo(Path(self.temp.name))
        self.assertFalse(report['ok'])
        self.assert_error(report['errors'], 'missing requested skill')

    def test_spec_only_does_not_require_nine_specific_skills(self):
        root = Path(self.temp.name) / 'spec-repo'
        source = root / 'skills' / 'code-grader'
        source.parent.mkdir(parents=True)
        shutil.copytree(self.dir, source)
        result = validate_repo(root, strict_policy=False)
        self.assertTrue(result['ok'], result['errors'])
        self.assertEqual(result['count'], 1)

    def test_bom_is_rejected(self):
        self.file.write_bytes(b'\xef\xbb\xbf' + self.file.read_bytes())
        self.assert_error(validate_skill(self.dir), 'frontmatter must start')

    def test_quoted_description_rejected(self):
        source = self.file.read_text(encoding='utf-8')
        line = next(l for l in source.splitlines() if l.startswith('description: '))
        quoted = 'description: "' + line[len('description: '):].replace('"', "'") + '"'
        self.assert_error(self.mutate(line, quoted), 'unquoted')

    def test_description_without_when_clause(self):
        self.assert_error(self.mutate('Use after another agent', 'Run after another agent'), 'when to use')

    def test_description_too_long(self):
        self.assert_error(self.mutate('description: Independently', 'description: ' + 'x' * 1100 + ' Independently'), 'max 1024')

    def test_missing_purpose_heading(self):
        self.assert_error(self.mutate('## Purpose', '## Goal'), 'missing expected section ## Purpose')

    def test_missing_review_checklist(self):
        self.assert_error(self.mutate('## Review checklist', '## Things to check'), 'missing expected section ## Review checklist')

    def test_missing_examples_section(self):
        self.assert_error(self.mutate('## Examples', '## Samples'), 'missing expected section ## Examples')

    def test_examples_section_without_reference_link(self):
        source = self.file.read_text(encoding='utf-8')
        start = source.index('## Examples')
        end = source.index('## Common operating rules')
        (self.dir / 'references' / 'EXAMPLES.md').unlink()
        self.file.write_text(source[:start] + '## Examples\nSee the wiki.\n\n' + source[end:], encoding='utf-8')
        self.assert_error(validate_skill(self.dir), 'Examples section must link')

    def test_missing_examples_file(self):
        (self.dir / 'references' / 'EXAMPLES.md').unlink()
        self.assert_error(validate_skill(self.dir), "missing resource 'references/EXAMPLES.md'")

    def test_orphan_resource_rejected(self):
        (self.dir / 'assets' / 'UNUSED.md').write_text('orphan', encoding='utf-8')
        self.assert_error(validate_skill(self.dir), 'not linked from SKILL.md')

    def test_token_budget(self):
        self.assert_error(self.mutate('## Review checklist', '## Review checklist\n' + 'word ' * 4200), 'token budget')

    def test_full_repository(self):
        report = validate_repo(ROOT)
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(report['count'], 11)


if __name__ == '__main__':
    unittest.main()
