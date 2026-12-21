SANDBOX：不是证据

# exam_v1 quality report (DEV)

Recomputed from data/dev_questions.jsonl with the solver by quality.py. Overall: all checks hold.

## C1 uniqueness

- questions where the solver does not accept exactly one option: 0
- questions whose recorded answer is not the accepted option: 0
- other problems (single root fault, single conflicting pair among all listed pairs, target value unique among all values, observation reproduced): 0
- step labels that differ from the number of rules needed (smallest sufficient rule set; proprietary label requires that the generic rules alone do not suffice): 0

## C2 no leak, prompt lengths

- prompts (a) with a rule id or with text of a rule used: 0
- LAYER prompts quote the observed error message, which is also quoted inside the manual section of the rule that produces it; whole lines of a section, the rule's title, its explanation sentence and its training sentence do not appear.

| type | prompt | min words | median | max |
|---|---|---|---|---|
| LAYER | (a) | 179 | 204.0 | 226 |
| LAYER | (b) | 267 | 413.5 | 556 |
| LAYER | (c) | 567 | 618.0 | 666 |
| CONFLICT | (a) | 149 | 165.0 | 183 |
| CONFLICT | (b) | 244 | 357.5 | 488 |
| CONFLICT | (c) | 518 | 585.0 | 629 |
| MATCH | (a) | 158 | 171.0 | 187 |
| MATCH | (b) | 247 | 361.5 | 498 |
| MATCH | (c) | 533 | 586.0 | 625 |

## C3 shortcuts that read the options only

| type | always first | longest option | most frequent value | limit |
|---|---|---|---|---|
| LAYER | 0.1417 | 0.1417 | 0.1417 | 0.25 |
| CONFLICT | 0.2500 | 0.2250 | 0.2500 | 0.40 |
| MATCH | 0.2500 | 0.3250 | 0.2500 | 0.40 |

Ties go to the first option. Over the limit: none.

## C4 duplicates

- identical prompts (a): 0
- identical after removing the first sentence (enterprise name and network): 0
- near-duplicate pairs (same type, same listed setting names, same observation / option set / target, and the listed values differ in exactly one setting): 0 pairs, 0 questions

## C5 retrieval hit@k (prompt (c))

k = 4, word pattern [0-9a-z]+, library = the 84 manual sections, query = prompt (a). hit = every rule the question uses is among the k sections.

| type | 1 step | 2 steps | 3 steps | all | share of needed rules retrieved (1 / 2 / 3 steps) |
|---|---|---|---|---|---|
| LAYER | 0.9750 | 0.2250 | 0.0000 | 0.4000 | 0.9750 / 0.4750 / 0.3000 |
| CONFLICT | 0.1750 | 0.1000 | 0.0000 | 0.0917 | 0.1750 / 0.1375 / 0.0333 |
| MATCH | 0.2250 | 0.0000 | 0.0000 | 0.0750 | 0.2250 / 0.1000 / 0.0833 |

Sections retrieved most often (times retrieved over the 360 questions): VQ-R028 193, VQ-R024 186, VQ-R014 178, VQ-R023 159, VQ-R058 89.

Informational only (not used in any prompt: hit@k when the query is prompt (a) without its first sentence (the enterprise and the list of systems)): LAYER 0.4250, CONFLICT 0.0833, MATCH 0.1250.

## Counts

| type | step | generic | proprietary |
|---|---|---|---|
| LAYER | 1 | 19 | 21 |
| LAYER | 2 | 19 | 21 |
| LAYER | 3 | 19 | 21 |
| LAYER | all | 57 | 63 |
| CONFLICT | 1 | 16 | 24 |
| CONFLICT | 2 | 14 | 26 |
| CONFLICT | 3 | 12 | 28 |
| CONFLICT | all | 42 | 78 |
| MATCH | 1 | 18 | 22 |
| MATCH | 2 | 14 | 26 |
| MATCH | 3 | 10 | 30 |
| MATCH | all | 42 | 78 |

| type | answer positions (A, B, ...) | distinct rule chains | most questions on one chain | distinct rules used |
|---|---|---|---|---|
| LAYER | 17, 17, 17, 17, 18, 17, 17 | 96 | 3 | 68 |
| CONFLICT | 30, 30, 30, 30 | 69 | 12 | 44 |
| MATCH | 30, 30, 30, 30 | 47 | 9 | 28 |
