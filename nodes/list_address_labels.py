import usaddress

from gen.messages_pb2 import ListAddressLabelsInput, AddressLabels
from gen.axiom_context import AxiomContext
from nodes.address_shared import label_to_snake


def list_address_labels(ax: AxiomContext, input: ListAddressLabelsInput) -> AddressLabels:
    """List the USPS Thoroughfare/Landmark/Postal-Address-Data-Standard label
    vocabulary TagAddressTokens's AddressToken.label always uses and
    USAddressComponents.raw_labels draws from, as the same snake_case keys
    those fields actually use."""
    out = AddressLabels()
    out.labels.extend(label_to_snake(label) for label in usaddress.LABELS)
    return out
