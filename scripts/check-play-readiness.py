"""Report external release gates separately from whether an AAB builds."""
import argparse
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--strict', action='store_true', help='Fail until privacy environment settings are confirmed')
args = parser.parse_args()
config = json.loads((root / 'server/legal/privacy-config.json').read_text(encoding='utf-8'))
pending = []
days = config.get('azure_log_retention_days')
if not config.get('azure_settings_verified') or not config.get('azure_region') or type(days) is not int or days < 0:
    pending.append('Confirm actual Azure region/log retention and update privacy-config.json; regenerate privacy HTML.')
print('Play release readiness: ' + ('PRIVACY REVIEW REQUIRED' if pending else 'privacy configuration recorded'))
for item in pending:
    print('- ' + item)
print('- Deploy server/legal to the existing Azure app and verify the public /api/privacy URL.')
print('- Review school content rights, Data safety, Play signing identity and required closed testing in Play Console.')
if args.strict and pending:
    raise SystemExit(1)
