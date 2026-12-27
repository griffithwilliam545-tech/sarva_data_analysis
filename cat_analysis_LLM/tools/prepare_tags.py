"""Build tagged inventory locally without contacting Firestore."""
import json
from pathlib import Path
from .firebase_tags import read_json, validate


def available_scores(folder):
    """Prefer final results, otherwise include even partially filled checkpoints."""
    final = folder / "complete.json"
    if final.exists():
        return final, read_json(final)
    batches = sorted(folder.glob("batch_*.json"))
    if not batches:
        snapshot = folder / "snapshot.json"
        if not snapshot.exists():
            raise ValueError(f"No saved scores in {folder}")
        return snapshot, read_json(snapshot)
    products = []
    config = None
    for path in batches:
        batch = read_json(path)
        if config is not None and batch["config"] != config:
            raise ValueError(f"Mixed scoring settings in {folder}")
        config = batch["config"]
        products.extend(batch["results"])
    snapshot = folder / "snapshot.json"
    total = read_json(snapshot)["total"] if snapshot.exists() else len(products)
    return folder / "batch_*.json", dict(products=products, total=total)


def tagged_inventory(folder, thresholds, *, include_scores=False):
    """Return the same proposed tags for preview and export without writing files."""
    folder = Path(folder)
    validate(thresholds)
    if any(type(v) is not int or not 0 <= v <= 10 for v in thresholds.values()):
        raise ValueError("Thresholds must be integers from 0 through 10")
    path, data = available_scores(folder)
    if path.name == "snapshot.json" and data["completed"] != len(data["products"]):
        raise ValueError("Snapshot count mismatch")
    products, seen = [], set()
    for p in data["products"]:
        ident = p["id"]
        if not isinstance(ident, str) or not ident or "/" in ident or ident in seen:
            raise ValueError(f"Invalid or duplicate document ID {ident!r}")
        seen.add(ident)
        scores = p.get("scores")
        if not isinstance(scores, dict) or any(
                type(scores.get(c)) is not int or not 0 <= scores[c] <= 10 for c in thresholds):
            continue
        products.append(dict(id=ident, name=p["name"], description=p.get("description") or "",
                             tags=[c for c, limit in thresholds.items() if scores[c] >= limit]))
        if include_scores:
            products[-1]["scores"] = scores
    if not products:
        raise ValueError("No valid scored products. No export written.")
    export = dict(source=f"{folder.name}/{path.name}", categories=list(thresholds),
                  thresholds=thresholds, products=products)
    return export, len(seen) - len(products)


def prepare(folder, thresholds, destination):
    destination = Path(destination)
    export, skipped = tagged_inventory(folder, thresholds)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = destination.with_suffix(".tmp")
    temp.write_text(json.dumps(export, indent=2, ensure_ascii=False), encoding="utf8")
    temp.replace(destination)
    print(f"Saved {len(export['products'])} products to {destination}. Skipped {skipped} invalid scores.")
