import csv, json, pathlib, sys
csv_path = pathlib.Path(__file__).resolve().parent.parent / "traducao.csv"
rows = list(csv.DictReader(open(csv_path, encoding="utf-8")))
by_key = {r["key"]: r for r in rows}
total_applied = 0
for batch in sys.argv[1:]:
    data = json.loads(pathlib.Path(batch).read_text(encoding="utf-8"))
    n = 0
    for k, v in data.items():
        if k not in by_key:
            print("KEY NOT FOUND:", k)
            continue
        by_key[k]["pt"] = v
        n += 1
    print(batch, "applied", n)
    total_applied += n
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["key", "en", "pt"])
    w.writeheader()
    w.writerows(rows)
done = sum(1 for r in rows if r["pt"])
print("total pt filled:", done, "/", len(rows))
