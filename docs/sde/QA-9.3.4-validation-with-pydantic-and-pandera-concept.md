<a id="topic-9-3-4"></a>
# 9.3.4 Validation with Pydantic and pandera (concept)

A scanner delivers `e1` twice after reconnecting. Both copies have the same well-formed fields. Acme also receives `e7` from a software update that writes the wait as the JSON string `"12"`. The data team requires JSON numbers for measured waits, and the published event table must contain one row per dispatch. The first rule can be checked with one record in hand. The second becomes visible only when records are compared.

## 9.3.4.1 State the rules at the record boundary

**Validation** checks whether some data satisfies an explicit contract. A parser establishes that the bytes can be read in the chosen format, as in [9.3.3 CSV and JSON vs Parquet and Avro](QA-9.3.3-csv-and-json-vs-parquet-and-avro.md#topic-9-3-3). The decoded value `"12"` is a valid JSON string. Acme's dispatch contract requires a nonnegative integer for a measured wait, or a missing value represented by `null`.

Acme validates the decoded Python records with a Pydantic model, using the approach from [2.1.16 Pydantic](QA-2.1.16-pydantic.md#topic-2-1-16). A **model** supplies the allowed fields and their rules. In the fixture, the site has already been mapped to A or B, and `occurred_minute` is an offset from the start of the hour.

```python
class Dispatch(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    event_id: Annotated[str, Field(min_length=1)]
    site: Literal["A", "B"]
    occurred_minute: Annotated[int, Field(ge=0, lt=60)]
    wait_minutes: Annotated[int, Field(ge=0)] | None
```

`Annotated` attaches an extra rule such as `Field(ge=0)` to a type. `ge` means greater than or equal to, and `lt` means strictly less than. `Literal` limits the site to the named values in this two-site fixture. `strict=True` makes Acme's Python-input check reject a string wait instead of coercing it to an integer, and `extra="forbid"` rejects additional keys. The wait key is required because the field has no default. Its value can explicitly be `None`. That lets Acme distinguish a scanner that reported an unavailable measurement from a payload that omitted the expected field.

For a CSV producer, text fields are expected. Its adapter would interpret `"12"` according to the CSV contract, then pass the integer to the same model. This is **normalization**, the deliberate conversion from an agreed source representation to a common representation. Here the model receives decoded records from a source that already promises JSON numbers. Accepting and converting a string at this boundary would conceal a producer change the team wants to detect.

## 9.3.4.2 Ask a question about the whole table

The first `e1` and its identical retry both satisfy the model. Each record in isolation is a plausible dispatch. To enforce the table grain from [9.2.2 Facts, dimensions, and grain](QA-9.2.2-facts-dimensions-and-grain.md#topic-9-2-2), Acme needs to compare their IDs within the batch.

Pandera expresses checks over DataFrames. The example extracts each validated model's fields with `model_dump()`, uses those dictionaries as rows, and explicitly assigns the pandas types from [9.3.1 pandas](QA-9.3.1-pandas.md#topic-9-3-1). The schema below expects a nullable integer dtype for each numeric column. It allows a missing value only on the wait field.

```python
BATCH_SCHEMA = pa.DataFrameSchema(
    {
        "event_id": pa.Column(pd.StringDtype(), pa.Check.str_length(min_value=1)),
        "site": pa.Column(pd.StringDtype(), pa.Check.isin(["A", "B"])),
        "occurred_minute": pa.Column(pd.Int64Dtype(), pa.Check.in_range(0, 59)),
        "wait_minutes": pa.Column(pd.Int64Dtype(), pa.Check.ge(0), nullable=True),
    },
    unique=["event_id"],
    strict=True,
)
```

The schema checks the shape and column values, which protects the boundary even after a transformation. For example, if a merge adds an unexpected column to the table intended for publication, `strict=True` rejects it. `unique=["event_id"]` asks for a property of the entire frame. It notices the second copy of `e1`, including when the two values appear far apart. `validate(frame, lazy=True)` collects failures into a report the caller can inspect. Here “lazy” refers to accumulating errors before raising them. Validation runs when called.

Run [validate_dispatch_batch.py](code/9.3.4/validate_dispatch_batch.py) with `python code/9.3.4/validate_dispatch_batch.py`. It was tested with Python 3.13.11, pandas 3.0.3, Pydantic 2.13.4, and pandera 0.37.1. In the first run through the record validator, five records are accepted, including both copies of `e1`. `e7` is rejected at its wait field. Passing the five accepted records to pandera then rejects the batch for repeated `e1`. The comparison batch contains the four distinct events and passes with one missing wait. That batch is provided separately in the fixture, so the script never has to decide which real duplicate to keep.

## 9.3.4.3 Locate the check where its evidence exists

A per-record model works well when a message arrives independently and the application must decide immediately if it can proceed. A frame schema works well when an application has columns and can compare multiple rows. Pandera can also validate individual cell values. Acme uses both here because the contract applies once to decoded records and again to a table after transformation.

The choice of rejection policy depends on what the pipeline can publish faithfully. A malformed row can be held for review while Acme processes a clearly labelled partial result, if the report has a way to show its coverage. A duplicate affecting several rows can carry a greater risk of miscounting. The example rejects the batch and supplies the duplicated key for investigation. A real loader can collapse proven retries using an agreed stable ID and payload policy, but a conflict between two different payloads for one event calls for a decision about which is authoritative.

If the two copies of `e1` land in separate chunks, each chunk can satisfy its own uniqueness rule. To enforce uniqueness across runs, the destination can use a unique key and a write policy that distinguishes identical retries from conflicts. Completeness also needs evidence outside the records being validated. A batch of entirely valid records can still be missing an entire scanner's export. The loader needs an independent expectation for coverage, such as a manifest of source files or expected source offsets.

## 9.3.4.4 Try it yourself

One scanner sends a payload with no `wait_minutes` field. A second sends that field with `null`. Two otherwise valid monthly exports each contain one copy of `e1`. Which checks in this lesson catch each case?

<details>
<summary>Worked answer</summary>

The first record fails the Pydantic model because the key is required. The second passes and gives the batch a missing wait. It contributes to the dispatch count and is excluded from the mean's observation count. Both exports can independently pass pandera's uniqueness rule. A check over their combined table would catch both copies of `e1`, as would a destination-level uniqueness policy applied at write time. The choice depends on whether both exports are available in the same processing step.

</details>

A decoded record can be well formed while the collection it enters is wrong. Put each check where it can see the problem, and build the report only after those checks have the evidence they need.

## 9.3.4.5 Complete runnable example

```python file=validate_dispatch_batch.py
from typing import Annotated, Literal

import pandas as pd
from pandera import errors
import pandera.pandas as pa
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Dispatch(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    event_id: Annotated[str, Field(min_length=1)]
    site: Literal["A", "B"]
    occurred_minute: Annotated[int, Field(ge=0, lt=60)]
    wait_minutes: Annotated[int, Field(ge=0)] | None


BATCH_SCHEMA = pa.DataFrameSchema(
    {
        "event_id": pa.Column(pd.StringDtype(), pa.Check.str_length(min_value=1)),
        "site": pa.Column(pd.StringDtype(), pa.Check.isin(["A", "B"])),
        "occurred_minute": pa.Column(pd.Int64Dtype(), pa.Check.in_range(0, 59)),
        "wait_minutes": pa.Column(pd.Int64Dtype(), pa.Check.ge(0), nullable=True),
    },
    unique=["event_id"],
    strict=True,
)

EVENTS = [
    {"event_id": "e1", "site": "A", "occurred_minute": 2, "wait_minutes": 2},
    {"event_id": "e2", "site": "B", "occurred_minute": 4, "wait_minutes": 12},
    {"event_id": "e3", "site": "A", "occurred_minute": 7, "wait_minutes": 6},
    {"event_id": "e8", "site": "B", "occurred_minute": 9, "wait_minutes": None},
]


def make_frame(events):
    columns = {
        "event_id": "string",
        "site": "string",
        "occurred_minute": "Int64",
        "wait_minutes": "Int64",
    }
    return pd.DataFrame([event.model_dump() for event in events], columns=list(columns)).astype(
        columns
    )


def main():
    row_input = [*EVENTS, EVENTS[0], {**EVENTS[1], "event_id": "e7", "wait_minutes": "12"}]
    accepted, rejected = [], {}
    for payload in row_input:
        try:
            accepted.append(Dispatch.model_validate(payload))
        except ValidationError as error:
            rejected[payload["event_id"]] = [
                info["loc"][0] for info in error.errors(include_input=False)
            ]
    assert rejected == {"e7": ["wait_minutes"]}
    assert len(accepted) == 5 and accepted[3].wait_minutes is None
    print("Row validation rejected:", rejected)

    try:
        BATCH_SCHEMA.validate(make_frame(accepted), lazy=True)
    except errors.SchemaErrors as error:
        assert set(error.failure_cases["failure_case"]) == {"e1"}
        print("Batch validation rejected the repeated e1.")
    else:
        raise AssertionError("Expected the repeated event to fail batch validation")

    clean_records = [Dispatch.model_validate(payload) for payload in EVENTS]
    clean = BATCH_SCHEMA.validate(make_frame(clean_records), lazy=True)
    assert clean["event_id"].tolist() == ["e1", "e2", "e3", "e8"]
    assert clean["wait_minutes"].isna().sum() == 1
    print("Clean batch accepted:", clean["event_id"].tolist())


if __name__ == "__main__":
    main()
```

## Sources

- [Pydantic V2 Strict Mode](https://pydantic.dev/docs/validation/latest/concepts/strict_mode/). Explains coercion and strict input validation for models.
- [Pydantic V2 Fields](https://pydantic.dev/docs/validation/latest/concepts/fields/). Documents annotated field constraints, defaults, and required nullable fields.
- [pandera DataFrame Schemas](https://pandera.readthedocs.io/en/stable/dataframe_schemas.html). Describes column types and checks, nullability, strict column schemas, and unique keys.
- [pandera Lazy Validation](https://pandera.readthedocs.io/en/stable/lazy_validation.html). Documents collecting failures and reporting them together.

Verified on: 2026-12-30
