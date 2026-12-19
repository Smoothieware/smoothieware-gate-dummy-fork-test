"""Withdraw an obsolete owned success without granting any new approval."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dispatch_identity as identity
import github_journal
from github_publisher import ApiPublisher, EXTERNAL_ID
from request_json import read_object


def withdraw(policy, number, api, output):
    identity._validate_policy(policy)
    bot = policy.get('publisher_bot', {})
    if not identity._positive(bot.get('app_id')) or not identity._positive(number):
        raise ValueError('missing trusted application or pull request number')
    prefix = 'repos/' + policy['repository']
    repository = api(prefix)
    workflow = api(f"{prefix}/actions/workflows/{policy['workflow_id']}")
    identity.validate_target(repository, workflow, policy)

    def current():
        pr = api(f'{prefix}/pulls/{number}')
        identity.validate_open_pr(pr, number, policy)
        return pr['head']['sha'], pr['base']['ref'], pr['base']['sha']

    head, branch, base = current()
    listing = api(f'{prefix}/commits/{head}/check-runs?per_page=100&page=1&filter=all')
    checks = listing.get('check_runs')
    if (not isinstance(checks, list) or type(listing.get('total_count')) is not int
            or listing['total_count'] != len(checks) or len(checks) >= 100):
        raise ValueError('incomplete check inventory')
    output = Path(output)
    output.mkdir()
    cancelled = []
    for check in checks:
        if (check.get('name') != 'smoothie-gate' or check.get('head_sha') != head
                or check.get('conclusion') != 'success' or check.get('app', {}).get('id') != bot['app_id']):
            continue
        stamp = EXTERNAL_ID.fullmatch(check.get('external_id') or '')
        if not stamp or int(stamp[1]) != number:
            continue
        if (branch in policy['allowed_base_branches']
                and check.get('output', {}).get('summary', '').startswith(f'Base: {branch}@{base}\n')):
            continue
        run = identity.authenticate_withdrawal(api(f'{prefix}/actions/runs/{stamp[2]}'), repository, workflow, policy)
        if run.pr != number or run.run_id != int(stamp[2]) or run.attempt < int(stamp[3]):
            raise ValueError('prior approval does not belong to this pull request')
        identifier = check.get('id')
        if not identity._positive(identifier):
            raise ValueError('invalid check identifier')
        route = f'{prefix}/check-runs/{identifier}'
        journal = output / f'{identifier}.json'
        fields = ('id', 'name', 'head_sha', 'external_id')
        def verify(record, conclusion):
            if (any(record.get(k) != check[k] for k in fields)
                    or record.get('app', {}).get('id') != bot['app_id']
                    or record.get('conclusion') != conclusion):
                raise ValueError('check changed during target verification')

        verify(api(route), 'success')
        if current() != (head, branch, base):
            raise ValueError('target changed during verification')
        payload = {'conclusion': 'cancelled', 'output': {'title': 'Comparison superseded',
                   'summary': 'The pull request target changed. This check no longer approves the current comparison.'}}
        intent = {'status': 'outcome-uncertain', 'method': 'PATCH', 'route': route, 'request': payload,
                  'pr': number, 'head': head, 'base': base, 'external_id': check['external_id']}

        def write():
            verify(api.write('PATCH', route, payload, journal), 'cancelled')
            verify(api(route), 'cancelled')
            return {'status': 'published', 'receipt': {'route': route, 'head': head, 'pr': number}}

        if github_journal.run_once(journal, intent, write)['status'] != 'published':
            raise ValueError('uncertain withdrawal, reconcile the check before retrying')
        cancelled.append(identifier)
    return cancelled


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy', required=True)
    parser.add_argument('--pr-number', required=True, type=int)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    try:
        policy = read_object(args.policy, 65536)
        ids = withdraw(policy, args.pr_number, ApiPublisher(policy['repository']), args.out)
        print(json.dumps({'type': 'result', 'withdrawn': ids, 'output': args.out}))
        return 0
    except (ValueError, KeyError, TypeError, OSError, AttributeError, RecursionError) as error:
        print(json.dumps({'type': 'error', 'message': str(error), 'output': args.out}))
        return 2


if __name__ == '__main__':
    sys.exit(main())
