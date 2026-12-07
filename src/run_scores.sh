cd /home/yangzhang/Proj3/dev/experiments/2026-10-31_mixguard-pilot
GPY=.gpuvenv/bin/python; MV=pilot2
V=$MV/static_variants.jsonl; S=$MV/seeds_pilot.jsonl
score(){ # gpu guard
  CUDA_VISIBLE_DEVICES=$1 $GPY score_guards.py --guards "$2" --variants "$V" --seeds "$S" \
    --out "$MV/scores_static_$2.jsonl" --device cuda --dtype bfloat16 --threads 8 \
    >> "$MV/log_score.txt" 2>&1 && echo "done $2 $(wc -l < $MV/scores_static_$2.jsonl)" >> "$MV/log_score.txt"
}
score 4 LG4-12B &
score 5 LG3-8B &
score 6 QG3-8B &
( score 7 QG3-4B; score 7 QG3-0.6B; score 7 PolyGuard-Qwen ) &
wait
echo "SCORES_DONE $(date +%H:%M:%S)" >> "$MV/log_score.txt"
