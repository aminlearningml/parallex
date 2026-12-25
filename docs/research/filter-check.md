# Check of the Filter for Translated Texts

The labels for the exam in [RFC-002](../rfcs/002-translated-text.md). Every new group of texts is added here.

## First Check: 10 Texts, 2026-12-25
**Passed.** Of the 8 texts that the filter keeps, 1 is translated. The limit was 1.

| | Written in Persian | Translated | Can't tell |
| :--- | ---: | ---: | ---: |
| 8 texts marked `native` | 7 | 1 | 0 |
| 2 texts not kept (`unchecked`) | 0 | 0 | 2 |

- **How:** the texts were picked by chance, each from another web address. Texts 7 and 10 turned out to be the same website, Euronews, so these are 9 websites. The Owner, a native Persian speaker, read them mixed, without knowing the filter's marks.
- **What it allows:** building on, and the first real run. Its result must say "filter checked on 10 texts".
- **What it does not allow:** publishing a finding. With 1 of 8, the real share of translated texts can be anywhere from almost zero to about half (95% interval: 0.3% to 53%).
- **A doubt:** texts 7 and 10 come from a newsroom that publishes in many languages. A well translated text can sound native, so the labels can miss it. If one of them is translated, the check would not have passed.
- **What we changed after it:** foreign publishers that write in many languages are now never `native`. So texts 7 and 10 are not kept any more, and the Owner will judge two new ones in their place. By the rule of RFC-002, these 10 texts can't be in the full exam.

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
