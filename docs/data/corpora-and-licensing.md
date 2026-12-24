# Corpora, Provenance & Licensing

> Status: **Discovery TBD** (populated during ADR-001).

## Requirements Checklist
- [ ] **Native-first provenance:** Confirm text was originally written in the target language, not translated/dubbed/MT-generated.
- [ ] **Two independent sources per language:** Needed for the cross-corpus stability check (different genres/platforms).
- [ ] **License clarity:** Document allowed uses (research, commercial, redistribution of excerpted proof sentences). Flag non-profit-only licenses explicitly.
- [ ] **No raw corpus commits:** Raw dumps stay in `data/raw/` (gitignored); commit only checksums, download scripts, and manifest metadata.

## Candidate Sources — Persian (`fa`)
| Source | Genre / Register | Native? | Size Est. | License | Commercial OK? | Notes / Risks |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *TBD* | | | | | | |

## Candidate Sources — English (`en`)
| Source | Genre / Register | Native? | Size Est. | License | Commercial OK? | Notes / Risks |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| *TBD* | | | | | | |

## Persian-Specific Normalization Notes (Verify in Spike)
- Arabic vs. Persian character variants (e.g., `ي`/`ی`, `ك`/`ک`)
- Zero-width non-joiner / half-space (`ZWNJ`, U+200C) consistency
- Formal written vs. colloquial spoken register mismatch
- Diacritics, digits (`۰-۹` vs `0-9`), punctuation, and compound verbs / morphology

## Anchor Dictionary / Seed Pair Sources
| Source | Pair Count | Quality / Bias Notes | License |
| :--- | :--- | :--- | :--- |
| *TBD* | | | |

## ~100 Seed Ideas Plan
- **Known-tight controls:** numbers, kinship/family words, basic physical terms
- **Expected-divergent targets:** emotions, social norms, time/hospitality/duty concepts
- *Seed list file TBD.*
