"""Structural checks use a tiny temporary training corpus, never the final test labels."""
import pandas as pd
import pytest
from src import prepare as prep
from src.documents import WO, INV


def test_split_and_labels(tmp_path, monkeypatch):
    for name in ["RAW", "CLEAN", "KEYS", "TEMPLATES", "DATA"]:
        path = tmp_path / name
        path.mkdir()
        monkeypatch.setattr(prep, name, path)
    monkeypatch.setattr(prep, "make_dirs", lambda: None)
    work, bills, keys = [], [], []
    for k, split in enumerate(prep.SPLITS):
        (prep.DATA / split).mkdir()
        wid = f"W{k}"
        work += [[wid, "V", wid+"A", "Glass door", "nos", 5, 0, 100],
                 [wid, "V", wid+"B", "Glass partition", "sqft", 50, 0, 80]]
        bills.append([wid+"S", "V", f"N{k}", wid, wid+"I", "Door glass", "nos", 1, 100, 100])
        keys.append([wid, wid+"I", wid+"A", split])
    pd.DataFrame(work, columns=WO).to_csv(prep.RAW / "work_orders.csv", index=False)
    pd.DataFrame(bills, columns=INV).to_csv(prep.RAW / "invoices.csv", index=False)
    key = pd.DataFrame(keys, columns=["work_id", "item_id", "true_line_id", "split"])
    key.to_csv(prep.KEYS / "lines.csv", index=False)
    prep.prepare()
    train = prep.load_pairs("train")
    assert len(train) == 2 and train.label.sum() == 1
    assert not set(train.work_id).intersection(prep.load_pairs("validation").work_id)
    assert "true_line_id" not in train
    train.assign(label="").to_csv(prep.DATA / "train/manual.csv", index=False)
    with pytest.raises(ValueError):
        prep.load_pairs("train", manual=True)
    train.to_csv(prep.DATA / "train/manual.csv", index=False)
    assert prep.load_pairs("train", manual=True).label.tolist() == train.label.tolist()
