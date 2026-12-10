<a id="topic-2-1-16"></a>

# 2.1.16 Pydantic

A document-ingestion worker receives a JSON object with revision `"2"`, an unexpected field named `tenent`, and a list containing an empty fragment. Annotations on the worker's function do not inspect those values. A handwritten boundary check could, but it quickly accumulates rules for nested fields, defaults, error locations, and serialization.

Pydantic builds runtime validation from annotated schemas. The important decisions remain ours: which conversions are acceptable, what unknown fields mean, which constraints belong to one field or the whole request, and where successful validation stops being a guarantee.

**Scope:** [study unit 2.1.16](README.md#topic-2-1-16), Pydantic V2 models, coercion and strict mode, required versus nullable fields, nested constraints, custom validators, structured errors, serialization, aliases, TypeAdapter, and validation bypasses. Prerequisites are [2.1.15 Static typing and boundary validation](QA-2.1.15-typing-and-protocol.md#topic-2-1-15), [2.1.13 Record defaults and shallow immutability](QA-2.1.13-dataclasses-and-slots.md#topic-2-1-13), and basic JSON knowledge from [2.1.7](QA-2.1.7-read-large-files-without-loading-them-fully.md#topic-2-1-7). This is a runtime data-boundary lesson, not a web-framework integration or a complete authorization system.

**Setup:** CPython 3.13.11, Pydantic 2.13.4, and its installed pydantic-core 2.46.4. In an isolated environment, `python3 -m pip install pydantic==2.13.4` selects the library version used here; normal dependency resolution installs its dependencies. Guided Python blocks run independently. The final implementation plus appendix forms one runnable script. Examples use trusted application-defined schemas and untrusted incoming JSON bytes. No project dependency files are modified, and no external API, database, or model provider is called.

## 2.1.16.1 Start with the output guarantee, then examine input conversion

A **model** declares named fields and the rules for constructing a validated instance. A **schema** describes those expected types and constraints. A **validation error** means an input could not be processed into an acceptable result under those rules.

```python
from pydantic import BaseModel


class Revision(BaseModel):
    revision: int

record = Revision.model_validate({"revision": "2", "tenent": "T"})
assert record.revision == 2
assert type(record.revision) is int
assert record.model_dump() == {"revision": 2}
```

The result contains integer two, even though the input contained a string. This is **coercion**, converting an accepted input representation into the declared output type. Pydantic's default mode permits selected conversions; it does not mean every arbitrary value is convertible. The unexpected field is ignored under the default extra-field policy.

Both behaviors can be useful for an import format that intentionally tolerates alternate representations. Both can also conceal mistakes if the boundary requires exact input types and rejects misspelled keys. Successful validation says the resulting model conforms to the applied rules; it does not prove every original value already had the declared type or every supplied key was retained.

The V2 APIs used here are `model_validate` for Python input, `model_validate_json` for JSON text or bytes, `model_dump` for a Python representation, and `model_dump_json` for a JSON string. Do not mix examples from different major-version APIs without checking the migration rules.

## 2.1.16.2 Make strictness, unknown fields, and omission explicit

Our ingestion boundary should reject string or Boolean revisions rather than reinterpret them. It should also reject unknown keys so a typo does not disappear. `ConfigDict` supplies model configuration, including `strict=True` and `extra="forbid"`.

```python
from pydantic import BaseModel, ConfigDict, ValidationError


class StrictRevision(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    revision: int

assert StrictRevision.model_validate({"revision": 2}).revision == 2
for payload in [{"revision": "2"}, {"revision": True},
                {"revision": 2, "tenent": "T"}]:
    try:
        StrictRevision.model_validate(payload)
    except ValidationError:
        pass
    else:
        raise AssertionError("invalid strict input was accepted")


class Notes(BaseModel):
    required_note: str | None
    defaulted_note: str | None = None

notes = Notes.model_validate({"required_note": None})
assert notes.required_note is None and notes.defaulted_note is None
try:
    Notes.model_validate({})
except ValidationError as error:
    assert error.errors()[0]["loc"] == ("required_note",)
else:
    raise AssertionError("required nullable field was treated as optional")
```

Nullable means None is an accepted value. Omittable means the caller may leave a field out and use a default. These are independent decisions: required_note accepts null but must be present, whereas defaulted_note may be absent. This follows the distinction between union types and defaults taught in 2.1.15.

Strictness can be configured at model, field, or validation-call level. This lesson uses the same explicit configuration on every nested model. A parent model's policy should not be assumed to rewrite the policy of an independently declared nested model. Verify the whole graph of schemas rather than inspect only the outer class.

Strict mode is also sensitive to the input channel. JSON has fewer native types than Python, so strict JSON validation permits representations for some types that strict Python validation rejects. We will demonstrate that boundary with a date later; “strict” does not mean “no transformation of any kind in every format.”

## 2.1.16.3 Build nested rules before adding whole-request policy

A chunk contains one nonblank text fragment. The field should be a string of at most 2,000 characters, and spaces alone should not count as content. `Field` expresses size constraints; an after field validator examines the already-validated string.

```python
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class Chunk(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text", mode="after")
    @classmethod
    def require_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("chunk must contain non-whitespace text")
        return value

chunk = Chunk.model_validate({"text": " cover "})
assert chunk.text == " cover "
try:
    Chunk.model_validate({"text": "   "})
except ValidationError:
    pass
else:
    raise AssertionError("blank chunk was accepted")
```

First the built-in string and length rules apply. For valid string input, the custom validator checks whether stripping surrounding whitespace would leave any content, but returns the original value unchanged. That distinction is intentional: the boundary rejects blank fragments without silently normalizing nonblank document text.

The decorator marks a validator method, and classmethod makes its first argument the model class rather than a constructed instance. The method must return the accepted value. Forgetting that return is not an innocuous omission: custom validators participate in construction and can undermine the output contract if written incorrectly.

An after validator operates on values Pydantic has already checked. A before validator instead sees raw input before normal validation and can transform it, which requires handling more input shapes. Plain and wrap validators offer more control and can bypass normal validation paths. Use the least powerful mechanism that expresses the rule; this implementation uses after validators and raises ValueError for domain failures.

The request will contain one to 32 chunks. Each chunk can satisfy its own 2,000-character limit while the request still exceeds an overall 4,000-character budget. An after **model validator** checks the relationship across the already-built chunk list and returns the validated model instance.

For two chunks of length 2,000, the running total becomes 2,000 then 4,000, which is allowed. Adding a third one-character chunk produces 4,001 and rejects the request. This policy uses Python string length, not UTF-8 byte length or a language model's token count. All numbers here are illustrative application limits, not recommended provider limits.

```text
raw JSON bytes -> byte-length gate -> JSON/model validation
                                          |
                                          v
                        fields -> nested chunks -> total budget
                                          |
                                          v
                               model or ValidationError
```

The whole-model budget runs after nested construction. It cannot be described as preventing every allocation associated with oversized input. That is why the input byte gate and per-field limits are separate parts of the design.

## 2.1.16.4 Keep error structure while controlling what is disclosed

Pydantic raises ValidationError with structured entries available through `errors()`. Each entry includes a location and a machine-readable error type. For a bad first chunk's text, the location can be `("chunks", 0, "text")`: follow the chunks field, its first list item, then text.

Errors can include original input values and validator context. Logging the full exception or blindly returning its dictionary can disclose document text or credentials. Our helper will project only locations and error codes, explicitly excluding input and context. Those fields still reveal some schema information; this is a limited error representation, not a universal privacy guarantee.

Aggregate rejection also needs a clear success boundary. If the request fails validation, the ingestion operation must not proceed with a partially trusted subset just because some chunks passed. Conversely, validation itself should not perform persistent writes or remote calls. Validator execution can be repeated in different validation flows; treating a validator as an exactly-once external action would be a separate correctness error.

Malformed JSON is reported through the same ValidationError family by `model_validate_json`. The byte-limit gate in our wrapper raises its own ValueError before attempting model parsing. A real HTTP or queue adapter must decide how to translate those distinct boundary errors; this lesson does not assign a framework-specific response status.

## 2.1.16.5 Complete bounded ingestion schema

The outer request contains tenant, document, revision, and chunks. Tenant and document must be nonempty strings of at most 64 characters with no surrounding whitespace. Text identifiers are preserved rather than trimmed. Revision defaults to one and must be a positive integer. Both models forbid extra fields and use strict mode.

`validate_default=True` makes defaults go through validation too; default values are not validated by default in ordinary Pydantic field handling. We choose the policy explicitly even though the declared default one is already valid.

Save the following reference as `ingest_schema.py`, append the tests later on this page, and run `python3 ingest_schema.py`.

```python
from typing import Self
from pydantic import (
    BaseModel, ConfigDict, Field, ValidationError,
    field_validator, model_validator,
)

MAX_BODY_BYTES = 64 * 1024
MAX_TOTAL_CHARACTERS = 4000


class Chunk(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", validate_default=True)
    text: str = Field(min_length=1, max_length=2000)

    @field_validator("text", mode="after")
    @classmethod
    def require_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("chunk must contain non-whitespace text")
        return value


class IngestRequest(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", validate_default=True)
    tenant: str = Field(min_length=1, max_length=64)
    document: str = Field(min_length=1, max_length=64)
    revision: int = Field(default=1, ge=1)
    chunks: list[Chunk] = Field(min_length=1, max_length=32)

    @field_validator("tenant", "document", mode="after")
    @classmethod
    def reject_outer_whitespace(cls, value: str) -> str:
        if value != value.strip():
            raise ValueError("identifier must not have surrounding whitespace")
        return value

    @model_validator(mode="after")
    def enforce_total_budget(self) -> Self:
        if sum(len(chunk.text) for chunk in self.chunks) > MAX_TOTAL_CHARACTERS:
            raise ValueError("total chunk text exceeds character budget")
        return self


def parse_request(raw: bytes) -> IngestRequest:
    if type(raw) is not bytes:
        raise TypeError("request body must be bytes")
    if len(raw) > MAX_BODY_BYTES:
        raise ValueError("request body exceeds byte limit")
    return IngestRequest.model_validate_json(raw)


def summarize_errors(error: ValidationError) -> list[dict[str, object]]:
    details = error.errors(include_input=False, include_context=False, include_url=False)
    return [{"location": list(item["loc"]), "code": item["type"]}
            for item in details]
```

For `{"tenant":"T","document":"A","chunks":[{"text":"cover"}]}`, parsing creates the nested Chunk, uses revision one, checks the identifier fields, and accepts a five-character total. A string revision is rejected rather than converted; an unknown chunk key is rejected by Chunk's own configuration.

The `Self` return annotation means the model validator returns its own model type. Its `return self` is essential: this validator confirms an already-constructed instance rather than replacing it with an unrelated result. Keep cross-field rules here instead of relying on a field validator reading fields that may not yet have been validated in declaration order.

The wrapper limits the already-received byte string before parsing. It does not prevent a transport from buffering a larger body before calling it. Configure ingress limits and bounded reads at the appropriate upstream layer when that is required. The schema also does not authenticate the tenant, authorize the document, limit provider token usage, or establish that submitted text is truthful.

## 2.1.16.6 Separate wire names, Python values, and serialized output

An **alias** maps an external field name to an internal name. This is useful when an API uses documentId while Python code uses document_id. It is not a way to accept every spelling automatically.

```python
from pydantic import BaseModel, Field


class WireDocument(BaseModel):
    document_id: str = Field(alias="documentId")

record = WireDocument.model_validate({"documentId": "A"})
assert record.document_id == "A"
assert record.model_dump() == {"document_id": "A"}
assert record.model_dump(by_alias=True) == {"documentId": "A"}
```

Input-name acceptance and output-name selection are distinct configuration choices. Validation aliases and serialization aliases can also be configured separately. The example demonstrates only the named alias policy above; our ingestion request has no aliases and does not silently accept a misspelled tenant field.

`model_dump()` recursively produces a Python representation of nested models; its default mode can retain non-JSON Python values for types that need them. `model_dump(mode="json")` selects JSON-compatible values. `model_dump_json()` produces a JSON string. These operations do not mean the request is safe to publish in full. Select an explicit response or logging shape rather than expose every validated input field indiscriminately.

`model_json_schema()` produces a machine-readable JSON Schema, a description of supported structure and constraints. It can help document a boundary or feed compatible tooling. Arbitrary Python validator logic, such as our sum-across-chunks budget, is not automatically translated into an equivalent schema rule. A consumer accepting the generated schema has not necessarily enforced all application validators.

For structured GenAI output, the same distinction applies: schema compatibility is different from factual accuracy, permission, or application consistency. Provider support for schema features is a separate interface contract and is not verified by this local example.

## 2.1.16.7 Use TypeAdapter for a type without a named model

Sometimes the desired result is a list or union, rather than a record with named fields. `TypeAdapter` builds validation and serialization support for such a type without declaring a wrapper BaseModel class. Construct reusable adapters once rather than rebuild their schema for every item.

Strictness still depends on the input channel:

```python
from datetime import date
from pydantic import TypeAdapter, ValidationError

numbers = TypeAdapter(list[int])
assert numbers.validate_python([1, 2], strict=True) == [1, 2]
try:
    numbers.validate_python([1, "2"], strict=True)
except ValidationError:
    pass
else:
    raise AssertionError("strict list element coercion occurred")

dates = TypeAdapter(date)
assert dates.validate_json('"2026-12-10"', strict=True) == date(2026, 12, 10)
try:
    dates.validate_python("2026-12-10", strict=True)
except ValidationError:
    pass
else:
    raise AssertionError("strict Python string accepted as a date")
```

The date string is accepted through strict JSON because JSON has no date object representation. The same string is rejected as strict Python input, where an actual date instance can be supplied. This is documented type-specific behavior, not evidence that strict mode has been ignored.

This experiment also contrasts with our small runtime decorator in 2.1.11. That checker deliberately rejected parameterized list annotations. Pydantic supplies a larger runtime interpretation of supported typing forms, including element validation here. More capable validation still requires deliberate schema and cost choices.

## 2.1.16.8 Do not confuse construction helpers with lifetime invariants

Pydantic models are mutable by default, and assignment validation is not enabled by default. A valid instance can later become invalid through unchecked assignment or mutation of nested collections. `validate_assignment=True` adds assignment checks, but does not recursively intercept every list operation or promise transactional rollback of all cross-field changes. Frozen models restrict ordinary field assignment but remain shallow, as the dataclass lesson established.

Some helpers intentionally skip validation:

```python
from pydantic import BaseModel, ConfigDict


class Ticket(BaseModel):
    model_config = ConfigDict(strict=True)
    revision: int

valid = Ticket.model_validate({"revision": 1})
unchecked = valid.model_copy(update={"revision": "invalid"})
assert unchecked.revision == "invalid"
assert Ticket.model_validate(unchecked) is unchecked
constructed = Ticket.model_construct(revision="also invalid")
assert constructed.revision == "also invalid"
```

The copy update is trusted rather than validated. `model_construct` is explicitly a construction-without-validation path. Under the default instance revalidation policy, passing an existing Ticket instance back through model_validate does not repair its invalid field. These objects are intentionally invalid diagnostics; do not feed untrusted updates through those helpers.

Our parse_request path accepts fresh JSON bytes, so it does not rely on an existing model instance being trustworthy. If you need to validate an update, construct candidate input with an explicit merge policy and send it through real validation. Deep copying changes ownership and identity, not the validity of copied values.

Finally, custom validators are executable Python code. They must return values consistent with the intended model and use appropriate error signaling. An after validator that returns an incompatible value or a plain validator that bypasses normal checks can undermine an annotation's apparent promise. Test custom behavior instead of treating every BaseModel subclass as automatically correct.

Validation has allocation and execution costs: nested records, normalized values, error details, and the received body can all be live during processing. Reuse model classes and adapters instead of rebuilding their schemas on each request, and measure representative valid and invalid payloads when capacity matters. Do not assume model_construct is a universally faster substitute; skipping checks changes the contract and still needs workload evidence before it is justified. No throughput, latency, or retained-memory benchmark is claimed here.

**Independent exercise:** an endpoint wants to “fix” revision `"2"` by enabling lax conversion, but uses revision as part of an idempotency key shared with strict internal callers. What must be decided before changing the schema?

**Solution:** define whether the two representations mean the same logical revision at that boundary and where normalization occurs. Make insertion, lookup, retries, and serialized output use the same identity policy. If the distinction matters, reject or preserve it instead of silently merging it. A successful conversion establishes a chosen output type, not agreement among all systems using that identity.

Pydantic makes a runtime boundary explicit, but the boundary's meaning comes from your policies. Choose conversions, limits, error disclosure, and update paths deliberately, then keep the validated result separate from claims the schema cannot establish.

## 2.1.16.9 Appendix: focused verification

Append these tests after the complete ingestion implementation. They use JSON byte payloads and assert structured error locations or outcomes rather than depend on a full human-readable exception string.

```python
import json
import unittest


def payload_bytes(**changes: object) -> bytes:
    payload = {"tenant": "T", "document": "A", "chunks": [{"text": "cover"}]}
    payload.update(changes)
    return json.dumps(payload).encode("utf-8")


class IngestTests(unittest.TestCase):
    def test_valid_nested_model_and_default(self):
        request = parse_request(payload_bytes())
        self.assertEqual((request.tenant, request.document, request.revision),
                         ("T", "A", 1))
        self.assertIsInstance(request.chunks[0], Chunk)
        self.assertEqual(request.chunks[0].text, "cover")

    def test_strict_revision_and_positive_constraint(self):
        for value in ["2", True, 2.0, 0, -1]:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    parse_request(payload_bytes(revision=value))
        self.assertEqual(parse_request(payload_bytes(revision=2)).revision, 2)

    def test_unknown_root_and_nested_fields_are_rejected(self):
        for changes in [{"tenent": "T"},
                        {"chunks": [{"text": "cover", "unexpected": 1}]}]:
            with self.subTest(changes=changes):
                with self.assertRaises(ValidationError) as caught:
                    parse_request(payload_bytes(**changes))
                self.assertIn("extra_forbidden",
                              [entry["type"] for entry in caught.exception.errors()])

    def test_identifier_policy_preserves_or_rejects(self):
        for value in ["", " T", "T ", "T" * 65, 3]:
            with self.subTest(value=value):
                with self.assertRaises(ValidationError):
                    parse_request(payload_bytes(tenant=value))
        self.assertEqual(parse_request(payload_bytes(document="Doc-A")).document,
                         "Doc-A")

    def test_nested_text_and_collection_bounds(self):
        for chunks in [[], [{"text": ""}], [{"text": "   "}],
                       [{"text": "x" * 2001}], [{"text": 3}],
                       [{"text": "x"}] * 33]:
            with self.subTest(count=len(chunks)):
                with self.assertRaises(ValidationError):
                    parse_request(payload_bytes(chunks=chunks))
        request = parse_request(payload_bytes(chunks=[{"text": " cover "}]))
        self.assertEqual(request.chunks[0].text, " cover ")

    def test_total_budget_boundary(self):
        chunks = [{"text": "a" * 2000}, {"text": "b" * 2000}]
        self.assertEqual(len(parse_request(payload_bytes(chunks=chunks)).chunks), 2)
        with self.assertRaises(ValidationError) as caught:
            parse_request(payload_bytes(chunks=chunks + [{"text": "c"}]))
        self.assertEqual(caught.exception.errors()[0]["loc"], ())

    def test_error_projection_omits_input_values_and_context(self):
        with self.assertRaises(ValidationError) as caught:
            parse_request(payload_bytes(revision="private-value"))
        report = summarize_errors(caught.exception)
        self.assertEqual(report, [{"location": ["revision"], "code": "int_type"}])
        self.assertNotIn("private-value", json.dumps(report))
        with self.assertRaises(ValidationError) as nested:
            parse_request(payload_bytes(chunks=[{"text": ""}]))
        self.assertEqual(nested.exception.errors()[0]["loc"], ("chunks", 0, "text"))

    def test_malformed_json_and_outer_byte_gate(self):
        with self.assertRaises(ValidationError):
            parse_request(b"{broken}")
        with self.assertRaisesRegex(ValueError, "byte limit"):
            parse_request(b"x" * (MAX_BODY_BYTES + 1))
        with self.assertRaises(TypeError):
            parse_request("not bytes")

    def test_dump_roundtrip_and_schema_constraints(self):
        request = parse_request(payload_bytes())
        dumped = request.model_dump(mode="json")
        self.assertEqual(dumped["chunks"], [{"text": "cover"}])
        self.assertEqual(IngestRequest.model_validate_json(request.model_dump_json()),
                         request)
        schema = IngestRequest.model_json_schema()
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(schema["properties"]["chunks"]["maxItems"], 32)
        self.assertEqual(schema["properties"]["revision"]["minimum"], 1)

    def test_default_validation_is_explicit(self):
        class BadDefault(BaseModel):
            model_config = ConfigDict(strict=True, validate_default=True)
            revision: int = "invalid"

        with self.assertRaises(ValidationError):
            BadDefault()


if __name__ == "__main__":
    unittest.main()
```

The expected summary reports ten tests and `OK`, with environment-dependent timing. The tests verify local schema behavior, not authorization, downstream token budgets, provider compatibility, transport buffering, or measured throughput. Some test declarations deliberately violate their annotations to exercise runtime validation; they are not positive static-checker fixtures.

## Sources

- Pydantic contributors, [Models, v2.13.4 documentation source](https://github.com/pydantic/pydantic/blob/v2.13.4/docs/concepts/models.md). Supports validation paths, conversions, extra-field policies, nested models, errors, instance revalidation, copying, construction without validation, mutability, and generated schema APIs.
- Pydantic contributors, [Strict Mode, v2.13.4 documentation source](https://github.com/pydantic/pydantic/blob/v2.13.4/docs/concepts/strict_mode.md). Supports configurable strictness, integer conversion rejection, and different strict Python versus JSON representations for supported types.
- Pydantic contributors, [Validators, v2.13.4 documentation source](https://github.com/pydantic/pydantic/blob/v2.13.4/docs/concepts/validators.md). Supports field/model validator phases, returned-value requirements, default-validation qualifications, field-ordering implications, and error signaling. Application limits and cross-field policy are defined by this lesson.
- Pydantic contributors, [Serialization, v2.13.4 documentation source](https://github.com/pydantic/pydantic/blob/v2.13.4/docs/concepts/serialization.md). Supports recursive Python dumping, JSON-compatible mode, JSON strings, alias-aware output, and deliberate field selection. Validation and disclosure are distinguished explicitly.
- Pydantic contributors, [Type Adapter, v2.13.4 documentation source](https://github.com/pydantic/pydantic/blob/v2.13.4/docs/concepts/type_adapter.md). Supports validating non-model typing forms and reusing adapters rather than rebuilding them for every value.

- Pydantic contributors, [BaseModel API implementation, v2.13.4](https://github.com/pydantic/pydantic/blob/v2.13.4/pydantic/main.py), especially model_copy, model_construct, and model_validate. Supports the explicit trusted-update/no-validation contract and provides pinned API details alongside the conceptual documentation.

Verification performed on CPython 3.13.11, Pydantic 2.13.4, and pydantic-core 2.46.4: all six independent guided examples executed successfully, and the complete ingestion schema plus appendix passed ten unit tests. Checks covered default coercion/extra-field behavior, strict revision rejection, required-versus-nullable fields, field validators, nested constraints, identifier preservation, chunk-count and text bounds, cross-model character totals, byte gates, malformed JSON, structured error projection, aliases, TypeAdapter element checks, strict Python-versus-JSON date handling, copy/construction bypasses, default instance nonrevalidation, recursive dumping, JSON roundtrip, schema constraints, and explicit default validation. Version-pinned documentation and BaseModel API source were inspected. All six cited source URLs returned HTTP 200. Numbering, relative links, ASCII diagram widths, and whitespace passed checks. README links all 49 QA files; earlier lessons and study checkbox states were preserved. No unresolved factual verification gaps were identified. No transport buffering limit, authorization enforcement, external schema consumer, provider token budget, framework integration, mutation-lifetime guarantee, concurrency behavior, static-checker fixture, or performance benchmark was tested.

Verified on: 2026-12-10
