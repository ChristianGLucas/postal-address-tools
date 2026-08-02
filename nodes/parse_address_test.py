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
import re

from gen.messages_pb2 import ParseAddressInput, USAddressComponents
from nodes.parse_address import parse_address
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


# Independent oracle #1: the official USPS two-letter state/territory
# abbreviations (Publication 28, Appendix B) — hand-transcribed here from the
# public standard, NOT derived from usaddress, so a state_name usaddress
# extracts can be checked against ground truth independent of the library.
USPS_STATE_ABBREVIATIONS = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN",
    "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV",
    "NH", "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN",
    "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC", "AS", "GU", "MP", "PR", "VI",
}

ZIP_RE = re.compile(r"^\d{5}(-\d{4})?$")


def test_parse_address_full_street_address():
    ax = _TestContext()
    result = parse_address(ax, ParseAddressInput(address="123 N Main St Apt 4B, Springfield, IL 62701"))
    assert isinstance(result, USAddressComponents)
    assert result.error == ""
    assert result.address_type == "Street Address"
    assert result.line1 == "123 N Main St"
    assert result.line2 == "Apt 4B"
    assert result.city == "Springfield"
    assert result.province_or_state == "IL"
    assert result.postal_or_zip == "62701"
    assert result.country == "US"
    assert result.address_number == "123"
    assert result.street_name_pre_directional == "N"
    assert result.street_name == "Main"
    assert result.street_name_post_type == "St"
    assert result.occupancy_type == "Apt"
    assert result.occupancy_identifier == "4B"
    # oracle: every raw label usaddress actually returned must survive into raw_labels
    assert result.raw_labels["address_number"] == "123"
    assert result.raw_labels["zip_code"] == "62701"
    # independent oracle: the extracted state is a real USPS abbreviation
    assert result.province_or_state in USPS_STATE_ABBREVIATIONS
    # independent oracle: the extracted ZIP is well-formed and verbatim in the input
    assert ZIP_RE.match(result.postal_or_zip)
    assert result.postal_or_zip in "123 N Main St Apt 4B, Springfield, IL 62701"


def test_parse_address_known_landmark():
    # Independent oracle: the White House's address is a well-known, hand-verifiable
    # fact (not derived from usaddress) — https://en.wikipedia.org/wiki/White_House
    ax = _TestContext()
    result = parse_address(ax, ParseAddressInput(address="1600 Pennsylvania Avenue NW, Washington, DC 20500"))
    assert result.error == ""
    assert result.address_number == "1600"
    assert result.street_name == "Pennsylvania"
    assert result.street_name_post_type == "Avenue"
    assert result.street_name_post_directional == "NW"
    assert result.city == "Washington"
    assert result.province_or_state == "DC"
    assert result.postal_or_zip == "20500"
    assert result.line1 == "1600 Pennsylvania Avenue NW"


def test_parse_address_po_box_and_rural_route():
    ax = _TestContext()
    result = parse_address(ax, ParseAddressInput(address="PO Box 123, Springfield, IL 62701"))
    assert result.error == ""
    assert result.address_type == "PO Box"
    assert result.usps_box_type == "PO Box"
    assert result.usps_box_id == "123"
    assert result.line1 == "PO Box 123"

    rural = parse_address(ax, ParseAddressInput(address="RR 2 Box 45, Smalltown, KS 67401"))
    assert rural.error == ""
    assert rural.address_type == "PO Box"
    assert rural.usps_box_group_type == "RR"
    assert rural.usps_box_group_id == "2"
    assert rural.usps_box_id == "45"
    assert rural.province_or_state in USPS_STATE_ABBREVIATIONS


def test_parse_address_intersection():
    ax = _TestContext()
    result = parse_address(ax, ParseAddressInput(address="Main St and 5th Ave, Springfield, IL"))
    assert result.error == ""
    assert result.address_type == "Intersection"
    assert result.street_name == "Main"
    assert result.raw_labels["second_street_name"] == "5th"
    # our convenience line1 is deliberately left blank for intersections — there is
    # no single "the street" to compose it from
    assert result.line1 == ""


def test_parse_address_non_ascii_place_name():
    # Non-ASCII: a real Puerto Rico (US territory) street name with a tilde.
    ax = _TestContext()
    result = parse_address(ax, ParseAddressInput(address="350 Ave. Muñoz Rivera, San Juan, PR 00918"))
    assert result.error == ""
    assert result.street_name == "Muñoz Rivera"
    assert result.city == "San Juan"
    assert result.province_or_state == "PR"
    assert result.province_or_state in USPS_STATE_ABBREVIATIONS


def test_parse_address_ambiguous_gibberish_does_not_crash():
    ax = _TestContext()
    result = parse_address(ax, ParseAddressInput(address="asdkfj alskdjf laksjdf"))
    assert result.error == ""
    assert result.address_type == "Ambiguous"
    assert result.line1 == ""


def test_parse_address_empty_input():
    ax = _TestContext()
    result = parse_address(ax, ParseAddressInput(address=""))
    assert result.error == ""
    assert result.address_type == "Ambiguous"
    assert result.country == ""


def test_parse_address_repeated_label_returns_structured_error_not_crash():
    # Two distinct full addresses joined together defeat usaddress's single-address
    # grouping and it raises RepeatedLabelError — the node must catch it, not crash.
    ax = _TestContext()
    result = parse_address(
        ax,
        ParseAddressInput(
            address="123 Main St, Springfield, IL 62701 and 456 Main St, Springfield, IL 62701"
        ),
    )
    assert result.error != ""
    assert result.address_type == ""
    assert result.line1 == ""
