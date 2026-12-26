# OBD-II Telemetry Decoder

A useful telemetry decoder should distinguish a valid measurement from unsupported or malformed responses. This project works with a small offline OBD-style sample vocabulary.

[![Tests](https://github.com/Ykpern/obd-telemetry-decoder/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/obd-telemetry-decoder/actions/workflows/tests.yml)

## Quick start

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/obd-telemetry-decoder.git
cd obd-telemetry-decoder
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Two speed readings and one RPM response

The fixture decodes speed readings of 80 and 100 and one RPM sample; `00` is rejected as unsupported. The arithmetic speed mean is 90, while the interval-weighted sample mean is 80.

`frames` includes numeric `time` and a hexadecimal response string; unsupported frames are recorded as invalid.

Input from [`examples/scenario.json`](examples/scenario.json):

```json
{
  "frames": [
    {
      "time": 0,
      "hex": "41 0D 50"
    },
    {
      "time": 1,
      "hex": "41 0D 64"
    },
    {
      "time": 2,
      "hex": "41 0C 1A F8"
    },
    {
      "time": 3,
      "hex": "00"
    }
  ]
}
```

- Rejected core frames: `[{"time": 3, "reason": "Unsupported response"}]` (`invalid`)
- Decoded signal metrics: `{"kmh": {"latest": 100, "min": 80, "max": 100, "mean": 90.0}, "rpm": {"latest": 1726.0, "min": 1726.0, "max": 1726.0, "mean": 1726.0}}` (`metrics`)
- Per-channel ranges and time-weighted means: Object with `kmh`, `rpm` (`engineering_analysis.channels`)

## Each channel has its own clock

The decoder recognizes selected response PIDs for speed, RPM and coolant temperature. The reporting workflow creates timestamped records and metrics. The resampler groups successfully decoded values by signal, tracks gaps and computes a time-weighted mean using adjacent sample intervals.

RPM timestamps must not manufacture new speed measurements. The channel analysis groups decoded observations before weighting intervals, preserving a distinction between latest reading and duration-weighted value.

### PID decoding and channel statistics

The resampler processes known response PIDs into timestamped channels, then derives range and interval-weighted statistics.

```mermaid
flowchart TD
    A["Recorded OBD response frames"] --> B["Sort frames by time"]
    B --> C{"Supported response and size?"}
    C -->|No| X["Increment invalid-frame count"]
    C -->|Yes| D{"Decoded PID"}
    D -->|Speed| E["Append speed value to channel"]
    D -->|RPM| F["Append engine-speed value to channel"]
    D -->|Coolant| G["Append temperature value to channel"]
    E --> H{"More frames?"}
    F --> H
    G --> H
    X --> H
    H -->|Yes| C
    H -->|No| I["Build adjacent time intervals per channel"]
    I --> J{"Positive observation duration?"}
    J -->|Yes| K["Calculate time-weighted mean"]
    J -->|No| L["Use latest value"]
    K --> M["Per-channel min, max and mean"]
    L --> M
```

### Source paths

- [`obd_codec.py`](obd_codec.py) — Decode known response PIDs. Code: `decode`.
- [`obd_session.py`](obd_session.py) — Telemetry channel report (scenario orchestration). Code: `base_run`, `run`.
- [`signal_resampler.py`](signal_resampler.py) — Aggregate signal series. Code: `analyze`.

## Try another case

Provide a second valid speed observation with a different time interval and inspect the time-weighted result.

## Check the implementation

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_obd_codec.py
python test_obd_session.py
python test_server.py
python test_signal_resampler.py
python test_client.py
python test_batch_runner.py
```

[`test_signal_resampler.py`](test_signal_resampler.py) checks the sample invariants, including:

```python
self.assertGreaterEqual(len(report['channels']), 1)
```

## Known limitations

Only a few demonstration responses are supported; this does not perform live vehicle diagnostics or transmit diagnostic requests.

<details>
<summary>HTTP and batch tools — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
