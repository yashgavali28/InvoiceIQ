# Publish work you can demonstrate

## Prepare a clean repository

1. Install [Git for Windows](https://git-scm.com/download/win) and reopen VS Code. Run `git --version`. Set a Git author name and a verified email or GitHub-provided private commit address if Git asks. Use a repository-local setting if this is a shared PC.
2. Run the project personally. Save your own observations. Update README results using actual numbers from your reports. Keep the distinction between synthetic and real data. Credit the reference and describe your changes.
3. Create a folder `docs/images`. Capture a screenshot of the fictional worked example, hiding account names, local paths and notifications. Save it as `docs/images/review.png`. Add `![Synthetic invoice review](docs/images/review.png)` in README.md. For a short video, record the fictional input, match, calculation, review and limitation, then link to a permitted hosted copy with `[Watch the demo](YOUR_VIDEO_URL)` after replacing the URL.
4. Review the provided `.gitignore` before staging. It excludes generated data, samples, results, private files, the environment and models. Keep the generator and clean notebook. Clear notebook outputs before sharing. Check PDFs, spreadsheets, screenshots and every added file manually. Ignoring a file does not erase it from prior commits.
5. In GitHub select **New repository**, enter `InvoiceIQ`, start private if you want to review it, and create an empty repository without another README, license or gitignore. Choose a license deliberately if publishing code.

In the project terminal run these lines, inspecting the staged file list before committing.

```powershell
git init -b main
git status --short
git add .gitignore .streamlit/config.toml README.md START_HERE.md requirements.txt requirements-notebook.txt run.py app.py src tests sql docs notebooks
git diff --cached --stat
git diff --cached
```

Press **q** to leave the diff viewer if it opens. Remove anything sensitive from staging and inspect again before proceeding. If the initial commit has not been made, `git rm --cached -- path/to/file` removes a specific path from the index while retaining the working copy. Replace the example path with the one you reviewed. For a file already in history, stop and follow the appropriate remediation process before publishing.

Replace YOUR_USERNAME below with your actual GitHub username. Sign in through Git's supported authentication prompt. Never type a token into a file or remote URL.

```powershell
git commit -m "Build local construction invoice verification demo"
git remote add origin https://github.com/YOUR_USERNAME/InvoiceIQ.git
git remote -v
git push -u origin main
```

Open the repository page and check its file list, rendered README, links and diagrams. On subsequent changes review the diff, stage specific files, commit and use `git push`. If origin already exists, inspect `git remote -v` before changing anything. Avoid force pushing to resolve unrelated histories. [GitHub's local project guide](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github)

## Résumé language after implementation

**Project title**  
InvoiceIQ | Construction invoice verification with NLP, Logistic Regression and SQL

Use the appropriate three bullets only after completing those activities. Replace brackets with measured values and write percentages consistently. Report the task, method, dataset and denominator. Convert a fraction to percent by multiplying by 100. Omit any line you cannot demonstrate. Do not claim prevented loss, customers, deployment or adoption from a classroom run.

### AI/ML engineer

- Implemented a Python NLP matcher using TF-IDF, cosine similarity and seven description features to rank construction work-order candidates across 1,080 synthetic pairs.
- Compared class-weighted Logistic Regression against a cosine baseline using whole-order splits, measuring [F1] pair F1 and [X%] exact line accuracy on [N] held-out lines.
- Integrated validation-tuned match thresholds and deterministic billing rules into Streamlit, with [N] passing pytest cases covering ambiguity, duplicates and amount checks.

### Data science

- Built a reproducible fictional dataset of 36 work orders and 36 invoices, documenting label creation, class imbalance and risks from repeated templates.
- Analyzed quantity, rate and invoice distributions using Pandas, NumPy, Seaborn and Matplotlib, and investigated [N] reviewed data-quality examples.
- Evaluated baseline and classification methods on held-out orders, comparing [X%] versus [Y%] line accuracy and examining [N] incorrect accepted links.

### Data analyst

- Structured 216 approved lines and 180 billed lines from simulated construction records into linked SQLite tables for invoice review.
- Used SQL joins, GROUP BY and conditional aggregation to summarize rate, quantity and calculation flags, separating incomparable rows from signed INR totals.
- Developed a Streamlit review and CSV reporting workflow, identifying [N] flagged rows among [N] synthetic billed lines under documented assumptions.

For technical interviews keep one command, one example invoice, one SQL query, one failure case and one limitation ready. Record the project revision and actual Python package versions alongside your results. To list the environment locally run `.\.venv\Scripts\python.exe -m pip freeze`.
