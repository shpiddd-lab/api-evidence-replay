# API Evidence Replay

Early-stage, standard-library Python utility for checking sanitized API fixtures and replaying sequential request/response exchanges offline. Intended for integration tests involving time-sensitive APIs, where stale responses and modified fixtures can invalidate a result.

## Quick start (Python 3.10+)

```sh
python evidence.py example.json --max-age-ms 20
python -m unittest -v
```

```python
from evidence import Replay, load
replay = Replay(load('example.json'), max_age_ms=20)
assert replay.call('read_sensor', {'id':'demo'}) == {'value':42}
replay.finish()
```

Each record has an operation name, JSON request and response, integer timestamps in milliseconds on the same clock, and a SHA-256 digest of the canonical JSON record excluding the digest field. The checker rejects overlapping or out-of-order exchanges, invalid timestamps, stale responses, changed records, duplicate JSON keys and non-finite JSON numbers. Replay rejects unexpected requests, exhaustion and unused records.

## Scope and limitations

This is an offline prototype, not a network recorder or an HTTP mocking framework. Only explicitly sanitized fixtures should be used. The included sample is fictional. Never include API credentials, private URLs, customer information, or real account data. Hashes detect changes relative to the stored digest but do not authenticate the source or prevent intentional replacement of both content and hash. Clock synchronization and source timestamps are assumed, not independently verified. Concurrent exchanges and automatic redaction are not implemented. No external dependencies or API calls.

## Status

New standalone prototype; external adoption has not yet been established. Licensed under MIT; see LICENSE. No external adoption is claimed.

## Reproduce a live API capture offline

The bundled `usgs_fixture.json` contains the numeric response from the public
[USGS Earthquake Catalog count endpoint](https://earthquake.usgs.gov/fdsnws/event/1/count?starttime=2024-01-01&endtime=2024-02-01&minmagnitude=6&format=geojson), captured at 2026-12-14T21:48:41.079000+00:00
(HTTP 200; response Date: Mon, 14 Dec 2026 21:48:13 GMT). It contains no account data or
credentials. The query counts magnitude 6+ events between the recorded dates.
The example uses the time our client finished reading the response as the
fixture source timestamp. It does not claim the age or freshness of the
underlying earthquake catalogue. The stale case explicitly simulates an
older timestamp; it is not an observed USGS failure.

Run `python demo_usgs.py` offline to replay the actual response and confirm that
both an edited response and a simulated stale response are rejected.
See the [USGS API documentation](https://earthquake.usgs.gov/fdsnws/event/1/).

## How it differs

- [VCR.py](https://vcrpy.readthedocs.io/en/latest/) records and replays HTTP
  traffic through supported clients. Use it when automatic interception and
  HTTP cassettes are the goal. This project takes explicitly selected local
  JSON records and checks ordering, a caller-defined age limit and a digest.
- [pytest monkeypatch](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)
  lets tests substitute an HTTP call or prevent network access. This project
  validates the evidence fed into such tests; it does not replace patching.
