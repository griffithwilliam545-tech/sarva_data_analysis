"""Firestore connection, query and completeness helpers."""
import firebase_admin
from firebase_admin import firestore
import pandas as pd


def get_db(project_id):
    if not project_id.strip():
        raise ValueError("Enter project_id in the previous cell and rerun it.")

    try:
        app = firebase_admin.get_app(project_id)
    except ValueError:
        app = firebase_admin.initialize_app(options={"projectId": project_id}, name=project_id)

    return firestore.client(app)


def run_query(query):
    return pd.DataFrame([
        {**doc.to_dict(), "document_id": doc.id}
        for doc in query.stream()
    ])


fields = ("barcode", "name", "image")
null_strings = {"", "null", "none", "nan", "undefined", "n/a", "na", "unknown"}

def is_missing(value):
    if isinstance(value, str):
        return value.strip().lower() in null_strings
    return value is None or (isinstance(value, float) and pd.isna(value))

def missing_counts(collection):
    counts = {field: 0 for field in fields}
    total = any_missing = 0
    for doc in collection.select(list(fields)).stream(timeout=180):
        data = doc.to_dict()
        missing = [field for field in fields if is_missing(data.get(field))]
        total += 1
        any_missing += bool(missing)
        for field in missing:
            counts[field] += 1
    return {
        "Collection": collection.id,
        "Total": total,
        **{f"Missing {field}": counts[field] for field in fields},
        "Any missing": any_missing,
    }
