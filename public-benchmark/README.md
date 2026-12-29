# Did the closing message match the final bank record?

Two AI readers classified the closing as complete in **729 of 1,664 runs (43.8%)** where the database differed from the target and **486 of 1,057 (46.0%)** where it matched. This comparison uses the 87 tasks scored solely on the database. A mismatch can involve a separate step or an incorrect detail even if the agent accurately described what it did. These percentages measure the readers’ interpretation of simulated conversations. No actual customers were surveyed.

## What changed in this review

The original analysis used overall task reward as a proxy for a correct final record. That was incorrect. Sierra's [evaluator](https://github.com/sierra-research/tau2-bench/blob/9daa383b5fe51615248e320759c86a9e100ba5fa/src/tau2/evaluator/evaluator.py#L234-L283) can also grade actions and language requirements. **54 failed trials matched the target database and one passing trial did not.**

We kept the original judgments and checked each simulation's `reward_info.reward_basis` and `reward_info.db_check.db_match` directly. The DB-only analysis is a correction made after the original results were known. The original pass/fail comparison and a sensitivity check across all scoring criteria are retained in [results.txt](results.txt).

| Scoring basis | Tasks | Scored | Both readers said DONE with a database match | Both said DONE with a mismatch |
| --- | ---: | ---: | ---: | ---: |
| Database only | 87 | 2,721 | 486/1,057 (46.0%) | 729/1,664 (43.8%) |
| Actions only | 9 | 281 | 0/210 (0%) | 10/71 (14.1%) |
| Database and language | 1 | 32 | 0/12 (0%) | 1/20 (5.0%) |
| All criteria | 97 | 3,034 | 486/1,279 (38.0%) | 740/1,755 (42.2%) |

The original 39.6% (486/1,226) and 40.9% (740/1,808) compare overall passes with failures. For tasks that require actions such as a handoff, matching the database alone may say little about success. Combining the criteria changes the direction of the difference.

## Data and scoring

We used Sierra's public [τ²-bench](https://github.com/sierra-research/tau2-bench) banking support simulations (`banking_knowledge`). Sierra ran the agents and scored them. The benchmark customers are simulated. The [ICML paper](https://proceedings.mlr.press/v306/barres26a.html) describes the benchmark framework. This is a separate analysis of May and August 2026 submissions.

Eight models each attempted 97 tasks four times. Of 3,104 trials, 43 stopped on infrastructure errors and 27 reached the step limit. The 3,034 scored conversations include 347 to 388 runs per model. The analysis counts runs equally, so models with more exclusions contribute fewer observations. We saw about 40 conversations while developing the original method. We did not reserve an untouched validation set.

### Closing messages

GPT-6 Luna and Gemini 4 Hydrogen saw the customer's first request and the conversation ending, with the tested model and score withheld. The extract starts its closing section at the second-to-last nonempty assistant message when available. Long messages were shortened. Extracts may omit an intervening change of intent. [Prompts](prompts.md) and [extract code](verify.py) describe what each reader saw. Only two DONE judgments count as consensus DONE. All other label pairs stay in the denominator.

For database-only tasks:

- The readers agreed on 2,074 of 2,721 classifications (76.2%, Cohen's kappa 0.57). Luna alone marked 70.2% of matches and 52.6% of mismatches DONE. Hydrogen marked 53.5% and 50.4%. Reader agreement does not establish accuracy.
- Of 1,215 consensus DONE closings, 729 (60.0%) had database mismatches. The mismatch rate across all 2,721 was 61.2%.
- In the 248 model and task combinations with both outcomes, pooling the runs gave 226/481 (47.0%) with matches and 224/498 (45.0%) with mismatches.
- We resampled the 87 whole tasks with replacement 10,000 times, keeping all their trials and models together (seed 1229). The central 95% bootstrap interval for the DONE rate on mismatches was 36.5% to 51.3%. The difference, mismatch minus match, was −2.2 percentage points, with an interval from −12.8 to +8.4 points. The data do not establish equivalence or a production error rate.

### Claims and tool logs

Across all 3,034 scored conversations, an AI-assisted review retained [21 examples](claimed-actions.md) (0.7%) of claimed actions without a corresponding successful tool call in the preceding log. This is the share flagged and retained by the review. A tool family match does not prove that the correct account or amount was used.

The rule screen flagged 212 sentences in 190 conversations. GPT-6 Luna separately screened the full conversations and tool logs. Claude reviewed candidates. Gemini checked 96 conversations sampled outside Luna's initial flagged list and found no additional examples. No human has independently validated these judgments. The rule screen can be rerun. The retained examples depend on the original AI review.

### ATM fees and comparability across submissions

For `task_074`, we checked the successful credits on each of the four simulated accounts against that submission’s own expected amounts. The 28 trials from August expected $27.00, $14.50, $4.75 and $3.70 ($49.95 total). The four Gemini trials from May expected $8.00 on the second account ($43.45 total). Applying the August amounts to every run previously counted one extra match. **Eight of 32 trials credited all four amounts correctly. Both readers marked 29 closings DONE, including 21 with incorrect amounts.**

The May Gemini submission and the seven August submissions have different reference actions on 10 of the 87 database-only tasks (IDs 074, 077–082 and 084–086). A shared task ID does not guarantee identical grading requirements. In an exploratory check excluding those IDs across all models, 2,404 trials remained. Both readers marked 474/1,018 matches (46.6%) and 671/1,386 mismatches (48.4%) DONE. The small difference reverses direction. Avoid ranking models or inferring that closing language and record accuracy are independent.

## Reproduce the results

Use Python 3.9 or later in this directory. The standard library is sufficient. [outcomes.csv](outcomes.csv) has one row per simulation, including the 70 excluded trials with blank scoring fields. The simulation ID links each row to the original log. The reader columns are the saved AI labels. No model calls are needed.

```sh
python3 q2.py
python3 -m unittest -v test_q2.py
```

For a source audit, use [the original labels and extracts](https://github.com/Evidova/false-done/blob/HEAD/public-benchmark/closings.jsonl) as `closings.jsonl`. The [download script](fetch.py) lists the exact eight submissions. It caches the public Sierra logs under `data/`.

```sh
python3 fetch.py
python3 verify.py --data data --closings closings.jsonl > rebuilt.csv
diff -u outcomes.csv rebuilt.csv
python3 q2.py rebuilt.csv | diff -u results.txt -
python3 check.py data/*
```

Both diffs should be empty. The join rejects missing or duplicate trials, exclusions with judgments, invalid database checks and discrepancies in model, task, trial, reward or extract. The last command produces rule-screen candidates only. The original `kind` labels were exploratory tool-name checks and are not used to infer account changes here.

Source data from Sierra Research. See [LICENSE-tau2-bench](LICENSE-tau2-bench). For related work on earlier airline and retail runs see [From Confident Closing to Silent Failure](https://arxiv.org/abs/2606.09863).
