"""Contracts for the student template. No credentials or paid calls."""
from pathlib import Path
import json
import re
import shutil
import sys
import tempfile
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ('jarvis-onboarding', 'jarvis-audience-research', 'jarvis-content-plan')


class DualClientTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text(encoding='utf-8')

    def test_clients_share_rules_and_profile_paths(self):
        rules = self.read('AGENTS.md')
        self.assertIn('@AGENTS.md', self.read('CLAUDE.md'))
        self.assertIn('](INSTALL.md)', rules)
        for target in ('local/USER.md', 'local/MEMORY.md', 'local/GOALS.md',
                       'local/knowledge/', 'local/memory/', 'docs/MIGRATE-LOCAL.md'):
            self.assertIn(target, rules)
        self.assertIn('@AGENTS.md', self.read('docs/MIGRATE-LOCAL.md'))

    def test_install_snapshot_without_git_and_stop_on_collision(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'project'
            target.mkdir()
            command = [sys.executable, str(ROOT / 'scripts/install-local.py'), str(target)]
            occupied = target / 'README.md'
            occupied.write_text('user file', encoding='utf-8')
            rejected = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertEqual(list(target.iterdir()), [occupied])
            self.assertEqual(occupied.read_text(encoding='utf-8'), 'user file')
            occupied.unlink()

            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            for path in ('AGENTS.md', 'CLAUDE.md', 'INSTALL.md', 'README.md'):
                self.assertEqual((target / path).read_bytes(), (ROOT / path).read_bytes())
            self.assertFalse((target / '.git').exists())
            for skill in SKILLS:
                for client in ('.agents', '.claude'):
                    self.assertTrue((target / client / 'skills' / skill / 'SKILL.md').is_file())

    def test_profile_selection_is_read_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in ('USER.md', 'SOUL.md', 'GOALS.md', 'MEMORY.md'):
                shutil.copyfile(ROOT / name, root / name)
            command = [sys.executable, str(ROOT / 'scripts/profile-path.py')]

            def read_profile():
                return json.loads(subprocess.check_output(command, cwd=root, text=True))

            self.assertEqual(read_profile()['status'], 'new')
            self.assertEqual(read_profile()['files']['GOALS.md'], 'local/GOALS.md')
            goal = root / 'GOALS.md'
            initial = goal.read_bytes()
            legacy_data = b'# Old goal\nPublish five test models.'
            goal.write_bytes(legacy_data)
            self.assertEqual(read_profile()['status'], 'legacy')
            self.assertEqual(read_profile()['files']['GOALS.md'], 'GOALS.md')
            self.assertEqual(goal.read_bytes(), legacy_data)
            self.assertFalse((root / 'local').exists())

            (root / 'local').mkdir()
            (root / 'local' / 'GOALS.md').write_text('# New goal', encoding='utf-8')
            self.assertEqual(read_profile()['status'], 'conflict')
            self.assertEqual(goal.read_bytes(), legacy_data)
            goal.write_bytes(initial)
            self.assertEqual(read_profile()['status'], 'local')
            self.assertEqual(read_profile()['files']['GOALS.md'], 'local/GOALS.md')

    def test_skills_have_metadata_and_identical_copies(self):
        for name in SKILLS:
            with self.subTest(name=name):
                a = self.read(f'.agents/skills/{name}/SKILL.md')
                b = self.read(f'.claude/skills/{name}/SKILL.md')
                self.assertEqual(a, b)
                frontmatter = a.split('---', 2)[1]
                self.assertRegex(frontmatter, rf'(?m)^name: {name}$')
                self.assertRegex(frontmatter, r'(?m)^description: .+')
                for target in re.findall(r'`(knowledge/[a-z-]+\.md)`', a):
                    self.assertTrue((ROOT / target).is_file(), target)

    def test_knowledge_and_legacy_install_remain_available(self):
        for name in ('bot-prompts.md', 'ai-marketer-bot.md'):
            self.assertTrue((ROOT / 'knowledge' / name).is_file())
        guide = self.read('INSTALL.md')
        self.assertIn('git clone --depth 1 --branch main', guide)
        self.assertIn('scripts/install-local.py', guide)
        self.assertNotIn('git add -A', guide)
        self.assertNotIn('for FILE in INSTALL.md README.md', guide)
        self.assertIn('local/GOALS.md', self.read('server/INSTALL-SERVER.md'))
        for token in ('INSTALL.md', 'docs/INSTALL-CODEX.md', 'AGENTS.md', 'server/INSTALL-SERVER.md', 'docs/MIGRATE-LOCAL.md'):
            self.assertIn(token, self.read('README.md'))

    def test_private_paths_ignored_but_release_files_are_not(self):
        def ignored(name):
            return subprocess.run(['git', 'check-ignore', '--no-index', '-q', name],
                                  cwd=ROOT, check=False).returncode == 0
        for path in ('local/USER.md', 'local/outputs/test.md', 'MEMORY.md',
                     'memory/2026-01-01.md', 'knowledge/private.md', '.env.production'):
            self.assertTrue(ignored(path), path)
        for path in ('AGENTS.md', 'knowledge/bot-prompts.md', 'knowledge/ai-marketer-bot.md',
                     '.agents/skills/jarvis-onboarding/SKILL.md'):
            self.assertFalse(ignored(path), path)
