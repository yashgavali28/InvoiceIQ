# Sources and design rationale

These links provide context for the teaching decisions. The sample invoices, rates, labels and thresholds were designed for this exercise. They are not taken from employers, clients or accounting records.

## Workflow and early-career skills

[Microsoft Learn on accounts payable matching](https://learn.microsoft.com/en-us/dynamics365/finance/accounts-payable/accounts-payable-invoice-matching) describes comparing invoice and order prices and the additional receipt evidence used in three-way matching. InvoiceIQ adapts an order comparison to construction, adds an explicit cumulative quantity limit and uses a human review queue. [Three-way matching policies](https://learn.microsoft.com/en-us/dynamics365/finance/accounts-payable/three-way-matching-policies) provide context for why checking actual completion would require another record.

A [Hyderabad Junior AI Engineer listing from Trackmind](https://jobs.lever.co/trackmind/ad66c0ec-1ae9-47cb-9d5d-83ae1cb6d200?lever-origin=applied&lever-source%5B%5D=JobTarget) describes Python, hands-on data handling, model evaluation, debugging and integration. A [Bangalore AI Engineer internship from Meraki Labs](https://jobs.ashbyhq.com/Meraki-Labs/93ff65d2-f0cd-4fd1-b76f-b2e350f2d6c8) emphasizes programming fundamentals and data preparation. These examples motivate showing preprocessing, an actual evaluation, code structure and a working demo. They do not establish universal hiring rules or guarantee eligibility. Listings can close or change.

## Setup and files

- [Python on Windows](https://docs.python.org/3/using/windows.html) covers the manager and version selection. [venv](https://docs.python.org/3/library/venv.html) explains isolation and direct interpreter paths.
- [VS Code Python tutorial](https://code.visualstudio.com/docs/python/python-tutorial) covers interpreter selection and terminals. [Jupyter](https://jupyter.org/install) covers optional notebooks.
- [Streamlit launch instructions](https://docs.streamlit.io/develop/concepts/architecture/run-your-app) cover the module command. [pypdf text extraction](https://pypdf.readthedocs.io/en/stable/user/extract-text.html) explains layout and OCR limits.
- [GitHub's import guide](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github) covers an existing local project and remote repository.

## Machine learning

- [Scikit-learn feature extraction](https://scikit-learn.org/stable/modules/feature_extraction.html) explains counts, TF-IDF, smoothing and sparse representations.
- [LogisticRegression](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) documents the classifier, probability estimates and class weights.
- [Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html) explains the separation of fitting and transformation to avoid leakage.
- [Classification metrics](https://scikit-learn.org/stable/modules/model_evaluation.html) provides definitions for accuracy, precision, recall, F1 and confusion matrices. The exact link and referral metrics are defined specifically for this project in METHODS.md.
