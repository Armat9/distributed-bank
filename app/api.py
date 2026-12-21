"""Banking transfer CLI.

  python app/api.py balance 1
  python app/api.py transfer 1 2 50
  python app/api.py transfer 1 2 50 --id <uuid>   (re-send the same transfer)
"""
import argparse
import hashlib
import uuid
from decimal import Decimal

from psycopg import errors

from db import close_pool, open_pool, run_transaction


def account_id(number):
    """Account number (1-1000) to the UUID created by seed.sql."""
    return uuid.UUID(hashlib.md5(f"account{number}".encode()).hexdigest())


def money(text):
    value = Decimal(text)
    if not value.is_finite() or value <= 0 or value.as_tuple().exponent < -2:
        raise argparse.ArgumentTypeError("use a positive amount, max 2 decimals")
    return value


def transfer(transfer_id, source, target, amount):
    def work(conn):
        # 1. Record the transfer. If this ID already exists, move nothing.
        new = conn.execute(
            "INSERT INTO transfers (id, from_account, to_account, amount) "
            "VALUES (%s, %s, %s, %s) ON CONFLICT (id) DO NOTHING RETURNING id",
            (transfer_id, source, target, amount),
        ).fetchone()
        if new is None:
            return "Already recorded: no money moved again."
        # 2. Take the money only if there is enough.
        debit = conn.execute(
            "UPDATE accounts SET balance = balance - %s "
            "WHERE id = %s AND balance >= %s",
            (amount, source, amount),
        )
        if debit.rowcount != 1:
            raise ValueError("Not enough money.")  # rolls everything back
        # 3. Give it to the receiver.
        conn.execute(
            "UPDATE accounts SET balance = balance + %s WHERE id = %s",
            (amount, target),
        )
        return "Transfer complete."

    return run_transaction(work)


def balance(account):
    row = run_transaction(lambda conn: conn.execute(
        "SELECT balance FROM accounts WHERE id = %s", (account,)).fetchone())
    return f"Balance: {row[0]}" if row else "No such account."


def main():
    parser = argparse.ArgumentParser(description="Banking transfer CLI")
    commands = parser.add_subparsers(dest="command", required=True)
    b = commands.add_parser("balance")
    b.add_argument("account", type=int)
    t = commands.add_parser("transfer")
    t.add_argument("source", type=int)
    t.add_argument("target", type=int)
    t.add_argument("amount", type=money)
    t.add_argument("--id", type=uuid.UUID, help="reuse to re-send a transfer")
    args = parser.parse_args()

    open_pool()
    try:
        if args.command == "balance":
            print(balance(account_id(args.account)))
        else:
            transfer_id = args.id or uuid.uuid4()
            print(f"Transfer ID: {transfer_id}")
            print(transfer(transfer_id, account_id(args.source),
                           account_id(args.target), args.amount))
    except errors.ForeignKeyViolation:
        print("No such account.")
    except errors.CheckViolation:
        print("Not allowed: sender and receiver must be different.")
    except ValueError as e:
        print(e)
    finally:
        close_pool()


if __name__ == "__main__":
    main()
