"""Install the exact hosted simulator checker before exposing its path to later steps."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from request_json import read_object


def install(sim, policy, output):
    digest = policy.get('pins', {}).get('checker_sha256')
    if not (sim / 'checkers/rust_exec.py').is_file():
        if digest is not None:
            raise ValueError('checker pin does not match Python simulator')
        return None
    if not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest):
        raise ValueError('Rust simulator requires pins.checker_sha256')
    if (sim / 'checkers/smoothie-sim-checks').exists():
        raise ValueError('simulator checkout shadows the pinned checker')
    url = f'https://assets.smoothieware.org/smoothie-gate/{digest}/smoothie-sim-checks'
    with output.open('xb') as handle:
        subprocess.run(['/usr/bin/curl', '-q', '--fail', '--silent', '--show-error',
                        '--max-time', '90', '--max-filesize', '67108864', url],
                       stdout=handle, check=True)
    if hashlib.sha256(output.read_bytes()).hexdigest() != digest:
        raise ValueError('simulator checker digest mismatch')
    output.chmod(0o555)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--policy', required=True)
    parser.add_argument('--sim-dir', type=Path, required=True)
    args = parser.parse_args()
    try:
        output = Path(os.environ['RUNNER_TEMP']) / 'smoothie-sim-checks'
        digest = install(args.sim_dir, read_object(args.policy, 65536), output)
        if digest:
            with open(os.environ['GITHUB_ENV'], 'a') as handle:
                handle.write(f'SMOOTHIE_SIM_CHECKS={output}\n')
        print(json.dumps({'type': 'result', 'checker_sha256': digest,
                          'output': str(output) if digest else None}))
        return 0
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        print(json.dumps({'type': 'error', 'message': str(error)}))
        return 2


if __name__ == '__main__':
    sys.exit(main())
