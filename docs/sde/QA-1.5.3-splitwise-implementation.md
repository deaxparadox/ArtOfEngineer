<a id="topic-1-5-3"></a>

# 1.5.3 Splitwise implementation

Three friends split a bill of 1,001 smallest currency units. Dividing by three gives 333 units each, with two units left over. If the program discards that remainder, the recorded shares no longer explain the bill. If it rounds every share independently, it can create or lose units instead.

The next bill creates a second difficulty. Asha paid for the first meal, but Ben paid for a later expense that included Asha. Keeping both obligations forever is inconvenient; blindly overwriting the first with the second is wrong. We need exact allocation and a debt representation that combines obligations without losing their direction.

**Scope:** only [study unit 1.5.3](README.md#topic-1-5-3): a small expense-sharing ledger with equal, explicit-amount, and percentage splits; opposite-direction debt netting; balance queries; and recorded partial or full settlements. This is a hypothetical implementation exercise inspired by the problem category named in the roadmap. It does not reproduce the Splitwise product, API, internal design, or accounting policies.

**Prerequisites:** [1.5.1 Small-system implementation](QA-1.5.1-code-a-small-system-in-60-90-minutes.md#topic-1-5-1) and [1.5.2 State ownership and rejected operations](QA-1.5.2-parking-lot-implementation.md#topic-1-5-2). Basic Python dictionaries, tuples, sets, and functions are assumed. We introduce the money representation, allocation rules, signs, and settlement direction before using them in code.

**Setup:** CPython 3.13, standard library only. Partial implementation fragments use `text` fences. The complete reference is independently runnable; a short verification appendix uses its definitions. Ordinary Python code and tests call the ledger directly. Calls are sequential, inputs are ordinary built-in values, and callers do not mutate private state. Process crashes, memory exhaustion, persistence, authentication, payment execution, refunds, editing, multiple currencies, and concurrent access are outside the implementation's guarantees.

## 1.5.3.1 Define the unit before defining the classes

An **expense** records that one member paid an amount whose cost is allocated among specified members. A member's **share** is the part of that cost they should bear. The payer may also have a share, but need not be among the participants. The payer's own share creates no debt to themselves.

All amounts are ordinary integer counts of one agreed smallest unit. In a hypothetical currency with one hundred such units per displayed whole unit, 1,001 means 10.01. We do not assume every currency has that scale; the caller and this ledger must agree on the unit, and all entries in one ledger use it. This interface accepts neither decimal strings nor floating-point amounts.

Python's binary floating-point values cannot exactly represent many decimal fractions. For example, `0.1 + 0.2 == 0.3` is false under the ordinary float behavior documented by Python. Tolerating a small difference would still leave the domain question unanswered: who receives the remaining smallest unit? Integer amounts make that question explicit. Decimal arithmetic can also support appropriate designs, but still needs a scale, validation, and a rounding policy.

Member IDs here are unique, nonempty strings without surrounding whitespace. They are case-sensitive identifiers, not authenticated identities or display names. A ledger has a fixed nonempty set of members. Unknown members raise `KeyError`; malformed types raise `TypeError`; invalid values such as negative shares or inconsistent totals raise `ValueError`. Boolean values are rejected wherever an integer amount is required.

The public operations are:

| Operation | Meaning |
| --- | --- |
| `add_expense(payer, total, shares)` | Record validated explicit shares that sum exactly to the positive total |
| `add_equal(payer, total, participants)` | Construct equal shares with a deterministic remainder rule, then record them |
| `add_percent(payer, total, weights)` | Construct shares from integer percentage weights, then record them |
| `owed(debtor, creditor)` | Return the current nonnegative amount owed in that direction |
| `settle(debtor, creditor, amount)` | Record an already-agreed repayment, at most the current debt |
| `debts()` | Return sorted `(debtor, creditor, amount)` tuples for nonzero debts |

Explicit shares may include zeros. A positive bill with no participants is invalid. Payers and participants must all belong to the ledger; the split functions themselves perform arithmetic and ID-shape validation, while the ledger checks membership. Every ordinary rejection leaves stored debts unchanged. Successful recording operations return `None`; read methods expose the resulting obligations.

Recording a settlement does not send money. It states that this application's outstanding claim has been reduced by an accepted repayment. Confirming who may make that statement is a separate responsibility in a deployed system.

## 1.5.3.2 Allocate an equal split without losing the remainder

Use short IDs `A`, `B`, and `C` for Asha, Ben, and Chen. Split 1,001 among the ordered participants `("A", "B", "C")`. Integer division gives a base share of 333 and a remainder of two:

```text
1001 = 3 * 333 + 2

participant   base   extra   final share
A             333    1       334
B             333    1       334
C             333    0       333
                            ----
                            1001
```

Our contract awards one extra unit to each of the first two participants. Input order is therefore consequential and must not disappear through conversion to an unordered set. Duplicate participants are rejected rather than silently removed, because removal changes the division.

`divmod(total, count)` returns the integer quotient and remainder together. The partial allocation is:

```text
base, extra = divmod(total, len(names))
shares = {}
for index, name in enumerate(names):
    shares[name] = base + (1 if index < extra else 0)
```

`names` is the validated participant tuple. `enumerate` supplies the zero-based position that decides who receives an extra unit. No participant receives more than one extra unit because the remainder is smaller than the participant count.

The resulting shares differ by at most one unit, and their sum is exactly the total: every participant contributes the base, and exactly `extra` participants contribute one more. These are separate requirements. Giving everything to A also conserves the total, but is not an equal split under this policy.

**Try it:** split two units among A, B, and C in that order. Must every share be positive?

**Answer:** the result is `{A: 1, B: 1, C: 0}`. A positive bill can be smaller than the participant count. Zero shares are valid; forcing all shares positive would invent units or require rejecting this otherwise valid split.

## 1.5.3.3 Make percentage rounding explicit too

Percentages add a second representation choice. We accept integer **basis points**, meaning hundredths of one percentage point: 5,000 means 50%, and a complete allocation sums to 10,000. This is this exercise's input convention, not a claim about a particular product's interface. Nonnegative weights must sum exactly to 10,000.

Split 101 units with A at 50%, B at 30%, and C at 20%. Multiplying by the weights gives ideal shares of 50.5, 30.3, and 20.2. We perform that arithmetic with integers instead of creating those decimal values:

```text
name   total * weight   quotient / 10000   remainder
A      505000           50                 5000
B      303000           30                 3000
C      202000           20                 2000
```

The integer quotients sum to 100, leaving one unit to allocate. Give leftover units to the largest remainders first. A receives the unit, producing `{A: 51, B: 30, C: 20}`. Equal remainders are resolved by the input dictionary's insertion order. That order is part of this exercise's documented policy.

This method first computes each floor share, meaning the largest whole-unit share no greater than the ideal amount. It then awards at most one additional unit to selected participants. The leftover count is less than the number of participants: the sum of their fractional parts is an integer smaller than that count. A zero-weight participant has no fractional remainder and does not need an extra unit.

The partial second stage is:

```text
leftover = total - sum(shares.values())
order = sorted(names, key=lambda name: -remainders[name])
for name in order[:leftover]:
    shares[name] += 1
```

The negative key puts larger remainders first. Python's stable sorting preserves the input order for equal keys; stable means tied entries retain their relative order. The slice selects exactly the number of participants receiving extra units. This is an explicit rounding rule, not a proof that repeated bills distribute every rounding advantage fairly over time.

**Try it:** allocate one unit with weights `{A: 0, B: 5000, C: 5000}` in that insertion order.

**Answer:** B receives one unit; A and C receive zero. B and C have equal nonzero remainders, so B wins the order tie. Moving C before B changes this tied result. If long-term rotation is required, it needs additional state and another policy.

## 1.5.3.4 Trace obligations before compressing them into signs

When A pays the 1,001-unit bill, A bears their own 334-unit share. B owes A 334, and C owes A 333. Do not charge A the full total again or create a self-debt.

Next B pays a 300-unit expense with explicit shares `{A: 150, B: 150}`. A now owes B 150 for that expense. Combining the opposing A/B obligations leaves B owing A 184:

```text
first expense:    B -- 334 --> A
second expense:  A -- 150 --> B

net obligation:  B -- 184 --> A
other pair:      C -- 333 --> A
```

An arrow means “owes,” not “has paid.” **Bilateral netting** combines opposite obligations between the same two members. It does not move obligations through a third member.

A single signed entry per unordered pair prevents contradictory duplicate state. Put member IDs in lexical order, so A/B always uses key `("A", "B")`. A positive stored value means the lower ID owes the higher; a negative value means the higher owes the lower. Zero entries are removed.

For this pair, B owing A 334 is stored as `-334`. Adding A's 150-unit obligation changes it to `-184`. If A later owed B another 200, the entry would become `+16`: the debt's direction would reverse. Keep the sign convention beside the trace until it becomes familiar.

The internal update takes a debtor, creditor, and signed change to the amount owed in that direction:

```text
low, high = sorted((debtor, creditor))
key = (low, high)
delta = amount if debtor == low else -amount
updated = self._debts.get(key, 0) + delta
```

For an expense, `amount` is a positive participant share. For a repayment, it is negative because the existing obligation must shrink. The helper stores `updated` if nonzero and removes the key otherwise. It is internal: public methods establish valid members, no self-debt, and valid amounts before using it.

**Try it:** B owes A 100, then B pays a new expense entirely attributable to A for 140. What should the ledger report?

**Answer:** A owes B 40. The stored A/B value moves from `-100` to `+40`. Taking an absolute value before combining the updates would erase the information needed to discover the reversed direction.

## 1.5.3.5 Validate the whole expense before changing any pair

An explicit-share request supplies a payer, positive total, and nonempty dictionary of participant amounts. Check every participant and share, then check their sum, before applying any debt updates.

Suppose the dictionary begins with a valid B share of twenty but later names an unknown member Z. Updating B's debt while validating the first entry would partially record a request that ultimately fails. A caller receiving `KeyError` would reasonably believe nothing was accepted. Separate validation from mutation to preserve that promise.

The successful mutation loop is small:

```text
for member, share in shares.items():
    if member != payer and share:
        self._adjust(member, payer, share)
```

By the time this loop starts, the entire request is valid. A zero share contributes no obligation, and the payer's share contributes no self-debt. The total is not another debt update; it was the constraint checked against all shares.

`add_equal` and `add_percent` construct shares and delegate to this one expense method. They do not each reimplement the ledger update. This boundary separates allocation policy from accounting state: the arithmetic helpers can be tested independently, while every valid expense enters through the same checks.

The book retains aggregated obligations, not references to input dictionaries. Changing a caller's share dictionary afterward therefore does not rewrite recorded debt. The design also deliberately retains no expense history; we will examine that limitation after the runnable core.

## 1.5.3.6 Reduce debt in the direction of repayment

Continue our example: B owes A 184, and C owes A 333. Chen repays A 100, so C should now owe A 233. Record the settlement as `settle("C", "A", 100)`.

The public method validates both members, rejects a self-settlement, validates a positive integer amount, and checks the directed outstanding debt. Overpayment is rejected rather than silently creating a reverse obligation. Only then does it call `_adjust(debtor, creditor, -amount)`.

```text
before: C -- 333 --> A
repay:  C -- 100 --> A   recorded payment
change: reduce C's debt by 100
after:  C -- 233 --> A
```

The two arrows describe different events; the labels matter. An expense establishes who should bear a cost, while a repayment reduces an existing outstanding claim. Adding the repayment as another expense with the same debtor would increase the debt instead.

`owed("A", "C")` now returns zero, while `owed("C", "A")` returns 233. Querying a known member against themselves returns zero. Settlement to oneself remains an error because it cannot reduce a genuine pair obligation.

**Try it:** B owes A 184. What happens if A records a repayment of fifty to B?

**Answer:** rejection with unchanged debts. The current A-to-B obligation is zero. Allowing the opposite-direction payment under this API would create another kind of transaction, not settle the specified outstanding debt.

## 1.5.3.7 Assemble and run the reference implementation

Save this complete program as `expense_book.py`, then run `python3 expense_book.py`. The validation helpers reject unsupported types before operations such as membership or arithmetic. `_names` preserves participant order while rejecting duplicates. `_amount` permits zero only when validating a share or weight.

The tests use the `unittest` methods introduced in 1.5.1. They check exact example results, reversed debt direction, invalid requests with unchanged state, settlement limits, input independence, and whole-group conservation. The group check computes member positions from the worked scenario, providing an expectation beyond merely checking that every stored pair has two ends.

```python
import unittest


def _amount(value, allow_zero=False):
    if type(value) is not int:
        raise TypeError("amount must be an integer")
    if value < 0 or (value == 0 and not allow_zero):
        raise ValueError("invalid amount")


def _names(values):
    if type(values) not in (list, tuple):
        raise TypeError("members must be a list or tuple")
    if not values:
        raise ValueError("members must not be empty")
    seen = set()
    for name in values:
        if type(name) is not str:
            raise TypeError("member ID must be a string")
        if not name or name != name.strip() or name in seen:
            raise ValueError("blank, padded, or duplicate member ID")
        seen.add(name)
    return tuple(values)


def split_equal(total, participants):
    _amount(total)
    names = _names(participants)
    base, extra = divmod(total, len(names))
    return {name: base + (1 if index < extra else 0)
            for index, name in enumerate(names)}


def split_percent(total, weights):
    _amount(total)
    if type(weights) is not dict:
        raise TypeError("weights must be a dictionary")
    names = _names(tuple(weights))
    for weight in weights.values():
        _amount(weight, allow_zero=True)
    if sum(weights.values()) != 10000:
        raise ValueError("weights must total 10000")
    shares = {}
    remainders = {}
    for name in names:
        shares[name], remainders[name] = divmod(
            total * weights[name], 10000
        )
    leftover = total - sum(shares.values())
    order = sorted(names, key=lambda name: -remainders[name])
    for name in order[:leftover]:
        shares[name] += 1
    return shares


class ExpenseBook:
    def __init__(self, members):
        self._members = set(_names(members))
        self._debts = {}

    def _person(self, member):
        if type(member) is not str:
            raise TypeError("member ID must be a string")
        if member not in self._members:
            raise KeyError(member)

    def _adjust(self, debtor, creditor, amount):
        low, high = sorted((debtor, creditor))
        key = (low, high)
        delta = amount if debtor == low else -amount
        updated = self._debts.get(key, 0) + delta
        if updated:
            self._debts[key] = updated
        else:
            self._debts.pop(key, None)

    def add_expense(self, payer, total, shares):
        self._person(payer)
        _amount(total)
        if type(shares) is not dict:
            raise TypeError("shares must be a dictionary")
        if not shares:
            raise ValueError("shares must not be empty")
        for member, share in shares.items():
            self._person(member)
            _amount(share, allow_zero=True)
        if sum(shares.values()) != total:
            raise ValueError("shares must sum to total")
        for member, share in shares.items():
            if member != payer and share:
                self._adjust(member, payer, share)

    def add_equal(self, payer, total, participants):
        self.add_expense(payer, total, split_equal(total, participants))

    def add_percent(self, payer, total, weights):
        self.add_expense(payer, total, split_percent(total, weights))

    def owed(self, debtor, creditor):
        self._person(debtor)
        self._person(creditor)
        if debtor == creditor:
            return 0
        low, high = sorted((debtor, creditor))
        balance = self._debts.get((low, high), 0)
        return max(0, balance if debtor == low else -balance)

    def settle(self, debtor, creditor, amount):
        self._person(debtor)
        self._person(creditor)
        if debtor == creditor:
            raise ValueError("cannot settle with yourself")
        _amount(amount)
        if amount > self.owed(debtor, creditor):
            raise ValueError("repayment exceeds debt")
        self._adjust(debtor, creditor, -amount)

    def debts(self):
        rows = []
        for (low, high), balance in self._debts.items():
            if balance > 0:
                rows.append((low, high, balance))
            else:
                rows.append((high, low, -balance))
        return tuple(sorted(rows))


class ExpenseBookTests(unittest.TestCase):
    def test_equal_remainders(self):
        self.assertEqual(split_equal(1001, ("A", "B", "C")),
                         {"A": 334, "B": 334, "C": 333})
        self.assertEqual(split_equal(2, ("A", "B", "C")),
                         {"A": 1, "B": 1, "C": 0})

    def test_percentage_remainders_and_ties(self):
        self.assertEqual(split_percent(101, {"A": 5000, "B": 3000,
                                            "C": 2000}),
                         {"A": 51, "B": 30, "C": 20})
        self.assertEqual(split_percent(1, {"A": 0, "B": 5000,
                                          "C": 5000}),
                         {"A": 0, "B": 1, "C": 0})
        self.assertEqual(split_percent(1, {"C": 5000, "B": 5000}),
                         {"C": 1, "B": 0})

    def test_worked_expenses_and_partial_settlement(self):
        book = ExpenseBook(["A", "B", "C"])
        book.add_equal("A", 1001, ["A", "B", "C"])
        self.assertEqual(book.debts(), (("B", "A", 334),
                                       ("C", "A", 333)))
        book.add_expense("B", 300, {"A": 150, "B": 150})
        book.settle("C", "A", 100)
        self.assertEqual(book.debts(), (("B", "A", 184),
                                       ("C", "A", 233)))
        self.assertEqual(book.owed("A", "C"), 0)
        book.settle("B", "A", 184)
        self.assertEqual(book.debts(), (("C", "A", 233),))

    def test_opposite_debts_cancel_and_reverse(self):
        book = ExpenseBook(["A", "B"])
        book.add_expense("A", 100, {"B": 100})
        book.add_expense("B", 140, {"A": 140})
        self.assertEqual(book.debts(), (("A", "B", 40),))
        self.assertEqual(book.owed("B", "A"), 0)
        book.settle("A", "B", 40)
        self.assertEqual(book.debts(), ())
        self.assertEqual(book.owed("A", "A"), 0)

    def test_invalid_expenses_preserve_state(self):
        book = ExpenseBook(["A", "B"])
        book.add_expense("A", 10, {"B": 10})
        before = book.debts()
        cases = [("Z", 10, {"B": 10}, KeyError),
                 ("A", True, {"B": 1}, TypeError),
                 ("A", 0, {"B": 0}, ValueError),
                 ("A", 100, {"B": 20, "Z": 80}, KeyError),
                 ("A", 10, {"B": -1, "A": 11}, ValueError),
                 ("A", 10, {"B": 10.0}, TypeError),
                 ("A", 10, {"B": 9}, ValueError),
                 ("A", 10, {}, ValueError),
                 ("A", 10, [], TypeError)]
        for payer, total, shares, error in cases:
            with self.subTest(payer=payer, shares=shares):
                with self.assertRaises(error):
                    book.add_expense(payer, total, shares)
                self.assertEqual(book.debts(), before)

    def test_invalid_splits_and_member_configuration(self):
        calls = [
            (lambda: split_equal(10, []), ValueError),
            (lambda: split_equal(10, ["A", "A"]), ValueError),
            (lambda: split_equal(10, [" A"]), ValueError),
            (lambda: split_equal(10, [1]), TypeError),
            (lambda: split_percent(10, {"A": 9999}), ValueError),
            (lambda: split_percent(10, {"A": True}), TypeError),
            (lambda: split_percent(10, {"A": -1, "B": 10001}),
             ValueError),
            (lambda: ExpenseBook([]), ValueError),
            (lambda: ExpenseBook(["A", "A"]), ValueError),
        ]
        for call, error in calls:
            with self.subTest(call=call):
                with self.assertRaises(error):
                    call()

    def test_invalid_settlements_preserve_state(self):
        book = ExpenseBook(["A", "B"])
        book.add_expense("A", 100, {"B": 100})
        before = book.debts()
        cases = [("B", "A", 101, ValueError),
                 ("A", "B", 1, ValueError),
                 ("B", "B", 1, ValueError),
                 ("Z", "A", 1, KeyError),
                 ("B", "A", True, TypeError),
                 ("B", "A", 0, ValueError),
                 ("B", "A", -1, ValueError)]
        for debtor, creditor, amount, error in cases:
            with self.subTest(debtor=debtor, amount=amount):
                with self.assertRaises(error):
                    book.settle(debtor, creditor, amount)
                self.assertEqual(book.debts(), before)

    def test_percentage_recording_and_input_independence(self):
        members = ["A", "B", "C"]
        book = ExpenseBook(members)
        members.clear()
        weights = {"A": 5000, "B": 3000, "C": 2000}
        book.add_percent("A", 101, weights)
        snapshot = book.debts()
        weights.clear()
        self.assertEqual(snapshot, (("B", "A", 30),
                                    ("C", "A", 20)))
        shares = {"B": 10}
        book.add_expense("A", 10, shares)
        shares["B"] = 999
        self.assertEqual(book.owed("B", "A"), 40)
        self.assertEqual(snapshot, (("B", "A", 30),
                                    ("C", "A", 20)))
        self.assertEqual(ExpenseBook(["A", "B"]).debts(), ())

    def test_group_positions_match_worked_scenario(self):
        book = ExpenseBook(["A", "B", "C"])
        book.add_equal("A", 1001, ["A", "B", "C"])
        book.add_expense("B", 300, {"A": 150, "B": 150})
        book.settle("C", "A", 100)
        net = {"A": 0, "B": 0, "C": 0}
        for debtor, creditor, amount in book.debts():
            net[debtor] -= amount
            net[creditor] += amount
        self.assertEqual(net, {"A": 417, "B": -184, "C": -233})
        self.assertEqual(sum(net.values()), 0)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports nine tests and `OK`; elapsed time and formatting may vary. Those tests cover the public interactions without mocks. They do not establish that any real payment happened or that this aggregate-only ledger can reconstruct historical expenses.

## 1.5.3.8 Defend what is conserved, and what has been discarded

There are two different conservation checks. An expense's shares must sum to its total. Separately, each outstanding pair contributes an equal negative position to its debtor and positive position to its creditor, so group positions sum to zero. Here a **net position** is the amount a member is owed minus what they owe in the current outstanding ledger; it is not their bank balance or total wealth.

In the worked scenario, A is owed 417 after C's repayment; B owes 184 and C owes 233. The positions are therefore `+417`, `-184`, and `-233`. Their sum is zero. A repayment reduces the creditor's remaining claim and brings the debtor's outstanding position closer to zero. It does not erase the historical fact that someone originally paid a bill.

Zero-sum positions alone do not prove an expense was correct. Omitting a participant or charging the wrong member could still produce balanced pairs. That is why the tests also check exact shares, worked obligations, and rejection before mutation.

**Bilateral netting is not group-wide debt simplification.** If A owes B 100 and B owes C 100, this ledger retains both pairs. B's net position is zero, but B still appears in two bilateral obligations. Replacing them with A owing C 100 preserves member net positions while changing who owes whom. Such rewriting is a separate policy and may require agreement about permissible counterparties. Our reference does not perform it or claim a minimum number of transfers.

Let `k` be the participant count and `e` the number of stored nonzero pairs. Under the usual expected hash-table model with bounded-size IDs and integers, equal allocation and explicit-expense validation/update take O(k) work. Percentage allocation sorts remainders, adding O(k log k) work. A directional query or settlement has expected constant dictionary work. Reporting debts sorts `e` rows, adding O(e log e) work and O(e) result space; dictionary traversal also depends on its retained layout. The ledger can retain up to one entry per member pair, plus member IDs. Arbitrarily long IDs and large integers add string and arithmetic costs. These are model-based bounds, not measured performance claims.

Aggregates discard information. You cannot identify which meal caused an amount, distinguish two identical bills, or safely edit one old expense using only the current pair balances. A durable design can retain accepted expense and settlement records and derive or reconcile aggregates from that history. This is a future responsibility, not an audit guarantee supplied by `_debts`.

Retries expose the same boundary. Recording the same expense twice doubles its effect. A second partial-settlement request can also reduce debt again if enough remains. A production request identity must distinguish a retry of one logical command from a legitimate second command, and acceptance must be coordinated with the durable mutation. Merely checking a separate in-memory “seen” set is not a crash-safe solution.

Sequential validation-before-update protects ordinary rejected requests, not concurrent or interrupted execution. Two calls can overwrite pair updates, and a crash during an expense's multiple pair changes can leave a partial result in a different storage design. Transactions, concurrency control, recovery, authorization, and payment reconciliation each need their own evidence. An integer amount by itself provides none of those guarantees.

## 1.5.3.9 Practice a change that tests the representation

**Try it:** A owes B 40. A then pays a new bill of 90, split explicitly as `{A: 30, B: 60}`. Predict the new directed debt, explain the signed update, and decide whether a subsequent repayment of 25 by B to A should succeed.

**Answer:** B owes A 20. The original A/B entry was `+40`; B's new share adds `-60`, leaving `-20`. A's own share creates no self-debt. A repayment of 25 from B to A exceeds the remaining twenty-unit claim and must be rejected without changing the ledger. A valid repayment of twenty would remove the pair entirely.

For a larger independent exercise, add an expense-preview operation that validates and returns shares without changing debts. Reuse the allocation and membership rules; do not simulate preview by recording and trying to undo a bill. An inverse update can accidentally interact with other changes, and a rejected preview should have no business effect to reverse in the first place.

**Solution direction:** construct shares with the selected split function, apply the same payer/member/total validation through a pure validation helper, and return a copied immutable representation such as a tuple of `(member, share)` pairs. Refactor recording to use that validator too. Check that an existing debt snapshot is unchanged after successful and rejected previews. This variation is not implemented in the reference.

A shared-expense ledger starts with deciding where every unit belongs. Exact allocation, directed netting, and validated settlement then describe different changes to one coherent state. Preserve those distinctions, and balanced arithmetic becomes an explanation rather than a reassuring coincidence.

## Verification appendix: exercise the rounding boundaries

After loading the reference definitions, the following independently checks 1,400 equal-allocation cases and 6,666 three-participant percentage cases. It checks conservation, whole-unit bounds around the ideal share, and zero-weight behavior. The worked tests above establish the chosen tie policy; this finite check does not prove it for all inputs or assess long-term rounding fairness.

```python
for total in range(1, 201):
    for count in range(1, 8):
        names = tuple(str(index) for index in range(count))
        shares = split_equal(total, names)
        assert sum(shares.values()) == total
        assert max(shares.values()) - min(shares.values()) <= 1

for total in range(1, 102):
    for first in range(11):
        for second in range(11 - first):
            weights = {"A": first * 1000, "B": second * 1000,
                       "C": (10 - first - second) * 1000}
            shares = split_percent(total, weights)
            assert sum(shares.values()) == total
            for name, weight in weights.items():
                product = total * weight
                floor = product // 10000
                ceiling = (product + 9999) // 10000
                assert floor <= shares[name] <= ceiling
                if weight == 0:
                    assert shares[name] == 0
```

## Sources

- Python Software Foundation, [Python 3.13: Floating-Point Arithmetic: Issues and Limitations](https://docs.python.org/3.13/tutorial/floatingpoint.html). Supports binary approximation of decimal fractions and the need to distinguish displayed decimals from stored float values. The integer-unit and remainder policies are choices developed for this exercise.
- Python Software Foundation, [Python 3.13: Built-in Functions](https://docs.python.org/3.13/library/functions.html#divmod), `divmod`, `enumerate`, and `sorted`. Supports quotient/remainder calculation, indexed traversal, key-based sorting, and stable handling of equal sort keys.
- Python Software Foundation, [Python 3.13: Built-in Types](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict), dictionary operations, ordering, integer behavior, and sequence comparison. Supports insertion-order tie input, canonical pair ordering, missing-key defaults, and zero-entry removal. Complexity statements use the explicitly qualified hash-table model rather than a language-level worst-case guarantee.
- Python Software Foundation, [Python 3.13: `unittest` — Unit testing framework](https://docs.python.org/3.13/library/unittest.html#unittest.TestCase.assertRaises), including subtests. Supports the executable focused tests and assertions for specific rejected-request failures.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all nine unittest tests passed. The appendix also passed 1,400 equal-allocation and 6,666 percentage-allocation checks for conservation and whole-unit bounds, including zero-weight behavior. The illustrative floating-point comparison was reproduced. Focused tests cover the worked debt trace, direction reversal, partial and full settlement, invalid requests with unchanged state, percentage tie ordering, member and input independence, and expected group positions. All four primary sources were inspected and returned HTTP 200; supplied URL fragments were checked. Relative links and anchors, numbering, ASCII diagram widths, whitespace, and README links to all twenty-six QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No actual product integration, payment, database transaction, concurrent execution, crash recovery, performance benchmark, group-wide simplification, or preview variation was implemented or tested; the text makes no claim of those guarantees.

Verified on: 2026-12-09
