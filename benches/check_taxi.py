"""Rebuild the taxi benchmark counts independently using PyArrow and SQLite."""
import argparse
import datetime as dt
import hashlib
from pathlib import Path
import sqlite3

import pyarrow.parquet as pq

DIGESTS = {
    "green_tripdata_2024-01.parquet": "1512a953bed564ac68dcb622827424dfb4f68ad93c2a4572e50ef6ab0b09c1ad",
    "green_tripdata_2024-02.parquet": "cb7eb405ee7e795c9fd6b8ad1b291f46f4e0a1cd60a57067b0aaca2420e8bc5d",
}
FIRST = dt.datetime(2024, 1, 1)
END = dt.datetime(2024, 3, 1)
HOUR = dt.timedelta(hours=1)


def pickup_hours(folder):
    hours = []
    missing = outside = 0
    for name, digest in DIGESTS.items():
        source = folder / name
        if hashlib.sha256(source.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected file digest for {name}")
        column = pq.read_table(source, columns=["lpep_pickup_datetime"]).column(0)
        for timestamp in column.to_pylist():
            if timestamp is None:
                missing += 1
            elif FIRST <= timestamp < END:
                hours.append((timestamp - FIRST) // HOUR)
            else:
                outside += 1
    print(f"{len(hours)} in-window pickups, {missing} missing, {outside} outside")
    return hours


def group(hours):
    counts = [0] * ((END - FIRST) // HOUR)
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute("CREATE TABLE rides (slot INTEGER)")
        connection.executemany("INSERT INTO rides VALUES (?)", ((h,) for h in hours))
        for slot, count in connection.execute("SELECT slot, COUNT(*) FROM rides GROUP BY slot"):
            counts[slot] = count
    finally:
        connection.close()
    return counts


def compare(path, values):
    lines = path.read_text(encoding="ascii").splitlines()
    if lines != [str(value) for value in values]:
        raise ValueError(f"{path} differs from the reference")
    print(f"Checked {len(lines)} rows in {path.name}")


def check_history(binary, counts):
    # A pickup observed in hour t may affect t+1 but cannot predict hour t.
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        def predict(values):
            data = Path(tmp) / "hourly.txt"
            data.write_text("".join(f"{n}\n" for n in values), encoding="ascii")
            output = subprocess.check_output([binary], text=True, cwd=tmp, timeout=120)
            duration, *rows = output.splitlines()
            if int(duration) <= 0 or len(rows) != 336:
                raise ValueError("Expected timing and 336 forecasts")
            return rows

        original = predict(counts)
        for i in (0, 168, 335):
            changed = counts.copy()
            changed[-336 + i] += 1000
            trial = predict(changed)
            if trial[:i + 1] != original[:i + 1]:
                raise ValueError(f"Forecast uses an unavailable observation at index {i}")
            if i + 1 < len(trial) and trial[i + 1] == original[i + 1]:
                raise ValueError(f"Forecast ignored the previous hour at index {i + 1}")
    print("Checked historical inputs at the start, middle and end of the holdout")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="folder with both pinned Parquet files")
    parser.add_argument("--pickups", type=Path, help="optional DataFrame output")
    parser.add_argument("--counts", type=Path, help="optional Query output")
    parser.add_argument("--binary", type=Path, help="also check the forecast uses only past counts")
    args = parser.parse_args()
    hours = pickup_hours(args.folder)
    counts = group(hours)
    if args.pickups:
        compare(args.pickups, hours)
    if args.counts:
        compare(args.counts, counts)
    compare(Path(__file__).with_name("data") / "hourly.txt", counts)
    if args.binary:
        check_history(args.binary.resolve(strict=True), counts)
