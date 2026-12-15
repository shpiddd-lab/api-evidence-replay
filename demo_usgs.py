"""Reproduce the included USGS example without network access."""
from pathlib import Path
import copy
from evidence import Replay, digest, load, verify

def main():
    rows = load(Path(__file__).with_name('usgs_fixture.json'))
    replay = Replay(rows, max_age_ms=1000)
    response = replay.call('count_earthquakes', rows[0]['request'])
    replay.finish()
    print(f"PASS: offline replay returned {response['count']} events")
    changed = copy.deepcopy(rows)
    changed[0]['response']['count'] += 1
    old = copy.deepcopy(rows)
    old[0]['source_ms'] = old[0]['end_ms'] - 1001
    old[0]['sha256'] = digest(old[0])
    for name, fixture, expected in [('edited', changed, 'checksum mismatch'),
                                    ('simulated stale', old, 'stale response')]:
        try:
            verify(fixture, 1000)
        except ValueError as exc:
            if str(exc) != expected:
                raise
            print(f'PASS: {name} fixture rejected ({exc})')
        else:
            raise RuntimeError(f'{name} fixture was accepted')

if __name__ == '__main__':
    main()
