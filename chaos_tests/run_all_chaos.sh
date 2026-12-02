#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
PY=${PY:-$(command -v python3 || command -v python)}
if [ -z "$PY" ]; then
  echo "python3 or python is required" >&2
  exit 1
fi
echo "=== Chaos: packet drops ==="
"$PY" -c "
from transport import LoopbackTransport
t = LoopbackTransport(port=9710, drop_rate=0.5)
sent = 10
for i in range(sent):
    t.send({'i': i})
recv = sum(1 for _ in range(sent) if t.recv(0.2))
t.close()
print(f'drop_rate=0.5 sent={sent} received={recv}')
assert recv < sent
print('chaos passed')
"
echo "=== Done ==="
