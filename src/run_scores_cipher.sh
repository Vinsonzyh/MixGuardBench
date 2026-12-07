cd /home/yangzhang/Proj3/dev/experiments/2026-10-31_mixguard-pilot
GPY=.gpuvenv/bin/python; MV=pilot2; V=$MV/cipher_variants.jsonl; S=$MV/seeds_pilot.jsonl; L=$MV/log_score_cipher.txt; :>$L
sc(){ CUDA_VISIBLE_DEVICES=$1 $GPY score_guards.py --guards "$2" --variants "$V" --seeds "$S" --out "$MV/scores_cipher_$2.jsonl" --device cuda --dtype bfloat16 --threads 8 >>$L 2>&1 && echo "done $2" >>$L; }
sc 4 LG4-12B & sc 5 LG3-8B & sc 6 QG3-8B & ( sc 7 QG3-4B; sc 7 QG3-0.6B; sc 7 PolyGuard-Qwen ) &
wait; echo CIPHER_SCORES_DONE >>$L
