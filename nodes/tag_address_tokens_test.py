# TESTS — delete this block when done ────────────────────────────────────────
# Tests are required to publish this package. The publish pipeline runs your
# tests as a quality gate — a package will not be published if tests fail or
# do not meet the minimum requirements.
#
# Requirements checked before publishing:
#   - At least one test per node
#   - All tests must pass
#   - Output fields must be meaningfully asserted — not just type-checked
#
# The generated test below is a starting point. Replace the TODO comment with
# real assertions that verify your node returns correct data for known inputs.
# Think: given a specific input, what should the output fields contain?
#
# Run your tests locally at any time:
#   axiom test
from gen.messages_pb2 import TagAddressTokensInput, AddressTokens
from nodes.tag_address_tokens import tag_address_tokens
from gen.axiom_context import SecretStatus


class _TestContext:
    """Minimal AxiomContext implementation for unit tests.

    Override secrets_map with a dict to supply specific secrets your node
    requires, e.g. _TestContext(secrets_map={"OPENAI_KEY": "sk-test"}).
    To exercise a revoked secret (ADR-156), pass its name in revoked_names.
    """

    class _Logger:
        def debug(self, msg: str, **attrs) -> None: pass
        def info(self, msg: str, **attrs) -> None: pass
        def warn(self, msg: str, **attrs) -> None: pass
        def error(self, msg: str, **attrs) -> None: pass

    class _Secrets:
        def __init__(self, m: dict, revoked: set) -> None:
            self._m = m or {}
            self._revoked = revoked or set()
        def get(self, name: str):
            v = self._m.get(name)
            return (v, True) if v is not None else ("", False)
        def status(self, name: str) -> SecretStatus:
            if name in self._m:
                return SecretStatus.AVAILABLE
            if name in self._revoked:
                return SecretStatus.REVOKED
            return SecretStatus.UNSET

    def __init__(self, secrets_map: dict | None = None, revoked_names: set | None = None) -> None:
        self.log = self._Logger()
        self.secrets = self._Secrets(secrets_map or {}, revoked_names)
        self.execution_id = "test-execution-id"
        self.flow_id = "test-flow-id"
        self.tenant_id = "test-tenant-id"


def test_tag_address_tokens_full_street_address():
    ax = _TestContext()
    result = tag_address_tokens(ax, TagAddressTokensInput(address="123 N Main St, Springfield, IL 62701"))
    assert isinstance(result, AddressTokens)
    assert result.error == ""
    labels = [(t.token, t.label) for t in result.tokens]
    assert labels == [
        ("123", "address_number"),
        ("N", "street_name_pre_directional"),
        ("Main", "street_name"),
        ("St,", "street_name_post_type"),
        ("Springfield,", "place_name"),
        ("IL", "state_name"),
        ("62701", "zip_code"),
    ]
    # independent structural oracle: every token, punctuation stripped, is a
    # substring the original input actually contains, in order — the tagger
    # cannot have invented text that wasn't there.
    remaining = result.tokens
    cursor = 0
    original = "123 N Main St, Springfield, IL 62701"
    for tok in remaining:
        bare = tok.token.strip(",.")
        idx = original.find(bare, cursor)
        assert idx != -1, f"token {bare!r} not found in original after position {cursor}"
        cursor = idx + len(bare)


def test_tag_address_tokens_does_not_collapse_repeats():
    # PO Box: usaddress.parse() keeps "PO" and "Box" as two separate tokens
    # both labeled usps_box_type — ParseAddress (usaddress.tag) collapses these
    # into one joined field, but TagAddressTokens must NOT, since that's the
    # whole point of exposing the raw token stream.
    ax = _TestContext()
    result = tag_address_tokens(ax, TagAddressTokensInput(address="PO Box 123, Springfield, IL"))
    assert result.error == ""
    box_type_tokens = [t.token for t in result.tokens if t.label == "usps_box_type"]
    assert box_type_tokens == ["PO", "Box"]


def test_tag_address_tokens_intersection_does_not_apply_second_prefix():
    # usaddress's "Second<Label>" relabeling for the cross street of an
    # Intersection is applied by tag() while it GROUPS tokens (see ParseAddress) —
    # the raw parse() stream TagAddressTokens exposes is ungrouped and therefore
    # tags both streets plainly as street_name / street_name_post_type.
    ax = _TestContext()
    result = tag_address_tokens(ax, TagAddressTokensInput(address="Main St and 5th Ave, Springfield, IL"))
    assert result.error == ""
    labels = [t.label for t in result.tokens]
    assert labels == [
        "street_name",
        "street_name_post_type",
        "intersection_separator",
        "street_name",
        "street_name_post_type",
        "place_name",
        "state_name",
    ]


def test_tag_address_tokens_empty_input():
    ax = _TestContext()
    result = tag_address_tokens(ax, TagAddressTokensInput(address=""))
    assert result.error == ""
    assert list(result.tokens) == []
