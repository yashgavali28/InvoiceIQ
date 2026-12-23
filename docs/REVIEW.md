# Review rules, reports, SQL and tests

## 1 · Read the results in order

`src/rules.py` calls `clean` first. An invalid approved order stops the comparison because the reference itself is unreliable. An invalid billed row is retained for review. Required columns must exist even when a cell is empty. After basic checks the app looks at submission identity, vendor and order reference. A blocked row never enters the scorer. Several faults can coexist. Resolve reported blockers and rerun to expose later checks.

| Status or detail | Meaning and reviewer action |
|---|---|
| MISSING_ID, MISSING_TEXT, MISSING_REF, UNKNOWN_REF | Obtain the missing or corrected information before comparison. |
| INVALID_QTY, INVALID_RATE, INVALID_AMOUNT, INVALID_UNIT | Check unrecognized, malformed or out-of-range values against the source. |
| VENDOR_MISMATCH, INCONSISTENT_HEADER | Confirm who issued the invoice and which single order it references. |
| DUPLICATE | A vendor and printed number recur in distinct submissions, or a billed row ID repeats. Examine the originals. |
| MULTIPLE_SUBMISSIONS | Multiple submissions use the same order in this batch. Confirm chronological balances first. |
| NO_MATCH | No candidate passes the low score floor. Look for a variation order or new authorized work. |
| REVIEW | A weak, conflicting or ambiguous match needs a human. A suffix can identify another blocking condition. |
| REPEATED_WORK_LINE | Two rows propose the same accepted line. Reconcile split billing before comparing. |
| UNIT_MISMATCH | The units are recognized but disagree. Verify the billing basis. No automatic conversion. |
| RATE_HIGH, RATE_LOW | A difference in billed rate. Confirm the effective contract revision and rate. |
| HIGH_QTY | Quantity exceeds the approved balance after prior billing. Ask for measurements and approved changes. |
| AMOUNT_ERROR | The printed line amount differs from the rounded product of billed quantity and rate. |
| OK | Comparable row has no detected discrepancy under these assumptions. Human sign-off remains necessary. |

A vertical bar combines simultaneous issues. `proposed` is the highest scoring line even when the program abstains. `line_id` is the accepted link only. An accepted link can still have incompatible units. In all blocked or incompatible cases the difference fields stay empty.

Duplicate checks are limited to the current batch. Two rows with different item IDs under a single submission normally belong to one invoice. A duplicate of the same activity within that submission is flagged conservatively. A file seen in a previous browser session cannot be detected. Invoice number series should distinguish periods. Do not use an aggregate of printed amounts before resolving duplicates.

## 2 · Calculate comparable values

Use `Decimal` from original text and round money to the nearest paise with ties rounded up. Let q be billed quantity, r the billed unit rate, a the approved rate and P the printed line amount. Let round2 mean round to two decimal places.

```text
remaining_qty    = max_qty − prior_qty
excess_qty       = max(0, q − remaining_qty)
rate_delta       = r − a
computed         = round2(q × r)
at_approved      = round2(q × a)
at_cap           = round2(min(q, remaining_qty) × a)
rate_effect      = computed − at_approved
excess_effect    = at_approved − at_cap
arithmetic_delta = P − computed
potential_delta  = P − at_cap
                 = rate_effect + excess_effect + arithmetic_delta
```

A positive difference is a reason to investigate an amount above the reference. A negative value can indicate a discount or a data error. The sum is a signed comparison. A high line and a low line may offset, so always inspect flags separately.

| Worked case with approved rate ₹24 | Calculation | Expected finding |
|---|---|---|
| 1,000 available, 1,000 at ₹28, printed ₹28,000 | ₹28,000 − ₹24,000 | RATE_HIGH, +₹4,000 |
| 1,000 available, 1,000 at ₹22, printed ₹22,000 | ₹22,000 − ₹24,000 | RATE_LOW, −₹2,000 |
| 1,000 available, 25 at ₹24, printed ₹600 | Compare ₹600 with 25 × ₹24 | OK, ₹0. The unbilled balance is allowed. |
| 1,000 approved and 800 previously billed, 250 at ₹24 | 200 available, excess 50 × ₹24 | HIGH_QTY, +₹1,200 |
| 1,000 at ₹24 but printed ₹24,100 | ₹24,100 − ₹24,000 | AMOUNT_ERROR, +₹100 |
| 1,000 available, 1,100 at ₹28, printed ₹30,810 | +₹4,400 rate, +₹2,400 excess at approved rate, +₹10 arithmetic | Three flags, +₹6,810 total |
| Invoice states sqm while order states sqft | Different measurement bases | UNIT_MISMATCH, blank difference |

Past billing is an explicit input. The system does not change prior_qty after a review. For the next bill supply an independently verified updated quantity. A wrong prior quantity can make an apparently correct calculation misleading.

## 3 · Read the exported files

Run `.\.venv\Scripts\python.exe run.py verify` after training and evaluation. This command scores the entire fictional batch. Its totals are operational examples and cannot substitute for test metrics.

| Under reports/ | Use |
|---|---|
| verification.csv | All input line identifiers, proposed links, scores, accepted work, rates, components, status and action. |
| matches.csv | Short comparison of invoice wording and accepted order descriptions. Compare top and second. |
| review.csv | Every non-OK line. Sort by status before discussing potential impact. |
| rates.csv, quantities.csv, arithmetic.csv | Filtered subsets. A single row may appear in all three. Never sum the subsets together. |
| summary.csv | Lines and comparable counts per status combination plus signed difference in INR. |
| model_metrics.csv, thresholds.json, coefficients.csv | Performance of both methods, validation choices and fitted feature weights. |
| quality_train.csv, statistics_train.csv, invoice_values_train.csv, activities_train.csv, signals_train.csv | Exploratory summaries. See DATA.md and the PNGs in visualizations/. |

In the browser the verify button reads the current files, calls `verify` and keeps the result in the current Streamlit session. The CSV download quotes fields and protects text that resembles a spreadsheet formula. The browser path does not append uploads to the demo database. Use only permitted, anonymized examples.

## 4 · Understand SQLite

`sql/schema.sql` declares five tables. Each primary key identifies one record. A foreign key must reference an existing parent. The scoring result can omit line_id when no approved link is accepted.

```mermaid
erDiagram
    orders ||--|{ work_lines : contains
    orders ||--o{ invoices : referenced_by
    invoices ||--|{ items : contains
    items ||--|| checks : receives
    work_lines o|--o{ checks : matched_by
    orders {
        text work_id PK
        text vendor_id
    }
    work_lines {
        text line_id PK
        text work_id FK
        integer approved_paise
    }
    invoices {
        text invoice_id PK
        text work_id FK
        text vendor_id
        text invoice_no
    }
    items {
        text item_id PK
        text invoice_id FK
        integer amount_paise
    }
    checks {
        text item_id PK,FK
        text line_id FK
        text status
        integer delta_paise
        text review_note
    }
```

Use the actual schema file for all columns. Money is stored as integer paise to keep sums exact. Quantities are stored as canonical decimal strings. In this exercise Python handles decimal arithmetic. Use explicit conversion for numeric SQL analysis of quantities. The invoice identity index speeds looking up vendor and printed number. It permits duplicate submissions so they can be reviewed.

`sqlite3.connect` creates the local file. `PRAGMA foreign_keys=ON` enables referential checks for the writer. `executescript` creates tables if necessary. The transaction replaces the earlier synthetic snapshot in child-to-parent deletion order and parent-to-child insertion order. An exception rolls the transaction back. `executemany` binds parameter values for batches. There is no production audit history. Keep this file separate from any real accounts system.

Run the four queries and a practice update.

```powershell
.\.venv\Scripts\python.exe run.py sql
.\.venv\Scripts\python.exe run.py note --item SUB001-I1 --text "Check signed rate revision"
```

The first command prints up to 12 rows per query. The second updates a note and reads it back. It does not change the calculated status. See `src/storage.py` for the bound update. Read `sql/queries.sql` for the exact statements. The first uses a left join to retain unmatched items. The second groups by vendor. The third uses HAVING to detect repeated supplier invoice numbers. The fourth compares total and comparable rows by status.

Try this query from a SQLite client or a Python notebook connected to the demo database.

```sql
SELECT i.invoice_no, t.description, c.status,
       c.delta_paise / 100.0 AS signed_inr, c.review_note
FROM invoices AS i
JOIN items AS t ON t.invoice_id = i.invoice_id
JOIN checks AS c ON c.item_id = t.item_id
WHERE c.status LIKE '%RATE_HIGH%'
ORDER BY c.delta_paise DESC;
```

`COUNT(*)` includes all rows. `COUNT(delta_paise)` excludes nulls. `SUM` skips nulls and returns null when there is nothing comparable. A missing figure is informative.

## 5 · Test before relying on output

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pytest tests/test_rules.py -k "balance or comparable" -vv
.\.venv\Scripts\python.exe run.py sample
```

The first two commands use fixtures and the final command needs your trained model. The fake predictor allows an arithmetic test to control whether the match was accepted. It cannot establish prediction quality. Tests also check a temporary database, repeated snapshot, updated note, reference integrity, a sample PDF round trip and blank labels. They never require a real company file.

| Change to a test record | Expected behavior |
|---|---|
| Identical rate, partial quantity, correct printed amount | OK and zero difference. |
| Raise or lower the rate, exceed quantity, alter printed total | Relevant flags and the component sum above. |
| Blank description, absent header column, bad reference | REVIEW for invalid rows. File error for missing columns. |
| Repeat an item ID or send two copies of the same vendor number | DUPLICATE, no comparison. |
| Change sqft to boxes, then to sqm | INVALID_UNIT then UNIT_MISMATCH. |
| Reorder gypsum words, change walls to ceiling | Same token set for the first change, location conflict for the second. |
| No candidate or two nearly equal scores | NO_MATCH or REVIEW with no money difference. |
| Supply a PNG, malformed file or incomplete labels | Readable validation error. |
| More prior quantity than approved | Invalid order, stop and repair the reference. |

To debug, reproduce with one line, read the bottom of the traceback, find the first frame in your code and inspect the exact input. Use a VS Code breakpoint at `differences` or `decide` to inspect each variable. Compare raw, cleaned, scored and final values in that order. Add the failing example as a test before changing a rule. For a poor model result, examine the normalized descriptions and score gap before adjusting a threshold. Make model changes using training and validation only.
