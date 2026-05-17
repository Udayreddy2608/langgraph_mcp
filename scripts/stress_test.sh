#!/bin/bash

ENDPOINT="http://localhost:8000/research"
APPROVE_ENDPOINT="http://localhost:8000/approve"
TOTAL=100
CONCURRENT=10

QUERIES=(
  "today+gold+price+in+hyderabad"
  "latest+updates+in+langgraph"
  "current+bitcoin+price"
  "weather+in+hyderabad+today"
  "latest+news+in+AI"
  "stock+price+of+apple+today"
  "top+news+in+india+today"
  "current+usd+to+inr+rate"
  "latest+openai+news"
  "hyderabad+temperature+today"
)

NUM_QUERIES=${#QUERIES[@]}
mkdir -p logs

for i in $(seq 0 $((TOTAL - 1))); do
  cat > "/tmp/job_${i}.sh" << EOF
#!/bin/bash
QUERIES=(${QUERIES[@]})
NUM_QUERIES=${NUM_QUERIES}
i=${i}
query=\${QUERIES[\$((i % NUM_QUERIES))]}
thread_id="stress-test-\${i}"
log="logs/thread_\${i}.log"
mkdir -p logs
echo "[thread-\${i}] START query=\${query}" > "\${log}"
response=\$(curl -s -X POST "${ENDPOINT}?query=\${query}&thread_id=\${thread_id}" -H "Accept: text/event-stream" --max-time 30 2>>"\${log}")
echo "[thread-\${i}] STREAM: \${response}" >> "\${log}"
if echo "\${response}" | grep -q "\[INTERRUPT\]"; then
  echo "[thread-\${i}] INTERRUPT detected" >> "\${log}"
else
  echo "[thread-\${i}] NO INTERRUPT" >> "\${log}"
fi
echo "[thread-\${i}] DONE" >> "\${log}"
EOF
  chmod +x "/tmp/job_${i}.sh"
done

echo "=== PHASE 1: Sending $TOTAL research requests ($CONCURRENT concurrent) ==="
seq 0 $((TOTAL - 1)) | xargs -P "$CONCURRENT" -I{} bash -c '/tmp/job_{}.sh'

INTERRUPTED=$(grep -rl 'INTERRUPT detected' logs/ 2>/dev/null | wc -l | tr -d ' ')
echo ""
echo "Phase 1 done. $INTERRUPTED threads interrupted, approving all now..."

echo ""
echo "=== PHASE 2: Approving all interrupted threads ($CONCURRENT concurrent) ==="
grep -rl 'INTERRUPT detected' logs/ 2>/dev/null \
  | sed 's/logs\/thread_\(.*\)\.log/\1/' \
  | xargs -P "$CONCURRENT" -I{} bash -c \
    'approve=$(curl -s -X POST "'"$APPROVE_ENDPOINT"'/stress-test-{}?decision=approve" --max-time 60 2>/dev/null)
     echo "[thread-{}] APPROVE: $approve" >> logs/thread_{}.log
     echo "[thread-{}] APPROVED" >> logs/thread_{}.log'

echo ""
echo "=== RESULTS ==="
echo "Total requests   : $TOTAL"
echo "Completed        : $(grep -l  'DONE'               logs/thread_*.log 2>/dev/null | wc -l | tr -d ' ')"
echo "Interrupted      : $(grep -rl 'INTERRUPT detected' logs/             2>/dev/null | wc -l | tr -d ' ')"
echo "Approved         : $(grep -rl 'APPROVED'           logs/             2>/dev/null | wc -l | tr -d ' ')"
echo "Final answers    : $(grep -rl 'final_answer'        logs/             2>/dev/null | wc -l | tr -d ' ')"
echo "Errors           : $(grep -rl 'curl: ('            logs/             2>/dev/null | wc -l | tr -d ' ')"

rm -f /tmp/job_*.sh