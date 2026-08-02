from gen.messages_pb2 import ListSupportedCountriesInput, SupportedCountries
from gen.axiom_context import AxiomContext
from nodes.address_shared import FORMATTER


def list_supported_countries(ax: AxiomContext, input: ListSupportedCountriesInput) -> SupportedCountries:
    """List every ISO 3166-1 alpha-2 country code FormatAddress has a
    dedicated address-layout template for, as opposed to falling back to the
    generic template."""
    out = SupportedCountries()
    codes = sorted(
        key for key in FORMATTER.model.keys() if len(key) == 2 and key.isalpha() and key.isupper()
    )
    out.country_codes.extend(codes)
    return out
