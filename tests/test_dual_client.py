"""Contracts for the student template. No credentials or paid calls."""
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ('jarvis-onboarding', 'jarvis-audience-research', 'jarvis-content-plan')


class DualClientTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text(encoding='utf-8')

    def test_codex_profile_layout_and_legacy_claude_teacher_path(self):
        rules = self.read('AGENTS.md')
        self.assertIn('INSTALL.md', self.read('CLAUDE.md'))
        self.assertIn('docs/INSTALL-CODEX.md', rules)
        for target in ('local/USER.md', 'local/MEMORY.md', 'local/GOALS.md',
                       'local/knowledge/', 'local/memory/', 'docs/MIGRATE-LOCAL.md'):
            self.assertIn(target, rules)
        self.assertIn('USER.md', self.read('docs/MIGRATE-LOCAL.md'))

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
        guide = self.read('docs/INSTALL-CODEX.md')
        self.assertIn('npx degit Ntmib/jarvis-architect .', self.read('INSTALL.md'))
        self.assertIn('npx degit Ntmib/jarvis-architect .', guide)
        self.assertNotIn('git add -A', guide)
        self.assertNotIn('for FILE in INSTALL.md README.md', guide)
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
