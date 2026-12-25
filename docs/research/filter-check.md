# Check of the Filter for Translated Texts

The labels for the exam in [RFC-002](../rfcs/002-translated-text.md). Every new group of texts is added here.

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
