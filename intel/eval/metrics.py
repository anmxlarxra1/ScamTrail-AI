"""Shared metrics for systems A/B/C. Standard library only."""
from __future__ import annotations

import random


def binary(y_true: list[bool], y_pred: list[bool]) -> dict:
    tp = sum(t and p for t, p in zip(y_true, y_pred))
    fp = sum((not t) and p for t, p in zip(y_true, y_pred))
    fn = sum(t and (not p) for t, p in zip(y_true, y_pred))
    tn = sum((not t) and (not p) for t, p in zip(y_true, y_pred))
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    return {"n": len(y_true), "pos": tp + fn, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
            "fpr": round(fpr, 4), "fnr": round(1 - rec, 4) if tp + fn else 0.0}


def bootstrap_ci(y_true: list[bool], y_pred: list[bool], metric: str = "f1", n: int = 1000, seed: int = 7) -> list[float]:
    rng = random.Random(seed)
    idx = list(range(len(y_true)))
    vals = []
    for _ in range(n):
        s = [rng.choice(idx) for _ in idx]
        vals.append(binary([y_true[i] for i in s], [y_pred[i] for i in s])[metric])
    vals.sort()
    return [round(vals[int(0.025 * n)], 4), round(vals[int(0.975 * n) - 1], 4)]


def early_warning(records: list[dict]) -> dict:
    """records: {gold_payment_turn:int, prefix_flags: {k: bool}} for scam chats with payment_turn > 1.
    warned_before_payment = flagged on the prefix that ends just before the payment request.
    lead = payment_turn - (smallest flagged prefix length) in messages."""
    rs = [r for r in records if r["payment_turn"] and r["payment_turn"] > 1]
    if not rs:
        return {"n": 0}
    warned, leads = 0, []
    for r in rs:
        k = r["payment_turn"]
        flags = r["prefix_flags"]
        if flags.get(k - 1):
            warned += 1
        flagged = [j for j, f in flags.items() if f and j < k]
        leads.append(k - min(flagged) if flagged else 0)
    return {"n": len(rs), "warned_before_payment": warned, "rate": round(warned / len(rs), 4),
            "mean_lead_messages": round(sum(leads) / len(leads), 2)}


def prefix_fpr(records: list[dict]) -> dict:
    """Legit chats: fraction of prefixes flagged positive."""
    tot = flagged = 0
    for r in records:
        for f in r["prefix_flags"].values():
            tot += 1
            flagged += bool(f)
    return {"prefixes": tot, "flagged": flagged, "rate": round(flagged / tot, 4) if tot else None}
