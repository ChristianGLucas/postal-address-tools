import usaddress

from gen.messages_pb2 import ParseAddressInput, USAddressComponents
from gen.axiom_context import AxiomContext
from nodes.address_shared import LABEL_TO_FIELD, label_to_snake, compose_line1, compose_line2


def parse_address(ax: AxiomContext, input: ParseAddressInput) -> USAddressComponents:
    """Parse one free-form US postal address string into its USPS
    Thoroughfare/Landmark/Postal-Address-Data-Standard components, plus
    line1/line2/city/province_or_state/postal_or_zip/country convenience
    fields ready to feed straight into an address-verification node."""
    out = USAddressComponents()

    try:
        tagged, address_type = usaddress.tag(input.address)
    except usaddress.RepeatedLabelError as e:
        out.error = str(e)
        return out
    except Exception as e:  # usaddress is a third-party CRF tagger; never crash the node
        out.error = f"could not parse address: {e}"
        return out

    out.address_type = address_type
    for label, value in tagged.items():
        out.raw_labels[label_to_snake(label)] = value
        field = LABEL_TO_FIELD.get(label)
        if field is not None:
            setattr(out, field, value)

    out.line1 = compose_line1(tagged) if address_type != "Intersection" else ""
    out.line2 = compose_line2(tagged)
    out.city = tagged.get("PlaceName", "")
    out.province_or_state = tagged.get("StateName", "")
    out.postal_or_zip = tagged.get("ZipCode", "")
    out.country = "US" if tagged else ""

    return out
