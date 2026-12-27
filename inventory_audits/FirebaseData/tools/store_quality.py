"""Load vendor inventories and summarize missing product fields."""
import pandas as pd
from google.cloud.firestore_v1.base_query import FieldFilter

from .inventory import fields, is_missing, run_query


def clean_vendors(vendors):
    """Filter excluded shop names before reading any inventory."""
    names = (vendors["shopName"].astype("string").str.casefold()
             .str.replace(r"[\s'\u2019]+", "", regex=True))
    excluded = names.isin({"shahirsshop", "sarvateststore", "rolandshop",
                           "rolandsshop", "asda", "asdsa"})
    valid = vendors["uid"].fillna("").ne("")
    return vendors.loc[valid & ~excluded].drop_duplicates("uid").reset_index(drop=True)


def load_vendors(db):
    vendors = run_query(db.collection("vendors").select(["uid", "shopName"])).reindex(columns=["uid", "shopName"])
    return clean_vendors(vendors)


def load_store_inventory(db, vendors_tags):
    """Read each distinct vendor once and return the summary and frames by UID."""
    inventory = db.collection("inventory")
    stores = vendors_tags

    inventory_by_store = {}
    for uid in stores["uid"]:
        query = inventory.where(filter=FieldFilter("vendorID", "==", uid))
        inventory_by_store[uid] = run_query(query.select(list(fields)))

    return stores, inventory_by_store


def missing_mask(frame, columns=fields):
    values = frame.reindex(columns=columns)
    return values.isna() | values.apply(lambda column: column.map(is_missing))


def store_quality(frame):
    missing = missing_mask(frame)
    return {
        "Total": len(frame),
        **{f"Missing {field}": int(missing[field].sum()) for field in fields},
        "Any missing": int(missing.any(axis=1).sum()),
    }


def build_store_report(stores, inventory_by_store):
    metrics = ["Total", *[f"Missing {field}" for field in fields], "Any missing"]
    counts = pd.DataFrame(
        [store_quality(inventory_by_store[uid]) for uid in stores["uid"]],
        columns=metrics, index=stores.index,
    )
    store_report = stores[["shopName", "uid"]].join(counts)
    return store_report
