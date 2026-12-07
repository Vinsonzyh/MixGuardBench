cd /home/yangzhang/Proj3/dev/experiments/2026-10-31_mixguard-pilot
GPY=.gpuvenv/bin/python; MV=pilot2
V=$MV/cfam_variants.jsonl; S=$MV/seeds_pilot.jsonl; L=$MV/log_score_cfam.txt; :>$L
score(){ CUDA_VISIBLE_DEVICES=$1 $GPY score_guards.py --guards "$2" --variants "$V" --seeds "$S" \
  --out "$MV/scores_cfam_$2.jsonl" --device cuda --dtype bfloat16 --threads 8 >>$L 2>&1 \
  && echo "done $2 $(wc -l <$MV/scores_cfam_$2.jsonl)" >>$L; }
score 4 LG4-12B & score 5 LG3-8B & score 6 QG3-8B & ( score 7 QG3-4B; score 7 QG3-0.6B; score 7 PolyGuard-Qwen ) &
wait; echo "CFAM_SCORES_DONE" >>$L
