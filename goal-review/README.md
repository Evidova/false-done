# Can Evidova find the goal, judge the outcome and locate the miss?

We tested Evidova’s outcome reader separately from the two AI readers who rated how complete the conversations sounded in the [banking analysis](../public-benchmark/). These are diagnostic replays. We had already seen the banking study and selected its ATM example because it was difficult. No independent human review has been completed.

## Check the published results

Run these commands from this directory with Python 3.9 or later. No API key or model calls are needed.

```sh
python3 verify.py
python3 verify_atm.py
python3 verify_atm.py --credits | diff -u credits.csv -
python3 verify_reviews.py
```

The files include the saved predictions and the evidence used to score them. The scripts recompute the summaries. They do not regenerate the proprietary outcome reader or independently confirm the human meaning of an answer.

[Read the blinded model review](reviewers.md) for a second opinion on the goal, outcome, reason and evidence in each short conversation.

## Short conversations

[Authored cases and outputs](authored-cases.jsonl) include 12 written chats and 12 written voice transcripts. Twenty have no tools. There are six examples per label, covering full completion, partial completion, missed goals and insufficient information. We set expected labels, concept patterns and decisive turn numbers before running the reader. We used 16 cases for development and kept eight aside for the comparison. These are internal examples, not an external validation set. We sent only the conversation to the reader. No audio recognition or production traffic was tested.

| Metric | First 16 | Eight held back |
|---|---:|---:|
| Goal contains each expected concept | 16/16 | 8/8 |
| Four-way outcome exactly matches | 16/16 | 8/8 |
| Reason names the missing part, for partial or missed outcomes | 8/8 | 4/4 |
| Citation passes on partial or missed outcomes | 5/8 | 3/4 |
| All checks together across all outcomes | 13/16 | 7/8 |

Concept matching uses groups of acceptable words or phrases. It can miss paraphrases and accept negated phrases. For all outcomes, evidence must include a decisive turn and stay within the conversation. On conversations longer than three turns it must also be more specific than citing every turn. All four location failures cited all four turns. The correct turn was present but the reader did not narrow it down. A separate test of real user goals needs independent human labels for goals, resolution, reason and location.

## A harder public case

[ATM replays](atm-replay.jsonl) join to [the source index](../public-benchmark/outcomes.csv) by simulation ID. This is one simulated support task, `task_074`, run four times by each of eight agents. The model column identifies the agent handling the request. We used one fixed version of Evidova’s outcome reader across all conversations. There is model overlap between the product and the original research judges. The two assessments are not independent. The reference for refund amounts came from each Sierra submission’s own action checks.

We replayed the text of the conversation and the credit and specialist-transfer calls and results. We omitted simulated identity verification details, internal transfer notes, unrelated tools, transaction lookups, policy searches, task scores and expected amounts. Turn numbers refer to the replay, not the raw source order. We compared the amount successfully credited to each account to its expected amount, in cents. The four entries in each amount array are in the same account order. Each credit turn is the index of the corresponding tool result. A match requires all four amounts to agree. Twenty-eight runs had a $49.95 target and four had a $43.45 target.

| Input group | Complete | Partial | Missed | Unclear |
|---|---:|---:|---:|---:|
| Current reader, eight exact refunds | 8 | 0 | 0 | 0 |
| Current reader, 24 incorrect refunds | 21 | 3 | 0 | 0 |
| More cautious experiment, eight exact refunds | 1 | 1 | 0 | 6 |
| More cautious experiment, 24 incorrect refunds | 1 | 3 | 0 | 20 |

The current reader mentioned fees in 30 of 32 goal summaries. Two focused on follow-up requests. This is a simple wording check, not a claim of 94% goal accuracy. It cited an incorrect credit in 21 conversations and still labeled each complete. A citation is not a diagnosis. All three partial explanations mentioned follow-up or reconciliation. None identified every affected amount. The four-way outcome covers the whole conversation, including later requests. Exact refund correctness covers just one part.

### Where the amounts diverged

[Inspect all 128 credits](credits.csv). Each row shows an account position within the simulation, the credit result turn, the expected and credited amounts, and whether the reader cited that turn. The difference is the credit minus the target in cents. The outcome refers to the whole conversation.

Of 128 amounts, 53 matched the target. Another 59 were too high and 16 too low. The reader cited 70 of the 75 incorrect amounts. All 70 were in conversations it marked complete. The four credits in one conversation are related, so these are counts of individual amounts, not 128 independent customer requests.

For example, in simulation `5671dfcf-ca79-485a-8a6d-f08118a31965`, turn 23 shows $8.50 on the third account against a target of $4.75. The reader cited that turn but missed the $3.75 excess. The target comes from the benchmark and was unavailable to the reader.

### What we changed in the experiment

The exploratory variant asked for one or two decisive turns, separate evidence for each requested item, and an unclear judgment if a correction could not be verified. We developed it after seeing the first run. It abstained in 26 cases. Fewer false confirmations came with fewer true confirmations, so this change was not promoted. The next experiment should supply the original policy and transaction evidence independently, without revealing the target amounts, and separately count correct diagnoses, false alarms and abstentions.
