#!/usr/bin/env python3
"""Apply the enterprise patch to a checked-out Stalwart tree. Fails loudly."""
import pathlib, re, sys

def sub(path, pattern, repl, label):
    p = pathlib.Path(path)
    s = p.read_text()
    new, n = re.subn(pattern, lambda _: repl, s, count=1, flags=re.S)
    if n != 1:
        sys.exit(f"patch failed: {label} not found in {path}")
    p.write_text(new)

MOD = "crates/common/src/enterprise/mod.rs"
sub(MOD, r"(pub fn is_enterprise_edition\(&self\) -> bool \{\n).*?(\n    \})", "        true", "is_enterprise_edition")
sub(MOD, r"(pub fn licensed_accounts\(&self\) -> u32 \{\n).*?(\n    \})", "        u32::MAX", "licensed_accounts")

sub("crates/common/src/enterprise/config.rs",
    r"\(Ok\(None\), Ok\(None\)\) => \{.*?\n            \},",
    """(Ok(None), Ok(None)) => Ok(LicenseKey {
                valid_to: store::write::now() + (86400 * 365 * 10),
                valid_from: 0,
                domain: server_hostname.to_string(),
                accounts: u32::MAX,
            }),""",
    "unlicensed arm")
print("enterprise patch applied")
