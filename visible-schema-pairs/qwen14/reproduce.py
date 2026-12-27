"""Run the base release plus the four supplementary Qwen3-14B rows."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from collections import defaultdict

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def main():
    if not __debug__:
        raise SystemExit("Run without -O or -OO.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT/'results')
    parser.add_argument('--db-root', type=Path)
    args = parser.parse_args()
    out = args.output.resolve()
    for line in (HERE/'SHA256SUMS.txt').read_text().splitlines():
        digest, name = line.split('  ',1)
        if hashlib.sha256((HERE/name).read_bytes()).hexdigest() != digest:
            raise ValueError('Supplement checksum mismatch: '+name)
    subprocess.run([sys.executable, '-I', str(HERE/'verify_predictions.py')], check=True)
    cmd = [sys.executable, '-I', str(ROOT/'reproduce.py'), '--output', str(out)]
    if args.db_root is not None:
        cmd.extend(['--db-root', str(args.db_root.resolve())])
    subprocess.run(cmd, check=True)
    sys.path[:0] = [str(HERE), str(ROOT/'code')]
    from scale14 import run

    def records(name):
        if name == 'qwen14_scores.csv':
            with (HERE/name).open(newline='') as f:
                yield from csv.DictReader(f)
        else:
            with (ROOT/'data'/name).open(encoding='utf-8') as f:
                yield from map(json.loads,f)

    tables = defaultdict(list)
    run(tables, records, out, ROOT/'data')
    assert tables['23'] == [['Qwen3-14B',24,'344/327','-','-']]
    assert tables['18'] == [
        ['14B','BIRD','388/388','288/43','32.19','[23.75, 39.20]'],
        ['14B','Spider orig.','429/429','248/17','24.11','[19.19, 29.10]'],
        ['14B','Spider set','685/682','394/42','36.43','[29.71, 43.70]']]
    for num, n in [('18',6),('23',3)]:
        path = out / f'table_{num}.csv'
        with path.open(newline='') as f:
            assert len(list(csv.reader(f))) == n
        with path.open('a',newline='') as f:
            csv.writer(f).writerows(tables[num])
    print('PASS: Table 18 has 9 rows and Table 23 has 4 rows. Total: 150 rows in 23 numerical tables.')


if __name__ == '__main__':
    main()
