import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENGINEERING_SKILLS = ['security-auditor','secure-api-review','code-reviewer','code-grader','bug-investigator','bug-documentation','performance-optimizer','clean-code','deployment-reviewer']

class SkillRepositoryTests(unittest.TestCase):
    def test_structural_validation(self):
        result = subprocess.run([sys.executable, str(ROOT/'scripts/validate_skills.py')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_grader_warns_about_self_review(self):
        grader=(ROOT/'skills/code-grader/SKILL.md').read_text()
        rubric=(ROOT/'skills/code-grader/references/RUBRIC.md').read_text()
        self.assertIn('independent',grader.lower())
        self.assertIn('self-review',rubric.lower())
        self.assertIn('hard blockers',rubric.lower())

    def test_all_requested_skills_have_workflows(self):
        for name in ['security-auditor','secure-api-review','code-reviewer','code-grader','bug-investigator','bug-documentation','performance-optimizer','clean-code','deployment-reviewer']:
            with self.subTest(name=name):
                text=(ROOT/'skills'/name/'SKILL.md').read_text()
                self.assertIn('## Execution workflow',text)
                self.assertIn('## Required deliverable',text)
                self.assertIn('## Common operating rules',text)

    def test_common_operating_rules_do_not_drift(self):
        # The block is duplicated on purpose so each skill works when installed alone.
        # This test keeps the copies identical; update all nine together.
        blocks = {}
        for name in ENGINEERING_SKILLS:
            text = (ROOT/'skills'/name/'SKILL.md').read_text()
            blocks[name] = text.split('## Common operating rules', 1)[1].strip()
        self.assertEqual(len(set(blocks.values())), 1, sorted(blocks))

    def test_examples_are_short_and_cover_three_cases(self):
        for name in ENGINEERING_SKILLS:
            with self.subTest(name=name):
                text = (ROOT/'skills'/name/'references/EXAMPLES.md').read_text()
                self.assertLessEqual(len(text.splitlines()), 40)
                self.assertEqual(len([l for l in text.splitlines() if l.startswith('## ')]), 3)

    def test_honesty_language_preserved(self):
        readme = (ROOT/'README.md').read_text().lower()
        verification = (ROOT/'docs/VERIFICATION.md').read_text().lower()
        security = (ROOT/'SECURITY.md').read_text().lower()
        self.assertIn('do not establish real-model accuracy', readme)
        self.assertIn('does not certify', security)
        self.assertIn('not tested or claimed', verification)
        results = (ROOT/'docs/EVALUATION-RESULTS.md').read_text().lower()
        self.assertIn('synthetic', results)
        self.assertIn('not production workloads', results)

if __name__=='__main__':
    unittest.main()
