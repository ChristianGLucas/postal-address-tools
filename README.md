# postal-address-tools

Composable [Axiom](https://axiomide.com) nodes for parsing free-form US postal addresses into labeled structured components, and for formatting structured address parts into a country-correct standardized string for ~200 countries.

## Use it from your agent or app

Every node in this package is a **live, auto-scaling API endpoint** on the
[Axiom](https://axiomide.com) marketplace — call it from an AI agent or your
own code, with nothing to self-host.

**📦 See it on the marketplace:**
https://dev.axiomide.com/marketplace/christiangeorgelucas/postal-address-tools@0.1.0

**Hook it up to an AI agent (MCP).** Add Axiom's hosted MCP server to any MCP
client and every node becomes a typed tool your agent can call — search the
catalog, inspect a schema, and invoke it directly.

```bash
# Claude Code
claude mcp add --transport http axiom https://api.axiomide.com/mcp \
  --header "Authorization: Bearer $AXIOM_API_KEY"
```

Claude Desktop, Cursor, or any config-based client:

```json
{
  "mcpServers": {
    "axiom": {
      "type": "http",
      "url": "https://api.axiomide.com/mcp",
      "headers": { "Authorization": "Bearer YOUR_AXIOM_API_KEY" }
    }
  }
}
```

**Call it from the CLI.**

```bash
axiom invoke christiangeorgelucas/postal-address-tools/ParseAddress --input '{"address":"123 N Main St Apt 4B, Springfield, IL 62701"}'
```

**Call it over HTTP.**

```bash
curl -X POST https://api.axiomide.com/invocations/v1/nodes/christiangeorgelucas/postal-address-tools/0.1.0/ParseAddress \
  -H "Authorization: Bearer $AXIOM_API_KEY" \
  -H 'Content-Type: application/json' \
  -d '{"address":"123 N Main St Apt 4B, Springfield, IL 62701"}'
```

### Get started free

Install the CLI:

```bash
# macOS / Linux — Homebrew
brew install axiomide/tap/axiom

# macOS / Linux — install script
curl -fsSL https://raw.githubusercontent.com/AxiomIDE/axiom-releases/main/install.sh | sh
```

**Windows:** download the `windows/amd64` `.zip` from the
[releases page](https://github.com/AxiomIDE/axiom-releases/releases), unzip
it, and put `axiom.exe` on your `PATH`.

Then `axiom version` to verify, `axiom login` (GitHub or Google) to
authenticate, and create an API key under **Console → API Keys**. Docs and
sign-up at **[axiomide.com](https://axiomide.com)**.

## What this covers — and what it honestly doesn't

- **Parsing is US-only.** `ParseAddress` and `TagAddressTokens` wrap
  [`usaddress`](https://github.com/datamade/usaddress), a CRF model trained
  on US address data. It does not parse addresses from other countries.
- **Formatting is international.** `FormatAddress` wraps
  [`addressformatting`](https://github.com/pudo/addressformatting), a Python
  port of [OpenCageData's `address-formatting`](https://github.com/OpenCageData/address-formatting)
  Mustache templates, and covers ~200 countries. It takes already-structured
  components (house number, road, city, postcode, country code, ...) — it
  does not parse free text for non-US addresses.
- `ParseAddress`'s output includes convenience fields
  (`line1`/`line2`/`city`/`province_or_state`/`postal_or_zip`/`country`)
  designed to feed directly into a US address-verification node with no
  manual field mapping.

## Nodes

| Node | Input → Output | What it does |
|---|---|---|
| `ParseAddress` | `ParseAddressInput` → `USAddressComponents` | Parse one free-form US address string into USPS Thoroughfare/Landmark/Postal-Address-Data-Standard components (street number, directionals, unit, city, state, ZIP, PO Box, etc.), plus verification-ready convenience fields. |
| `TagAddressTokens` | `TagAddressTokensInput` → `AddressTokens` | Tag every token of a free-form US address string with its USPS label, in original order, without collapsing repeats — the raw stream `ParseAddress` groups into components. |
| `FormatAddress` | `FormatAddressInput` → `FormattedAddress` | Render structured OpenStreetMap/Nominatim-style address components into a standardized, country-correct string (multi-line and one-line layouts). |
| `ListSupportedCountries` | `ListSupportedCountriesInput` → `SupportedCountries` | List every ISO 3166-1 alpha-2 country code with a dedicated `FormatAddress` template. |
| `ListAddressLabels` | `ListAddressLabelsInput` → `AddressLabels` | List the full USPS label vocabulary `TagAddressTokens` and `USAddressComponents.raw_labels` use. |

## License

MIT — see [LICENSE](./LICENSE). Built for the [Axiom](https://axiomide.com) marketplace.

This package wraps:
- [`usaddress`](https://github.com/datamade/usaddress) (MIT), by the DataMade team.
- [`addressformatting`](https://github.com/pudo/addressformatting) (BSD-3-Clause), a Python port of [OpenCageData's `address-formatting`](https://github.com/OpenCageData/address-formatting) (code MIT; the bundled `worldwide.yml` template data is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), © OpenCageData contributors).
