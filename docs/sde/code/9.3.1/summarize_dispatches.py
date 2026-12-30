from io import StringIO

import pandas as pd

EXPORT = """event_id,device_code,occurred_minute,wait_minutes
e1, a01 ,2,2
e2,B01,4,12
e3,A01,7,6
e4,X99,8,3
e8,B01,9,
"""

DTYPES = {
    "event_id": "string",
    "device_code": "string",
    "occurred_minute": "Int64",
    "wait_minutes": "Int64",
}


def read_export(source):
    scan = pd.read_csv(
        source,
        dtype=DTYPES,
        keep_default_na=False,
        na_values={"wait_minutes": [""]},
    )
    scan["device_code"] = scan["device_code"].str.strip().str.upper()
    return scan


def attach_sites(scan, sites):
    return scan.merge(
        sites,
        on="device_code",
        how="left",
        validate="many_to_one",
        indicator="site_match",
    )


def summarize(events):
    grouped = events.groupby("site")
    summary = grouped.agg(
        dispatches=("event_id", "size"),
        observed_waits=("wait_minutes", "count"),
    )
    summary["total_wait"] = grouped["wait_minutes"].sum(min_count=1)
    summary["mean_wait"] = summary["total_wait"] / summary["observed_waits"].where(
        summary["observed_waits"] > 0
    )
    return summary


def main():
    scan = read_export(StringIO(EXPORT))
    sites = pd.DataFrame(
        {"device_code": ["A01", "B01"], "site": ["A", "B"]},
        dtype="string",
    )
    joined = attach_sites(scan, sites)
    accepted = joined.loc[joined["site_match"].eq("both")]
    rejected = joined.loc[joined["site_match"].eq("left_only"), ["event_id", "device_code"]]

    assert len(joined) == len(scan)
    assert list(rejected.itertuples(index=False, name=None)) == [("e4", "X99")]
    summary = summarize(accepted)
    assert list(summary.itertuples(name=None)) == [
        ("A", 2, 2, 8, 4.0),
        ("B", 2, 1, 12, 12.0),
    ]
    print(summary.to_string())
    print("Unresolved site:", rejected["event_id"].tolist())

    no_measurement = summarize(accepted.loc[accepted["event_id"].eq("e8")])
    assert no_measurement.loc["B", "dispatches"] == 1
    assert no_measurement.loc["B", "observed_waits"] == 0
    assert pd.isna(no_measurement.loc["B", "total_wait"])
    assert pd.isna(no_measurement.loc["B", "mean_wait"])

    duplicate_map = pd.concat([sites, sites.iloc[[0]]], ignore_index=True)
    try:
        attach_sites(scan, duplicate_map)
    except pd.errors.MergeError:
        print("Duplicate alias rejected before it could multiply dispatches.")
    else:
        raise AssertionError("Expected the repeated alias to fail the join")


if __name__ == "__main__":
    main()
