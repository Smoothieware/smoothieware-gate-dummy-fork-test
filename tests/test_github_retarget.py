"""No external calls. Check revocation only on a verified old comparison."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from test_dispatch_identity import fixture
import github_retarget


class RetargetTests(unittest.TestCase):
    def setUp(self):
        self.policy, repository, workflow, self.run, self.pr, _ = fixture()
        self.policy['publisher_bot'] = {'app_id': 77}
        self.check = dict(name='smoothie-gate', id=4, head_sha=self.pr['head']['sha'],
                          external_id='smoothie-gate:23:101:2', app={'id': 77}, conclusion='success',
                          output={'summary': 'Base: edge@' + self.pr['base']['sha'] + '\n\nReport'})
        self.prefix = 'repos/owner/firmware'
        self.route = self.prefix + '/check-runs/4'
        self.listing = dict(total_count=1, check_runs=[self.check])
        self.routes = {self.prefix: repository, self.prefix+'/actions/workflows/51': workflow,
                       self.prefix+'/pulls/23': self.pr, self.prefix+'/actions/runs/101': self.run,
                       self.route: self.check, self.prefix + '/commits/' + '3'*40 +
                       '/check-runs?per_page=100&page=1&filter=all': self.listing}
        self.api = Mock(side_effect=lambda route: copy.deepcopy(self.routes[route]))
        self.api.write.side_effect = self.write
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.out = Path(root.name) / 'journal'

    def write(self, method, route, payload, journal):
        self.assertEqual((method, route, payload['conclusion']), ('PATCH', self.route, 'cancelled'))
        self.assertEqual(json.loads(journal.read_text())['status'], 'outcome-uncertain')
        self.check.update(payload)
        return copy.deepcopy(self.check)

    def withdraw(self):
        return github_retarget.withdraw(self.policy, 23, self.api, self.out)

    def test_out_of_policy_target_withdraws_previous_approval(self):
        self.pr['base']['ref'] = 'other'
        self.assertEqual(self.withdraw(), [4])
        self.assertEqual(json.loads((self.out/'4.json').read_text())['status'], 'published')

    def test_same_commit_different_allowed_branch(self):
        self.pr['base']['ref'] = 'master'
        self.assertEqual(self.withdraw(), [4])

    def test_preserve_current_and_unrelated_approvals(self):
        for overrides in ({}, {'app': {'id': 99}}, {'external_id': 'smoothie-gate:33:101:2'},
                          {'head_sha': '9'*40}, {'conclusion': 'failure'}):
            with self.subTest(overrides=overrides):
                self.listing['check_runs'] = [dict(self.check, **overrides)]
                self.out = self.out.parent / ('check' + str(self.api.call_count))
                self.assertEqual(self.withdraw(), [])
        self.api.write.assert_not_called()

    def test_changed_target_during_read_prevents_write(self):
        self.pr['base']['ref'] = 'master'
        def read(route):
            if route == self.route:
                self.pr['base']['ref'] = 'edge'
            return copy.deepcopy(self.routes[route])
        self.api.side_effect = read
        with self.assertRaisesRegex(ValueError, 'target changed'):
            self.withdraw()
        self.api.write.assert_not_called()

    def test_uncertain_write_keeps_journal(self):
        self.pr['base']['ref'] = 'master'
        self.api.write.side_effect = OSError('synthetic outage')
        with self.assertRaisesRegex(ValueError, 'uncertain withdrawal'):
            self.withdraw()
        self.assertEqual(self.api.write.call_count, 1)
        self.assertEqual(json.loads((self.out/'4.json').read_text())['status'], 'outcome-uncertain')

    def test_retired_branch_is_for_withdrawal_only(self):
        self.pr['base']['ref'] = 'other'
        self.run.update(head_branch='former', path=self.policy['workflow_path'] + '@former')
        self.policy['withdrawal_revisions'] = {self.run['head_sha']: 'former'}
        with self.assertRaises(ValueError):
            github_retarget.identity.authenticate_run(
                self.run, self.routes[self.prefix], self.routes[self.prefix+'/actions/workflows/51'], self.policy)
        self.assertEqual(self.withdraw(), [4])

    def test_retired_branch_requires_exact_revision_and_branch(self):
        self.pr['base']['ref'] = 'other'
        self.run.update(head_branch='former', path=self.policy['workflow_path'] + '@former')
        for pins in ({}, {'2'*40: 'former'}, {self.run['head_sha']: 'another'}):
            self.policy['withdrawal_revisions'] = pins
            self.out = self.out.parent / ('revision' + str(self.api.call_count))
            with self.assertRaisesRegex(ValueError, 'unrecognized retired'):
                self.withdraw()
        self.api.write.assert_not_called()
