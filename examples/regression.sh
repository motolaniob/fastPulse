#!/usr/bin/env bash
# Hits the raw and wrapped servers identically and diffs the client output.
# usage: ./regression.sh RAW_PORT WRAPPED_PORT [RAW_LOG WRAPPED_LOG]
# Restart both servers fresh first so /count starts at zero.
RAW_PORT=${1:?raw port}; WRAP_PORT=${2:?wrapped port}
RAW_LOG=$3; WRAP_LOG=$4
WORK=$(mktemp -d)
mkdir -p "$WORK/raw" "$WORK/wrapped"
seq 1 100000 > "$WORK/big.txt"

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

strip() { grep -viE '^(date|x-pulse-request-id):' "$1"; }
fail=0

echo; echo "--- client output: raw vs wrapped ---"
for f in "$WORK"/raw/*.txt; do
  n=$(basename "$f")
  if ! grep -q "HTTP/1.1" "$f" || ! grep -q "HTTP/1.1" "$WORK/wrapped/$n"; then
    echo "FAIL $n (no HTTP response, is a server down?)"; fail=1; continue
  fi
  if diff <(strip "$f") <(strip "$WORK/wrapped/$n") > "$WORK/$n.diff"; then
    echo "PASS $n"
  else
    echo "FAIL $n (see $WORK/$n.diff)"; fail=1
  fi
done

echo; echo "--- request id header on wrapped (not expected on /boom) ---"
for f in "$WORK"/wrapped/*.txt; do
  n=$(basename "$f")
  [ "$n" = "06_boom.txt" ] && continue
  grep -qi '^x-pulse-request-id:' "$f" || { echo "FAIL $n missing x-pulse-request-id"; fail=1; }
done
[ $fail -eq 0 ] && echo "PASS header present"

if [ -n "$RAW_LOG" ] && [ -n "$WRAP_LOG" ]; then
  echo; echo "--- server logs (informational) ---"
  norm() { grep -v '^Record(' "$1" | sed -E "s/\('127\.0\.0\.1', [0-9]+\)/(ADDR)/g; s/127\.0\.0\.1:[0-9]+/ADDR/g; s/\[[0-9]+\]/[PID]/g; s/0x[0-9a-f]+/0xX/g"; }
  diff <(norm "$RAW_LOG") <(norm "$WRAP_LOG") > "$WORK/server.diff"
  echo "diff written to $WORK/server.diff"
  echo "expected: only the extra middleware.py frames in the /boom and /late-boom tracebacks"
  grep -c "Pulse failed" "$WRAP_LOG" | sed 's/^/"Pulse failed" lines in wrapped log: /'
fi

echo; echo "output kept in $WORK"
[ $fail -eq 0 ] && echo "ALL PASS" || echo "FAILURES"
exit $fail
