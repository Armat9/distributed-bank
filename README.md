# Distributed Banking Transfer System

Built on CockroachDB v23.1 (3 nodes) behind HAProxy 3.4, with a Python (psycopg 3) CLI.
Starting point: https://github.com/LinlyBoi/dist-db-template

## ERD

```mermaid
erDiagram
    customers ||--o{ accounts : owns
    accounts ||--o{ transfers : sends
    accounts ||--o{ transfers : receives
    customers {
        uuid id PK
        string name
        string email UK
        timestamptz created_at
    }
    accounts {
        uuid id PK
        uuid customer_id FK
        decimal balance
        timestamptz created_at
    }
    transfers {
        uuid id PK
        uuid from_account FK
        uuid to_account FK
        decimal amount
        timestamptz created_at
    }
```

## Run it (Windows PowerShell)

```
docker compose up -d
docker compose cp db/schema.sql roach1:/tmp/schema.sql
docker compose cp db/seed.sql roach1:/tmp/seed.sql
docker compose exec roach1 cockroach sql --insecure -f /tmp/schema.sql
docker compose exec roach1 cockroach sql --insecure -f /tmp/seed.sql
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r app/requirements.txt
```

## Use it

```
.venv\Scripts\python app/api.py balance 1
.venv\Scripts\python app/api.py transfer 1 2 50
.venv\Scripts\python app/api.py transfer 1 2 50 --id <transfer id>
.venv\Scripts\python loadtest/load.py
```

## Distributed design

- Random UUID primary keys avoid a sequential write hotspot.
- `accounts` and `transfers` are split into 3 ranges each and scattered across the cluster.
- HAProxy balances connections round-robin and health-checks every node.

## Failure handling

- **Serialization retries:** `run_transaction()` retries with exponential backoff and jitter.
- **Idempotent sends:** the client creates the transfer ID; `ON CONFLICT DO NOTHING` stops a second payment.
- **Failover:** dropped connections are retried, and HAProxy removes dead nodes.

## Test results (20 concurrent clients, 60 seconds)

| Run | Successful transfers | Per second | Total balance after |
|---|---|---|---|
| All nodes up | 12,450 | 207.5 | 1,000,000.00 |
| roach2 stopped mid-run | 10,603 | 176.7 | 1,000,000.00 |

No transfer failed in either run.

Admin console: http://localhost:8080. HAProxy stats: http://localhost:8404.
The cluster runs in insecure mode, for local use only.
