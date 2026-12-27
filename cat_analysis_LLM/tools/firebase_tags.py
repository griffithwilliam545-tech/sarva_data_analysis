"""Selective inventory changes. Importing this module performs no network I/O."""
import hashlib
import json
import os
import uuid
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "uploads"
PROJECT = "desi-bazaar-a1dd8"
FIELDS = ["name", "description", "tags", "updated_at", "updated_at_ts", "updated_at_date"]
STATES = ("ready", "finished", "conflicts")


def connect(credentials_file=None):
    from google.auth.exceptions import DefaultCredentialsError
    from google.cloud import firestore

    if credentials_file is not None:
        path = Path(credentials_file).expanduser()
        if not path.is_file():
            raise FileNotFoundError("Check CREDENTIALS_FILE. Select an existing service-account JSON file.")
        try:
            return firestore.Client.from_service_account_json(str(path), project=PROJECT)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise ValueError("CREDENTIALS_FILE must be a valid service-account JSON key.") from None
    try:
        return firestore.Client(project=PROJECT)
    except DefaultCredentialsError:
        raise RuntimeError("Set CREDENTIALS_FILE to a service-account JSON path in the setup cell "
                           "and rerun it, or configure Application Default Credentials.") from None


def key(tag):
    return tag.strip().lower()


def merge(tags, targets):
    """Replace only targeted groups, retaining unrelated spelling and order."""
    replacements = {key(k): list(v) for k, v in targets.items()}
    result = []
    for tag in tags:
        k = key(tag)
        if k in replacements:
            result.extend(replacements[k])
            replacements[k] = []
        else:
            result.append(tag)
    for values in replacements.values():
        result.extend(values)
    return result


def group(tags, category):
    return [t for t in tags if key(t) == key(category)]


def inventory_update(tags, now):
    from google.cloud import firestore
    zone = ZoneInfo(os.getenv("NEXT_PUBLIC_STORE_TZ") or "America/New_York")
    return dict(tags=tags, tags_lc=list(dict.fromkeys(key(t) for t in tags if key(t))),
                updated_at=firestore.SERVER_TIMESTAMP, updated_at_ts=int(now.timestamp()),
                updated_at_date=now.astimezone(zone).date().isoformat())


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def chunks(items):
    for i in range(0, len(items), 200):
        yield items[i:i+200]


def validate(categories):
    allowed = read_json(ROOT / "prompts/tags_and_def.json")
    if not categories or any(c not in allowed or c == "On Sale" for c in categories):
        raise ValueError("Select one or more exact category names from prompts/tags_and_def.json")


def applied_ids(source, thresholds, requests):
    """Only successful writes for this scoring run and threshold selection count."""
    applied = set()
    for receipt in OUT.glob("*/results.json"):
        backup = receipt.with_name("backup.json")
        if not backup.exists():
            continue
        plan = read_json(backup)
        meta = plan["meta"]
        if (meta["project"] == PROJECT and meta["operation"] == "upload"
                and meta.get("thresholds") == thresholds
                and (meta["source"] == source or
                     (thresholds and Path(meta["source"]).parent == Path(source).parent))):
            for i, status in read_json(receipt).items():
                if status != "applied" or i not in requests:
                    continue
                row = plan["rows"][i]
                req = requests[i]
                if (row["name"] == req["name"] and row["description"] == req["description"]
                        and set(meta["categories"]) == set(req["targets"])
                        and all(group(row["after"], c) == v for c, v in req["targets"].items())):
                    applied.add(i)
    return applied


def preview_upload(db, source):
    """Read explicit product tags. Only categories declared in the file are managed."""
    path = Path(source)
    data = read_json(path)
    categories = data.get("categories")
    if not isinstance(categories, list) or len(categories) != len(set(categories)):
        raise ValueError("Provide a list of distinct managed categories")
    validate(categories)
    requests = {}
    for p in data["products"]:
        ident = p["id"]
        if not isinstance(ident, str) or not ident or "/" in ident or ident in requests:
            raise ValueError(f"Invalid or duplicate document ID {ident!r}")
        assigned = p.get("tags")
        if (not isinstance(assigned, list) or any(c not in categories for c in assigned)
                or len(assigned) != len(set(assigned))):
            raise ValueError(f"Missing, duplicate or unmanaged tags for {ident}")
        requests[ident] = dict(name=p["name"], description=p.get("description") or "",
                               targets={c: [c] if c in assigned else [] for c in categories})
    origin = data.get("source", path.name)
    thresholds = data.get("thresholds")  # Provenance only, for matching earlier receipts.
    done = applied_ids(origin, thresholds, requests)
    pending = {i: r for i, r in requests.items() if i not in done}
    print(f"{len(requests)} tagged, {len(done)} already applied, {len(pending)} to check.")
    if not pending:
        return None
    return review(db, pending, dict(source=origin, source_hash=digest(data),
                  thresholds=thresholds, categories=categories, total=len(requests), operation="upload"))


def load_backup(ref):
    meta = ref.get().to_dict()
    if not meta or meta["status"] not in STATES:
        raise ValueError("Backup missing or still being prepared")
    docs = [s.to_dict() for s in ref.collection("products").stream()]
    rows = {d["row"]["id"]: d["row"] for d in docs}
    if len(rows) != meta["count"] or digest(rows) != meta["hash"]:
        raise ValueError("Backup verification failed")
    return meta, docs


def preview_restore(db, backup_id, categories=None):
    ref = db.collection("tag_backups").document(backup_id)
    meta, docs = load_backup(ref)
    if meta["status"] == "ready":
        raise ValueError("Finish or resume the original operation first")
    selected = meta["categories"] if categories is None else list(categories)
    validate(selected)
    if not set(selected) <= set(meta["categories"]):
        raise ValueError("Category outside this backup")
    requests = {}
    for d in docs:
        r = d["row"]
        changed = [c for c in selected if c in r["changed"]]
        if d.get("result") == "applied" and changed:
            requests[r["id"]] = dict(name=r["name"], description=r["description"],
                expected={c: group(r["after"], c) for c in changed},
                targets={c: group(r["before"], c) for c in changed})
    return review(db, requests, dict(operation="restore", source=backup_id,
                  categories=selected, total=len(requests)))


def compare(ident, request, current, meta):
    row = dict(id=ident, name=request["name"], description=request["description"],
               proposed_tags=[t for values in request["targets"].values() for t in values], status="missing")
    if current is None:
        return row
    tags = current.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        return dict(row, status="invalid tags")
    row["before"] = tags
    if (current.get("name") != row["name"] or
            (current.get("description") or "") != row["description"]):
        return dict(row, status="product text changed")
    if "expected" in request and any(
            group(tags, c) != v for c, v in request["expected"].items()):
        return dict(row, status="restore conflict")
    targets = request["targets"]
    changed = [c for c, values in targets.items() if group(tags, c) != values]
    row.update(changed=changed, after=merge(tags, {c: targets[c] for c in changed}),
               status="change" if changed else "unchanged",
               previous={k: str(current[k]) for k in FIELDS if k.startswith("updated") and k in current})
    return row


def review(db, requests, meta):
    import pandas as pd
    if db.project != PROJECT or not requests:
        raise ValueError("Check project and input records")
    rows = []
    for ids in chunks(list(requests)):
        refs = [db.collection("inventory").document(i) for i in ids]
        snapshots = {s.id: s.to_dict() for s in db.get_all(refs, field_paths=FIELDS)}
        rows.extend(compare(i, requests[i], snapshots.get(i), meta) for i in ids)
    run = uuid.uuid4().hex
    folder = OUT / run
    folder.mkdir(parents=True)
    changes = {r["id"]: r for r in rows if r["status"] == "change"}
    summary = []
    for c in meta["categories"]:
        affected = [r for r in changes.values() if c in r["changed"]]
        summary.append(dict(category=c, added=sum(not group(r["before"], c) for r in affected),
                            removed=sum(not group(r["after"], c) for r in affected),
                            changed=len(affected)))
    with pd.ExcelWriter(folder / "review.xlsx", engine="xlsxwriter",
                        engine_kwargs={"options": {"strings_to_formulas": False,
                                                   "strings_to_urls": False}}) as book:
        pd.DataFrame(summary).to_excel(book, sheet_name="Summary", index=False)
        pd.DataFrame(rows).to_excel(book, sheet_name="Products", index=False, freeze_panes=(1, 2))
    plan = dict(meta=dict(meta, project=PROJECT, run=run, count=len(changes), hash=digest(changes)),
                rows=changes)
    (folder / "backup.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print(pd.DataFrame(summary), pd.Series([r["status"] for r in rows]).value_counts(), sep="\n")
    print(f"Reviewed {len(rows)} of {meta['total']}. Review {folder / 'review.xlsx'}")
    if not changes:
        print("No changes to apply.")
        return None
    return run


def apply(db, run, *, confirm, operator, progress=None):
    """Stage and verify every backup row before the first inventory write."""
    from google.cloud import firestore
    if (db.project != PROJECT or uuid.UUID(hex=run).hex != run or
            confirm != f"APPLY {PROJECT} {run}" or not operator.strip()):
        raise ValueError("Check project, operator and confirmation")
    def report(stage, done=0, total=0, applied=0, eta=None):
        if progress:
            progress(stage, done, total, applied, eta)

    report("Checking backup")
    ref = db.collection("tag_backups").document(run)
    parent = ref.get()
    if not parent.exists or parent.get("status") == "preparing":
        plan = read_json(OUT / run / "backup.json")
        meta, rows = plan["meta"], plan["rows"]
        validate(meta["categories"])
        if (meta["project"] != PROJECT or meta["run"] != run or not rows or
                digest(rows) != meta["hash"] or len(rows) != meta["count"]):
            raise ValueError("Empty or inconsistent plan")
        if not parent.exists:
            created = ref.create(dict(meta, status="preparing", createdBy=operator,
                                      createdAt=firestore.SERVER_TIMESTAMP))
            version = created.update_time
        elif parent.get("hash") != meta["hash"]:
            raise ValueError("Different backup already exists")
        else:
            version = parent.update_time
        products = ref.collection("products")
        existing = {s.id for s in products.stream()}
        backed_up = len(existing)
        report("Saving backup", backed_up, len(rows))
        for ids in chunks(sorted(set(rows) - existing)):
            batch = db.batch()
            for ident in ids:
                batch.create(products.document(ident), {"row": rows[ident]})
            batch.commit()
            backed_up += len(ids)
            report("Saving backup", backed_up, len(rows))
        report("Verifying backup")
        saved = {s.id: s.get("row") for s in products.stream()}
        if digest(saved) != meta["hash"]:
            raise ValueError("Remote backup differs from local backup")
        ref.update({"status": "ready"}, option=db.write_option(last_update_time=version))
    report("Reading verified backup")
    meta, docs = load_backup(ref)
    validate(meta["categories"])
    from time import monotonic
    results = {d["row"]["id"]: d["result"] for d in docs if d.get("result")}
    applied = sum(result == "applied" for result in results.values())
    total = len(docs)
    if meta["status"] != "ready":
        report(meta["status"], len(results), total, applied)
        return meta["status"]
    commit = firestore.transactional(commit_one)
    initial = len(results)
    report("Processing", initial, total, applied)
    started = monotonic()
    for doc in docs:
        row = doc["row"]
        ident = row["id"]
        if ident in results:
            continue
        results[ident] = commit(db.transaction(), ref.collection(
            "products").document(ident), db.collection("inventory").document(ident),
            row, meta["categories"], operator)
        applied += results[ident] == "applied"
        done = len(results)
        eta = (monotonic() - started) * (total - done) / (done - initial)
        report("Processing", done, total, applied, eta)
    report("Finalizing", total, total, applied)
    conflicts = [i for i, result in results.items() if result != "applied"]
    status = "conflicts" if conflicts else "finished"
    ref.update(dict(status=status, finishedAt=firestore.SERVER_TIMESTAMP,
                    applied=len(results)-len(conflicts), conflicts=len(conflicts)))
    folder = OUT / run
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    report(status, total, total, applied)
    print(status, len(conflicts), "conflicts", folder)
    return status


def commit_one(tx, backup, product, row, categories, operator):
    from google.cloud import firestore
    saved = backup.get(transaction=tx).to_dict()
    if saved["row"] != row or product.id != row["id"]:
        raise ValueError("Backup changed")
    if saved.get("result"):
        return saved["result"]
    targets = {c: group(row["after"], c) for c in row["changed"]}
    if not targets.keys() <= set(categories) or merge(row["before"], targets) != row["after"]:
        raise ValueError("Change outside selected categories")
    snap = product.get(transaction=tx)
    current = snap.to_dict() or {}
    result = "conflict"
    if (snap.exists and current.get("tags", []) == row["before"] and
            current.get("name") == row["name"] and
            (current.get("description") or "") == row["description"]):
        tx.update(product, inventory_update(row["after"], snap.read_time))
        result = "applied"
    tx.update(backup, dict(result=result, processedAt=firestore.SERVER_TIMESTAMP,
                           processedBy=operator))
    return result
