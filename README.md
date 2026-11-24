# Document Provenance Specification

**Status: 1.0, draft 1.** Nothing in this specification is stable until the final version 1.0.

An XMP extension schema for what a generated PDF says about itself: the sources
it was built from, the observations made about its source material (evidence),
its lineage, and how long its record is kept (retention).

- `document-provenance-spec.tex`, `body.tex`: the specification
- `examples/xmp-provenance.rdf`: the complete example packet from the *Worked example* section
- `schema/pdfa-extension-schema.xmp`: the extension-schema description of both namespaces,
  in the `pdfaExtension` form of ISO 19005, for a producer to copy into its packet
- `schema/document-provenance-spec.rng`: a RELAX NG schema for the `xdp` and `xdap`
  properties in a packet, element form only (see its header); not an ISO 16684-2 schema
- `schema/test-schema.py`: checks the RELAX NG schema against the example and against
  copies of it that each break one rule (`make check`, needs `xmllint`)

## Building the PDF

Needs TeX Live and the public [texmf-packaging](https://github.com/Xerdi/texmf-packaging) tree:

    make PACKAGING=/path/to/texmf-packaging

## Licence

The text of this specification (`document-provenance-spec.tex`, `body.tex`)
and the PDF built from it are licensed under
[CC BY-ND 4.0](https://creativecommons.org/licenses/by-nd/4.0/) (see `LICENSE`):
anyone may share them, unmodified and with attribution.

The schemas, the example and the build and test scripts (`schema/`, `examples/`,
`Makefile`) are licensed under [0BSD](https://spdx.org/licenses/0BSD.html)
(see `LICENSE-CODE`): copy, modify and embed them freely, without attribution.
That includes copying the extension-schema description into a produced PDF.

The Xerdi name and logo are licensed under neither.

Anyone may implement this specification, royalty-free.

## Namespaces

The specification has no abbreviation of its own. The prefixes are named after
the systems the two schemas were designed for: `xdp` after XDP (Xerdi's
Documentation Project, the typesetting producer) and `xdap` after XDAP (Xerdi's
Document Automation Platform, the custodian). Any producer or custodian may use
them; a consumer binds on the namespace URI, not on the prefix.

Only Xerdi publishes versions of this specification under
`http://ns.xerdi.com/xdp/` and `http://ns.xerdi.com/xdap/`.
A modified schema may exist under its licence, but must not use these namespace
URIs for its own definitions.
