"""Local inventory scoring with per-item checkpoints and periodic snapshots."""
from contextlib import contextmanager
from datetime import datetime, timedelta
import hashlib
import json
import sys
from time import perf_counter

from .workflow import ROOT, EXPERIMENTS, run, save


@contextmanager
def keep_awake():
    if sys.platform != "win32":
        yield
        return
    import ctypes
    request = ctypes.windll.kernel32.SetThreadExecutionState
    if not request(0x80000001):
        raise RuntimeError("Could not prevent idle sleep. Check Windows power settings.")
    try:
        yield
    finally:
        request(0x80000000)


def score_inventory(items, progress=print, *, experiment="D"):
    if experiment not in ("D", "E"):
        raise ValueError("Choose overnight experiment D or E")
    prompt = "category_fit_direct.txt" if experiment == "E" else "category_fit_decomposed.txt"
    if not items or len({p["id"] for p in items}) != len(items):
        raise ValueError("Expected products with unique IDs")
    inputs = [items, EXPERIMENTS[experiment], *( (ROOT / "prompts" / name).read_text(encoding="utf-8-sig")
              for name in ("tags_and_def.json", prompt) )]
    token = hashlib.sha256(json.dumps(inputs).encode()).hexdigest()[:12]
    folder = ROOT / "output" / f"overnight_{experiment}_{token}"
    folder.mkdir(parents=True, exist_ok=True)
    rows, failures = [], []
    total = len(items)
    started = perf_counter()
    fresh = 0

    def report(message):
        nonlocal fresh
        fresh += 1
        done = len(rows) + int(message.split()[1].split("/")[0])
        remaining = (total - done) * (perf_counter() - started) / fresh
        eta = datetime.now() + timedelta(seconds=remaining)
        progress(f"{done}/{total} saved | Estimated finish {eta:%a %I:%M %p} | {message}")

    with keep_awake():
        for start in range(0, total, 25):
            batch = items[start:start+25]
            try:
                scored = run(experiment, batch, f"{folder.name}/batch_{start:05}", progress=report)
            except (ValueError, KeyError, TypeError) as exc:
                # Retry this batch on resume. Its completed prefix stays on disk.
                failures.append(dict(start=start, ids=[p["id"] for p in batch], error=str(exc)))
                save(folder / "retry.json", failures)
                if len(failures) >= 3:
                    raise RuntimeError("Three batches failed. Check retry.json before resuming.") from exc
            else:
                rows.extend(scored)
            if (start + len(batch)) % 100 == 0 or start + len(batch) == total:
                save(folder / "snapshot.json", dict(total=total, completed=len(rows),
                     retry_batches=failures, products=rows))
        save(folder / "retry.json", failures)
        if failures:
            raise RuntimeError(f"Rerun to finish {len(failures)} incomplete batches in {folder}")
        if [r["id"] for r in rows] != [p["id"] for p in items]:
            raise ValueError("Inventory IDs do not match the results")
        save(folder / "complete.json", dict(experiment=experiment, products=rows))
    return folder / "complete.json"
