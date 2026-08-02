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
from gen.messages_pb2 import FormatAddressInput, FormattedAddress, AddressParts
from nodes.format_address import format_address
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


def test_format_address_uk():
    # Independent oracle: UK postal convention (Royal Mail) puts the postcode on
    # the same line as the post town — a well-documented, hand-verifiable fact,
    # not derived from this library. https://www.royalmail.com/sending/how-to-address-mail
    ax = _TestContext()
    address = AddressParts(
        house_number="10", road="Downing Street", city="London",
        postcode="SW1A 2AA", country_code="GB", country="United Kingdom",
    )
    result = format_address(ax, FormatAddressInput(address=address))
    assert isinstance(result, FormattedAddress)
    assert result.error == ""
    assert result.formatted_multiline == "10 Downing Street\nLondon SW1A 2AA\nUnited Kingdom"
    assert result.formatted_one_line == "10 Downing Street, London SW1A 2AA, United Kingdom"


def test_format_address_germany_non_ascii():
    # Independent oracle: German convention is "<road> <house_number>" then
    # "<postcode> <city>" (Deutsche Post) — hand-verified, not derived from this
    # library. Also exercises non-ASCII (umlaut) text end to end.
    ax = _TestContext()
    address = AddressParts(
        road="Königsallee", house_number="1", postcode="40212",
        city="Düsseldorf", country="Deutschland", country_code="DE",
    )
    result = format_address(ax, FormatAddressInput(address=address))
    assert result.error == ""
    assert "Königsallee 1" in result.formatted_multiline
    assert "40212 Düsseldorf" in result.formatted_multiline
    assert result.formatted_one_line == "Königsallee 1, 40212 Düsseldorf, Deutschland"


def test_format_address_japan_non_ascii_cjk():
    # Non-ASCII: full CJK (kanji) address components, and Japan's very different
    # field order (postcode/city before the more-specific road line is unusual —
    # this just asserts nothing is dropped or mis-encoded, not a specific layout).
    ax = _TestContext()
    address = AddressParts(
        house_number="2-3", road="丸の内", city="千代田区", state="東京都",
        postcode="1000005", country="日本", country_code="JP",
    )
    result = format_address(ax, FormatAddressInput(address=address))
    assert result.error == ""
    for expected in ("丸の内", "千代田区", "東京都", "1000005", "日本"):
        assert expected in result.formatted_multiline
        assert expected in result.formatted_one_line


def test_format_address_one_line_has_no_newlines():
    ax = _TestContext()
    address = AddressParts(house_number="5", road="Rue de Rivoli", postcode="75001", city="Paris", country="France", country_code="FR")
    result = format_address(ax, FormatAddressInput(address=address))
    assert result.error == ""
    assert "\n" not in result.formatted_one_line
    assert "Rue de Rivoli" in result.formatted_one_line
    assert "Paris" in result.formatted_one_line


def test_format_address_unknown_country_falls_back_to_generic():
    ax = _TestContext()
    address = AddressParts(house_number="1", road="Main St", city="Nowhere", country="Nowhereland", country_code="ZZ")
    result = format_address(ax, FormatAddressInput(address=address))
    assert result.error == ""
    assert "Main St 1" in result.formatted_multiline
    assert "Nowhere" in result.formatted_multiline
    assert "Nowhereland" in result.formatted_multiline


def test_format_address_empty_input_does_not_crash():
    ax = _TestContext()
    result = format_address(ax, FormatAddressInput())
    assert result.error == ""
    assert result.formatted_multiline == ""
    assert result.formatted_one_line == ""
