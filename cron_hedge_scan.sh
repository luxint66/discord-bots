#!/bin/bash
# Automated hedge scanning cron job
# Runs on schedule: Every 6 hours at 00:00, 06:00, 12:00, 18:00 UTC

cd /home/luxinterior/.openclaw/skills/polyclaw

# Log file with date
LOG_DIR="/home/luxinterior/.openclaw/workspace/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/hedge_scan_$(date +\%Y\%m\%d).log"

echo "========================================" >> "$LOG_FILE"
echo "Hedge Scan: $(date '+%Y-%m-%d %H:%M:%S UTC')" >> "$LOG_FILE"
echo "========================================" >> "$LOG_FILE"

# Run hedge scan using venv Python directly
.venv/bin/python testing/hedge_scanner.py \
    --limit 50 \
    --min-coverage 0.85 \
    --tier 2 \
    --bankroll 1000 \
    --scan-type cron_6h \
    2>&1 | tee -a "$LOG_FILE"

EXIT_CODE=${PIPESTATUS[0]}

if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ Scan completed successfully" >> "$LOG_FILE"
else
    echo "❌ Scan failed with exit code: $EXIT_CODE" >> "$LOG_FILE"
fi

echo "" >> "$LOG_FILE"
exit $EXIT_CODE
