"""Validate and replay explicitly sanitized JSON API fixtures offline."""
import argparse
import hashlib
import json
from pathlib import Path

MAX_BYTES = 4 * 1024 * 1024

def require(ok, message):
    if not ok:
        raise ValueError(message)

def unique(pairs):
    result = {}
    for k, v in pairs:
        require(k not in result, 'duplicate JSON key')
        result[k] = v
    return result

def parse(value):
    def invalid(_):
        raise ValueError('non-finite number')
    return json.loads(value, object_pairs_hook=unique, parse_constant=invalid)

def digest(row):
    encoded = json.dumps({k:v for k,v in row.items() if k != 'sha256'}, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()
    return hashlib.sha256(encoded).hexdigest()

def verify(rows, max_age_ms):
    require(type(max_age_ms) is int and max_age_ms >= 0, 'invalid max age')
    require(isinstance(rows, list) and bool(rows), 'empty or invalid fixture')
    previous_end = -1
    for i, row in enumerate(rows):
        require(isinstance(row, dict) and set(row) == {'operation','request','response','source_ms','start_ms','end_ms','sha256'}, 'invalid record schema')
        require(isinstance(row['operation'], str) and bool(row['operation']), 'invalid operation')
        require(all(type(row[k]) is int and row[k] >= 0 for k in ('source_ms','start_ms','end_ms')), 'invalid timestamp')
        require(row['source_ms'] <= row['end_ms'] and previous_end <= row['start_ms'] <= row['end_ms'], 'invalid timeline')
        require(row['end_ms'] - row['source_ms'] <= max_age_ms, 'stale response')
        require(digest(row) == row['sha256'], 'checksum mismatch')
        previous_end = row['end_ms']
    return len(rows)

class Replay:
    def __init__(self, rows, max_age_ms):
        # Freeze a JSON-compatible copy to prevent caller mutation after validation.
        self.rows = parse(json.dumps(rows, allow_nan=False))
        verify(self.rows, max_age_ms)
        self.position = 0
    def call(self, operation, request):
        require(self.position < len(self.rows), 'fixture exhausted')
        row = self.rows[self.position]
        require(row['operation'] == operation and json.dumps(row['request'], sort_keys=True, allow_nan=False) == json.dumps(request, sort_keys=True, allow_nan=False), 'unexpected request')
        self.position += 1
        return parse(json.dumps(row['response'], allow_nan=False))
    def finish(self):
        require(self.position == len(self.rows), 'unused records')

def load(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, 'fixture too large')
    return parse(raw)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('fixture')
    p.add_argument('--max-age-ms', type=int, required=True)
    a = p.parse_args()
    try:
        count = verify(load(a.fixture), a.max_age_ms)
    except (ValueError, OSError, RecursionError, TypeError) as e:
        p.exit(1, f'FAIL: {e}\n')
    print(f'PASS: {count} records')

if __name__ == '__main__':
    main()
