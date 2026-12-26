# Check of the Filter for Translated Texts

The labels for the exam in [RFC-002](../rfcs/002-translated-text.md). Every new group of texts is added here, also when the filter fails.

## First Check, 2026-12-25
**Failed.** Of 8 kept texts, 3 are translated. The limit was 1.

The Owner, a native Persian speaker, judged them in two rounds:

| | Written in Persian | Translated | Can't tell |
| :--- | ---: | ---: | ---: |
| Round 1: 8 texts marked `native` | 7 | 1 | 0 |
| Round 1: 2 texts not kept (`unchecked`) | 0 | 0 | 2 |
| Round 2: 2 new texts marked `native` | 0 | 2 | 0 |

- **Round 1** was blind: 10 texts, mixed, without the filter's marks. It passed, with 1 of 8. But texts 7 and 10 are both from Euronews, which writes in many languages, and very good translations can sound native. So we took out all foreign publishers of that kind.
- **Round 2** gave two new texts in place of 7 and 10. It was not blind: the Owner knew that the filter had kept them. Both are translated, so 3 of the 8 that count (1 to 6, 11 and 12).
- **All three translated texts are about health or beauty.** The Owner says that medical and academic texts in Persian are often translated and copied between websites.
- **Are the copies in our texts?** We looked for texts that share passages with another website. Health texts do so as often as other texts (about 4 in 100), so copies can't show us which ones are translated. A likely reason: we read only a small part of the web, and FineWeb2 already removed many copies.
- **What we changed:** texts about health are left out, in both languages, and the limit is stricter. With the new rules, texts 6, 11 and 12 are out, and texts 1 to 5 stay.
- **What it means:** the filter was not good enough. We changed it, and check it again with new texts. These 12 can't be in a later exam, because we learned from them.

| # | Website | Filter | Owner |
| ---: | :--- | :--- | :--- |
| 1 | shahreajor.com | `native` | written in Persian |
| 2 | akhbarejadid.com | `native` | written in Persian |
| 3 | rahbordemoaser.ir | `native` | written in Persian |
| 4 | e-estekhdam.com | `native` | written in Persian |
| 5 | amitistechco.chaparblog.ir | `native` | written in Persian |
| 6 | clinictehrani.com | `native` | translated |
| 7 | farsi.euronews.com | `native` | written in Persian |
| 8 | hafezstudies.ir | `unchecked` | can't tell |
| 9 | zoomit.ir | `unchecked` | can't tell |
| 10 | fa.euronews.com | `native` | written in Persian |
| 11 | dreshraghi.ir | `native` | translated |
| 12 | behtiam.com | `native` | translated |

**Source of the texts:** FineWeb2, license ODC-By 1.0, corpus version `HuggingFaceFW/fineweb-2@af9c13333eb981300149d5ca60a8e9d659b276b9`. The texts themselves are not in Git. Their ids, in the same order:

1. `<urn:uuid:b74f5668-a111-42f6-9ebe-184a3b7e31ae>`
2. `<urn:uuid:9f5cc346-b556-425d-8878-a77bf28773bf>`
3. `<urn:uuid:c47248e6-067b-4c3b-94d1-38d5d3939833>`
4. `<urn:uuid:07a8b9db-b196-4794-bf08-695fb9a779e6>`
5. `<urn:uuid:c090993c-9b2e-4498-8113-1f2502f0ab05>`
6. `<urn:uuid:a6e209cc-768f-42b4-b2b3-7d0c2ab153d3>`
7. `<urn:uuid:a60e8098-e849-4144-999f-160beef2fa74>`
8. `<urn:uuid:b5c5dc07-ec90-47fb-9736-ef1f8882763f>`
9. `<urn:uuid:473d674d-87de-46a0-ac7f-be48bbae016f>`
10. `<urn:uuid:cfc86089-5fb2-4116-bece-3fa7720cd0aa>`
11. `<urn:uuid:86e65f74-5a09-4e17-95a9-66f45d8266e2>`
12. `<urn:uuid:1596dc20-36ee-4593-8be6-f1f629acf498>`

## Second Check, 2026-12-25
**Passed, but only just.** Of 8 kept texts, 1 is translated. The limit was 1.

| | Written in Persian | Translated | Can't tell |
| :--- | ---: | ---: | ---: |
| 8 texts marked `native` | 7 | 1 | 0 |
| 2 texts not kept (`unchecked`) | 1 | 1 | 0 |

- **How:** 10 new texts from 10 new websites, picked by chance. Blind: the Owner didn't see the filter's marks.
- **One text was replaced.** The first pick had a porn spam page, clearly translated by a machine, and the filter had kept it. Claude took another text by chance, and decided to leave such pages out, before the Owner answered. **Without that rule it would be 2 of 8, a fail.**
- **What we did not change:** the translated text is about an imported product. We make no rule for such texts. A rule for each text that the Owner happens to read would make the check look better, but not the filter. The name to look up is **overfitting**.
- **What it allows:** building on, and the first real run. Its result must say "filter checked on 10 texts".
- **What it does not allow:** publishing a finding. With 1 of 8, the real share of translated texts can be anywhere from almost zero to about half (95% interval: 0.3% to 53%).
- **Changed after this check:** we read 3 times more Persian text, so the program learned from 3,091 examples in place of 1,088. It separates the texts a little better now (AUC 0.88, it was 0.86). At the same limit it would also keep more health texts and foreign newsrooms, so we made the limit stricter (3 in 100, it was 5). Nobody has checked this last version on new texts yet. The full exam will.

| # | Website | Filter | Owner |
| ---: | :--- | :--- | :--- |
| 1 | raetcochemi.com | `native` | written in Persian |
| 2 | irnaft.ir | `native` | written in Persian |
| 3 | ebrahimtv.com | `native` | written in Persian |
| 4 | chilanonline.com | `native` | written in Persian |
| 5 | hatco.ir | `native` | written in Persian |
| 6 | seawater.ir | `native` | translated |
| 7 | vistor.shop | `native` | written in Persian |
| 8 | zingapp.ir | `unchecked` | translated |
| 9 | academi60.mihanblog.com | `unchecked` | written in Persian |
| 10 | vatanlink.com | `native` | written in Persian |

**Source of the texts:** the same as in the first check. Their ids:

1. `<urn:uuid:fcb4aacd-3df8-4de7-8d9b-aae575ec4966>`
2. `<urn:uuid:76adbe00-5e21-4b9f-8f35-488f834b8e1b>`
3. `<urn:uuid:63649644-a6b9-49ac-a795-67a63fe44227>`
4. `<urn:uuid:0a703782-f216-4365-af64-d3877ff4057d>`
5. `<urn:uuid:b78c5633-2726-4a23-8401-eec945b6b47b>`
6. `<urn:uuid:45ab249a-5dd5-4c3c-9fe9-d7f2f2436f94>`
7. `<urn:uuid:f1f93074-83c8-45d3-a092-e3aece0d128a>`
8. `<urn:uuid:0132847d-7584-40ca-9e7e-e3f9ca4ced24>`
9. `<urn:uuid:98067f67-eae0-45aa-b9c1-70b3c2111129>`
10. `<urn:uuid:dc120b4d-41d7-4d4a-a7c9-0b60c21af445>`

## Reading by Claude, 2026-12-26
**The last version of the strict filter stays as it is.** This is not the full exam: Claude read the pages, not a native speaker. So it does not allow publishing a finding.

**Why we looked.** An earlier blind reading made us doubt the filter. It showed only about 500 letters of each text, and asked if a piece "looks translated". In texts of the strict filter, 15 of 120 did. But the reader found only 4 of 10 texts that we know are translated (6 were needed), so that reading did not count. About 6 of the 15 were only news with foreign quotes.

**How we read again.** 140 new pages from 140 new websites, longer parts of each page, mixed, without the filter's marks. The rules were written down before the reading. There was a new answer, "part": written in Persian, but with foreign quotes or a translated piece.

| | Pages | Translated | Part | Can't tell | Written in Persian |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Kept by the strict filter | 120 | 4 | 9 | 4 | 103 |
| Known to be translated (they name a translator) | 20 | 15 | 2 | 0 | 3 |

- **The reader was good enough this time:** 17 of the 20 known ones were found, and 12 were needed.
- **Translated: about 3 in 100 of the kept texts** (4 of 120; 95% interval: about 1% to 8%). Our limit is 5 in 100. The reader called two more pages close to the line. With those two it would be just over the limit.
- **A stricter limit would not help.** We tried 1 and 2 in 100 in place of 3. The share stayed the same, 3 in 100.
- **A stricter limit would cost a lot.** It would drop good Persian texts, and above all texts about feelings (measured on 1 in 4 of our texts):

| Share of the texts that we keep | Today (3 in 100) | 2 in 100 | 1 in 100 |
| :--- | ---: | ---: | ---: |
| All words | 37% | 30% | 22% |
| Texts with a word for fear | 19% | 14% | 9% |
| Texts with a word for worry | 30% | 23% | 16% |
| Texts with a word for a story | 20% | 14% | 9% |
| Texts with an official title, such as governor | 84% | 81% | 75% |

**What stays weak:** a very good translation can pass as Persian, for Claude too. The same Claude session did the earlier readings. The known ones were easy to find, because pages that name a translator are often about foreign topics. The simple rule lets in many more translated texts, as [RFC-002](../rfcs/002-translated-text.md#a-second-way-for-big-gaps) says.

**Source of the texts:** the same as above, corpus version `HuggingFaceFW/fineweb-2@af9c13333eb981300149d5ca60a8e9d659b276b9`.
