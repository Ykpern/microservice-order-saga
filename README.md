# Order Saga Simulator

A checkout spanning multiple services may need to compensate an earlier step when a later step fails. This example models that idea without contacting a payment provider.

[![Tests](https://github.com/Ykpern/microservice-order-saga/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/microservice-order-saga/actions/workflows/tests.yml)

## Start with a reproducible request

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/microservice-order-saga.git
cd microservice-order-saga
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Compensate completed steps, not hypothetical work

The core inventory and payment simulations reserve, authorize and roll back stock when simulated approval is false. The compensation journal records received, reserved, paid, committed, rejected or compensated transitions and checks that remaining plus committed stock equals initial inventory.

The state journal records whether reservation actually succeeded before considering rollback. It exposes the sequence of simulated transactions but provides no process isolation, message broker or distributed consistency guarantee.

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

## A rejected payment must restore inventory

Five units are available initially. An order that reserves three fails payment and compensates; a later approved order commits two, leaving three. The journal verifies the inventory conservation invariant.

`stock` is the starting quantity; each order provides quantity, total and an illustrative approval flag.

Fixture: [`examples/scenario.json`](examples/scenario.json). Fields — `stock`: integer; `orders`: array (3 items; object).

- Core final stock: `3` (`final_stock`)
- Confirmed simulated total: `50` (`confirmed_total`)
- Stock conservation after compensation: `true` (`engineering_analysis.inventory_invariant`)

## Local service and batch requests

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

## Regression and integration checks

[`test_compensation_journal.py`](test_compensation_journal.py) checks the sample invariants, including:

```python
self.assertTrue(report['inventory_invariant'])
self.assertIn('compensated', report['journal'][0]['steps'])
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_saga_services.py
python test_saga_replay.py
python test_server.py
python test_compensation_journal.py
python test_client.py
python test_batch_runner.py
```

## Implementation entry points

- [`saga_services.py`](saga_services.py) — Replay order and compensation. Code: `Inventory`, `Payment`, `order`.
- [`saga_replay.py`](saga_replay.py) — Inventory invariant report (scenario orchestration). Code: `base_run`, `run`.
- [`compensation_journal.py`](compensation_journal.py) — Record saga transition journal. Code: `analyze`.

## Exercise another request sequence

Set an order's approval flag to false and compare the transition journal and inventory before/after compensation.

## Deployment boundaries

The saga is synchronous and local, with no real payment, durable message bus or cross-service recovery guarantee.
