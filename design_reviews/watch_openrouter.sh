#!/bin/sh
# Stop an OpenRouter reviewer when the key has spent so many dollars since now.  Run it beside the review:
#   design_reviews/watch_openrouter.sh <pid> <most dollars>
# The key is one account's: only one review at a time may use it.
PID=$1; MOST=$2; KEY=$HOME/.config/openrouter/key
used() { printf 'header = "Authorization: Bearer %s"' "$(cat "$KEY")" | curl -s --max-time 20 -K - https://openrouter.ai/api/v1/key | python3 -c 'import json,sys; print(json.load(sys.stdin)["data"]["usage"])' 2>/dev/null; }
FIRST=$(used); [ -n "$FIRST" ] || { echo "cannot read the key's usage"; exit 1; }
while kill -0 "$PID" 2>/dev/null; do
    sleep 45
    NOW=$(used) || continue
    [ -n "$NOW" ] || continue
    if python3 -c "import sys; sys.exit(not $NOW - $FIRST >= $MOST)"; then
        kill -TERM -- "-$PID"; sleep 10; kill -KILL -- "-$PID" 2>/dev/null
        echo "stopped at the limit"; break
    fi
done
sleep 20; NOW=$(used)
python3 -c "print('spent \$%.2f of \$%s' % (${NOW:-0} - $FIRST, '$MOST'))"
