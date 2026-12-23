# InvoiceIQ

**Construction invoice verification with Python, NLP and SQLite**

InvoiceIQ links billed activities to approved work-order lines. It checks the rate, remaining quantity, unit and arithmetic only when the proposed link is clear enough. A reviewer can inspect the evidence and download a CSV. The app cannot authorize payments.

For example, “Wall gypsum plaster” and “Gypsum plaster on walls” can describe the same work. For 1,000 sq ft at ₹28 against an approved ₹24, the review shows **RATE_HIGH** and a potential difference of **+₹4,000**.

## Run locally on Windows

Use standard 64-bit Python 3.13 and PowerShell. From the folder containing `run.py`, run each line in order.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py demo
```

The demo generates fictional documents, prepares training pairs, creates charts, runs tests, trains and evaluates the matcher, creates a SQLite snapshot and opens Streamlit. Use **Worked example → Verify invoice**. Stop the server with **Ctrl+C**. Reopen it with `.\.venv\Scripts\python.exe run.py app`. The `demo` command retrains the model, so use `app` when you only need the interface.

For separate stage commands, manual labeling, Jupyter and troubleshooting see [START_HERE.md](START_HERE.md).

## How it works

```mermaid
flowchart LR
    A[Orders and invoices] --> B[Validate references and check duplicates]
    B -->|Blocked| R[Human review]
    B -->|Valid| C[Find candidates within the order]
    C --> D[Score and rank descriptions]
    D -->|Unclear or unmatched| R
    D -->|Clear link| E[Check units and remaining quantity]
    E -->|Incompatible units| R
    E -->|Comparable| F[Calculate signed differences]
    F --> R
```

1. **Prepare the records.** Pandas reads CSV, XLSX or the project's single-page selectable-text PDF layout. Fixed rules standardize units, abbreviations and selected spellings. Missing references and suspected duplicates are flagged before matching.
2. **Find the activity.** TF-IDF cosine similarity provides a baseline. A balanced Logistic Regression classifier uses cosine, Jaccard overlap, text length ratio, shared word count and three conflict indicators for material, location and object. Prices, quantities, IDs and answer keys are excluded from the predictors.
3. **Handle uncertainty.** A weak score, a small gap between the top two candidates or a conflict can trigger review. Unlinked and incompatible rows keep their financial differences blank.
4. **Check the bill.** Python Decimal arithmetic compares the printed amount with the approved rate applied to the smaller of the current quantity and the remaining authorized balance. Reports separate rate, excess quantity and arithmetic effects.
5. **Inspect the evidence.** Streamlit displays the decisions, candidate scores and CSV download. The batch workflow produces analytical charts, reports and a relational SQLite snapshot. SQL joins retain items without accepted links.

## Evaluation on synthetic data

The default generator uses seed 2027 and 12 construction activity types. It creates 36 orders, 36 invoices, 216 approved lines and 180 billed lines. Six candidates per billed line produce 1,080 pairs. Whole orders are split into 24 training, six validation and six test orders. The vocabulary and model weights are fitted on training examples. Validation selects separate pair and line thresholds.

### Held-out results

The recorded run used **180 test pairs from 30 billed lines**. Percentages are rounded to two decimal places.

| Metric | TF-IDF cosine | Logistic Regression |
|---|---:|---:|
| Pair accuracy | 98.89% | 100% |
| Pair precision | 100% | 100% |
| Pair recall | 92.59% | 100% |
| Pair F1 | 96.15% | 100% |
| Correct line decisions | 30/30 | 30/30 |
| Matching referrals | 3/30 | 3/30 |
| Incorrect accepted links | 0 | 0 |

Logistic Regression classified two additional positive pairs correctly. Both approaches reached the same final line accuracy. Each linked 27 lines and correctly identified three lines without an approved match. These three NO_MATCH decisions count toward the matching referral rate. The separate billing review queue also includes discrepancies on correctly linked lines.

The results are specific to a small synthetic benchmark with recurring language. One additional line error would lower 30/30 to 29/30, or 96.67%. See `reports/model_metrics.csv` after running `evaluate` to inspect a new run.

## Additional manual checks

These fictional scenarios were reviewed in the Streamlit interface separately from the held-out metrics.

| Scenario | Observed behavior |
|---|---|
| Two invoices across two work orders | Six lines, five flags and five comparable amounts. The signed total was +₹1,350, including a −₹200 lower-rate adjustment. One unit mismatch was excluded. |
| Same supplier and printed invoice number in two submissions | Both rows were flagged as duplicates. Neither received a monetary comparison. |
| Missing order reference | The row was referred for review with MISSING_REF. The financial difference stayed blank. |
| “Internal wall colour coating” | Linked to interior wall painting. The rate and amount agreed. |
| “Supply of roof drainage pipes” | NO_MATCH. The referenced order had no applicable activity. |
| “Fixed glazed divider panels” | REVIEW. The intended glass partition link was not accepted. This is an example of missed coverage on unfamiliar wording. |
| “Partition works” | REVIEW. The order included both glass and plywood partitions and the description omitted the material. |

In the four-line wording exercise, only the painting row was comparable. Its signed difference was ₹0. The three other rows had no calculated difference. A human reviewer still needs to examine those rows.

## Limitations and next experiment

The model can miss unfamiliar descriptions. The current word map recognizes “divider” as “partition” but lacks a contextual rule for “glazed divider.” An experiment could compare the current matcher with a context-specific synonym on new examples of glass partitions, glazed doors, glazed tiles and unspecified partitions. Track wrong accepted links as well as review rates. Keep the original test results separate from this development exercise.

The app assumes one current submission per work order in a batch and uses a supplied prior quantity. It does not maintain a billing ledger across browser sessions. It cannot verify site completion, revised rates, taxes or discounts. Its PDF support is limited to the generated layout. Use fictional examples for public demonstrations.

## Project files

| Location | Contents |
|---|---|
| [run.py](run.py) · [app.py](app.py) | Command-line stages and Streamlit interface |
| [src](src/) | Data preparation, NLP features, training, evaluation, billing rules, reporting and storage |
| [tests](tests/) · [sql](sql/) | Automated test cases, SQLite schema and queries |
| [notebooks](notebooks/) | Training-data exploration |
| [Build guide](docs/BUILD.md) · [Data dictionary](docs/DATA.md) | Implementation and annotation instructions |
| [Methods](docs/METHODS.md) · [Review rules](docs/REVIEW.md) | Mathematics, evaluation, calculations and SQL examples |

**Acknowledgements.** This learning project builds on an AI-assisted reference implementation and uses fictional construction records. [Sources and technical references](docs/SOURCES.md) document the design background.
