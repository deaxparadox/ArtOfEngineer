<a id="topic-9-3-1"></a>
# 9.3.1 pandas

The afternoon shift asks for dispatch counts and average waiting times from Acme's morning export. A pivot table gives the engineer separate counts for `" a01 "` and `"A01"`, even though both scanners belong to Site A. One Site B row also has a blank waiting time. That dispatch happened, but the scanner never supplied a wait measurement. A correct report must count the departure and leave its wait out of the average.

## 9.3.1.1 Read the export with the types the report needs

A pandas **DataFrame** is a table with named columns and row labels. Each column can have its own **data type**, which governs the values pandas can represent and the operations it can perform. A single labelled column is a **Series**. Here pandas will represent the export as a DataFrame, attach the canonical site to each row, and aggregate by site once the unresolved codes have been accounted for.

The export preserves one row per dispatch event, the grain from [9.2.2 Facts, dimensions, and grain](QA-9.2.2-facts-dimensions-and-grain.md#topic-9-2-2). This fixture adds `e8`, a Site B dispatch with an unobserved wait. It also includes the unresolved `e4` from [9.1.6 Medallion architecture](QA-9.1.6-medallion-architecture.md#topic-9-1-6).

| Event | Raw device code | Minute past 09:00 UTC | Wait minutes |
| --- | --- | ---: | ---: |
| `e1` | `" a01 "` | 2 | 2 |
| `e2` | `"B01"` | 4 | 12 |
| `e3` | `"A01"` | 7 | 6 |
| `e4` | `"X99"` | 8 | 3 |
| `e8` | `"B01"` | 9 | Missing |

This excerpt assumes `source` is a file or a readable text stream containing the export. A **nullable** type can represent a missing value as well as its usual values. pandas' `"Int64"` uses a capital I and keeps integers even when some cells are missing. Text identifiers stay text, preserving values such as `"001"` if a scanner uses them.

```python
scan = pd.read_csv(
    source,
    dtype={
        "event_id": "string",
        "device_code": "string",
        "occurred_minute": "Int64",
        "wait_minutes": "Int64",
    },
    keep_default_na=False,
    na_values={"wait_minutes": [""]},
)
scan["device_code"] = scan["device_code"].str.strip().str.upper()
```

The loader turns an empty wait field into pandas' missing marker, `pd.NA`, while preserving other text literally. The settings matter because a text label can look like one of pandas' default missing-value tokens. The last assignment replaces the device-code Series with its normalized values. `.str` exposes string operations on a whole Series. It trims `" a01 "` to `"a01"` and uppercases that result to `"A01"`. `X99` survives the same operations unchanged. The approved site mapping determines which codes belong to a site.

## 9.3.1.2 Join the site mapping without multiplying dispatches

The approved mapping gives A01 → A and B01 → B. Several dispatches can use one device code, and each code must point to just one mapping row. The example enforces this **many-to-one** relationship during `merge`, pandas' table join operation. See [3.1.3 JOIN types](QA-3.1.3-join-types-self-joins-and-anti-joins.md#topic-3-1-3).

```python
joined = scan.merge(
    sites,
    on="device_code",
    how="left",
    validate="many_to_one",
    indicator="site_match",
)
accepted = joined.loc[joined["site_match"].eq("both")]
```

The left join keeps every scan. For `e1`, pandas locates A01 in the mapping and sets the site to A. Its match indicator reads `both`. For `e4`, the indicator reads `left_only`. `.loc` selects the rows where the comparison is true, and the rejected subset is kept separately for review. If the reference file accidentally contains two A01 rows, even two identical ones, `validate="many_to_one"` raises an error before the duplicate can inflate the count. The fixture's mapping keys are all nonempty. At a less controlled boundary, validate them before merging because pandas can match missing keys to other missing keys.

## 9.3.1.3 Count dispatches and observed waits separately

Grouping splits the accepted rows into sets that share a site. The named aggregations below use `size` for rows and `count` for present measurements. Each output field names its input Series and the aggregation to apply.

```python
grouped = accepted.groupby("site")
summary = grouped.agg(
    dispatches=("event_id", "size"),
    observed_waits=("wait_minutes", "count"),
)
summary["total_wait"] = grouped["wait_minutes"].sum(min_count=1)
summary["mean_wait"] = summary["total_wait"] / summary["observed_waits"].where(
    summary["observed_waits"] > 0
)
```

For Site A, the two waits sum to 8, and dividing by two gives 4. For Site B, both departures contribute to `size`, and only the 12-minute wait contributes to `count`. The mean is 12. A group with no measurements at all has an unknown sum because `min_count=1` asks for at least one value. `.where` keeps positive denominators and makes the others missing. In both cases the report can distinguish “we observed a total of zero minutes” from “we have no wait measurements.”

| Site | Dispatches | Observed waits | Total wait | Mean wait |
| --- | ---: | ---: | ---: | ---: |
| A | 2 | 2 | 8 | 4.0 |
| B | 2 | 1 | 12 | 12.0 |

Run [summarize_dispatches.py](code/9.3.1/summarize_dispatches.py) with `python code/9.3.1/summarize_dispatches.py`. It was tested with Python 3.13.11 and pandas 3.0.3. The script uses one in-memory export, verifies the table above, checks an all-missing group, and rejects an ambiguous mapping. The report lists only sites with at least one accepted dispatch. A dashboard that lists idle sites too can join the result to a complete site list.

For a larger export, loading only relevant columns with `usecols` can reduce memory. `read_csv(chunksize=...)` yields successive DataFrames, which can help when the whole export is larger than available memory. An exact mean across chunks still needs the sum and observation count from each chunk. The worker must also handle any rules spanning chunks, such as event ID uniqueness, before treating each accepted row as a unique departure.

## 9.3.1.4 Try it yourself

The Site B scanner resends `e8` with evidence that the previously unknown wait was exactly zero. Assume Acme accepts this as an authorized correction to the existing event. How should the site report change? What would happen if Acme simply appended another `e8`?

<details>
<summary>Worked answer</summary>

Replace the existing missing measurement with zero. Site B still has two dispatches and now has two observed waits. It has a total of 12 wait minutes and a mean of 6. Appending another `e8` would inflate the dispatch count to three. The join checks uniqueness on the mapping side, so it would accept both fact rows. The loader needs a rule for replacing the prior event or a uniqueness check before aggregation.

</details>

The calculations only need a few totals per site. The next lesson makes that small amount of state explicit and pulls the export a batch at a time. [9.3.2 Generators](QA-9.3.2-generators.md#topic-9-3-2)

## 9.3.1.5 Complete runnable example

```python file=summarize_dispatches.py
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
```

## Sources

- [pandas.read_csv](https://pandas.pydata.org/docs/reference/api/pandas.read_csv.html). Documents explicit types, missing-value settings, column selection, and chunked reading.
- [pandas.DataFrame.merge](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.merge.html). Documents join indicators, cardinality checks, and matching missing keys.
- [pandas Nullable integer data type](https://pandas.pydata.org/docs/user_guide/integer_na.html). Explains `Int64` and the representation of missing integer values.
- [pandas Group by, split-apply-combine](https://pandas.pydata.org/docs/user_guide/groupby.html). Describes named aggregations, group size, and how missing values affect aggregation.

Verified on: 2026-12-30
