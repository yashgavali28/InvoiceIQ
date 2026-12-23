# InvoiceIQ · Start here

**Your first goal** is to see a wall-plaster invoice flagged for a potential ₹4,000 difference. You will create the dataset and train the model locally. This package contains reference source, tests and instructions. It contains no trained model, saved results or real invoices.

Use **Windows 10/11, 64-bit Python 3.13 and PowerShell**. An internet connection is needed to install software and packages. The example runs locally after setup. No API key, cloud account, database server, Excel license or GPU is required.

## 1 · Extract and open the right folder

1. Save the ZIP. Right-click it in File Explorer and choose **Extract All**. For example, extract it into a short path such as `C:\Projects` if that folder is writable. You can also use Documents. Do not run files inside the compressed-folder view.
2. Find the **InvoiceIQ** folder that directly contains `START_HERE.md`, `run.py`, `app.py` and `requirements.txt`. If Windows created two nested folders, use the inner one.
3. To learn by rebuilding, keep this folder as a reference. Create a new folder with **File Explorer → New → Folder**, open the reference beside it, and follow the [build order](docs/BUILD.md). For a first run you can use the extracted reference directly.
4. The sample data is fictional. Keep private files outside this folder. The demo regenerates derived files.

## 2 · Install the software once

- Install the **Python install manager** from [Python for Windows](https://www.python.org/downloads/windows/). Open a new PowerShell window. With the new manager, the first command below installs the standard Python 3.13 runtime. If `py -3.13 --version` already prints `Python 3.13.x`, skip the installation command.
- Install [VS Code for Windows](https://code.visualstudio.com/download). Open Extensions with **Ctrl+Shift+X**. Install **Python** by Microsoft (`ms-python.python`). **Jupyter** by Microsoft (`ms-toolsai.jupyter`) is optional for notebooks. Pylance provides code hints. Running in PowerShell alone requires no editor extension.

```powershell
py install 3.13
py -3.13 --version
```

If a previous Python launcher tries to open a file called `install`, use `pymanager install 3.13` after installing the manager. Close and reopen the terminal. See [Python on Windows](https://docs.python.org/3/using/windows.html).

## 3 · Open PowerShell in the project

In VS Code select **File → Open Folder → InvoiceIQ**. Open `START_HERE.md` and press **Ctrl+Shift+V** for a formatted preview. Choose **Terminal → New Terminal**. Select **PowerShell** from the terminal menu if needed.

Run commands **one line at a time**. Wait for the prompt to come back. Stop on the first error. The prompt often begins with `PS`. If you see `>>>`, enter `exit()` first.

```powershell
Get-Location
Get-Item .\run.py, .\app.py, .\requirements.txt
```

You should see three files. If any are missing, reopen the folder containing them. With File Explorer you can also open the folder, click its address bar, type `powershell` and press Enter.

## 4 · Create an isolated Python environment

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import pandas,numpy,sklearn,streamlit,sqlite3,matplotlib,seaborn,openpyxl,pypdf,reportlab,pytest; print('Imports OK')"
```

- `-m venv .venv` creates a private Python environment in the current folder. It can finish with no message.
- The second command upgrades the package installer inside it. `-r` reads the package list. This download can take several minutes. Use the Python path shown on every line to keep installations and execution together.
- Look for `No broken requirements found.` and `Imports OK`. In VS Code press **Ctrl+Shift+P → Python: Select Interpreter** and choose `.venv\Scripts\python.exe`. If missing, choose **Enter interpreter path** and browse to it.
- Activation is optional. In PowerShell `.\.venv\Scripts\Activate.ps1` makes `python` point to this environment. If scripts are blocked, simply use the full relative commands in this guide. No security setting needs to change. See [Python virtual environments](https://docs.python.org/3/library/venv.html).

## 5 · Choose one execution path

### A. Quick first run

After setup, this one command generates the synthetic data, prepares it, makes training charts, runs unit tests, trains, evaluates, writes reports and SQLite, checks the worked example and opens Streamlit.

```powershell
.\.venv\Scripts\python.exe run.py demo
```

Keep that terminal open. Go to step 6. For the same workflow without the web app, replace `demo` with `all`. Both commands use the generated reference labels. Use B for manual training or experimentation. A demo run exposes test results, so use a new holdout if you later develop against those results.

### B. Learn each stage separately

Use these commands **instead of A**. Run the next line only after the previous stage succeeds.

```powershell
.\.venv\Scripts\python.exe run.py generate
.\.venv\Scripts\python.exe run.py prepare
.\.venv\Scripts\python.exe run.py eda
.\.venv\Scripts\python.exe run.py test
.\.venv\Scripts\python.exe run.py train
.\.venv\Scripts\python.exe run.py explain
.\.venv\Scripts\python.exe run.py evaluate
.\.venv\Scripts\python.exe run.py verify
.\.venv\Scripts\python.exe run.py sql
.\.venv\Scripts\python.exe run.py sample
.\.venv\Scripts\python.exe run.py app
```

| Stage | Check before continuing |
|---|---|
| generate | 36 work orders with 216 approved rows and 36 invoices with 180 billed rows. Open `samples\invoice.csv`. |
| prepare | 720 training, 180 validation and 180 testing pairs. Check `data\templates\train_blank.csv`. Leave test labels closed. |
| eda | Open `visualizations\activities.png`, `billing.png` and `signals.png`. These are training charts. |
| test | pytest prints a pass or failure summary. It uses small fixtures and no fitted model. This is separate from measuring model quality. |
| train | `models\matcher.joblib`, `reports\coefficients.csv` and `reports\thresholds.json` appear. Saving is automatic. |
| explain | Compare four wall phrases with ceiling and roofing examples. Check the location conflict and similarities. |
| evaluate | When your choices are frozen, open `reports\model_metrics.csv`. There is one row per method. Use only your measured values. |
| verify | Open `reports\verification.csv` and `database\invoiceiq.sqlite`. This reports on the whole fictional batch, including training rows. |
| sql | Read previews of four queries. A duplicate search may correctly return zero rows. |
| sample | Expect the first gypsum item, `RATE_HIGH`, `4.00` per sq ft and `4000.00` total if the example matched. |
| app | The terminal stays busy. Use the local URL it prints. |

**Manual-label option.** After `prepare`, copy `data\templates\train_blank.csv` to `data\train\manual.csv`. Fill every label using [the labeling guide](docs/DATA.md). Substitute `.\.venv\Scripts\python.exe run.py train --manual` for `train`. The other stages stay the same. The reference demo commands will retrain with synthetic labels, so restart a manual run with `app` only.

## 6 · Check a bill in the browser

1. Open the URL shown in your terminal, usually [http://127.0.0.1:8501](http://127.0.0.1:8501). If the browser opens automatically, use that tab.
2. Leave **Worked example** selected. Click **Verify invoice**. Expand the source rows and calculation details.
3. Compare the first order line with the invoice. Wall gypsum plaster should point to **Gypsum plaster on walls**. ₹28 − ₹24 = ₹4 per sq ft. For 1,000 sq ft, ₹28,000 − ₹24,000 = **₹4,000**. This is an expected check derived from the example, not measured model performance.
4. Click **Download CSV report**. Your browser saves `invoiceiq_review.csv`. This export is separate from the batch reports.
5. Select **Upload files**. In **Work order** choose `samples\work_order.csv`. In **Invoice** choose `samples\invoice_mixed.csv`. Click **Verify invoice** again. Try `invoice_missing_ref.csv` and `invoice_duplicate.csv` separately. Expect referral for review and blank financial differences for blocked lines.
6. To try a new invoice, copy the two templates in `data\templates` named `work_order.csv` and `invoice.csv` into a private folder. Add rows, keep the headers, use matching `work_id` and `vendor_id`, and assign distinct line IDs. Choose those two files and verify the input preview. XLSX uses the first sheet. Only generated single-page text PDFs in the provided format are supported.

**No payment is approved.** A blank difference means the program could not compare safely. A zero on a comparable line means the amounts balanced under these limited rules. A human must check both.

## 7 · Stop, restart and repeat

Click in the terminal running Streamlit, press **Ctrl+C**, then close the browser tab. If you activated the environment you may type `deactivate`. To reopen tomorrow, open the same folder and a new PowerShell terminal. Run only the following command.

```powershell
.\.venv\Scripts\python.exe run.py app
```

If the port is already in use, stop the earlier server or run `.\.venv\Scripts\python.exe -m streamlit run app.py --server.address=127.0.0.1 --server.port=8502`. Use the printed URL. [Streamlit launch guide](https://docs.streamlit.io/develop/concepts/architecture/run-your-app)

To repeat the batch reports, run `verify` again. This refreshes the synthetic SQLite snapshot and batch files. Notes survive for unchanged item IDs. Keep a copy before replacing data. `generate` skips complete existing raw files. To regenerate from scratch, extract a fresh copy to another folder and repeat setup. A virtual environment should be recreated if moved.

## 8 · Optional notebook

After `prepare` and `eda`, open a second terminal in the project root.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-notebook.txt
.\.venv\Scripts\python.exe -m notebook
```

Open `notebooks/explore.ipynb`, choose the project kernel and press **Shift+Enter** per cell. Check that the printed Python path includes `.venv`. Stop the notebook server using **Ctrl+C** in its terminal and confirm if asked. Alternatively open the notebook in VS Code and select the same interpreter. [Jupyter installation](https://jupyter.org/install)

## When something goes wrong

| Symptom | First action |
|---|---|
| `py` is unrecognized | Install the manager, reopen VS Code and try `pymanager list`. If `python --version` already shows 3.13, `python -m venv .venv` also works. |
| `run.py`, `requirements.txt` or `.venv` missing | Repeat step 3. Then create the environment if needed. Check for accidentally nested folders. |
| `No module named ...` | Repeat step 4 in this folder. Select the same interpreter in the editor. The import name `sklearn` is installed by the package `scikit-learn`. |
| Install wants a compiler or has no matching wheel | Check `py -3.13 --version`, 64-bit Windows, the selected interpreter and upgraded pip. Use the standard x64 build. Check internet access if downloads fail. |
| `PermissionError` | Close CSV/XLSX files in Excel and retry from a writable folder. |
| `FileNotFoundError` or model missing | Look at the stage table. Finish the stage that creates the missing file. Never download someone else's joblib file to fix this. |
| Pytest failure | Read the first failed test and its assertion. Run `.\.venv\Scripts\python.exe -m pytest -x -vv`. Compare the first actual and expected values. |
| Blank amount or unexpected result | Check status, vendor, reference, normalized units, quantity balance and score margin. Do not replace blanks with zeros. |
| Browser is empty | Check the running terminal for errors and the actual port. Launch using `run.py app`. Restart after changing the model. |
| PDF/column error | Use the matching templates, a UTF-8 comma-separated file, or the first sheet of an XLSX. Transcribe scanned or unfamiliar PDFs yourself. |

For a deeper explanation open [BUILD](docs/BUILD.md), [DATA](docs/DATA.md), [METHODS](docs/METHODS.md), [REVIEW](docs/REVIEW.md), [INTERVIEW](docs/INTERVIEW.md) and [PUBLISH](docs/PUBLISH.md).
