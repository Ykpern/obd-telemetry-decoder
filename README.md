# OBD-II Telemetry Decoder

[![Tests](https://github.com/Ykpern/obd-telemetry-decoder/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/obd-telemetry-decoder/actions/workflows/tests.yml)

A useful telemetry decoder should distinguish a valid measurement from unsupported or malformed responses. This project works with a small offline OBD-style sample vocabulary.

## How it works

The decoder recognizes selected response PIDs for speed, RPM and coolant temperature. The reporting workflow creates timestamped records and metrics. The resampler groups successfully decoded values by signal, tracks gaps and computes a time-weighted mean using adjacent sample intervals.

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

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/obd-telemetry-decoder.git
cd obd-telemetry-decoder
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`frames` includes numeric `time` and a hexadecimal response string; unsupported frames are recorded as invalid.

| Field | Shape in the fixture |
| --- | --- |
| `frames` | array (4 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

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

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `invalid` | Rejected core frames | `[{"time": 3, "reason": "Unsupported response"}]` |
| `metrics` | Decoded signal metrics | `{"kmh": {"latest": 100, "min": 80, "max": 100, "mean": 90.0}, "rpm": {"latest": 1726.0, "min": 1726.0, "max": 1726.0, "mean": 1726.0}}` |
| `engineering_analysis.channels` | Per-channel ranges and time-weighted means | Object with `kmh`, `rpm` |

The `engineering_analysis` section comes from `signal_resampler.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Provide a second valid speed observation with a different time interval and inspect the time-weighted result.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`obd_codec.py`](obd_codec.py) | Decode known response PIDs. |
| [`obd_session.py`](obd_session.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`signal_resampler.py`](signal_resampler.py) | Aggregate signal series. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `signal_resampler.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_signal_resampler.py`](test_signal_resampler.py) pins the following sample expectations (excerpt):

```python
self.assertGreaterEqual(len(report['channels']), 1)
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_obd_codec.py
python test_obd_session.py
python test_server.py
python test_signal_resampler.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

Only a few demonstration responses are supported; this does not perform live vehicle diagnostics or transmit diagnostic requests.
