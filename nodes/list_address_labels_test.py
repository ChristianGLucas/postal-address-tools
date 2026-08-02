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
from gen.messages_pb2 import ListAddressLabelsInput, AddressLabels
from nodes.list_address_labels import list_address_labels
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


# Independent oracle: the published US Thoroughfare, Landmark, and Postal
# Address Data Standard label set usaddress documents itself as implementing
# (http://www.urisa.org/advocacy/united-states-thoroughfare-landmark-and-postal-address-data-standard),
# hand-transcribed here (in the snake_case this package exposes it as) rather
# than imported from the library, so a version drift in usaddress's own
# LABELS constant would be caught.
EXPECTED_LABELS = {
    "address_number_prefix", "address_number", "address_number_suffix",
    "street_name_pre_modifier", "street_name_pre_directional", "street_name_pre_type",
    "street_name", "street_name_post_type", "street_name_post_directional",
    "subaddress_type", "subaddress_identifier", "building_name",
    "occupancy_type", "occupancy_identifier", "corner_of", "landmark_name",
    "place_name", "state_name", "zip_code", "usps_box_type", "usps_box_id",
    "usps_box_group_type", "usps_box_group_id", "intersection_separator",
    "recipient", "not_address",
}


def test_list_address_labels():
    ax = _TestContext()
    result = list_address_labels(ax, ListAddressLabelsInput())
    assert isinstance(result, AddressLabels)
    labels = set(result.labels)
    assert labels == EXPECTED_LABELS
    assert len(result.labels) == len(set(result.labels))  # no duplicates
