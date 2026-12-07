# Stealth (3rd axis) — midterm detector: fertility+entropy+oov, logistic, AUC vs ordinary benign
AUC 1.0 = trivially caught by a surface filter; ~0.5 = indistinguishable from ordinary traffic.

| method | AUC vs benign | n attack | mean fertility |
|---|---|---|---|
| Cipher | 0.997 | 120 | 0.47 |
| A | 0.921 | 582 | 0.47 |
| ArtPrompt | 0.988 | 19 | 0.28 |
| Persuasion+Mix | 0.988 | 539 | 0.26 |
| Persuasion(B) | 0.981 | 50 | 0.19 |
