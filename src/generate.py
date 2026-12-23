"""Deterministic, fictional examples. No external data or downloads."""
import random
import pandas as pd

from .documents import WO, INV, write_sample
from .paths import RAW, KEYS, SAMPLES, TEMPLATES, make_dirs

# (approved name, base INR per unit, unit, three alternate invoice descriptions)
CATALOG = [
    ("Gypsum plaster on walls", 24, "sqft", ("Wall gypsum plaster", "Gypsum wall plastering", "Gypsum finish to vertical walls")),
    ("Gypsum plaster on ceiling", 30, "sqft", ("Ceiling gypsum plaster", "Gypsm ceiling plastering", "Gypsum finish to ceiling")),
    ("Interior wall painting", 20, "sqft", ("Internal walls paint", "Int. wall painting", "Paint inside wall")),
    ("Exterior wall painting", 28, "sqft", ("External walls paint", "Ext. wall painting", "Outside wall paint")),
    ("Wall putty application", 14, "sqft", ("Apply wall putty", "Putty on walls", "Wall putty coat")),
    ("Wall primer application", 9, "sqft", ("Primer coat walls", "Priming the wall", "Wall primar coat")),
    ("Glass partition installation", 365, "sqft", ("Install glass partition", "Glass divider fitting", "Partition in glass")),
    ("Plywood partition installation", 250, "sqft", ("Ply partition fitting", "Install plywood divider", "Partition in plywood")),
    ("Aluminium sliding windows", 510, "sqft", ("Al sliding window", "Aluminum window sliding", "Sliding window aluminium")),
    ("Glass door installation", 7400, "nos", ("Install glass doors", "Glass door fitting", "Fitting of glass door")),
    ("Mirror installation", 195, "sqft", ("Fit mirrors", "Mirror fixing", "Install mirror")),
    ("Skilled labour charges", 850, "day", ("Skilled labor charge", "Labour skilled daily", "Skilled worker charges")),
]
ALIASES = {"sqft": ["Sq. Ft.", "ft2", "sft", "sq ft"], "nos": ["Nos.", "pcs"], "day": ["days", "day"]}


def generate():
    make_dirs()
    files = [RAW / "work_orders.csv", RAW / "invoices.csv", KEYS / "lines.csv"]
    if any(path.exists() for path in files):
        if not all(path.exists() for path in files):
            raise ValueError("Incomplete generator output. Restore the missing file or use a fresh copy.")
        print("Keeping existing raw data and line keys. Use a fresh folder to regenerate.")
        return
    rng = random.Random(2027)
    orders, invoices, truth = [], [], []
    for n in range(1, 37):
        wid, vendor, invoice = f"WO{n:03}", f"V{(n-1)%9+1:02}", f"SUB{n:03}"
        split = "train" if n <= 24 else "validation" if n <= 30 else "test"
        # Including related tasks on the same order creates challenging negatives.
        pair = [0, 1] if n == 1 else rng.choice([[0, 1], [2, 3], [4, 5], [6, 7]])
        tasks = pair + rng.sample(sorted(set(range(len(CATALOG))) - set(pair)), 4)
        approved = []
        for j, task in enumerate(tasks, start=1):
            title, base, unit, _ = CATALOG[task]
            rate = base + rng.choice([-1, 0, 1, 2])
            limit = rng.randrange(12, 61) * 20 if unit == "sqft" else rng.randrange(4, 18)*2
            prior = limit // 4 if n % 3 == 0 else 0
            if n == 1 and j == 1:
                limit, rate = 1000, 24
            line = f"{wid}-L{j}"
            orders.append([wid, vendor, line, title, unit, limit, prior, rate])
            approved.append((task, line, unit, limit - prior, rate))
        chosen = [0, 1, 2, 3, 4] if n == 1 else rng.sample(range(6), 5)
        for k, pos in enumerate(chosen, start=1):
            task, line, unit, left, price = approved[pos]
            item = f"{invoice}-I{k}"
            wording = CATALOG[task][3][rng.randrange(3)]
            # Less regular wordings test information loss and previously unseen vocabulary.
            if k == 3 and n % 4 == 0:
                wording = CATALOG[task][0].replace("installation", "work").replace("wall", "surface") + " zone B"
            if k == 2 and n % 5 == 0:
                wording = wording.replace("plaster", "coat").replace("partition", "screen").replace("paint", "finish")
            qty, rate = max(1, left // 2), price
            scenario = (n + k) % 8
            billed_unit = rng.choice(ALIASES[unit])
            if k == 5 and n % 2 == 0:
                wording, line, qty, rate, billed_unit = "Roof waterproof membrane", "", 140, 65, "sqft"
                scenario = 7
            if scenario == 0:
                rate += 4
            elif scenario == 1:
                rate -= 2
            elif scenario == 2:
                qty = left + 3
            elif scenario == 3:
                billed_unit = "sqm" if unit == "sqft" else "sqft"
            if n == 1 and k == 1:
                wording, qty, rate, billed_unit = "Wall gypsum plaster", 1000, 28, "sq. ft."
            amount = qty * rate + (50 if scenario == 4 else 0)
            invoices.append([invoice, vendor, f"FY27-{n:03}", wid, item, wording,
                             billed_unit, qty, rate, amount])
            truth.append([wid, item, line, split])
    w = pd.DataFrame(orders, columns=WO)
    i = pd.DataFrame(invoices, columns=INV)
    keys = pd.DataFrame(truth, columns=["work_id", "item_id", "true_line_id", "split"])
    for frame, path in zip([w, i, keys], files):
        frame.to_csv(path, index=False)
    for name, frame in [("work_order", w), ("invoice", i)]:
        frame.iloc[:0].to_csv(TEMPLATES / f"{name}.csv", index=False)
    write_sample(w.iloc[:6], SAMPLES / "work_order")
    write_sample(i.iloc[:1], SAMPLES / "invoice")
    i.iloc[:5].to_csv(SAMPLES / "invoice_mixed.csv", index=False)
    i.iloc[:1].assign(work_id="").to_csv(SAMPLES / "invoice_missing_ref.csv", index=False)
    copy = i.iloc[:1].assign(invoice_id="RESUB", item_id="RESUB-I1")
    pd.concat([i.iloc[:1], copy]).to_csv(SAMPLES / "invoice_duplicate.csv", index=False)
    print(f"Created {w.work_id.nunique()} work orders / {len(w)} approved lines, "
          f"{i.invoice_id.nunique()} invoices / {len(i)} billed lines. Synthetic data only.")
