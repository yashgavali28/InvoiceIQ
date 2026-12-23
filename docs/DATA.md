# Data, labeling and exploration

## A. What a row means

Each raw order row is one approved activity. Each invoice row is one billed activity. Repeated headers such as WO001 are normal. Line IDs uniquely identify rows across the corpus. All sample amounts use Indian rupees and exclude taxes, discounts, retention and other adjustments. Prices are invented for teaching and are unsuitable for quotations.

```csv
work_id,vendor_id,line_id,description,unit,max_qty,prior_qty,approved_rate
WO001,V01,WO001-L1,Gypsum plaster on walls,sqft,1000,0,24
```

```csv
invoice_id,vendor_id,invoice_no,work_id,item_id,description,unit,qty,rate,amount
SUB001,V01,FY27-001,WO001,SUB001-I1,Wall gypsum plaster,sq. ft.,1000,28,28000
```

| Field | Type and meaning | Validity rule |
|---|---|---|
| work_id | Text, reference to a work order | Must be present and resolve to the same vendor. |
| vendor_id | Text, stable supplier code | One vendor per order. Preserve consistent spelling and case. |
| line_id | Text, approved line key | Globally unique. WO001-L1 is different from WO002-L1. |
| invoice_id | Text, internal submission key | All rows of one submission share it. A resubmission needs a new key. |
| invoice_no | Text, printed vendor number | Compare with vendor_id for duplicates. Include fiscal year or series if needed. |
| item_id | Text, billed line key | Globally unique even across resubmissions. |
| description | English text of the activity | Keep material, location and object. Empty or unrecognized text needs inspection. |
| unit | Text, billing basis | Use sqft, sqm, nos or day and their defined aliases. |
| max_qty | Positive decimal, total authorized quantity | Includes prior bills. |
| prior_qty | Nonnegative decimal, already accepted before this submission | Cannot exceed max_qty. Explicitly enter 0 for the first bill. |
| approved_rate | Positive INR per authorized unit | Read from the agreed order. |
| qty | Positive decimal, quantity this time | A partial amount is allowed. A positive excess is flagged. |
| rate | Positive invoice INR per unit | Preserve the billed rate, even if wrong. |
| amount | Positive INR, net amount shown on this line | Transcribe the printed amount independently so arithmetic errors are detectable. |

Use at most three decimal places for quantities and two for money. For this small demo the input cap is 999,999,999 per numeric field. The parser accepts plain digits and standard grouped strings such as `1,000` or `1,24,000.50`. Quote grouped numbers inside a CSV cell or omit separators. ₹ and INR are optional on currency fields. Enter IDs as text in Excel to preserve leading zeros. Blank, invalid or negative amounts are flagged. The exercise excludes refunds, credits and free items.

**Derived fields.** `text` is normalized wording. `uom` is the canonical unit. `issue` holds validation errors separated by a vertical bar. `true_line_id` is the independently known approved line or an empty string for genuinely unmatched work. `split` is train, validation or test. A candidate contains work_id, item_id, line_id, text_invoice, text_work and a binary label. Raw wording and invoice amounts stay available for the reviewer.

## B. How the synthetic set is built

1. `src/generate.py` lists 12 activities. These include wall and ceiling gypsum, interior and exterior paint, putty, primer, glass and plywood partitions, aluminium windows, glass doors, mirrors and labour.
2. A seeded random generator picks six distinct activities per order. One related pair is deliberately included to create difficult negative examples. Quantity and rate ranges vary by activity. Prior quantities appear on every third order.
3. Choose five approved positions without replacement. Rewrite descriptions, vary units and sometimes change numbers or the arithmetic. For every even order, replace the last item with unrelated roof work. The intentionally missing approved ID gives it six negatives.
4. The sample has 36 × 6 = 216 approved lines and 36 × 5 = 180 invoice lines. Six candidates per invoice line yield 1,080 pairs. Exactly 18 billed lines are unrelated by design. The default label counts therefore follow from the generator, with 162 positive and 918 negative pairs. These are design counts, not performance measurements.
5. Orders 1–24 are training, 25–30 validation and 31–36 testing. Fixed groups make the process easy to audit. Manual labels affect training only when the explicit option is supplied.

| Partition | Orders | Billed lines | Pairs | Positive labels by construction |
|---|---:|---:|---:|---:|
| train | 24 | 120 | 720 | 108 |
| validation | 6 | 30 | 180 | 27 |
| test | 6 | 30 | 180 | 27 |

## C. Practice human labeling

1. Generate and prepare the files. The templates directory has `work_order.csv` and `invoice.csv` for new documents and `train_blank.csv`, `validation_blank.csv`, `test_blank.csv` for annotation. Preserve the originals.
2. Copy the training template to `data/train/manual.csv`. Open only the copy. For a row, compare `text_invoice` with `text_work`. Use the IDs to find the original descriptions if needed. Avoid looking at the answer key during labeling.
3. Put **1** if both describe the same authorized activity, material and scope. Otherwise put **0**. A different rate alone does not change the activity. “Glass partition installation” versus “Plywood partition installation” is 0. Wall versus ceiling plaster is 0. “Wall gypsum plaster” versus “Gypsum plaster on walls” is 1.
4. Check all six candidates for one item together. At most one can be positive in this exercise. If no approved work matches, all six are 0. If evidence is ambiguous, record a separate unresolved note and ask another reviewer. Do not force a guessed label. Resolve it before training or remove the entire unresolved group in a separate curated dataset.
5. Save as comma-separated UTF-8 CSV. Preserve IDs and column names. Keep labels as integer 0 and 1. The loader joins on IDs, so sorting does not matter. It checks completeness, valid values, uniqueness and at most one positive per billed item.
6. After labeling, compare with `data/answer_keys/train.csv`. Investigate disagreements in the raw documents. The synthetic generator's intent can exceed what the visible words reveal. Keep a short record of hard cases. `data/answer_keys/lines.csv` contains reference links for all splits. Do not use it as a predictor or to tune test results.
7. Use `run.py train --manual` with the Python path from START_HERE. It reads your labels and the original processed text. The other held-out labels stay separate.

## D. Collect and expand responsibly

For a new fictional example, write a work order with its own ID, one vendor, unique approved rows and maximum quantities. Create a new invoice with a unique submission ID, one order reference and one stated amount per line. Try a half quantity, a wrong rate and an unrelated task. Use **Upload files** instead of editing the training data to test one case.

If allowed to collect real examples, obtain permission, record the source and revision, and remove names, addresses, signatures, tax IDs, bank information, logos and site identifiers. Use random replacement IDs that preserve links. Protect the mapping separately. Keep originals outside Git and outside this demo. Use a small approved de-identified export and check a second transcription against the source. If values remain sensitive, use fictional replacements and label the data accordingly. Never describe synthetic values as actual company records.

For scanned or unfamiliar PDFs, create the two template sheets, copy one source row at a time and compare counts and totals manually. Sample PDFs here contain selectable lines prefixed `IQ|`. The parser splits those fields at vertical bars, checks the header and rejects other structures. It has no OCR. Use only trusted, small documents and check every preview.

For a separate research corpus, keep a new project copy and its own data provenance file. Prepare the two raw CSV files and `data/answer_keys/lines.csv` with `work_id,item_id,true_line_id,split`. A confirmed out-of-scope item uses an empty true_line_id. Define all three whole-order groups before training. Run `prepare` onward with those explicit files. Keep demonstration and real evaluation outputs in separate locations. Custom data may need different aliases, unit policies, ranges and samples. The synthetic-only `sample` check expects WO001. Skip that stage for a new corpus.

## E. Follow the cleaning and EDA code

| Operation | Why it is there | What an error can reveal |
|---|---|---|
| `read_csv(dtype=str, keep_default_na=False)` | Preserve IDs, explicit blanks and text like NA. | Excel may already have stripped leading zeros. |
| `fillna("")`, `str.strip()`, `map` | Give missing cells a visible empty string, trim spaces and apply one fixed function per cell. | Important values such as rates should never be imputed from averages. |
| `duplicated(keep=False)` and `nunique()` | Find every occurrence of repeated keys and count distinct headers. | Repeated header IDs across different lines are normal. Repeated line keys need investigation. |
| `merge` with `validate="one_to_one"` | Match labels to billed rows without multiplying them. | Duplicate keys or a missing link can corrupt counts. The candidate join intentionally multiplies rows. |
| `loc`, `isin` and `copy` | Choose only training records and edit that selection safely. | A missing group may mean the order identifier changed. |
| `pd.to_numeric`, `to_numpy`, `np.isfinite` | Switch to numbers for plots and detect invalid values. | A currency symbol or malformed grouping may need a source correction. |
| `groupby`, `agg`, `describe`, `value_counts` | Compute counts, totals, quartiles and frequent categories. | A large maximum deserves inspection before deletion. |
| `np.isclose` | Approximate arithmetic screen in EDA using a half-paise tolerance. | Decimal and explicit rounding determine the final financial checks. |

Run `eda`. `quality_train.csv` summarizes column blanks and repeated records. Duplicate counts are table-wide and repeat across column rows, so do not sum that column. `statistics_train.csv` gives quantity, rate and amount statistics by **stated** unit. A mislabeled unit can distort a plot. `invoice_values_train.csv` totals printed amounts by submission. Compare its histogram with unusually large bills in the raw rows.

Open `activities.png` to see coverage by approved activity. A short bar means fewer examples. In `billing.png` the box centers indicate medians and the boxes contain the middle half. An outlying rate might be a different material. In `signals.png` a bar counts a potential problem using known training links. A single row can contribute to multiple bars. Use `activities_train.csv` and `signals_train.csv` for exact counts. No chart proves wrongdoing or model accuracy.
