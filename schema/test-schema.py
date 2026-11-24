#!/usr/bin/env python3
# SPDX-License-Identifier: 0BSD (see LICENSE-CODE)
"""Check the RELAX NG schema against the example and against broken copies of it.

The example must validate.  Every mutation breaks exactly one rule of the
specification and must be rejected; a mutation that validates means the
schema does not check that rule.  Needs xmllint.
"""
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
SCHEMA = HERE / "document-provenance-spec.rng"
EXAMPLE = HERE.parent / "examples" / "xmp-provenance.rdf"

# (rule broken, text to find, replacement).  Each find string occurs once.
MUTATIONS = [
    ("digest algorithm outside the closed set",
     "<xdp:algorithm>SHA-256</xdp:algorithm>\n     <xdp:digestValue>9f86",
     "<xdp:algorithm>MD5</xdp:algorithm>\n     <xdp:digestValue>9f86"),
    ("truncated digest",
     "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08",
     "9f86d081884c7d65"),
    ("truncated inputDigest",
     "5b62cedfcd253edea15dbd983f0bbf64f2565ad33b7867753d117fd317240f6f",
     "5b62cedfcd253ede"),
    ("inputDigest that is not a Digest struct",
     "<xdp:inputDigest rdf:parseType=\"Resource\">\n    <xdp:algorithm>SHA-256</xdp:algorithm>\n    <xdp:digestValue>5b62cedfcd253edea15dbd983f0bbf64f2565ad33b7867753d117fd317240f6f</xdp:digestValue>\n   </xdp:inputDigest>",
     "<xdp:inputDigest>5b62cedfcd253edea15dbd983f0bbf64f2565ad33b7867753d117fd317240f6f</xdp:inputDigest>"),
    ("inputDigest twice",
     "<xdp:inputDigest rdf:parseType=\"Resource\">\n    <xdp:algorithm>SHA-256</xdp:algorithm>\n    <xdp:digestValue>5b62cedfcd253edea15dbd983f0bbf64f2565ad33b7867753d117fd317240f6f</xdp:digestValue>\n   </xdp:inputDigest>",
     "<xdp:inputDigest rdf:parseType=\"Resource\">\n    <xdp:algorithm>SHA-256</xdp:algorithm>\n    <xdp:digestValue>5b62cedfcd253edea15dbd983f0bbf64f2565ad33b7867753d117fd317240f6f</xdp:digestValue>\n   </xdp:inputDigest><xdp:inputDigest rdf:parseType=\"Resource\">\n    <xdp:algorithm>SHA-256</xdp:algorithm>\n    <xdp:digestValue>5b62cedfcd253edea15dbd983f0bbf64f2565ad33b7867753d117fd317240f6f</xdp:digestValue>\n   </xdp:inputDigest>"),
    ("SHA-1 as a digest algorithm",
     [("<xdp:algorithm>SHA-256</xdp:algorithm>\n     <xdp:digestValue>9f86",
       "<xdp:algorithm>SHA-1</xdp:algorithm>\n     <xdp:digestValue>9f86")]),
    ("git-sha1 outside a source-commit record",
     [('<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>SHA-256</xdp:algorithm>\n       <xdp:digestValue>5f2b1e4c8a37d90b6e1f2c53a8d47b90ce3f1a6d258b7c04e9f3a1b6d2c58e07</xdp:digestValue>', '<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>git-sha1</xdp:algorithm>\n       <xdp:digestValue>a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdp:digestValue>')]),
    ("source-commit with a SHA-256 digest", [('<xdp:kind>source-signature</xdp:kind>', '<xdp:kind>source-commit</xdp:kind>'), ('<xdp:finding>valid</xdp:finding>', '<xdp:finding>verified</xdp:finding>'), ('<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>SHA-256</xdp:algorithm>\n       <xdp:digestValue>5f2b1e4c8a37d90b6e1f2c53a8d47b90ce3f1a6d258b7c04e9f3a1b6d2c58e07</xdp:digestValue>', '<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>SHA-256</xdp:algorithm>\n       <xdp:digestValue>5f2b1e4c8a37d90b6e1f2c53a8d47b90ce3f1a6d258b7c04e9f3a1b6d2c58e07</xdp:digestValue>')]),
    ("source-commit with a truncated commit id", [('<xdp:kind>source-signature</xdp:kind>', '<xdp:kind>source-commit</xdp:kind>'), ('<xdp:finding>valid</xdp:finding>', '<xdp:finding>verified</xdp:finding>'), ('<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>SHA-256</xdp:algorithm>\n       <xdp:digestValue>5f2b1e4c8a37d90b6e1f2c53a8d47b90ce3f1a6d258b7c04e9f3a1b6d2c58e07</xdp:digestValue>', '<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>git-sha1</xdp:algorithm>\n       <xdp:digestValue>a4fa479</xdp:digestValue>')]),
    ("abbreviated commit id",
     "<xdp:edtCommit>a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdp:edtCommit>",
     "<xdp:edtCommit>a4fa479</xdp:edtCommit>"),
    ("sourceTuple without toolchain",
     "<xdp:toolchain>", "<xdp:toolchainX>"),
    ("sourceDateEpoch with wall-clock",
     "<xdp:timestampGuarantee>wall-clock</xdp:timestampGuarantee>",
     "<xdp:timestampGuarantee>wall-clock</xdp:timestampGuarantee>"
     "<xdp:sourceDateEpoch>1755866527</xdp:sourceDateEpoch>"),
    ("source-date-epoch without sourceDateEpoch",
     "<xdp:timestampGuarantee>wall-clock</xdp:timestampGuarantee>",
     "<xdp:timestampGuarantee>source-date-epoch</xdp:timestampGuarantee>"),
    ("evidence without recordRef",
     "<xdp:recordRef>https://archive.example.org/v1/documents/20260814T090301-1f3ac902</xdp:recordRef>\n     </rdf:li>\n     <rdf:li",
     "</rdf:li>\n     <rdf:li"),
    ("finding on a source-document record",
     "<xdp:observedBy>xdap-api 1.4.0</xdp:observedBy>",
     "<xdp:observedBy>xdap-api 1.4.0</xdp:observedBy><xdp:finding>valid</xdp:finding>"),
    ("commit vocabulary on a signature record",
     "<xdp:finding>valid</xdp:finding>",
     "<xdp:finding>verified</xdp:finding>"),
    ("source-signature without a finding",
     "<xdp:finding>valid</xdp:finding>", ""),
    ("unknown evidence kind",
     "<xdp:kind>source-document</xdp:kind>",
     "<xdp:kind>screenshot</xdp:kind>"),
    ("xdap property without archiveRecord",
     "<xdap:archiveRecord>https://archive.example.org/v1/documents/20260822T144207-4b7e0d13/manifest.json</xdap:archiveRecord>",
     ""),
    ("origin outside the closed set",
     "<xdap:origin>built</xdap:origin>", "<xdap:origin>copied</xdap:origin>"),
    ("event trigger without triggerEvent",
     "<xdap:triggerEvent>contract-end</xdap:triggerEvent>", ""),
    ("period with a permanent trigger",
     "<xdap:trigger>event</xdap:trigger>\n    <xdap:triggerEvent>contract-end</xdap:triggerEvent>",
     "<xdap:trigger>permanent</xdap:trigger>"),
    ("period that is not an ISO 8601 duration",
     "<xdap:period>P7Y</xdap:period>", "<xdap:period>7 years</xdap:period>"),
    ("triggerDate and period without dispositionDate",
     "<xdap:period>P7Y</xdap:period>",
     "<xdap:period>P7Y</xdap:period><xdap:triggerDate>2030-01-01</xdap:triggerDate>"),
    ("dispositionDate without calculatedAt",
     "<xdap:period>P7Y</xdap:period>",
     "<xdap:period>P7Y</xdap:period><xdap:triggerDate>2030-01-01</xdap:triggerDate>"
     "<xdap:dispositionDate>2037-01-01</xdap:dispositionDate>"),
    ("legalHold that is not an XMP Boolean",
     "<xdap:legalHold>False</xdap:legalHold>", "<xdap:legalHold>no</xdap:legalHold>"),
    ("xdp:records, deliberately not introduced",
     "<xdp:toolchain>",
     "<xdp:records><rdf:Seq><rdf:li>party/example@1</rdf:li></rdf:Seq></xdp:records><xdp:toolchain>"),
    ("archiveRecord over plain http",
     "<xdap:archiveRecord>https://archive.example.org",
     "<xdap:archiveRecord>http://archive.example.org"),
    ("custodianContact that is not a Bag",
     "<xdap:custodianContact>\n    <rdf:Bag>\n     <rdf:li>mailto:archive@example.org</rdf:li>\n     <rdf:li>https://example.org/archive/</rdf:li>\n    </rdf:Bag>\n   </xdap:custodianContact>",
     "<xdap:custodianContact>mailto:archive@example.org</xdap:custodianContact>"),
    ("policySource with an abbreviated commit",
     "<xdap:policySource>legal/agreement-addendum@a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdap:policySource>",
     "<xdap:policySource>legal/agreement-addendum@a4fa479</xdap:policySource>"),
    ("policySource as a repository URI",
     "<xdap:policySource>legal/agreement-addendum@a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdap:policySource>",
     "<xdap:policySource>ssh://git@git.example.org/templates.git@a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdap:policySource>"),
    ("property not defined by the specification",
     "<xdap:origin>built</xdap:origin>",
     "<xdap:origin>built</xdap:origin><xdap:approver>Someone</xdap:approver>"),
]

# Changes that must still validate: order and serialisation are not the rule.
ACCEPTED = [
    ("fields in another order",
     "<xdp:edtRef>legal/agreement-addendum</xdp:edtRef>\n    <xdp:edtCommit>a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdp:edtCommit>",
     "<xdp:edtCommit>a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdp:edtCommit>\n    <xdp:edtRef>legal/agreement-addendum</xdp:edtRef>"),
    ("source-commit with git-sha1", [('<xdp:kind>source-signature</xdp:kind>', '<xdp:kind>source-commit</xdp:kind>'), ('<xdp:finding>valid</xdp:finding>', '<xdp:finding>verified</xdp:finding>'), ('<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>SHA-256</xdp:algorithm>\n       <xdp:digestValue>5f2b1e4c8a37d90b6e1f2c53a8d47b90ce3f1a6d258b7c04e9f3a1b6d2c58e07</xdp:digestValue>', '<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>git-sha1</xdp:algorithm>\n       <xdp:digestValue>a4fa4790c3d1e8b25f6047ac9e13bb2d5c8071af</xdp:digestValue>')]),
    ("source-commit with git-sha256", [('<xdp:kind>source-signature</xdp:kind>', '<xdp:kind>source-commit</xdp:kind>'), ('<xdp:finding>valid</xdp:finding>', '<xdp:finding>verified</xdp:finding>'), ('<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>SHA-256</xdp:algorithm>\n       <xdp:digestValue>5f2b1e4c8a37d90b6e1f2c53a8d47b90ce3f1a6d258b7c04e9f3a1b6d2c58e07</xdp:digestValue>', '<xdp:subjectName>Signature of the client</xdp:subjectName>\n      <xdp:digest rdf:parseType="Resource">\n       <xdp:algorithm>git-sha256</xdp:algorithm>\n       <xdp:digestValue>5f2b1e4c8a37d90b6e1f2c53a8d47b90ce3f1a6d258b7c04e9f3a1b6d2c58e07</xdp:digestValue>')]),
    ("packet without custodianContact",
     "<xdap:custodianContact>\n    <rdf:Bag>\n     <rdf:li>mailto:archive@example.org</rdf:li>\n     <rdf:li>https://example.org/archive/</rdf:li>\n    </rdf:Bag>\n   </xdap:custodianContact>", ""),
    ("packet without inputDigest",
     "<xdp:inputDigest rdf:parseType=\"Resource\">\n    <xdp:algorithm>SHA-256</xdp:algorithm>\n    <xdp:digestValue>5b62cedfcd253edea15dbd983f0bbf64f2565ad33b7867753d117fd317240f6f</xdp:digestValue>\n   </xdp:inputDigest>", ""),
    ("struct as a nested rdf:Description",
     "<xdp:payloadDigest rdf:parseType=\"Resource\">\n     <xdp:algorithm>SHA-256</xdp:algorithm>\n     <xdp:digestValue>9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08</xdp:digestValue>\n    </xdp:payloadDigest>",
     "<xdp:payloadDigest><rdf:Description><xdp:algorithm>SHA-256</xdp:algorithm><xdp:digestValue>9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08</xdp:digestValue></rdf:Description></xdp:payloadDigest>"),
    ("triggerDate, dispositionDate and calculatedAt together",
     "<xdap:period>P7Y</xdap:period>",
     "<xdap:period>P7Y</xdap:period><xdap:triggerDate>2030-01-01</xdap:triggerDate>"
     "<xdap:dispositionDate>2037-01-01</xdap:dispositionDate>"
     "<xdap:calculatedAt>2030-01-02T09:00:00Z</xdap:calculatedAt>"),
]


def validates(text):
    with tempfile.NamedTemporaryFile("w", suffix=".xmp", delete=False) as f:
        f.write(text)
    try:
        r = subprocess.run(["xmllint", "--noout", "--relaxng", str(SCHEMA), f.name],
                           capture_output=True, text=True)
        return r.returncode == 0
    finally:
        pathlib.Path(f.name).unlink()


def main():
    base = EXAMPLE.read_text()
    failures = 0
    if not validates(base):
        print("FAIL  the example does not validate")
        failures += 1
    for expect, cases in ((False, MUTATIONS), (True, ACCEPTED)):
        for case in cases:
            # (rule, find, replace) or (rule, [(find, replace), ...]):
            # several edits for a rule that needs more than one change.
            rule, edits = (case[0], case[1]) if len(case) == 2 else (case[0], [case[1:]])
            text, broken = base, False
            for find, repl in edits:
                if text.count(find) != 1:
                    print(f"ERROR {rule}: find string occurs {text.count(find)} times")
                    broken = True
                    break
                text = text.replace(find, repl)
            if broken:
                failures += 1
                continue
            ok = validates(text) == expect
            print(f"{'ok  ' if ok else 'FAIL'}  {'accepts' if expect else 'rejects'} {rule}")
            failures += not ok
    print(f"{failures} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
