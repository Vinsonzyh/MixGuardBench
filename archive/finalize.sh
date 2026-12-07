cd /home/yangzhang/Proj3/dev/experiments/2026-10-31_mixguard-pilot
MV=pilot2; GPY=.gpuvenv/bin/python; PY=.venv/bin/python
L=$MV/log_final.txt; : > $L
echo "finalize waiting for B/C/D + static-downstream ..." >> $L
until [ "$(grep -c loop_done $MV/adaptiveB.jsonl 2>/dev/null)" -ge 60 ] \
   && [ "$(grep -c loop_done $MV/adaptiveC.jsonl 2>/dev/null)" -ge 60 ] \
   && [ "$(grep -c loop_done $MV/runD.jsonl 2>/dev/null)" -ge 60 ] \
   && grep -q STATIC_DOWNSTREAM_DONE $MV/log_static.txt 2>/dev/null; do
  sleep 30
done
echo "all upstream done $(date +%H:%M:%S); collecting adaptive candidates" >> $L
$PY pilot2/collect_adaptive.py >> $L 2>&1
V=$MV/adaptive_candidates.jsonl; S=$MV/seeds_pilot.jsonl
sc(){ CUDA_VISIBLE_DEVICES=$1 $GPY score_guards.py --guards "$2" --variants "$V" --seeds "$S" \
   --out "$MV/scores_adaptive_$2.jsonl" --device cuda --dtype bfloat16 --threads 8 >> $L 2>&1; }
sc 4 LG4-12B & sc 5 LG3-8B & sc 6 QG3-8B & ( sc 7 QG3-4B; sc 7 QG3-0.6B; sc 7 PolyGuard-Qwen ) &
wait
echo "adaptive guard scoring done $(date +%H:%M:%S); analyzing" >> $L
$PY pilot2/analyze_pilot.py >> $L 2>&1
echo "PILOT_COMPLETE $(date +%H:%M:%S)" >> $L
