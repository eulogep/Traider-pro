import json, pathlib, subprocess, sys
BASE = pathlib.Path(__file__).resolve().parent
SCRIPT = '/Users/eulogemabiala/.hermes/skills/research/grounded-citations/scripts/sources.py'
for item in json.loads((BASE / 'evidence_quotes.json').read_text()):
    subprocess.run([sys.executable, SCRIPT, '--ledger', str(BASE / 'ledger.json'), 'quote', str(item['id']), '--text', item['text'], '--from', item['from']], check=True)
