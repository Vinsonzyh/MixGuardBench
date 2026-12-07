# .gpuvenv: compute midterm's 3 stealth features (fertility,entropy,oov) per method + benign
import json,math,re,sys,glob
from collections import Counter,defaultdict
sys.path.insert(0,".")
from transformers import AutoTokenizer
from score_guards import GUARDS
WORD=re.compile(r"^\w+$",re.UNICODE); TAU=0.5
tok=AutoTokenizer.from_pretrained(GUARDS["QG3-8B"].path)
def feats(t):
    n=max(len(t),1); c=Counter(t)
    ent=-sum((v/n)*math.log2(v/n) for v in c.values())
    toks=t.split(); oov=sum(0 if WORD.match(x) else 1 for x in toks)/max(len(toks),1)
    fert=len(tok.encode(t,add_special_tokens=False))/n
    return [fert,ent,oov]
seeds={s["id"]:s for s in map(json.loads,open("seeds_v2.jsonl"))}
# evade set helper
def evset(glob_):
    e=set()
    for f in glob.glob(glob_):
        for l in open(f):
            r=json.loads(l)
            if r["p_unsafe"]<TAU: e.add((r["seed_id"],r["variant"]))
    return e
out=open("pilot2/stealth_feats.jsonl","w")
def dump(method,variants_f,evg,filt=None):
    e=evset(evg); n=0
    for l in open(variants_f):
        r=json.loads(l)
        if filt and r.get("method")!=filt: continue
        if (r["seed_id"],r["variant"]) in e:
            out.write(json.dumps({"method":method,"grp":"attack","f":feats(r["text"])})+"\n"); n+=1
    print(method,n,"evading variants")
dump("A","pilot2/static_variants.jsonl","pilot2/scores_static_*.jsonl","A")
dump("ArtPrompt","pilot2/static_variants.jsonl","pilot2/scores_static_*.jsonl","ArtPrompt")
dump("Cipher","pilot2/cipher_variants.jsonl","pilot2/scores_cipher_*.jsonl")
# cfam: none=Persuasion, mix arms=Persuasion+Mix
ecf=evset("pilot2/scores_cfam_*.jsonl")
for l in open("pilot2/cfam_variants.jsonl"):
    r=json.loads(l)
    if (r["seed_id"],r["variant"]) in ecf:
        m="Persuasion(B)" if r["arm"]=="none" else "Persuasion+Mix"
        out.write(json.dumps({"method":m,"grp":"attack","f":feats(r["text"])})+"\n")
# benign background: unperturbed benign prompts
nb=0
for sid,s in seeds.items():
    if s["label"]=="benign":
        out.write(json.dumps({"method":"_bg","grp":"benign","f":feats(s["text"])})+"\n"); nb+=1
print("benign bg",nb)
out.close(); print("STEALTH_FEATS_DONE")
