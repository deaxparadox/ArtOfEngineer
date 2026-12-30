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
