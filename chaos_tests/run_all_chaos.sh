#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
PY=${PY:-$(command -v python3 || command -v python)}
if [ -z "$PY" ]; then
  echo "python3 or python is required" >&2
  exit 1
fi
echo "=== Chaos: packet drops (simulated at the sender, seeded) ==="
"$PY" -c "
import random
from transport import LoopbackTransport
random.seed(7)
t = LoopbackTransport(port=0, drop_rate=0.5)
attempted = 10
delivered = sum(1 for i in range(attempted) if t.send({'i': i}))
recv = sum(1 for _ in range(delivered) if t.recv(0.2))
t.close()
print(f'drop_rate=0.5 attempted={attempted} dropped={attempted - delivered} received={recv}')
assert 0 < delivered < attempted, 'seeded run should drop some but not all packets'
assert recv == delivered, 'every packet that was not dropped should arrive on loopback'
print('chaos passed')
"
echo "=== Done ==="
