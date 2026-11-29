#!/usr/bin/env python3

import pathlib
import sys
import subprocess

EXAMPLES = list(pathlib.Path('examples').glob('*.yaml'))

DIRECTORY = pathlib.Path('examples-output')


print('run', [pathlib.Path(__file__).name] + sys.argv[1:])

for path in EXAMPLES:
    cmd = [sys.executable, '-m', 'dmengine', '--report', str(path), str(DIRECTORY)]
    cmd += sys.argv[1:]
    print('', f'subprocess.run({cmd!r})', sep='\n')
    subprocess.run(cmd, check=True)
