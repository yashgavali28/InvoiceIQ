"""Run from the folder containing this file. Read START_HERE.md first."""
import argparse
import subprocess
import sys
from src.paths import ROOT, RAW, SAMPLES, make_dirs


def verify_batch():
    from src.documents import read_document, WO, INV
    from src.experiment import load_model
    from src.rules import verify
    from src.storage import save_batch
    from src.reports import reports
    w = read_document(RAW / "work_orders.csv", WO)
    i = read_document(RAW / "invoices.csv", INV)
    out = verify(w, i, load_model())
    reports(out)
    save_batch(w, i, out)


def sample():
    from src.documents import read_document, WO, INV
    from src.experiment import load_model
    from src.rules import verify
    w = read_document(SAMPLES / "work_order.csv", WO)
    i = read_document(SAMPLES / "invoice.csv", INV)
    out = verify(w, i, load_model())
    print(out[["item_id", "matched_description", "rate_delta", "potential_delta", "status"]]
          .to_string(index=False))
    if out.iloc[0].status != "RATE_HIGH" or out.iloc[0].potential_delta != 4000:
        raise ValueError("The worked example differs. Inspect the model, thresholds and sample files.")


def launch():
    subprocess.run([sys.executable, "-m", "streamlit", "run", "app.py",
                    "--server.address=127.0.0.1", "--browser.gatherUsageStats=false"],
                   cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description="InvoiceIQ | local learning workflow")
    parser.add_argument("stage", choices=["generate", "prepare", "eda", "train", "evaluate", "verify",
                                          "sample", "explain", "sql", "note", "test", "app", "all", "demo"])
    parser.add_argument("--manual", action="store_true", help="train only, use data/train/manual.csv")
    parser.add_argument("--item", help="item_id for note")
    parser.add_argument("--text", help="review note")
    args = parser.parse_args()
    if args.manual and args.stage != "train":
        parser.error("Use --manual with train only.")
    if args.stage == "note" and not (args.item and args.text):
        parser.error("note requires --item and --text")
    stages = ["generate", "prepare", "eda", "test", "train", "evaluate", "verify", "sample"]
    if args.stage == "demo":
        stages.append("app")
    elif args.stage != "all":
        stages = [args.stage]
    make_dirs()
    for step in stages:
        print(f"\n--- {step} ---", flush=True)
        if step == "generate":
            from src.generate import generate
            generate()
        elif step == "prepare":
            from src.prepare import prepare
            prepare()
        elif step == "eda":
            from src.eda import eda
            eda()
        elif step == "test":
            subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, check=True)
        elif step == "train":
            from src.experiment import train
            train(manual=args.manual)
        elif step == "evaluate":
            from src.experiment import evaluate
            evaluate()
        elif step == "explain":
            from src.experiment import explain
            explain()
        elif step == "verify":
            verify_batch()
        elif step == "sample":
            sample()
        elif step in {"sql", "note"}:
            from src.storage import query
            query((args.item, args.text) if step == "note" else None)
        elif step == "app":
            launch()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
    except (FileNotFoundError, ValueError, ModuleNotFoundError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Stopped: {exc}\nCheck START_HERE.md for the setup and stage order.")
