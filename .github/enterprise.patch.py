#!/usr/bin/env python3
"""Apply the enterprise patch to a checked-out Stalwart tree. Fails loudly."""
import pathlib, re, sys

MOD = "crates/common/src/enterprise/mod.rs"
CFG = "crates/common/src/enterprise/config.rs"

def patch(path, pattern, repl, sig, label, max_delta=12):
    p = pathlib.Path(path)
    s = p.read_text()
    new, n = re.subn(pattern, repl, s, flags=re.S)
    if n == 0:
        sys.exit(f"patch failed: {label} — pattern not found in {path}")
    if new.count(sig) != n:
        sys.exit(f"patch failed: {label} — {new.count(sig)} definitions, only {n} replaced")
    delta = abs(new.count("\n") - s.count("\n"))
    if delta > max_delta:
        sys.exit(f"patch failed: {label} — line count moved by {delta}, match too greedy")
    p.write_text(new)
    print(f"patched {n}x: {label}")

def must_contain(path, marker, label):
    if marker not in pathlib.Path(path).read_text():
        sys.exit(f"patch failed: {label} — {marker!r} missing from {path}")

# mod.rs — every definition, signature and closing brace emitted back intact
patch(MOD,
    r"    pub fn is_enterprise_edition\(&self\) -> bool \{\n.*?\n    \}",
    "    pub fn is_enterprise_edition(&self) -> bool {\n        true\n    }",
    "pub fn is_enterprise_edition", "is_enterprise_edition")

patch(MOD,
    r"    pub fn licensed_accounts\(&self\) -> u32 \{\n.*?\n    \}",
    "    pub fn licensed_accounts(&self) -> u32 {\n        u32::MAX\n    }",
    "pub fn licensed_accounts", "licensed_accounts")

# config.rs — the whole unlicensed arm; a block-bodied arm closes with "}", not "},"
patch(CFG,
    r"\(Ok\(None\), Ok\(None\)\) => \{\n.*?\n            \}",
    """(Ok(None), Ok(None)) => Ok(LicenseKey {
                valid_to: store::write::now() + (86400 * 365 * 10),
                valid_from: 0,
                domain: server_hostname.to_string(),
                accounts: u32::MAX,
            }),""",
    "(Ok(None), Ok(None)) =>", "unlicensed license arm", max_delta=16)

# neighbours must survive
must_contain(MOD, "log_license_details", "code following the license functions")
must_contain(CFG, "classifier.validate()", "code following the license arm")

print("enterprise patch applied")
