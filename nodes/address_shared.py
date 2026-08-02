"""Shared helpers for the postal-address-tools nodes. Not a node itself —
axiom compiles any non-registered file under nodes/ as a plain shared module."""

import re

from addressformatting import AddressFormatter

# AddressFormatter() parses its bundled worldwide.yml template file once at
# construction; the parsed model is read-only afterward, so one instance is
# shared across every invocation of FormatAddress and ListSupportedCountries
# instead of re-parsing on every call.
FORMATTER = AddressFormatter()

# usaddress LABELS (CamelCase, USPS Thoroughfare/Landmark/Postal-Address-Data-Standard)
# mapped to our proto's snake_case field names one-to-one.
LABEL_TO_FIELD = {
    "AddressNumberPrefix": "address_number_prefix",
    "AddressNumber": "address_number",
    "AddressNumberSuffix": "address_number_suffix",
    "StreetNamePreModifier": "street_name_pre_modifier",
    "StreetNamePreDirectional": "street_name_pre_directional",
    "StreetNamePreType": "street_name_pre_type",
    "StreetName": "street_name",
    "StreetNamePostType": "street_name_post_type",
    "StreetNamePostDirectional": "street_name_post_directional",
    "SubaddressType": "subaddress_type",
    "SubaddressIdentifier": "subaddress_identifier",
    "BuildingName": "building_name",
    "OccupancyType": "occupancy_type",
    "OccupancyIdentifier": "occupancy_identifier",
    "CornerOf": "corner_of",
    "LandmarkName": "landmark_name",
    "PlaceName": "place_name",
    "StateName": "state_name",
    "ZipCode": "zip_code",
    "USPSBoxType": "usps_box_type",
    "USPSBoxID": "usps_box_id",
    "USPSBoxGroupType": "usps_box_group_type",
    "USPSBoxGroupID": "usps_box_group_id",
    "IntersectionSeparator": "intersection_separator",
    "Recipient": "recipient",
    "NotAddress": "not_address",
}

_CAMEL_BOUNDARY = re.compile(r"(?<!^)(?=[A-Z])")


def _generic_camel_to_snake(label):
    return _CAMEL_BOUNDARY.sub("_", label).lower()


def label_to_snake(label):
    """Map one usaddress tag() label to a snake_case key. Handles the dynamic
    "Second<StreetName...>" labels tag() emits for the cross street of an
    Intersection (e.g. "SecondStreetNamePostType" -> "second_street_name_post_type"),
    and falls back to a generic CamelCase->snake_case conversion for any label
    outside the known 26 (forward-compatible with a future usaddress model)."""
    if label in LABEL_TO_FIELD:
        return LABEL_TO_FIELD[label]
    if label.startswith("Second") and label[len("Second"):] in LABEL_TO_FIELD:
        return "second_" + LABEL_TO_FIELD[label[len("Second"):]]
    return _generic_camel_to_snake(label)


def compose_line1(tagged):
    """Build the composed street line from a usaddress.tag() output dict."""
    if tagged.get("USPSBoxID"):
        return " ".join(
            part
            for part in (tagged.get("USPSBoxType") or "PO Box", tagged.get("USPSBoxID"))
            if part
        ).strip()
    parts = [
        tagged.get("AddressNumberPrefix"),
        tagged.get("AddressNumber"),
        tagged.get("AddressNumberSuffix"),
        tagged.get("StreetNamePreModifier"),
        tagged.get("StreetNamePreDirectional"),
        tagged.get("StreetNamePreType"),
        tagged.get("StreetName"),
        tagged.get("StreetNamePostType"),
        tagged.get("StreetNamePostDirectional"),
    ]
    return " ".join(p for p in parts if p).strip()


def compose_line2(tagged):
    """Build the composed unit/suite/building line from a usaddress.tag() output dict."""
    parts = [
        tagged.get("BuildingName"),
        tagged.get("SubaddressType"),
        tagged.get("SubaddressIdentifier"),
        tagged.get("OccupancyType"),
        tagged.get("OccupancyIdentifier"),
    ]
    return " ".join(p for p in parts if p).strip()
