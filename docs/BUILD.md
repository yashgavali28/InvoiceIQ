# Build InvoiceIQ from a blank folder

## 1 · Define the problem before writing code

A reviewer normally finds the signed order, checks the vendor and reference, identifies the same work, inspects the measurement unit and previously billed quantity, recalculates each charge and asks for supporting evidence. A busy reviewer may miss a ceiling charge billed as a wall, an extra zero, or a second copy of an invoice.

This project has two questions. **Which approved description best explains this bill line?** is a text matching problem. **What changes if I apply the approved unit rate and remaining quantity?** is an arithmetic problem. A classification score cannot establish that work happened. Keep a human responsible for checking records and decisions.

The application must take two structured inputs, validate their columns, constrain candidate work, display proposed and accepted matches, show reasons for excluded lines and export an auditable report. It must run locally and reproducibly on a student laptop. It covers one vendor per work order and one order per invoice. Real approval policies, contract revisions and certified site quantities are outside this exercise.

### Data flow

```mermaid
flowchart TD
    A[Order and invoice rows] --> B[Validate IDs, numbers and units]
    B --> C[Find the referenced order and vendor]
    B -->|Invalid| R[Human review]
    C -->|Missing or duplicate| R
    C --> D[Create a pair with each approved line]
    D --> E[Normalize text and compute features]
    E --> F[Rank scores and inspect the gap]
    F -->|Uncertain or no match| R
    F -->|Accepted link| G[Check units and repeated work lines]
    G -->|Incompatible or repeated| R
    G -->|Comparable| H[Recalculate with Decimal]
    H --> I[CSV, Streamlit or SQLite]
    I --> R
```

In training, labels teach the scorer. At prediction time, the scorer receives descriptions only. IDs restrict the candidate pool before scoring. Arithmetic starts only after a compatible link exists.

## 2 · Set up the project

Follow [START_HERE](../START_HERE.md). If rebuilding, create `requirements.txt` first and copy the provided dependency lines. Use the VS Code Explorer **New Folder** and **New File** buttons for the paths below. Save files with Ctrl+S as UTF-8. The source is supplied in full inside the archive. The first call to `run.py` creates the runtime directories.

```text
InvoiceIQ/
  START_HERE.md              run instructions and recovery steps
  README.md                  portfolio overview and results table
  requirements.txt           packages for normal work
  requirements-notebook.txt  adds the optional notebook tools
  .gitignore                 excludes local data, models and secrets
  .streamlit/config.toml     light theme, local bind and upload size
  run.py                     stage selector and workflow order
  app.py                     local interface
  src/
    __init__.py              marks src as a Python package
    paths.py                 absolute project-relative locations
    documents.py             columns, sample writing, file parsing, CSV download
    generate.py              synthetic records and reference links
    clean.py                 spelling, units, amount parsing, error flags
    prepare.py               order-level grouping, candidate join and labels
    eda.py                   training charts and summary tables
    matching.py              features, scorer, ranking, abstention
    experiment.py            training, saved model, evaluation and examples
    rules.py                 input blocks and financial calculations
    reports.py               batch tables and review queue
    storage.py               SQLite loading, update and queries
  tests/
    test_rules.py            examples, calculations, matching, files and SQL
    test_data.py             split and manual label checks
  sql/
    schema.sql               five tables and an index
    queries.sql              four read-only demonstrations
  notebooks/explore.ipynb    hands-on training data exercises
  docs/
    BUILD.md                 this implementation guide
    DATA.md                  columns, collection, labels and checks
    METHODS.md               mathematics, training and measurement
    REVIEW.md                business calculations, SQL, reports and tests
    INTERVIEW.md             questions, answers and spoken explanations
    PUBLISH.md               GitHub steps and role-specific résumé bullets
    SOURCES.md               documentation and job examples
  data/                      generated when you run the workflow
    raw/                     fictional source CSV files
    processed/               cleaned rows with text, uom and issue
    train/                   training pairs and optional manual.csv
    validation/              pairs for choosing thresholds
    test/                    final evaluation pairs
    templates/               blank labeling and document sheets
    answer_keys/             ground-truth links and split label keys
  samples/                   interchangeable documents and edge cases
  models/                    local vectorizer, classifier and policies
  database/                  replaceable demonstration database
  reports/                   CSV tables, metrics, thresholds and errors
  visualizations/            PNG charts
```

## 3 · Read or type one component at a time

The table maps source locations to the terminal stage. Run every stage from the project root using the full Python command in START_HERE. Because the dispatcher imports most modules only when needed, you can implement earlier steps before later ones.

| Order and source | What the key code means | Run and check | Interview prompt |
|---|---|---|---|
| 1 · `src/__init__.py`, `paths.py`, `run.py` | `Path(__file__).resolve()` finds an absolute file path. Two parents reach the project. `mkdir(parents=True, exist_ok=True)` reuses folders. `argparse` rejects misspellings. | `run.py --help` lists choices. Check where run.py lives if an import fails. | Why avoid hard-coded Windows paths? |
| 2 · `documents.py`, `generate.py` | Lists define column order. `random.Random(2027)` makes a local sequence. Each selected task keeps its exact approved ID before its wording changes. `DataFrame(rows, columns=...)` makes a table. | `generate`. Count headers with unique IDs and lines with row counts. Missing output often means a partial older copy. | How can generated labels be trustworthy yet limited? |
| 3 · `clean.py`, `prepare.py` | `map` transforms individual cells. `reset_index` gives positional row keys. `Decimal` reads text without a floating-point conversion. A merge on work and vendor expands possible pairs. The line key determines the target. | `prepare`. Check 720/180/180 rows. An unexpected count suggests duplicate IDs or a broken join. | What could go wrong with a global cross join? |
| 4 · `eda.py`, notebook | Filter to training orders, inspect missing and repeated rows, group by meaningful units and plot distributions. | `eda`. Open all three PNGs. If all values are strings at calculation time inspect `pd.to_numeric`. | Why should different units be separated? |
| 5 · `matching.py`, `experiment.py` | Fit vocabulary on training lines, convert text to seven numbers, train on 0/1 targets, score validation rows and choose cutoffs. `joblib.dump` stores the fitted objects together. | `train` and `explain`. A single-class error means labels need both classes. | Why keep the original vectorizer? |
| 6 · `rules.py`, `storage.py`, `sql/*`, `tests/*` | Functions separate prediction and arithmetic. A test double supplies a controlled decision. Parameters bind SQL values. A transaction groups writes. | `test`. Fix the first assertion before interpreting a later failure. You can run this before fitting any model. | How can you test a rule without a trained model? |
| 7 · `experiment.py` | `evaluate` loads frozen parameters and predicts test pairs once. The line check treats a referral conservatively. | `evaluate`. Compare both methods on the same rows. Never choose new settings on this result. | Can higher pair F1 make a worse line matcher? |
| 8 · `reports.py` and `storage.py` | Build CSV subsets by flag and store one row per billed item in a repeatable database snapshot. | `verify`, `sql` and `sample`. Check the gypsum arithmetic and null totals. | Why keep blank differences? |
| 9 · `app.py` | Streamlit reruns when a widget changes. The verify button calls the same `verify` function. Session state keeps the download visible. Changing an input clears stale results. | `app`. Preview both documents before verification. If a file fails, check columns and format. | Why share rules between the command line and UI? |

## 4 · Map the work to academic subjects

| Subject | Implementation exercise |
|---|---|
| Python and software engineering | Functions, modules, paths, exceptions, command-line arguments and pytest examples. |
| Data structures and algorithms | Dictionaries map aliases, sets measure overlap, grouping restricts candidates and sorting ranks them. For m invoice rows and k approved lines in one order, compare m × k pairs. Sorting costs roughly m × k log k. |
| Probability and statistics | Compare distributions, interpret class imbalance, study the sigmoid and test precision. |
| NLP and machine learning | Tokenization, TF-IDF, cosine, binary classification, weighted learning and abstention. |
| Data analytics | Joins, duplicate counts, group summaries, unit-aware plots, drill-down and exceptions. |
| DBMS | Primary keys, foreign keys, joins, aggregation, atomic writes and a parameterized update. |
| AI and responsible decisions | Use an interpretable proposal, evidence checks and a human decision. Deep learning, computer vision and generative AI are possible extensions for more complex inputs. |

## 5 · Why these tools

**Pandas** gives named columns and joins. **NumPy** handles numeric arrays and elementwise conditions. **Scikit-learn** supplies tested text and classification implementations. **Matplotlib** controls chart layout, while **Seaborn** summarizes tables visually. **SQLite** stores related records in one file. **Streamlit** turns Python widgets into a local review page. **Jupyter** lets you inspect intermediate values.

A few small libraries have specific jobs. **openpyxl** supplies the spreadsheet engine. **ReportLab** writes selectable text and **pypdf** reads it back. **joblib** stores compatible Python objects, so only load an artifact you generated. **pytest** checks expected behavior with tiny examples. **Decimal** and **sqlite3** are part of Python. No separately installed database service is necessary.
