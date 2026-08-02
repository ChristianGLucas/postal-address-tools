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
from gen.messages_pb2 import ListSupportedCountriesInput, SupportedCountries
from nodes.list_supported_countries import list_supported_countries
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


# Independent oracle: a small, hand-picked subset of countries that MUST have a
# dedicated template if the underlying OpenCageData address-formatting dataset
# is intact — chosen independently of this package's code, from countries with
# well-known distinctive postal conventions (UK, Germany, Japan, US, France).
EXPECTED_PRESENT = {"GB", "DE", "JP", "US", "FR", "CA", "AU"}


def test_list_supported_countries():
    ax = _TestContext()
    result = list_supported_countries(ax, ListSupportedCountriesInput())
    assert isinstance(result, SupportedCountries)
    codes = list(result.country_codes)
    # every code is a well-formed ISO 3166-1 alpha-2 code
    assert all(len(c) == 2 and c.isalpha() and c.isupper() for c in codes)
    # no duplicates, sorted
    assert len(codes) == len(set(codes))
    assert codes == sorted(codes)
    # a real, non-trivial dataset — not an empty or near-empty stub
    assert len(codes) > 100
    assert EXPECTED_PRESENT.issubset(set(codes))
    # the template file's non-country pseudo-keys ("default", "genericN", "fallbackN",
    # and language-suffixed variants like "JP_ja") must never leak in as fake codes
    assert "JP" in codes and "JP_ja" not in codes
    assert "default".upper() not in codes
