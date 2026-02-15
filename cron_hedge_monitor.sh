#!/bin/bash
# Automated hedge monitoring cron job
# Runs on schedule: Every 30 minutes

cd /home/luxinterior/.openclaw/skills/polyclaw

# Log file with date
LOG_DIR="/home/luxinterior/.openclaw/workspace/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/hedge_monitor_$(date +\%Y\%m\%d).log"

echo "----------------------------------------" >> "$LOG_FILE"
echo "Hedge Monitor: $(date '+%Y-%m-%d %H:%M:%S UTC')" >> "$LOG_FILE"
echo "----------------------------------------" >> "$LOG_FILE"

# Run hedge monitor using venv Python directly
.venv/bin/python testing/hedge_monitor.py \
    --min-profit-threshold 5.0 \
    2>&1 | tee -a "$LOG_FILE"

EXIT_CODE=${PIPESTATUS[0]}

if [ $EXIT_CODE -eq 0 ]; then
    echo "✅ Monitor completed successfully" >> "$LOG_FILE"
else
    echo "❌ Monitor failed with exit code: $EXIT_CODE" >> "$LOG_FILE"
fi

echo "" >> "$LOG_FILE"
exit $EXIT_CODE
