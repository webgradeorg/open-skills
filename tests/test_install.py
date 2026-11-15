import tempfile
import unittest
from pathlib import Path

from scripts.install_skills import install, PROJECT_DIRS

class InstallTests(unittest.TestCase):
    def test_each_platform_target_and_no_overwrite(self):
        for agent, rel in PROJECT_DIRS.items():
            with self.subTest(agent=agent), tempfile.TemporaryDirectory() as temp:
                project=Path(temp)
                plan=install(project,agent,['code-grader'])
                self.assertIn(rel,plan[0])
                self.assertFalse((project/rel/'code-grader').exists())
                install(project,agent,['code-grader'],apply=True)
                self.assertTrue((project/rel/'code-grader'/'SKILL.md').exists())
                self.assertTrue((project/rel/'code-grader'/'references'/'RUBRIC.md').exists())
                with self.assertRaises(ValueError):
                    install(project,agent,['code-grader'],apply=True)

    def test_reject_path_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                install(Path(temp),'codex',['../code-grader'],apply=True)

    def test_refuse_unknown_skill(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                install(Path(temp), 'codex', ['does-not-exist'], apply=True)

    def test_reject_destination_symlink(self):
        with tempfile.TemporaryDirectory() as temp:
            project=Path(temp)
            (project/'.agents').mkdir()
            (project/'.agents'/'skills').symlink_to(project, target_is_directory=True)
            with self.assertRaises(ValueError):
                install(project,'codex',['code-grader'],apply=True)

if __name__=='__main__': unittest.main()
