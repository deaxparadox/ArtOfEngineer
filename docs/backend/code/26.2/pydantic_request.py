from pydantic import BaseModel, ConfigDict, Field, ValidationError


class BookingBody(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    email: str
    seats: list[str] = Field(min_length=1, max_length=6)


if __name__ == "__main__":
    try:
        BookingBody.model_validate(
            {"email": "asha@example.com", "seats": "A12",
             "price": 1})
    except ValidationError as error:
        for item in error.errors():
            print(item["loc"][0], "->", item["type"])
