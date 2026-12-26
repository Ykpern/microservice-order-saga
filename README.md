# Order Saga Simulator

[![Tests](https://github.com/Ykpern/microservice-order-saga/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/microservice-order-saga/actions/workflows/tests.yml)

A checkout spanning multiple services may need to compensate an earlier step when a later step fails. This example models that idea without contacting a payment provider.

## How it works

The core inventory and payment simulations reserve, authorize and roll back stock when simulated approval is false. The compensation journal records received, reserved, paid, committed, rejected or compensated transitions and checks that remaining plus committed stock equals initial inventory.

### Order saga and compensation

The simulated saga reserves stock before the payment decision. A declined authorization compensates the reservation; conservation is checked at the end.

```mermaid
flowchart TD
    START["Initialize inventory and saga journal"] --> A
    A["Order received"] --> B{"Enough available inventory?"}
    B -->|No| C["Rejected"]
    B -->|Yes| D["Reserve quantity"]
    D --> E{"Synthetic payment approved?"}
    E -->|Yes| F["Mark paid and committed"]
    F --> G["Accumulate committed quantity and revenue"]
    E -->|No| H["Record payment declined"]
    H --> I["Compensate by restoring stock"]
    C --> J["Append saga transition journal"]
    G --> J
    I --> J
    J --> K{"Orders remain?"}
    K -->|Yes| A
    K -->|No| L["Check available plus committed equals initial stock"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/microservice-order-saga.git
cd microservice-order-saga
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

`stock` is the starting quantity; each order provides quantity, total and an illustrative approval flag.

| Field | Shape in the fixture |
| --- | --- |
| `stock` | integer |
| `orders` | array (3 items; object) |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "stock": 5,
  "orders": [
    {
      "id": "a",
      "approve": false,
      "quantity": 3,
      "total": 100
    },
    {
      "id": "b",
      "approve": true,
      "quantity": 2,
      "total": 50
    },
    {
      "id": "c",
      "approve": true,
      "quantity": 4,
      "total": 80
    }
  ]
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `final_stock` | Core final stock | `3` |
| `confirmed_total` | Confirmed simulated total | `50` |
| `engineering_analysis.inventory_invariant` | Stock conservation after compensation | `true` |

The `engineering_analysis` section comes from `compensation_journal.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Set an order's approval flag to false and compare the transition journal and inventory before/after compensation.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`saga_services.py`](saga_services.py) | Replay order and compensation. |
| [`saga_replay.py`](saga_replay.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`compensation_journal.py`](compensation_journal.py) | Record saga transition journal. |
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

The scenario and `compensation_journal.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_compensation_journal.py`](test_compensation_journal.py) pins the following sample expectations (excerpt):

```python
self.assertTrue(report['inventory_invariant'])
self.assertIn('compensated', report['journal'][0]['steps'])
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_saga_services.py
python test_saga_replay.py
python test_server.py
python test_compensation_journal.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The saga is synchronous and local, with no real payment, durable message bus or cross-service recovery guarantee.
