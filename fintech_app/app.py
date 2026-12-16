"""A small Flask service that simulates a fintech transaction API.

All data is dummy data kept in memory. There is no database,
no payment gateway and no authentication.
"""

from flask import Flask, jsonify, request

app = Flask(__name__)

SERVICE_NAME = "fintech-transaction-service"
VERSION = "1.0.0"

SUPPORTED_CURRENCIES = {"INR", "USD"}
MAX_AMOUNT = 100000

# Dummy transactions, used instead of a real database.
TRANSACTIONS = {
    "TXN1001": {"amount": 2500.00, "currency": "INR", "status": "SUCCESS"},
    "TXN1002": {"amount": 120.50, "currency": "USD", "status": "PENDING"},
    "TXN1003": {"amount": 99999.00, "currency": "INR", "status": "FAILED"},
}


@app.get("/")
def app_info():
    """Basic information about the service."""
    return jsonify(service=SERVICE_NAME, version=VERSION, status="running")


@app.get("/health")
def health():
    """Health check used by Docker, CI and load balancers."""
    return jsonify(status="UP")


@app.get("/transactions/<txn_id>")
def transaction_status(txn_id):
    """Return the status of a dummy transaction."""
    txn = TRANSACTIONS.get(txn_id.upper())
    if txn is None:
        return jsonify(error=f"Transaction {txn_id} not found"), 404
    return jsonify(transaction_id=txn_id.upper(), **txn)


@app.post("/transactions/validate")
def validate_transaction():
    """Check that a transaction request follows simple business rules."""
    data = request.get_json(silent=True) or {}
    errors = []

    amount = data.get("amount")
    # bool is a subclass of int in Python, so reject it explicitly.
    if not isinstance(amount, (int, float)) or isinstance(amount, bool):
        errors.append("amount must be a number")
    elif amount <= 0:
        errors.append("amount must be greater than 0")
    elif amount > MAX_AMOUNT:
        errors.append(f"amount must not exceed {MAX_AMOUNT}")

    if data.get("currency") not in SUPPORTED_CURRENCIES:
        errors.append(f"currency must be one of {sorted(SUPPORTED_CURRENCIES)}")

    if errors:
        return jsonify(valid=False, errors=errors), 400
    return jsonify(valid=True, message="Transaction is valid")


if __name__ == "__main__":
    # Development server only. The Docker image uses Gunicorn instead.
    app.run(host="0.0.0.0", port=8000, debug=True)
