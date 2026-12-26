"""Fetch orchid and butterfly pea records (Indonesia, Malaysia) from the GBIF API.

Source: iNaturalist Research-grade Observations, https://doi.org/10.15468/ab3s5x
Observer names, links, photos and place names are not stored. The raw file holds
coordinates and stays local (data/raw is excluded from the public repository).
"""
import csv, json, os, time, urllib.parse, urllib.request
API = "https://api.gbif.org/v1/occurrence/search"
DATASET = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
TAXA = {"orchid": 7689, "butterfly_pea": 2946519}
FIELDS = ["gbifID", "group", "country", "genus", "species", "iucn", "year", "month", "lat", "lon",
          "uncertainty_m", "withheld", "cultivated", "license"]

def page(**q):
    url = API + "?" + urllib.parse.urlencode(q)
    for k in range(5):
        try:
            with urllib.request.urlopen(url, timeout=90) as r: return json.load(r)
        except Exception as e:
            print("retry", e); time.sleep(3 * (k + 1))
    raise SystemExit("GBIF is not reachable")

def main():
    here = os.path.dirname(os.path.abspath(__file__)); rows = []
    for g, t in TAXA.items():
        for c in ("ID", "MY"):
            off = 0
            while True:
                d = page(datasetKey=DATASET, taxonKey=t, country=c, limit=300, offset=off)
                for r in d["results"]:
                    rows.append([r["gbifID"], g, c, r.get("genus"), r.get("species"), r.get("iucnRedListCategory"), r.get("year"), r.get("month"),
                                 r.get("decimalLatitude"), r.get("decimalLongitude"), r.get("coordinateUncertaintyInMeters"),
                                 r.get("informationWithheld", ""), r.get("http://unknown.org/captive_cultivated"), r.get("license")])
                off += 300
                if d["endOfRecords"]: break
            print(g, c, d["count"])
    rows.sort(key=lambda r: int(r[0]))
    os.makedirs(here + "/data/raw", exist_ok=True)
    with open(here + "/data/raw/occurrences.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(FIELDS); w.writerows(rows)
    json.dump({"accessed": time.strftime("%Y-%m-%d"), "rows": len(rows), "dataset": "https://doi.org/10.15468/ab3s5x"}, open(here + "/data/source.json", "w"), indent=1)

if __name__ == "__main__": main()
