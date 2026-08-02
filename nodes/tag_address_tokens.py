import usaddress

from gen.messages_pb2 import TagAddressTokensInput, AddressTokens, AddressToken
from gen.axiom_context import AxiomContext
from nodes.address_shared import label_to_snake


def tag_address_tokens(ax: AxiomContext, input: TagAddressTokensInput) -> AddressTokens:
    """Tag every token of a free-form US address string with its USPS
    component label, in original left-to-right order and without collapsing
    repeated labels — the raw token stream ParseAddress groups into
    components."""
    out = AddressTokens()

    try:
        pairs = usaddress.parse(input.address)
    except Exception as e:  # usaddress is a third-party CRF tagger; never crash the node
        out.error = f"could not tag address: {e}"
        return out

    for token, label in pairs:
        out.tokens.append(AddressToken(token=token, label=label_to_snake(label)))

    return out
