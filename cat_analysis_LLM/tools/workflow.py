from pathlib import Path
from time import perf_counter
import hashlib
import json
import random
from ollama import Client

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENTS = dict(zip("ABCDEF", [
    (model, method, think)
    for model, think in [("llama3.2:latest", None), ("qwen3:8b", False), ("qwen3:8b", True)]
    for method in ["direct", "decomposed"]
]))


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def save(path, data):
    path.parent.mkdir(exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
    temp.replace(path)


LIMITS = {"identity": 4, "use": 3, "expectation": 2, "form": 1}



def schema_for(tags):
    fields = {key: {"type": "integer", "enum": list(range(limit + 1))}
              for key, limit in LIMITS.items()}
    fields = {"category": {"type": "string", "enum": list(tags)}, **fields}
    match = {"type": "object", "properties": fields, "required": list(fields),
             "additionalProperties": False}
    return {"type": "object", "properties": {"matches": {"type": "array", "items": match,
            "maxItems": len(tags)}}, "required": ["matches"], "additionalProperties": False}


def total(value):
    if value is None:
        return 0
    if not isinstance(value, dict) or value.keys() != LIMITS.keys():
        raise ValueError(f"Invalid breakdown: {value}")
    for key, limit in LIMITS.items():
        if type(value[key]) is not int or not 0 <= value[key] <= limit:
            raise ValueError(f"Invalid {key}: {value[key]}")
    return sum(value.values())



def parse(answer, tags, method):
    if method == "direct":
        if not isinstance(answer, dict) or answer.keys() != tags.keys() or any(
            type(n) is not int or not 0 <= n <= 10 for n in answer.values()
        ):
            raise ValueError("Expected one integer from 0 to 10 per category")
        return {"scores": answer}
    raw = dict.fromkeys(tags)
    for entry in answer["matches"]:
        tag = entry["category"]
        if tag not in raw or raw[tag] is not None:
            raise ValueError(f"Unknown or duplicate category: {tag}")
        raw[tag] = {k:v for k,v in entry.items() if k != "category"}
    return {"breakdown": raw, "scores": {k:total(v) for k,v in raw.items()}}


def inventory(path, size=50, seed=42):
    data = read(path)
    records = data if isinstance(data, list) else data["products"]
    items = [{"id": str(p.get("document_id") or p.get("itemID") or p.get("id") or i),
              "name": p["name"], "description": p.get("description") or ""}
             for i,p in enumerate(records) if isinstance(p.get("name"), str) and p["name"].strip()]
    if not items or len({p["id"] for p in items}) != len(items):
        raise ValueError("Expected named products with unique IDs")
    return items if size is None else random.Random(seed).sample(items, min(size, len(items)))


def run(key, items, dataset="benchmark", temperature=0, progress=print, *, settings=None):
    model, method, think = EXPERIMENTS[key] if settings is None else settings
    tags = read(ROOT / "prompts/tags_and_def.json")
    filename = "category_fit_direct.txt" if method == "direct" else "category_fit_decomposed.txt"
    prompt = (ROOT / "prompts" / filename).read_text(encoding="utf-8-sig").strip()
    system = prompt + "\nDefinitions:\n" + json.dumps(tags, ensure_ascii=False)
    schema = schema_for(tags) if method == "decomposed" else {
        "type":"object", "properties":{k:{"type":"integer","enum":list(range(11))} for k in tags},
        "required":list(tags), "additionalProperties":False}
    config = dict(model=model, method=method, thinking=think, temperature=temperature,
                  definitions=tags, prompt=prompt, schema=schema)
    token = hashlib.sha256(json.dumps([config,items],ensure_ascii=False).encode()).hexdigest()[:12]
    path = ROOT / "output" / f"{dataset}_{key}_{token}.json"
    data = read(path) if path.exists() else dict(config=config, results=[])
    rows = data["results"]
    client = Client(host="http://127.0.0.1:11434", timeout=240)
    for item in items[len(rows):]:
        start = perf_counter()
        product = {field:item.get(field,"") for field in ("name","description")}
        for attempt in range(2):
            response = client.generate(model=model, system=system, prompt=json.dumps(product),
                format=schema, think=think, keep_alive="5m",
                options={"temperature":temperature, "num_ctx":8192 if think else 4096,
                         "num_predict":4800 if think else 1100, "seed":42+attempt})
            try:
                parsed = parse(json.loads(response.response),tags,method)
                break
            except (KeyError, TypeError, ValueError):
                if attempt:
                    raise
        rows.append({**item, **parsed, "seconds":round(perf_counter()-start,3)})
        save(path,data)
        if progress:
            progress(f"{key}  {len(rows)}/{len(items)}  {item['name']}  {rows[-1]['seconds']}s")
    return rows


def labels(row, percent=60):
    return [k for k,v in row["scores"].items() if v*10 >= percent]


def metrics(rows, percent=60):
    if not rows or any("expected" not in row for row in rows):
        raise ValueError("Metrics require reviewed reference labels")
    tp = fp = fn = exact = 0
    for row in rows:
        a, b = set(row["expected"]), set(labels(row,percent))
        tp += len(a & b)
        fp += len(b - a)
        fn += len(a - b)
        exact += a == b
    def ratio(n,d):
        return n/d if d else 0
    return dict(exact=exact, extra=fp, missed=fn, precision=ratio(tp,tp+fp),
                recall=ratio(tp,tp+fn), F1=ratio(2*tp,2*tp+fp+fn),
                F05=ratio(5*tp,5*tp+4*fp+fn),
                seconds=sum(row["seconds"] for row in rows)/len(rows))

