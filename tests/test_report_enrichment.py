import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import report
import report_enrichment
from gate_result import make_result


class EnrichmentTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / 'validated'
        (self.root / 'review').mkdir(parents=True)
        self.record = self.root / 'review/ai-review.result.json'
        self.record.write_text(json.dumps(make_result('ai-review', 'fail', 'AI review', 'pattern scan')))
        self.binding = {'workflow': {'pr': 3, 'run_id': 9, 'attempt': 2}, 'base': '1'*40, 'head': '2'*40}
        public = mock.patch.dict('os.environ', {'AI_PUBLIC_SOURCE': '1'})
        public.start()
        self.addCleanup(public.stop)
        self.uploads = []

    def github(self, arguments, payload=None):
        if payload:
            self.uploads.append(arguments)
        return b'diff --git a/x b/x\n'

    def enrich(self, script):
        enricher = report_enrichment.Enricher('o/r', '.', run_script=script, github=self.github)
        return enricher(self.root, self.binding, {'title': 't'}, {'profile': 'v2-prime'})

    def test_model_failure_keeps_pattern_scan_record(self):
        def broken(name, arguments, timeout):
            raise ValueError('down')
        self.assertEqual(self.enrich(broken), (None, {}, ''))
        record = json.loads(self.record.read_text())
        self.assertEqual(record['status'], 'fail')
        self.assertIn('pattern scan', record['summary'])
        self.assertIn('AI review unavailable', record['summary'])

    def test_private_source_never_reaches_hosted_model_or_diff_fetch(self):
        calls = []
        with mock.patch.dict('os.environ', {'AI_PUBLIC_SOURCE': '0'}):
            self.github = mock.Mock(side_effect=AssertionError('unexpected fetch'))
            self.enrich(lambda name, *args: calls.append(name))
        self.assertEqual(calls, ['charts.py'])

    def test_optional_review_cannot_create_a_failure(self):
        checked = make_result('ai-review', 'pass', 'AI review', 'scan')
        rerun = make_result('ai-review', 'fail', 'AI review', 'unconfirmed')
        self.assertEqual(report_enrichment.never_lower(checked, rerun)['status'], 'warn')

    def test_chart_conflict_requires_identical_contents(self):
        def chart(name, arguments, timeout):
            out = Path(arguments[arguments.index('--out') + 1])
            out.mkdir()
            (out / 'size.svg').write_bytes(b'abc')
            (out / 'charts.json').write_text(json.dumps({'size': {'file': 'size.svg'}}))
        for content, accepted in [('YWJj', True), ('eHl6', False)]:
            api = mock.Mock(side_effect=[ValueError('uncertain'), json.dumps(
                {'encoding': 'base64', 'content': content})])
            enricher = report_enrichment.Enricher('o/r', '.', run_script=chart, github=api)
            charts, _ = enricher._charts(self.root, self.root / content, 'fixture')
            self.assertEqual(bool(charts), accepted)
            self.assertEqual(api.call_count, 2)

    def test_second_review_cannot_clear_a_blocking_finding(self):
        for status in ('pass', 'skipped', 'warn'):
            checked = make_result('ai-review', 'fail', 'AI review', 'blocking call', details='SCAN')
            merged = report_enrichment.never_lower(checked, make_result('ai-review', status, 'AI review', 'x', details='NEW'))
            self.assertEqual(merged['status'], 'fail')
            self.assertIn('SCAN', merged['details'])
            self.assertIn('NEW', merged['details'])

    def test_adds_review_message_and_pictures(self):
        def script(name, arguments, timeout):
            out = Path(arguments[arguments.index('--out') + 1])
            out.mkdir(exist_ok=True)
            if name == 'charts.py':
                (out / 'size.svg').write_text('<svg/>')
                (out / 'charts.json').write_text(json.dumps({'size-release': {'file': 'size.svg', 'alt': 'a'}}))
                return
            stage = 'ai-review' if name == 'ai_review.py' else 'guidance'
            (out / (stage + '.result.json')).write_text(json.dumps(make_result(stage, 'warn', stage, 'found')))
        guidance, charts, base = self.enrich(script)
        self.assertEqual(guidance['stage'], 'guidance')
        self.assertIn('size-release', charts)
        self.assertEqual(base, 'https://github.com/o/r/raw/gate-images/pr-3/run-9/attempt-2')
        self.assertEqual(json.loads(self.record.read_text())['summary'], 'pattern scan; second review: found')
        self.assertIn('repos/o/r/contents/pr-3/run-9/attempt-2/size.svg', self.uploads[0])


class DuplicateTests(unittest.TestCase):
    def test_keeps_most_severe_finding_per_line(self):
        import ai_review
        base = {'file': 'a.cpp', 'line': 3, 'confidence': 0.9}
        kept = ai_review.one_per_line([dict(base, severity='medium'), dict(base, severity='high')])
        self.assertEqual([f['severity'] for f in kept], ['high'])


class LayoutTests(unittest.TestCase):
    def test_message_survives_huge_details_and_passing_build_log_is_left_out(self):
        results = [make_result('build-head-release', 'pass', 'Build', 'ok', details='COMPILER-LOG'),
                   make_result('sim', 'fail', 'Sim', 'bad', details='<details>\n' + 'é' * 200000),
                   make_result('guidance', 'pass', 'Message', 'written', details='CONTRIBUTOR-MESSAGE')]
        text = report.render_comment(results, [], 'https://example.invalid')
        self.assertLessEqual(len(text.encode()), report.MAX_COMMENT)
        self.assertIn('CONTRIBUTOR-MESSAGE', text)
        self.assertNotIn('COMPILER-LOG', text)
        self.assertEqual(text.count('<details'), text.count('</details>'))


if __name__ == '__main__':
    unittest.main()
