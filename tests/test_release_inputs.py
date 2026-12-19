"""Clean export checks for documentation, workflow consumers and historical inputs."""
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import replay_review


class ReleaseInputs(unittest.TestCase):
    def test_document_links(self):
        for page in [ROOT / 'README.md', *(ROOT / 'documentation').glob('*.md')]:
            links = re.findall(r'\]\(([^)]+)\)|href="([^"]+)"', page.read_text())
            for markdown, html in links:
                link = markdown or html
                if link.startswith(('https://', 'http://')):
                    continue
                path, _, fragment = link.partition('#')
                target = (page.parent / path).resolve() if path else page
                with self.subTest(page=page.name, link=link):
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists(), link)
                    if fragment:
                        headings = re.findall(r'^#+ (.+)$', target.read_text(), re.M)
                        self.assertIn(fragment, [re.sub(r'[^\w -]', '', h.lower()).replace(' ', '-') for h in headings])

    def test_both_pinned_corpora(self):
        for generation, count in [(2, 8), (1, 24)]:
            data = json.loads((ROOT / f'replay/v{generation}.json').read_text())
            self.assertEqual(data['firmware_version'], generation)
            self.assertEqual(len(set(row['head'] for row in data['examples'])), count)
            for row in data['examples']:
                self.assertRegex(row['diff_sha256'], r'^[0-9a-f]{64}$')
                self.assertIn(row['label'], ('merged', 'objection'))

    def test_changed_historical_input_rejected_before_review(self):
        with tempfile.TemporaryDirectory() as root:
            data = b'diff --git a/test b/test\n'
            row = dict(base='1'*40, head='2'*40, title='fixture', diff_sha256=hashlib.sha256(data).hexdigest())
            source = Path(root) / (row['head'] + '.diff')
            source.write_bytes(data + b'changed')
            with self.assertRaisesRegex(ValueError, 'reviewed bytes'):
                replay_review.pinned_inputs(None, row, root, root)
            source.write_bytes(data)
            diff, _ = replay_review.pinned_inputs(None, row, root, root)
            self.assertEqual(Path(diff).read_bytes(), data)
