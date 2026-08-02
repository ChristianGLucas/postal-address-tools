from gen.messages_pb2 import FormatAddressInput, FormattedAddress
from gen.axiom_context import AxiomContext
from nodes.address_shared import FORMATTER

_FIELD_NAMES = (
    "attention",
    "house",
    "house_number",
    "road",
    "suburb",
    "city",
    "town",
    "village",
    "municipality",
    "county",
    "state_district",
    "state",
    "state_code",
    "postcode",
    "country",
)


def format_address(ax: AxiomContext, input: FormatAddressInput) -> FormattedAddress:
    """Render structured address components (OpenStreetMap/Nominatim-style
    fields) into a standardized, country-correct address string, in both a
    multi-line and a one-line layout."""
    out = FormattedAddress()

    address = {name: getattr(input.address, name) for name in _FIELD_NAMES}
    address = {k: v for k, v in address.items() if v}
    country_code = input.address.country_code or None

    try:
        out.formatted_multiline = FORMATTER.format(address, country=country_code)
        out.formatted_one_line = FORMATTER.one_line(address, country=country_code)
    except Exception as e:  # addressformatting renders third-party templates; never crash the node
        out.error = f"could not format address: {e}"

    return out
