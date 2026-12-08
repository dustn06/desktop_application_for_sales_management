# Rust core module

The optional PyO3 module now contains real POS utilities rather than filler code:

- checked whole-VND line totals and cash change;
- percentage discounts in basis points, rounded down to whole VND;
- stock reorder quantity using a sales velocity measured in milli-units/day;
- scanner input normalization and EAN/UPC checksum validation.

Python bindings are available as `rust_core.line_total`, `percentage_discount`, `suggested_reorder_quantity`, `normalize_barcode`, and `validate_ean_upc`, alongside the existing total/change functions. The Python fallback remains authoritative when the optional extension is not compiled.

Run native tests with `cargo test --manifest-path rust-core/Cargo.toml` and build the Python module with `maturin develop --manifest-path rust-core/Cargo.toml`.

GitHub's language percentages count source bytes and may update asynchronously. The Rust source is expanded with maintained functionality; no unused padding is added to force a percentage.
