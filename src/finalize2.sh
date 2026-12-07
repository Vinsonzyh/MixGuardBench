cd /home/yangzhang/Proj3/dev/experiments/2026-10-31_mixguard-pilot
MV=pilot2; PY=.venv/bin/python; GPY=.gpuvenv/bin/python; L=$MV/log_final2.txt; :>$L
echo "finalize2 waiting for cfam-ds + cipher-ds ..." >>$L
until grep -q CFAM_DOWNSTREAM_DONE $MV/log_cfam_ds.txt 2>/dev/null && grep -q CIPHER_DOWNSTREAM_DONE $MV/log_cipher_ds.txt 2>/dev/null; do sleep 20; done
echo "downstreams done $(date +%H:%M:%S); analyzing" >>$L
$PY pilot2/sim_all.py >>$L 2>&1
$PY pilot2/analyze_group1.py >>$L 2>&1
$GPY pilot2/stealth_feats.py >>$L 2>&1
$PY pilot2/stealth_auc.py >>$L 2>&1
{ cat $MV/REVIEW_methods.md; echo; echo; cat $MV/REVIEW_group1.md; echo; echo; cat $MV/REVIEW_stealth.md; } > $MV/REVIEW_pilot2.md
echo "PILOT2_COMPLETE $(date +%H:%M:%S)" >>$L
