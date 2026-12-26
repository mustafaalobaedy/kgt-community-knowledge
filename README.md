# KGT reference platform and experiments

Code for "From Seed to Stewardship: A Knowledge-to-Governance-to-Terms-of-Reference Model for Community Orchid and Butterfly Pea Knowledge in Southeast Asia".
Contributor: Mustafa Muwafak Alobaedy (new.technology@hotmail.com)

- `kgt.py`: release rule, public channels, and 33 faults; `policies/`: one settings file per plant
- `suites.py`: four acceptance suites; `test_kgt.py`: unit tests
- `fetch_gbif.py`: downloads the records from GBIF (https://doi.org/10.15468/ab3s5x)
- `experiments.py`: e1 fault detection, e2 human error, e3 locations; `figures.py`: charts; `results/`: aggregated results

Run: `pip install -r requirements.txt`, `python3 test_kgt.py`, `python3 fetch_gbif.py`, `python3 experiments.py all`, `python3 figures.py`.
Steps e1 and e2 use synthetic data only. `data/raw` holds exact coordinates of wild orchids. Please do not publish it.
GBIF data change over time, so a new download can give slightly different values from the paper (access date: 26 December 2026).
