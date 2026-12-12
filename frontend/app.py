from flask import Flask, jsonify, request
import requests
import os
from itertools import cycle
from threading import Lock

if __package__:
    from .cache import ReadCache
else:
    from cache import ReadCache

app = Flask(__name__)
read_cache = ReadCache()
CACHE_ENABLED = os.getenv("CACHE_ENABLED", "true").lower() == "true"
ORDER_REQUEST_TIMEOUT = float(os.getenv("ORDER_REQUEST_TIMEOUT", "75"))


def replica_urls(plural, singular, default):
    return [
        url.strip().rstrip("/")
        for url in os.getenv(plural, os.getenv(singular, default)).split(",")
        if url.strip()
    ]


catalog_replicas = cycle(replica_urls(
    "CATALOG_URLS", "CATALOG_URL", "http://127.0.0.1:5001"
))

order_replicas = cycle(replica_urls(
    "ORDER_URLS", "ORDER_URL", "http://127.0.0.1:5002"
))

replica_lock = Lock()


def next_replica(replicas):
    with replica_lock:
        return next(replicas)


def read_conflict():
    return jsonify({"error": "Catalog update in progress or read invalidated",
                    "status": "retry_read"}), 503


@app.route("/search/<topic>", methods=["GET"])
def search(topic):
    key = ("search", topic)
    cache_version = read_cache.version()
    if not read_cache.read_allowed(cache_version):
        return read_conflict()
    if CACHE_ENABLED:
        cached = read_cache.get(key)
        if cached is not None:
            if not read_cache.read_allowed(cache_version):
                return read_conflict()
            print("CACHE HIT:", key, flush=True)
            return jsonify(cached), 200
        print("CACHE MISS:", key, flush=True)
    try:
        response = requests.get(
            f"{next_replica(catalog_replicas)}/search/{topic}",
            timeout=5
        )
        result = response.json()
        if not read_cache.read_allowed(cache_version):
            return read_conflict()
        if CACHE_ENABLED and response.status_code == 200:
            read_cache.set(key, result, cache_version)
        # Print nicely formatted search results.
        if response.status_code == 200 and isinstance(result, list):
            print("\n========== SEARCH RESULTS ==========", flush=True)
            print(f"Topic: {topic}", flush=True)
            if result:
                for book in result:
                    print(
                        f"Book ID: {book.get('id')} | "
                        f"Title: {book.get('title')}",
                        flush=True
                    )
            else:
                print("No books found.", flush=True)
            print("====================================\n", flush=True)
        if not read_cache.read_allowed(cache_version):
            return read_conflict()
        return jsonify(result), response.status_code
    except (requests.RequestException, ValueError):
        return jsonify({
            "error": "Catalog service unavailable or invalid response"
        }), 503


@app.route("/info/<int:item_id>", methods=["GET"])
def info(item_id):
    key = ("info", item_id)
    cache_version = read_cache.version()
    if not read_cache.read_allowed(cache_version):
        return read_conflict()
    if CACHE_ENABLED:
        cached = read_cache.get(key)
        if cached is not None:
            if not read_cache.read_allowed(cache_version):
                return read_conflict()
            print("CACHE HIT:", key, flush=True)
            return jsonify(cached), 200
        print("CACHE MISS:", key, flush=True)
    try:
        response = requests.get(
            f"{next_replica(catalog_replicas)}/info/{item_id}",
            timeout=5
        )
        result = response.json()
        if not read_cache.read_allowed(cache_version):
            return read_conflict()
        if CACHE_ENABLED and response.status_code == 200:
            read_cache.set(key, result, cache_version)
        # Print nicely formatted book information.
        if response.status_code == 200 and isinstance(result, dict):
            print("\n========== BOOK INFORMATION ==========", flush=True)
            print(f"Book ID : {item_id}", flush=True)
            print(f"Title   : {result.get('title')}", flush=True)
            print(f"Price   : ${result.get('price')}", flush=True)
            print(f"Stock   : {result.get('quantity')}", flush=True)
            print("======================================\n", flush=True)
        if not read_cache.read_allowed(cache_version):
            return read_conflict()
        return jsonify(result), response.status_code
    except (requests.RequestException, ValueError):
        return jsonify({
            "error": "Catalog service unavailable or invalid response"
        }), 503


@app.route("/purchase/<int:item_id>", methods=["POST"])
def purchase(item_id):
    try:
        response = requests.post(
            f"{next_replica(order_replicas)}/purchase/{item_id}",
            timeout=ORDER_REQUEST_TIMEOUT
        )
        return jsonify(response.json()), response.status_code
    except (requests.RequestException, ValueError):
        # A lost response does not prove that the purchase failed.
        # Never retry a write automatically on another replica.
        return jsonify({
            "error": "Order service unavailable or invalid response",
            "status": "outcome_unknown",
            "message": "Purchase outcome unknown; do not automatically retry"
        }), 503


@app.route("/cache/invalidate", methods=["POST"])
def invalidate_cache():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid JSON"}), 400
    transaction_id = data.get("transaction_id")
    phase = data.get("phase")
    if not isinstance(transaction_id, str) or not transaction_id:
        return jsonify({"error": "transaction_id is required"}), 400
    if phase == "begin":
        read_cache.begin_update(transaction_id)
    elif phase == "end":
        read_cache.end_update(transaction_id)
    else:
        return jsonify({"error": "Invalid phase"}), 400
    print("CACHE INVALIDATION:", phase, transaction_id, flush=True)
    return jsonify({"status": "success", "phase": phase}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
