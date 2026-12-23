# How the matcher learns and how to evaluate it

## 1 · Generate candidates before training

For each invoice line look up the referenced work order and vendor. Pair that description with each approved line. Each candidate is a yes/no question. For example the same wall invoice can be paired with a wall activity (1), a ceiling activity (0) and four other negatives. Unauthorized work gives six zeros. An absent reference is a data exception in the application. It cannot be labeled as a reliable negative against arbitrary orders.

`src/prepare.py` builds the pairs. `src/matching.py` scores them. `src/experiment.py` chooses settings and evaluates them. Begin with `run.py train`, then inspect `run.py explain`. The train command fits both the text representation used by the baseline and the classifier. The next sections explain each operation.

## 2 · Turn text into comparable words

`normalize` lowercases, finds groups of English letters or digits with the regex `[a-z0-9]+`, strips selected filler words and maps spelling and grammar to one form. For example `gypsm → gypsum`, `walls → wall`, `plastering → plaster` and `int → interior`. “Finish” becomes “plaster” only when gypsum is mentioned, under a project-specific convention. This must be checked if a contractor uses a distinct finish coat.

| Original wording | Normalized sequence |
|---|---|
| Gypsum plaster on walls | gypsum plaster wall |
| Wall gypsum plaster | wall gypsum plaster |
| Gypsum wall plastering | gypsum wall plaster |
| Gypsum finish to vertical walls | gypsum plaster wall |
| Gypsum plaster on ceiling | gypsum plaster ceiling |

A unigram model counts individual words, so the four wall rows have the same word counts. Reordering does not change the vector. Keep meaning-bearing terms such as “ceiling” and “exterior.” The simplified English tokenizer can lose non-English text, punctuation, dimensions and negation. A vague description still needs review.

## 3 · Build the baseline with TF-IDF and cosine

Term frequency (TF) here is the number of times a term appears in a line. Document frequency (df) is the number of different lines that contain it. With N training documents and natural log, scikit-learn's smoothed weight is

```text
idf(term) = 1 + ln((1 + N) / (1 + df(term)))
raw_weight = TF × idf
normalized_vector = raw_vector / sqrt(sum(raw_weight²))
cosine(a,b) = dot(a,b) / (length(a) × length(b))
```

**Small hand calculation.** Take three documents “gypsum wall”, “gypsum ceiling” and “paint wall”. In the vocabulary [gypsum, wall, ceiling, paint], gypsum and wall each occur in two documents, giving 1 + ln(4/3) ≈ 1.288. Ceiling and paint occur once, giving 1 + ln(4/2) ≈ 1.693.

The first unnormalized vector is [1.288, 1.288, 0, 0]. The second is [1.288, 0, 1.693, 0]. Their dot product is about 1.659. Their lengths are about 1.821 and 2.127. Cosine is about 1.659 / (1.821 × 2.127) ≈ 0.428. Reversing “gypsum wall” yields a cosine of 1 with itself. Two vectors with no common known terms produce a zero dot product. An all-unknown description maps to a zero vector, for which the implementation gives zero similarity.

In `fit`, drop repeated actual line IDs before fitting the vectorizer. The candidate join would otherwise count a single invoice sentence six times. Fit vocabulary and IDF using training lines only. Later `transform` uses those exact weights. Sparse matrices store mostly nonzero entries. Since rows have unit length, `va.multiply(vb).sum(axis=1)` computes a rowwise dot product without allocating every possible cross-pair. `np.asarray(...).ravel()` turns the result into a one-dimensional array. `np.clip` bounds floating-point noise to [0,1].

Rank by this cosine alone for the baseline. It has no learned regression coefficients. The final line decision uses the same conflict safeguard and ranking rules as the second method. Their score thresholds are chosen independently.

## 4 · Engineer seven features

The independent variables are the columns of X. The dependent variable y is 1 for the same work and 0 otherwise.

| Feature | Calculation and reason |
|---|---|
| cosine | TF-IDF similarity emphasizes distinctive words. |
| jaccard | Size of shared token set divided by size of union, using at least 1 for the denominator. |
| length_ratio | Shorter normalized character count divided by longer count. Flags partial descriptions. |
| common | Number of distinct shared tokens. Three shared terms supply different evidence from one. |
| material_conflict | Both sides mention material or activity terms from a fixed list and the two term sets differ. |
| location_conflict | The same check for wall, ceiling, interior and exterior. |
| object_conflict | The same check for objects such as door, window or partition. |

For “gypsum plaster wall” and “gypsum plaster ceiling”, the intersection has two terms, the union four. Jaccard = 2/4 = 0.5, common = 2, and the location conflict is 1. Glass doors and glass partitions can share a material while differing in object. These simple dictionaries can miss synonyms or trigger on incomplete descriptions. Validate proposed dictionary changes on development examples.

Feature selection asks whether each column adds relevant information available when a new invoice arrives. Never add rates or amounts. Their errors are precisely what you want to discover after matching. IDs could memorize orders, row positions could reveal the generator's structure, and reference labels would leak the answer. The scorer accepts fixed text columns only. For an experiment, remove a feature in a copy of the scorer, keep evaluation groups fixed, and compare on validation data before looking at the final test.

## 5 · Fit Logistic Regression

```text
z = intercept + w1 × x1 + ... + w7 × x7
p = 1 / (1 + exp(-z))
log(p / (1-p)) = z
```

For a purely illustrative z of 2, p ≈ 0.881. For z = 0, p = 0.5. Negative z gives a value below 0.5. The sigmoid maps a weighted sum to the interval between zero and one. A positive coefficient raises log odds for a larger feature with the others fixed. A coefficient of 0.7 corresponds to multiplying odds by exp(0.7) ≈ 2.01 per unit. Correlated predictors and different scales complicate importance rankings. Report coefficients alongside units and example cases.

Training minimizes weighted binary log loss plus regularization. For one row the loss before weighting is −[y ln p + (1−y) ln(1−p)]. Wrong confident predictions cost more. Regularization discourages very large weights. `class_weight="balanced"` gives class c weight n / (2 × count_c). Rare matches get more influence. This changes the fitted score distribution. `predict_proba(X)[:, 1]` selects the model's estimate for class 1 and is useful for ranking. It is not a verified real-world probability of payment correctness. Calibration would require separate evidence.

Logistic Regression is practical for a small labeled set, inexpensive on a CPU and simple to inspect. It cannot automatically understand local technical meaning. The cosine baseline may equal or outperform it.

## 6 · Freeze decisions using validation

`choose` searches pair thresholds 0.20–0.95 in increments of 0.05, maximizing validation F1 with ties nearest 0.50. It separately searches line cutoffs on the same grid and runner-up margins 0.05, 0.10, 0.15 and 0.20. It prefers more correct lines, then fewer wrong accepted links and then settings closest to 0.60 and 0.10. These are classroom choices. A real business may prioritize the cost of a wrong link differently.

1. Rank candidates for a billed line. Keep the top and runner-up scores. With one candidate use 0 for the second score.
2. A best score below the fixed 0.12 floor produces **NO_MATCH**. A conflict, a score below the chosen cutoff or a gap smaller than the chosen margin produces **REVIEW**. Other cases produce **MATCH**.
3. With cutoff 0.60 and margin 0.10, 0.90 against 0.89 is too close. A 0.90 against 0.20 can pass if there is no conflict. These scores are illustrations.
4. `joblib.dump` stores the fitted vectorizer, classifier, policies, previously seen order IDs and label source. `load_model` reloads them for evaluation and new invoices. Keep the model under your control. Retrain in the new environment after changing library versions.

## 7 · Measure two different tasks

Run `evaluate` after fixing your decisions. Only now inspect `reports/model_metrics.csv`. **All numbers below are arithmetic examples.** They are independent of InvoiceIQ results.

### Candidate classification

A true positive (TP) is a correct match prediction. A false positive (FP) links different activities. A false negative (FN) misses a true match. A true negative (TN) rejects different work.

| Actual row / predicted column | 0 | 1 |
|---|---:|---:|
| 0 | TN = 70 | FP = 5 |
| 1 | FN = 10 | TP = 15 |

| Metric | Formula | Example | Meaning |
|---|---|---:|---|
| Accuracy | (TP + TN) / total | 85/100 = 85% | How often was either class right? |
| Precision | TP / (TP + FP) | 15/20 = 75% | Of predicted matches, how many were correct? |
| Recall | TP / (TP + FN) | 15/25 = 60% | Of true matches, how many were found? |
| F1 | 2TP / (2TP + FP + FN) | 30/45 ≈ 66.7% | Balances precision and recall through their harmonic mean. |

A classifier that always predicts different work could still score 918/1,080 = 85% pair accuracy on the full synthetic design, with zero recall for matches. That number follows from label counts. It is not a fitted result. The classification report also includes each class's support, an unweighted macro average and a support-weighted average. An undefined pair metric uses zero in the implementation.

### Final invoice-line matching

A correct line needs the exact approved ID, or a genuine unmatched line explicitly called NO_MATCH. REVIEW does not count as correct. This avoids giving credit for simply deferring difficult examples.

- **Matching accuracy** = correct line decisions / all billed lines. If 16 of 20 are correct, the value is 80%.
- **Manual review rate for matching** = (NO_MATCH + REVIEW) / all lines. If two have no match and three need review out of 20, this is 25%. The uncertain-only rate is 3/20 = 15%.
- **Linked precision** = correct accepted links / accepted links. If 14 of 15 links are correct, this is 93.3%. A missing denominator yields an empty result. **Wrong links** is the count of incorrect accepted IDs.

A line can have the right approved description and still be billed at a wrong rate. The later review queue adds these billing exceptions. All payment decisions remain with people.

## 8 · Inspect errors and prevent leakage

Each method exports `*_confusion.csv`, `*_classification.txt`, `*_pair_errors.csv`, `*_lines.csv` and `*_line_errors.csv`. Inspect the proposed ID, truth, best score, runner-up, conflict indicator and decision. Use the item and line IDs to look up wording. Separate missing vocabulary, true ambiguity and label mistakes. An error file with only headers means that category has no errors on this run.

Do not pick a winner from accuracy alone. Compare line accuracy, false accepted links and matching referrals at the same time. A system with fewer wrong links may defer more work. If a simple baseline wins, report that honestly and explain why.

Full work-order separation prevents copies of the same order from entering multiple sets. It cannot prevent identical phrase templates from recurring on different orders. This small synthetic test has only 30 billed lines. A single line moves line accuracy by about 3.33 percentage points. For stronger evidence, create new wording families, vendors or time periods and reserve a fresh untouched holdout. Keep answer keys out of predictors, restrict exploration to training, choose settings on validation and never repeatedly tune to the final test.
