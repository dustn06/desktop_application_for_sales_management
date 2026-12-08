# Language balance and architecture

GitHub's language bar measures source-code bytes, not feature quality or number of files. It cannot be made exactly 20% each just by adding folders, and padding files with meaningless code would make the project harder to maintain. This repository therefore keeps the Python/Tkinter application as the main UI and adds meaningful modules for each requested language:

| Language | Responsibility |
| --- | --- |
| Python | Desktop UI, SQLite service, dynamic QR payment lifecycle |
| SQL | Database constraints, returns/register tables, reporting views |
| Java | Validated payment-intent lifecycle for JVM integrations |
| Rust | Checked VND calculations, change and EAN/UPC validation; Python bindings |
| C++ | VND value type, payment-intent lifecycle and QR URL library |

These are deliberately complementary implementations, not five copies of the entire app. The language percentages will change based on actual source size after GitHub re-indexes the default branch. Aim for similar **maintained functionality**, rather than exact byte counts.

## Build and test the language modules

```sh
python -m pytest
cargo test --manifest-path rust-core/Cargo.toml
(cd java-payment && mvn test)
cmake -S cpp-payment -B build && cmake --build build && ctest --test-dir build
```

Payment intent examples only model pending/paid state. A real order must be marked paid only after trusted bank/acquirer verification; the customer's OTP remains in their own banking app.
