from decimal import Decimal


def main():
    submitted_pages = 10_000
    finished_pages = 9_900
    local_cost = submitted_pages * Decimal("0.002")
    secondary_attempts = 1_500 + 75
    secondary_cost = secondary_attempts * Decimal("0.012")
    review_hours = Decimal("0.5") * 300 / 60
    review_cost = review_hours * Decimal("30")
    shared_cost = Decimal("12")
    total = local_cost + secondary_cost + review_cost + shared_cost
    assert (local_cost, secondary_cost, review_cost, total) == (
        Decimal("20"), Decimal("18.9"), Decimal("75"), Decimal("125.9"),
    )
    print(f"total={total:.2f} USD, submitted={total / submitted_pages:.5f} USD/page")
    print(f"finished={total / finished_pages:.5f} USD/page")
    extra_review = Decimal("150") * Decimal("0.5") / 60 * Decimal("30")
    assert extra_review == Decimal("37.50")
    print(f"150 more reviews add {extra_review:.2f} USD")


if __name__ == "__main__":
    main()
