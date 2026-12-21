"""Load test: 20 clients sending random transfers at the same time.

  python loadtest/load.py          (runs for 60 seconds)
"""
import collections
import random
import sys
import threading
import time
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from api import account_id, transfer  # noqa: E402
from db import close_pool, open_pool, run_transaction  # noqa: E402

SECONDS, CLIENTS = 60, 20
results = collections.Counter()
nodes = collections.Counter()
lock = threading.Lock()


def query(sql):
    return run_transaction(lambda c: c.execute(sql).fetchone())[0]


def client(end):
    while time.time() < end:
        source, target = random.sample(range(1, 1001), 2)
        try:
            node = query("SELECT crdb_internal.node_id()")
            transfer(uuid.uuid4(), account_id(source), account_id(target),
                     random.randint(1, 10))
            outcome = "ok"
        except ValueError:
            node, outcome = None, "not enough money"
        except Exception as e:
            node, outcome = None, f"failed: {type(e).__name__}"
        with lock:
            results[outcome] += 1
            if node:
                nodes[node] += 1


def main():
    open_pool()
    before = query("SELECT count(*) FROM transfers")
    end = time.time() + SECONDS
    threads = [threading.Thread(target=client, args=(end,)) for _ in range(CLIENTS)]
    for t in threads:
        t.start()
    while time.time() < end:
        time.sleep(5)
        with lock:
            print(f"--- {results['ok']} transfers done, per node: {dict(sorted(nodes.items()))}")
    for t in threads:
        t.join()

    print("\nResults:", dict(results))
    print("Transfers per second:", round(results["ok"] / SECONDS, 1))
    print("Requests per node:", dict(sorted(nodes.items())))
    print("New rows in transfers:", query("SELECT count(*) FROM transfers") - before)
    print("Total money:", query("SELECT sum(balance) FROM accounts"))
    close_pool()


if __name__ == "__main__":
    main()
