"""Download EPA's yearly AQI summary for Boston (Suffolk County, MA) and write history.json.

Source: EPA AirData "Annual AQI by County" files
https://aqs.epa.gov/aqsweb/airdata/download_files.html
Run by GitHub Actions once a month; no API key needed.
"""
import csv
import io
import json
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone

STATE = "Massachusetts"
COUNTY = "Suffolk"
FIRST_YEAR = 1980
URL = "https://aqs.epa.gov/aqsweb/airdata/annual_aqi_by_county_{year}.zip"

FIELDS = {
    "days": "Days with AQI",
    "good": "Good Days",
    "moderate": "Moderate Days",
    "usg": "Unhealthy for Sensitive Groups Days",
    "unhealthy": "Unhealthy Days",
    "very_unhealthy": "Very Unhealthy Days",
    "hazardous": "Hazardous Days",
    "max": "Max AQI",
    "p90": "90th Percentile AQI",
    "median": "Median AQI",
}


def download(year):
    """Return the zip file bytes for one year, or None if EPA has no file yet."""
    request = urllib.request.Request(
        URL.format(year=year), headers={"User-Agent": "Boston-air-quality student project"}
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def boston_row(zip_bytes):
    """Find the Suffolk County, MA row in one year's zip file."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        name = next(n for n in archive.namelist() if n.lower().endswith(".csv"))
        text = archive.read(name).decode("utf-8", errors="replace")
    for row in csv.DictReader(io.StringIO(text)):
        if row.get("State") == STATE and row.get("County") == COUNTY:
            return row
    return None


def to_record(year, row, current_year):
    record = {"year": year}
    for key, column in FIELDS.items():
        value = (row.get(column) or "").strip()
        record[key] = int(float(value)) if value else 0
    record["partial"] = year >= current_year  # this year's numbers are still coming in
    return record


def main():
    current_year = datetime.now(timezone.utc).year
    years = []
    for year in range(FIRST_YEAR, current_year + 1):
        zip_bytes = download(year)
        if zip_bytes is None:
            print(f"{year}: no file yet")
            continue
        row = boston_row(zip_bytes)
        if row is None:
            print(f"{year}: no Suffolk County row")
            continue
        years.append(to_record(year, row, current_year))
        print(f"{year}: median AQI {years[-1]['median']}")

    if not years:
        print("No data found; keeping the old history.json")
        return

    output = {
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "source": "EPA AirData, Annual AQI by County",
        "area": "Suffolk County, MA (Boston)",
        "years": years,
    }
    with open("history.json", "w") as f:
        json.dump(output, f, indent=1)
    print(f"Wrote history.json with {len(years)} years")


if __name__ == "__main__":
    main()
