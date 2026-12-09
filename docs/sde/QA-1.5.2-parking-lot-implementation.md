<a id="topic-1-5-2"></a>

# 1.5.2 Parking-lot implementation

A car arrives at a lot with an empty large space and an empty medium space. Your program assigns the first empty space it encounters: the large one. A van arrives next and is rejected, even though the car could have used the medium space. “Find an empty space” was executable, but it did not express the allocation rule the system needed.

Now consider the exit. Yesterday's ticket referred to space thirty. That space has since been assigned to another driver. If an exit command merely clears the space named on any ticket, replaying the old ticket removes the new driver's occupancy. Correct allocation and correct release both require a precise account of what is currently active.

**Scope:** only [study unit 1.5.2](README.md#topic-1-5-2): a runnable in-memory parking lot with vehicle compatibility, deterministic allocation, active tickets, departure, and failure checks. This is a hypothetical machine-coding exercise, not a description of a commercial parking system. Billing, reservations, payment, physical gates, multiple floors, persistence, and concurrent callers are excluded from the implementation. We examine how some of those requirements would change the design after establishing its local behavior.

**Prerequisites:** [1.5.1 Building a small system](QA-1.5.1-code-a-small-system-in-60-90-minutes.md#topic-1-5-1), including frozen data classes, dictionaries, instance-owned state, and `unittest`; [1.4.3 Correctness and complexity](QA-1.4.3-explain-correctness-complexity-and-edge-cases.md#topic-1-4-3). We develop the allocation scan and ticket lifecycle here rather than assuming parking-domain knowledge.

**Setup:** CPython 3.13, standard library only. Guided fragments use `text` fences and are incomplete unless explicitly assembled. The complete Python reference is self-contained. Ordinary Python code and tests call this synchronous object directly; no frontend or service calls it. Calls are sequential, inputs are ordinary built-in values, and callers neither mutate private state nor deliberately bypass frozen-record protections. Process failure and resource exhaustion are outside the guarantees. A ticket number is meaningful only within the particular lot instance that issued it.

## 1.5.2.1 Agree on fit, identity, and observable results

First define a **space** as one physical location that can hold at most one vehicle. A **vehicle kind** describes the minimum space size that a vehicle needs in this exercise. A **ticket** records one successful admission; it identifies a particular occupancy, rather than naming the space for all time.

We choose this compatibility policy:

| Vehicle kind | Small space | Medium space | Large space |
| --- | --- | --- | --- |
| `motorcycle` | Fits | Fits | Fits |
| `car` | Does not fit | Fits | Fits |
| `van` | Does not fit | Does not fit | Fits |

These labels are our simplified rules, not physical dimensions or a regulatory standard. Each vehicle occupies exactly one space. From the available compatible spaces, choose the smallest size; among equal sizes, choose the lowest space ID. A lower numerical ID does not outrank a better size fit.

The constructor accepts an ordinary dictionary mapping positive integer space IDs to the strings `small`, `medium`, or `large`. An empty dictionary is a valid zero-capacity lot. The object copies the configuration, so later changes to the caller's dictionary do not change the lot. Dictionary keys already identify distinct entries; the constructor cannot discover duplicate keys discarded while a dictionary was being built.

The public contract is compact:

| Operation | Result | Expected rejection |
| --- | --- | --- |
| `park(plate, vehicle_kind)` | New frozen ticket for the chosen space | Invalid input, duplicate active plate, or no compatible free space |
| `leave(ticket_id)` | Remove that active admission and return its ticket | Invalid ID or ID that is not active |
| `active_tickets()` | Tuple of current tickets in admission order | No ordinary validation failure |

A plate is a nonempty string after trimming surrounding whitespace. Comparison is case-sensitive: `CAR1` and `car1` are different strings under this exercise's policy. No claim is made about real registration formats or authentic vehicle identity. The same normalized plate cannot be active twice, but it can return after departure, even with a different supplied kind. This system trusts the supplied kind; it does not inspect a vehicle.

Non-string plates or kinds raise `TypeError`. Blank plates and unknown kind strings raise `ValueError`; kind labels must match exactly. A duplicate active plate raises `ValueError` before allocation. A well-formed admission with no compatible free space raises our domain-specific `NoSpaceError`. That error means *no suitable space*, which can occur while smaller spaces are still empty.

IDs must be ordinary positive integers; Boolean values are rejected. Wrong types raise `TypeError`, nonpositive integers raise `ValueError`, and an unknown or already-released positive ticket ID raises `KeyError`. Every ordinary rejected command leaves active tickets and the next ticket number unchanged. Successful ticket numbers start at one and increase without reuse during this instance's lifetime.

**Try it:** a car is rejected while two small spaces are empty. Is the lot's capacity count necessarily wrong?

**Answer:** no. Total vacancy and compatible vacancy are different. Under the table above, neither small space can accept a car. A single total-free counter cannot answer every vehicle's admission question.

## 1.5.2.2 Discover the allocation rule on a concrete inventory

Take the configuration `{10: "large", 20: "small", 30: "medium"}`. A first-free scan follows insertion order and gives a car space ten. The immediately following van then has no usable space. Assigning the car to thirty would have left ten available. This example motivates the agreed smallest-fitting policy without claiming knowledge of future arrivals.

Represent sizes as ranks: small is zero, medium is one, and large is two. Give motorcycle, car, and van the corresponding minimum required ranks. A candidate fits when its rank is at least the vehicle's required rank.

For a car, the scan proceeds as follows:

```text
space   rank   required   compatible?   best after step
10      2      1          yes           (2, 10)
20      0      1          no            (2, 10)
30      1      1          yes           (1, 30)
```

Each pair contains size rank first and space ID second. Compare pairs by size, then ID. Python tuple comparison follows that left-to-right ordering for these integer pairs. The final pair `(1, 30)` wins even though ten is the lower ID. On equal ranks, the lower ID wins instead.

We retain only the best candidate so far. Sorting all candidates would also implement the policy, but the task only needs their minimum. A scan can improve the retained candidate whenever it sees a smaller qualifying pair. If no candidate ever qualifies, admission fails without changing occupancy.

The partial selection fragment is:

```text
best = None
for spot_id, rank in self._spots.items():
    if spot_id in occupied or rank < required:
        continue
    candidate = (rank, spot_id)
    if best is None or candidate < best:
        best = candidate
```

`occupied` is the set of space IDs currently in use. `continue` skips an unusable space and examines the next entry. `None` means no compatible free candidate has been found yet; it is not a possible pair. After the first candidate, comparing pairs selects exactly the promised priority.

Before formalizing the scan, try changing the input order. If space thirty appears first, it immediately becomes best. Space ten cannot displace it because `(2, 10)` is greater than `(1, 30)`. The result depends on the policy, not dictionary order.

The scan's invariant is now familiar: after inspecting any prefix of the inventory, `best` is the minimum compatible free pair in that prefix, or `None` if the prefix has none. Skipping an unusable entry preserves it; comparing a qualifying entry with the previous best extends it. At the end, the prefix is the complete inventory, so the retained pair is the required choice.

**Try it:** medium spaces have IDs nine and two, and a large space has ID one. All are free. Where does a car go?

**Answer:** medium space two. Size rank comes first, so large space one loses. Medium space two wins the equal-size tie against medium space nine.

## 1.5.2.3 Let active admissions be the source of occupancy

We need fixed configuration and changing admissions. Store configuration in `_spots`, mapping space IDs to their ranks. Store current tickets in `_active`, mapping ticket IDs to frozen ticket records. Keep `_next_ticket` as the next admission number.

A ticket contains four fields: its admission ID, normalized plate, vehicle kind, and space ID. The record definition is a partial fragment:

```text
@dataclass(frozen=True)
class Ticket:
    ticket_id: int
    plate: str
    vehicle_kind: str
    spot_id: int
```

As in 1.5.1, the data class generates initialization and field-based equality. Its annotations describe fields without validating input types. `frozen=True` blocks ordinary field reassignment, but is not protection against deliberately hostile Python code. Here the record's fields are integers and strings, avoiding mutable nested payloads.

Do we also need an occupied flag on every space, a plate-to-ticket map, and a free-space counter? They would speed up some questions, but each adds another representation that must agree with the tickets. Start with one authority. During admission, scan active tickets to reject a duplicate plate and collect occupied space IDs:

```text
occupied = set()
for ticket in self._active.values():
    if ticket.plate == plate:
        raise ValueError("plate already parked")
    occupied.add(ticket.spot_id)
```

The set supports membership checks during the inventory scan. It is temporary derived state, discarded after the call. No later operation has to repair it when a vehicle leaves.

Trace the resulting lifecycle on our three spaces:

```text
command                  ticket   assigned   active spaces
park CAR1, car           1        30         30
park BIKE1, motorcycle   2        20         20, 30
park VAN1, van           3        10         10, 20, 30
park CAR2, car           error    none       10, 20, 30
leave 1                  1        released   10, 20
park CAR2, car           4        30         10, 20, 30
leave 1                  error    none       10, 20, 30
```

The failed fourth command consumes no ticket number. The final command cannot release CAR2, even though ticket one formerly named its space. Occupancy belongs to active admission four now.

Tickets two, three, and four remain in admission order. `_active` is a Python dictionary, whose insertion order is documented. Removing ticket one does not reorder the others. `active_tickets()` materializes its current values as a tuple, providing a snapshot of frozen records rather than exposing the dictionary.

## 1.5.2.4 Validate first, then commit the admission

A small helper, `_rank`, turns a validated label into its integer rank. It receives the relevant label table so the same validation logic handles both configuration sizes and incoming vehicle kinds. A second helper, `_positive_id`, implements the ordinary-positive-integer policy. These helpers enforce shared boundary rules; they do not choose a space or change occupancy.

`park` first validates and trims the plate, then validates the vehicle kind, then rejects any duplicate plate. Only after deriving occupancy and selecting a space does it construct a ticket. The successful tail is:

```text
if best is None:
    raise NoSpaceError("no compatible free space")
ticket = Ticket(self._next_ticket, plate,
                vehicle_kind, best[1])
self._active[ticket.ticket_id] = ticket
self._next_ticket += 1
return ticket
```

`best[1]` is the selected space ID; the first pair element was the ranking aid. `NoSpaceError` is an exception class derived from `Exception`. Giving it a distinct type lets a caller distinguish capacity rejection from an invalid request without parsing error-message text.

The first assignment to active business state occurs only after all normal admission rejections. Consequently, a full-lot failure cannot reserve a space, create a ticket, or consume a number. This reasoning assumes ordinary execution, not a process crash between assignments or an allocation failure.

Departure needs less code because it uses the active ticket ID directly:

```text
def leave(self, ticket_id):
    _positive_id(ticket_id)
    return self._active.pop(ticket_id)
```

Dictionary `pop` returns and removes an existing value; without a default, it raises `KeyError` for a missing key. Removing the active admission automatically makes its space absent from the next admission's derived occupied set. There is no separate occupied flag to clear.

Contrast that with a tempting exit design that accepts a ticket record and unconditionally clears `ticket.spot_id`. A frozen old record can still be stale. Its immutability says its fields did not change, not that its admission remains active. Looking up the active admission is what rejects reuse of a released ticket.

**Try it:** does removing a ticket from `_active` invalidate a previously returned tuple containing that ticket?

**Answer:** it does not change the tuple. That tuple describes the admissions active at the earlier read. A fresh `active_tickets()` returns the current set. A snapshot is historical information, not authority to release a space.

## 1.5.2.5 Run the complete implementation and focused checks

Save the following self-contained program as `parking_lot.py` and run `python3 parking_lot.py`. It uses no third-party packages. The constructor validates and copies inventory into ranks. The complete `park` method assembles the normalization, duplicate check, occupancy derivation, candidate scan, and successful commit just developed.

The tests check the promises at public boundaries. The lifecycle test verifies ticket numbering after capacity rejection and stale departure after reuse. Separate tests check equal-size ties, a smaller empty space that cannot admit a van, and duplicate normalized plates. Failure checks compare snapshots before and after rejection rather than accepting an exception as sufficient evidence.

```python
from dataclasses import dataclass, FrozenInstanceError
import unittest


SPOT_RANK = {"small": 0, "medium": 1, "large": 2}
VEHICLE_RANK = {"motorcycle": 0, "car": 1, "van": 2}


def _rank(label, table):
    if type(label) is not str:
        raise TypeError("kind must be a string")
    if label not in table:
        raise ValueError("unknown kind")
    return table[label]


def _positive_id(value):
    if type(value) is not int:
        raise TypeError("ID must be an integer")
    if value <= 0:
        raise ValueError("ID must be positive")


class NoSpaceError(Exception):
    pass


@dataclass(frozen=True)
class Ticket:
    ticket_id: int
    plate: str
    vehicle_kind: str
    spot_id: int


class ParkingLot:
    def __init__(self, spots):
        if type(spots) is not dict:
            raise TypeError("spots must be a dictionary")
        self._spots = {}
        for spot_id, size in spots.items():
            _positive_id(spot_id)
            self._spots[spot_id] = _rank(size, SPOT_RANK)
        self._active = {}
        self._next_ticket = 1

    def park(self, plate, vehicle_kind):
        if type(plate) is not str:
            raise TypeError("plate must be a string")
        plate = plate.strip()
        if not plate:
            raise ValueError("plate must not be blank")
        required = _rank(vehicle_kind, VEHICLE_RANK)
        occupied = set()
        for ticket in self._active.values():
            if ticket.plate == plate:
                raise ValueError("plate already parked")
            occupied.add(ticket.spot_id)
        best = None
        for spot_id, rank in self._spots.items():
            if spot_id in occupied or rank < required:
                continue
            candidate = (rank, spot_id)
            if best is None or candidate < best:
                best = candidate
        if best is None:
            raise NoSpaceError("no compatible free space")
        ticket = Ticket(self._next_ticket, plate,
                        vehicle_kind, best[1])
        self._active[ticket.ticket_id] = ticket
        self._next_ticket += 1
        return ticket

    def leave(self, ticket_id):
        _positive_id(ticket_id)
        return self._active.pop(ticket_id)

    def active_tickets(self):
        return tuple(self._active.values())


class ParkingLotTests(unittest.TestCase):
    def test_lifecycle_full_lot_and_stale_ticket(self):
        lot = ParkingLot({10: "large", 20: "small", 30: "medium"})
        first = lot.park("CAR1", "car")
        bike = lot.park("BIKE1", "motorcycle")
        van = lot.park("VAN1", "van")
        self.assertEqual((first.spot_id, bike.spot_id, van.spot_id),
                         (30, 20, 10))
        before = lot.active_tickets()
        with self.assertRaises(NoSpaceError):
            lot.park("CAR2", "car")
        self.assertEqual(lot.active_tickets(), before)
        self.assertEqual(lot.leave(first.ticket_id), first)
        next_car = lot.park("CAR2", "car")
        self.assertEqual(next_car, Ticket(4, "CAR2", "car", 30))
        with self.assertRaises(KeyError):
            lot.leave(first.ticket_id)
        self.assertEqual(lot.active_tickets(), (bike, van, next_car))

    def test_ties_fallback_and_incompatible_vacancy(self):
        lot = ParkingLot({9: "medium", 2: "medium", 1: "large"})
        self.assertEqual(lot.park("C", "car").spot_id, 2)
        self.assertEqual(lot.park("M", "motorcycle").spot_id, 9)
        self.assertEqual(lot.park("V", "van").spot_id, 1)
        small = ParkingLot({1: "small"})
        with self.assertRaises(NoSpaceError):
            small.park("V", "van")
        self.assertEqual(small.active_tickets(), ())
        self.assertEqual(small.park("M", "motorcycle").ticket_id, 1)

    def test_duplicate_plate_and_return_after_departure(self):
        lot = ParkingLot({1: "medium", 2: "medium"})
        first = lot.park("  CAR1  ", "car")
        self.assertEqual(first.plate, "CAR1")
        with self.assertRaises(ValueError):
            lot.park("CAR1", "car")
        self.assertEqual(lot.active_tickets(), (first,))
        lot.leave(first.ticket_id)
        second = lot.park("CAR1", "car")
        self.assertEqual(second.ticket_id, 2)
        self.assertEqual(second.spot_id, 1)

    def test_invalid_admissions_do_not_mutate_or_consume_ids(self):
        lot = ParkingLot({1: "large"})
        cases = [(None, "car", TypeError), (7, "car", TypeError),
                 (" \t", "car", ValueError), ("", "car", ValueError),
                 ("C", None, TypeError), ("C", 1, TypeError),
                 ("C", "CAR", ValueError), ("C", "bus", ValueError)]
        for plate, kind, error in cases:
            with self.subTest(plate=plate, kind=kind):
                with self.assertRaises(error):
                    lot.park(plate, kind)
                self.assertEqual(lot.active_tickets(), ())
        self.assertEqual(lot.park("C", "car").ticket_id, 1)

    def test_invalid_departures_preserve_active_ticket(self):
        lot = ParkingLot({1: "medium"})
        ticket = lot.park("C", "car")
        cases = [(True, TypeError), (1.0, TypeError),
                 ("1", TypeError), (None, TypeError),
                 (0, ValueError), (-1, ValueError), (99, KeyError)]
        for ticket_id, error in cases:
            with self.subTest(ticket_id=ticket_id):
                with self.assertRaises(error):
                    lot.leave(ticket_id)
                self.assertEqual(lot.active_tickets(), (ticket,))
        self.assertEqual(lot.leave(1), ticket)

    def test_configuration_validation(self):
        cases = [(None, TypeError), ([], TypeError),
                 ({True: "small"}, TypeError),
                 ({0: "small"}, ValueError),
                 ({"1": "small"}, TypeError),
                 ({1: None}, TypeError), ({1: "tiny"}, ValueError)]
        for config, error in cases:
            with self.subTest(config=config):
                with self.assertRaises(error):
                    ParkingLot(config)

    def test_empty_lot_snapshots_and_instance_isolation(self):
        empty = ParkingLot({})
        self.assertEqual(empty.active_tickets(), ())
        with self.assertRaises(NoSpaceError):
            empty.park("C", "car")
        config = {1: "medium"}
        lot = ParkingLot(config)
        config.clear()
        ticket = lot.park("C", "car")
        snapshot = lot.active_tickets()
        with self.assertRaises(FrozenInstanceError):
            ticket.spot_id = 99
        lot.leave(ticket.ticket_id)
        self.assertEqual(snapshot, (ticket,))
        self.assertEqual(lot.active_tickets(), ())
        other = ParkingLot({1: "small"})
        self.assertEqual(other.park("M", "motorcycle").ticket_id, 1)


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports seven tests and `OK`; timing and output formatting can vary. This suite tests local public behavior without mocks. It is not evidence of physical-space occupancy, safe payment processing, crash recovery, or concurrent admission.

## 1.5.2.6 Check the guarantees and locate their boundaries

An active ticket must refer to a configured compatible space. No two active tickets may share a space or a normalized plate, and each active map key must equal its ticket's ID. The next ticket number must exceed every previously issued number, including those already released. These invariants explain why the implementation works, rather than merely describing a successful demonstration.

The empty lot satisfies them. An admission rejects a duplicate plate, builds the occupied set from all current tickets, and selects only a compatible space absent from that set. It inserts one valid ticket with a fresh ID. Departure removes an existing ticket and cannot create a duplicate or incompatible assignment. Neither reads nor rejected commands change the active map. The argument relies on sequential calls and cooperative callers; private dictionaries and module-level rank tables are implementation state, not public mutation interfaces.

Let `s` be the number of configured spaces and `a` the number of active tickets. Under the ordinary hash-table model with bounded-size IDs and bounded-length labels and plates, admission scans `a` tickets and `s` spaces: O(a + s) time, with O(a) temporary occupied-set space. Departure has expected constant dictionary work. Listing materializes `a` record references and needs O(a) result space; its traversal cost also depends on the underlying dictionary layout, so output size alone is not an unconditional runtime guarantee. With unbounded input plate length `p`, account for trimming and string comparison costs too; do not claim admission time is independent of its text inputs. Retained storage includes O(s + a) entries plus retained plate text. These are analytical costs, not benchmarks or worst-case dictionary guarantees.

A plate index would make duplicate detection cheaper; free-space indexes could avoid the inventory scan. But maintaining several indexes makes every admission and departure responsible for keeping them consistent. An index should serve a stated workload rather than merely make the class diagram look more advanced. A later optimization can retain these public tests while adding focused checks for index agreement.

There are two distinct meanings of “the space is free.” This program guarantees only that no active local ticket currently assigns it. It cannot detect a vehicle that entered without a recorded admission, a failed physical departure, or a gate sensor error. Reconciliation, meaning checking stored state against another source of evidence and repairing discrepancies, would become a new responsibility in a deployed system.

A concurrent version also needs a larger boundary than a thread-safe dictionary operation. Two arrivals could both derive the same occupied set, select the same space, and then store different tickets for it. The selection and insertion must be protected together. A process-local lock can address cooperating threads using this one object; it does not coordinate independent service processes. Shared durable storage would need its own conditional allocation or transaction design, with constraints that enforce the claimed uniqueness. This lesson implements and tests none of those external guarantees.

Ticket numbers are local identifiers, not secrets or authorization credentials. Another lot can also issue number one. The caller must route a departure to the correct instance; a production interface must additionally establish that the actor may release that admission. A guessed number is not proof of authority. Logging plates also creates a data-handling decision; no particular legal retention or privacy policy is assumed here.

## 1.5.2.7 Extend one requirement without hiding a second problem

Suppose a hypothetical follow-up adds a charge on departure. The current ticket has no admission time, and `leave` returns no payment receipt. Adding a multiplication inside `leave` would leave essential choices unanswered: the time source, elapsed-time rule, rounding, currency representation, and whether a failed payment releases the space.

First separate calculation from collection. A deterministic fee calculation can accept explicit duration and rates and be tested without a payment service. Taking money introduces an external effect, a possible timeout, and a retry policy. Removing the active ticket before knowing the payment outcome can lose the pending business state; keeping it active forever after a successful but unacknowledged payment creates another failure. Those cases need a defined lifecycle and recovery evidence, not an exception handler that assumes the payment did not happen.

A similar constraint appears in a hypothetical GenAI worker allocator. Releasing a local capacity reservation does not establish that remote model work has stopped. Reusing capacity while old work continues can exceed the intended external limit. The lesson transfers as a question: what event actually ends the occupancy you are accounting for, and which component can establish that event?

Before attempting either extension, practice a smaller variation in the implemented domain.

**Try it:** change the policy so a motorcycle must use a small space and cannot overflow into a larger one. Predict the result for `{1: "medium"}` before changing code. Then identify the selection condition and tests that need revision.

**Answer:** admission of a motorcycle should now raise `NoSpaceError`, despite the empty medium space. For motorcycles, require `rank == 0`; for cars and vans, retain the existing minimum-rank rule. The current fallback test deliberately places a motorcycle in a medium space, so replace that expectation with rejection and add a small-space success case. Other allocation tests should still confirm that cars prefer medium over large and that vans need large. The compatibility table and documented contract must change along with the code. This variation is an exercise, not behavior implemented by the reference above.

A parking lot is a small allocation system whose correctness lives in its transitions. Selecting a compatible space is only half the promise; releasing exactly the active admission completes it. Once those boundaries are explicit, new requirements have somewhere precise to attach.

## Sources

- Python Software Foundation, [Python 3.13: `dataclasses` — Data Classes, Frozen instances](https://docs.python.org/3.13/library/dataclasses.html#frozen-instances). Supports ordinary frozen-field assignment protection and its limitations; the module also documents generated initialization/equality and annotation handling. The ticket model and parking policy are developed for this lesson.
- Python Software Foundation, [Python 3.13: Built-in Types](https://docs.python.org/3.13/library/stdtypes.html#mapping-types-dict), mapping operations, sequence comparison, sets, and string methods. Supports dictionary insertion order and `pop`, tuple priority comparison, membership operations, and whitespace trimming. The stated complexity bounds use an explicit hash-table model, not a language-level worst-case performance promise.
- Python Software Foundation, [Python 3.13: Errors and Exceptions, User-defined Exceptions](https://docs.python.org/3.13/tutorial/errors.html#user-defined-exceptions). Supports defining a distinct exception class derived from `Exception`; the meanings of parking rejections are this exercise's contract.
- Python Software Foundation, [Python 3.13: `unittest` — Unit testing framework](https://docs.python.org/3.13/library/unittest.html#unittest.TestCase.assertRaises), including subtests and exception assertions. Supports the focused executable test suite and checking specific rejection types.

Verification: the complete reference was extracted into a standalone program and executed with CPython 3.13.11; all seven unittest tests passed. Checks covered the worked lifecycle, smallest-fitting allocation and equal-size ties, fallback and incompatible vacancies, capacity rejection without ID consumption, normalized duplicate plates and return after departure, invalid admissions and departures, configuration validation and copying, stale tickets after space reuse, frozen snapshots, and independent instances. All four primary sources were inspected and returned HTTP 200; linked source fragments were checked. Relative links and anchors, roadmap numbering, ASCII diagram widths, whitespace, and README links to all twenty-five QA files passed checks. Previous lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. Concurrency, persistence, physical occupancy, authorization, payment, remote model cancellation, performance, and the exercise variation were not implemented or tested; their discussion identifies boundaries rather than claiming those guarantees.

Verified on: 2026-12-09
