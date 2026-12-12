"""Run against the local Docker lab, with no other clients writing."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
import uuid
import requests

BASE = 'http://localhost:5050'
CATALOG = 'http://localhost:5001'

def info():
    return requests.get(BASE + '/info/1', timeout=10)

def notify(phase, token):
    r = requests.post(BASE + '/cache/invalidate', json={'phase': phase, 'transaction_id': token}, timeout=5)
    r.raise_for_status()

def main():
    before = info()
    before.raise_for_status()
    stock = before.json()['quantity']
    assert stock == 3, f'Expected stock 3, found {stock}; no purchases started'
    token = str(uuid.uuid4())
    try:
        notify('begin', token)
        with ThreadPoolExecutor(max_workers=8) as pool:
            codes = list(pool.map(lambda _: info().status_code, range(8)))
        print('Concurrent reads during gate:', codes)
        assert codes == [503] * 8
    finally:
        notify('end', token)
    after = info()
    after.raise_for_status()
    assert after.json()['quantity'] == stock
    print('PASS: read gate and recovery')
    def buy(_):
        r = requests.post(BASE + '/purchase/1', timeout=45)
        return r.status_code, r.json()
    with ThreadPoolExecutor(max_workers=5) as pool:
        results = list(pool.map(buy, range(5)))
    for result in results:
        print(result)
    counts = Counter(code for code, _ in results)
    print('Purchase statuses:', dict(counts))
    assert counts == {200: 3, 409: 2}, 'Unexpected outcome; inspect logs, do not retry automatically'
    ids = [body['order_id'] for code, body in results if code == 200]
    assert len(set(ids)) == 3
    for url in (BASE, CATALOG, BASE):
        r = requests.get(url + '/info/1', timeout=10)
        r.raise_for_status()
        assert r.json()['quantity'] == 0
    print('PASS: 3 unique purchases, 2 rejected, final stock 0')
    print('Compare both order databases separately to verify replication.')

if __name__ == '__main__':
    main()
