import csv
import html
import json
from pathlib import Path


def export(path, report):
    suffix = Path(path).suffix.lower()
    if suffix not in (".json", ".csv", ".html"):
        raise ValueError("Choose JSON, CSV or HTML")
    with open(path,"w",encoding="utf-8-sig" if suffix==".csv" else "utf-8",newline="") as f:
        if suffix == ".json":
            json.dump(report,f,ensure_ascii=False,indent=2,allow_nan=False)
        elif suffix == ".csv":
            writer=csv.writer(f)
            writer.writerow(["field","value"])
            for key,value in report.items():
                writer.writerow([key,json.dumps(value,ensure_ascii=False)])
        elif suffix == ".html":
            f.write('<!doctype html><meta charset="utf-8"><title>StegoVision</title><h1>StegoVision</h1><pre>')
            f.write(html.escape(json.dumps(report,ensure_ascii=False,indent=2))+"</pre>")
