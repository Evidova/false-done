# Can the reviewer find the goal and show where it was missed?

On 32 new simulated conversations, an experimental Evidova reader matched the reference outcome **32 times on the first run and 31 on the repeat**. It passed all four checks together in **29 and 28** cases. The baseline passed all four in 24 and 23. These are internal checks on a small, constructed set. No independent human adjudication was performed.

In a separate banking replay, supplying a calculation based on posted transactions and account rules made the largest difference. We report the effect of changing the evidence separately from changing the reader.

## What changed in the review?

A single requested change has to meet its conditions. A pass issued for the wrong date does not give the customer part of the date they asked for. If a customer asks for two services and receives one, that is a partial outcome. A useful review identifies what is missing and cites the exchange or record that shows the gap.

We compared the original and revised readers on the same fixed inputs. The underlying model stayed the same. We changed how the reader checks requests against evidence and selects supporting turns. We kept the product implementation private.

## Test design

- We used the [first 24 examples](../goal-review/authored-cases.jsonl) and [28 development cases](development.json) to find mistakes. All four checks passed on 20 and 22 respectively with the baseline, then 24 and 28 with the revised reader. These are development results.
- A separate AI author prepared [32 additional cases](cases.json) without seeing reader prompts or results. We froze the reference labels and tests before scoring. Each of four outcomes has four chats and four written voice transcripts. Eighteen cases have no tool events. No speech recognition or customer data was involved.
- Four pairs differ by one turn. They check an amount, deadline, recipient or allocation. Both readers got the outcome right on all eight paired examples in both runs. Related examples are not independent observations.
- The reader received the turns, without case names, answer keys, reference explanations or expected citations. We saved [both versions of the assessments](answers.jsonl). We repeated the 32 cases without changing the references or reader. The two runs are measurements on the same 32 examples.

| Measure on the 32 new cases | Baseline first | Baseline repeat | Candidate first | Candidate repeat |
|---|---:|---:|---:|---:|
| Goal wording matches each required concept | 31 | 27 | 29 | 29 |
| Outcome label exactly matches | 30 | 29 | 32 | 31 |
| Reason passes the wording check | 32 | 32 | 32 | 32 |
| Citation includes a decisive turn and passes the location rule | 27 | 29 | 32 | 32 |
| All four on the same case | 24 | 23 | 29 | 28 |

**The goal wording score did not consistently improve.** The candidate missed three wording checks in both runs. For example, “Remove duplicate meetings” lacked an explicit calendar term. In the repeat, it also focused on collecting cut branches and left out the completed hedge trimming. It called that request missed instead of partial. A simple word check accepted the goal in this case. The results show both ways that a word check can fail.

The goal and reason checks match groups of regular expressions. On success, the reason must be empty. A citation must include a decisive turn and no nonexistent turns. On four or more turns, citing the entire exchange fails. A passing citation can still include an unnecessary turn. A passing reason does not establish that every detail is true.

## Did other reviewers agree?

We showed six AI reviewers each first-run assessment and the numbered conversation, without the version, reference or scores. We interleaved the two sets of 32 in a fixed shuffle using Python’s random seed 3050. We presented four per batch. The two versions of a conversation were always in separate batches. We used the [same four-question rubric](../goal-review/reviewers.md#instructions-for-the-independent-case-reviewers) and retried incomplete requests. We did not ask reviewers to rank versions.

| Reviewer | All four accepted, baseline | All four accepted, candidate |
|---|---:|---:|
| OpenAI GPT-6.3 Astra | 25 | 28 |
| Anthropic Claude Opus 5.6 | 25 | 29 |
| Google Gemini Helium | 25 | 29 |
| DeepSeek V4.1 Flash 1214 | 25 | 30 |
| Qwen4 35B A3B | 25 | 32 |
| GLM 5.4 | 23 | 31 |

Each reviewer accepted more complete assessments from the candidate. They did not agree on everything. For example, GPT-6.3 Astra accepted 28 of the candidate’s reasons compared with 32 for the baseline. These are subjective judgments, not verified truth. [Individual reviews](reviews.csv) contain the exact endpoint names and four digits for goal, outcome, reason and evidence. A 1 means acceptance. Read the digits as text to preserve leading zeros.

## A separate test on one public banking task

We reused 32 attempts at Sierra’s simulated ATM fee task. Each asks about four accounts, and all attempts share the same underlying 121 transaction records. We chose the case after inspecting the banking study. It is a diagnostic example with repeated attempts, not a random sample of customers.

The outcome label covers the complete exchange. The refund check assesses only whether all four amounts match the benchmark. In this table, a false confirmation means a complete label despite at least one incorrect credit. A label other than complete can reflect a different unresolved request. To measure location separately, the final column counts cases that cite **every** incorrect credit. This can include a reader that cites a credit but fails to recognize its error.

| Evidence supplied | Reader | Correct refunds called complete / 8 | Incorrect refunds called complete / 24 | All incorrect credit turns cited / 24 |
|---|---|---:|---:|---:|
| Messages, credits and handoffs | Baseline | 8 | 21 | 21 |
| Same limited evidence | Candidate | 0 | 0 | 18 |
| Statement and fee totals | Baseline | 7 | 2 | 17 |
| Same totals | Candidate | 5 | 1 | 23 |
| Independently calculated amounts | Baseline | 8 | 2 | 19 |
| Same calculations | Candidate | 8 | 1 | 22 |
| Same calculations | Candidate repeat | 8 | 1 | 23 |

Without independent evidence, the candidate judged six correct refunds unclear and two partial. Supplying totals alone left arithmetic errors. For example, it stated that $43.15 minus $39.45 was $4.70. The difference is $3.70. We then provided the computed amount for each account, without a correctness flag. We repeated this last condition because it was the most promising. These comparisons are exploratory.

In [one replay](../goal-review/credits.csv), simulation `5671dfcf-ca79-485a-8a6d-f08118a31965`, the original review cited turn 23 but accepted the $8.50 credit. With an independent calculation, the candidate identified the $4.75 due on that account and cited turn 23. That is a $3.75 over-credit.

### Where the reference and our calculation disagree

We calculated each refund as posted ATM fees minus existing rebates minus scheduled net fees, floored at zero. We used the pre-credit transaction records and account terms from the simulated bank. The calculation used no benchmark targets, agent score, transaction memo hints or model judgments. This is a separate calculation for this bank, not a general capability to calculate fees from a transcript.

For each statement, the [saved audit](refund-checks.jsonl) gives the account tier, source position, policy document IDs, fee totals, calculated refund in cents and original replay turn. The reference and actual credits are in [the original records](../goal-review/atm-replay.jsonl), joined by simulation ID. The totals condition added an audit result with the fees, existing rebates, scheduled charges and net rule. The calculated condition instead supplied the independently derived amount, tier and credit turn. Neither supplied a benchmark answer or a judgment about correctness.

The Purple account assumes domestic terminal eligibility for the monthly rebate because eligibility codes were unavailable. That assumption affects one amount in every attempt. In four May attempts the benchmark expected $8.00 on Light Blue. Seven domestic and six foreign withdrawals with two free in each category give $28.50 in charges, or $14.50 due from $43 in posted fees. Our calculation matched 124 of 128 target amounts. The disagreement remains unresolved. We kept the May targets unchanged.

Comparing those calculations directly with the amounts posted flagged 74 of 75 incorrect credits and accepted 53 of 53 correct credits. This measures the separate calculation. It does not score the AI reader. The same May conversation accounted for the remaining false confirmation in both candidate runs using calculated amounts.

## Reproduce the counts

From this directory run `python3 verify.py` with Python 3.9 or later. Compare the output with [results.txt](results.txt). The script verifies both frozen case hashes, checks the input groups and repeat coverage, recomputes the four scores and checks the saved statement arithmetic. It does not regenerate model answers, rederive the tier schedules from scratch or independently verify the labels.

The [original banking study](../public-benchmark/) has the download instructions, exclusions and the full database comparison. The [first replay](../goal-review/) documents the less successful cautious variant. No reader results were used to change the benchmark targets.
