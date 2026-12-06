"""Ensure the delivered APK/AAB actually contain the reviewed offline notices."""
import argparse
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--apk', type=Path, required=True)
parser.add_argument('--aab', type=Path, required=True)
args = parser.parse_args()
source = root / 'server/legal'
for path, prefix in [(args.apk, 'assets/'), (args.aab, 'base/assets/')]:
    with zipfile.ZipFile(path) as z:
        for file in source.rglob('*'):
            if file.is_file():
                name = prefix + file.relative_to(source).as_posix()
                if z.read(name) != file.read_bytes():
                    raise SystemExit(f'Stale or missing legal asset in {path.name}: {name}')
        if path.suffix == '.aab':
            names = z.namelist()
            if not any(n.startswith('META-INF/') and n.endswith('.SF') for n in names):
                raise SystemExit('Expected a signed AAB (no signature manifest found)')
    print(f'Reviewed legal assets match {path.name}')
