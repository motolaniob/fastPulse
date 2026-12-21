#!/usr/bin/env bash
# Starts raw and wrapped servers, hits both identically, diffs, stops them.
# Run with your venv active. usage: ./examples/regression.sh
# Optional env: RAW_PORT, WRAP_PORT, PYTHON
cd "$(dirname "$0")" || exit 1
RAW_PORT=${RAW_PORT:-8000}; WRAP_PORT=${WRAP_PORT:-8001}; PYTHON=${PYTHON:-python}
WORK=$(mktemp -d)
mkdir -p "$WORK/raw" "$WORK/wrapped"
seq 1 100000 > "$WORK/big.txt"

port_open() { (exec 3<>/dev/tcp/127.0.0.1/$1) 2>/dev/null; }
for p in $RAW_PORT $WRAP_PORT; do
  port_open $p && { echo "port $p already in use, stop the old server first"; exit 1; }
done

stop() { kill $RAW_PID $WRAP_PID 2>/dev/null; wait $RAW_PID $WRAP_PID 2>/dev/null; }
trap stop EXIT

$PYTHON -u -m uvicorn raw_app:application --port $RAW_PORT > "$WORK/raw_server.log" 2>&1 &
RAW_PID=$!
$PYTHON -u -m uvicorn wrapped_app:app --port $WRAP_PORT > "$WORK/wrapped_server.log" 2>&1 &
WRAP_PID=$!

for p in $RAW_PORT $WRAP_PORT; do
  for i in $(seq 1 50); do port_open $p && break; sleep 0.2; done
  port_open $p || { echo "server on $p failed to start, see $WORK/*_server.log"; exit 1; }
done

hit() {
  local PORT=$1 OUT=$2
  curl -sS -i -w "\n" localhost:$PORT/ > $OUT/01_root.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/empty > $OUT/02_empty.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/count > $OUT/03_count.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/slow > $OUT/04_slow.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/block > $OUT/05_block.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/boom > $OUT/06_boom.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/late-boom > $OUT/07_late_boom.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/echo > $OUT/08_echo_get.txt 2>&1
  curl -sS -i -w "\n" -X POST localhost:$PORT/echo -d "ping123" > $OUT/09_echo_post.txt 2>&1
  curl -sS -i -w "\n" -X POST localhost:$PORT/echo --data-binary @"$WORK/big.txt" > $OUT/10_echo_big.txt 2>&1
  curl -sS -i -w "\n" "localhost:$PORT/?token=abc&a=1&a=2" > $OUT/11_query.txt 2>&1
  curl -sS -i -w "\n" "localhost:$PORT/?a=" > $OUT/12_query_blank.txt 2>&1
  curl -sS -i -w "\n" localhost:$PORT/count > $OUT/13_count_again.txt 2>&1
}

echo "hitting raw on :$RAW_PORT (about 6s for /slow and /block)"
hit $RAW_PORT "$WORK/raw"
echo "hitting wrapped on :$WRAP_PORT"
hit $WRAP_PORT "$WORK/wrapped"

stop   # servers stopped now so shutdown output lands in the logs

strip() { grep -viE '^(date|x-pulse-request-id):' "$1"; }
fail=0

echo; echo "--- client output: raw vs wrapped ---"
for f in "$WORK"/raw/*.txt; do
  n=$(basename "$f")
  if ! grep -q "HTTP/1.1" "$f" || ! grep -q "HTTP/1.1" "$WORK/wrapped/$n"; then
    echo "FAIL $n (no HTTP response)"; fail=1; continue
  fi
  if diff <(strip "$f") <(strip "$WORK/wrapped/$n") > "$WORK/$n.diff"; then
    echo "PASS $n"
  else
    echo "FAIL $n (see $WORK/$n.diff)"; fail=1
  fi
done

echo; echo "--- request id header on wrapped (not expected on /boom) ---"
hdr_fail=0
for f in "$WORK"/wrapped/*.txt; do
  n=$(basename "$f")
  [ "$n" = "06_boom.txt" ] && continue
  grep -qi '^x-pulse-request-id:' "$f" || { echo "FAIL $n missing header"; hdr_fail=1; }
done
[ $hdr_fail -eq 0 ] && echo "PASS header present" || fail=1

echo; echo "--- server logs ---"
norm() { grep -v '^Record(' "$1" | sed -E "s/\('127\.0\.0\.1', [0-9]+\)/(ADDR)/g; s/127\.0\.0\.1:[0-9]+/ADDR/g; s/\[[0-9]+\]/[PID]/g; s/0x[0-9a-f]+/0xX/g"; }
diff <(norm "$WORK/raw_server.log") <(norm "$WORK/wrapped_server.log") > "$WORK/server.diff"
echo "diff in $WORK/server.diff (expect only extra middleware.py frames in /boom and /late-boom tracebacks)"
echo "Pulse failed lines: $(grep -c 'Pulse failed' "$WORK/wrapped_server.log")"

echo; echo "--- Records to check by eye ---"
grep '^Record(' "$WORK/wrapped_server.log"

echo; echo "all output kept in $WORK"
[ $fail -eq 0 ] && echo "ALL PASS" || echo "FAILURES"
exit $fail
