use pyo3::prelude::*;

/// Exact integer VND calculations shared by the Python POS and Rust clients.
pub fn calculate_total_vnd(subtotal: i64, discount: i64) -> Result<i64, &'static str> {
    if subtotal < 0 || discount < 0 {
        return Err("subtotal and discount must not be negative");
    }
    if discount > subtotal {
        return Err("discount must not exceed subtotal");
    }
    subtotal.checked_sub(discount).ok_or("total overflow")
}

pub fn calculate_change_vnd(total: i64, tendered: i64) -> Result<i64, &'static str> {
    if total < 0 || tendered < 0 {
        return Err("amounts must not be negative");
    }
    tendered.checked_sub(total).ok_or("payment is insufficient")
}

/// Validates an 8/12/13/14 digit EAN/UPC check digit.
pub fn valid_ean_upc(code: &str) -> bool {
    if !matches!(code.len(), 8 | 12 | 13 | 14) || !code.bytes().all(|b| b.is_ascii_digit()) {
        return false;
    }
    let (body, check) = code.split_at(code.len() - 1);
    let Some(check_digit) = check.bytes().next().map(|b| (b - b'0') as u32) else {
        return false;
    };
    let sum: u32 = body
        .bytes()
        .rev()
        .enumerate()
        .map(|(index, byte)| {
            let digit = (byte - b'0') as u32;
            digit * if index % 2 == 0 { 3 } else { 1 }
        })
        .sum();
    (10 - sum % 10) % 10 == check_digit
}

#[pyfunction]
fn calculate_total(subtotal: i64, discount: i64) -> PyResult<i64> {
    calculate_total_vnd(subtotal, discount).map_err(pyo3::exceptions::PyValueError::new_err)
}

#[pyfunction]
fn calculate_change(total: i64, tendered: i64) -> PyResult<i64> {
    calculate_change_vnd(total, tendered).map_err(pyo3::exceptions::PyValueError::new_err)
}

#[pyfunction]
fn validate_ean_upc(code: &str) -> bool {
    valid_ean_upc(code)
}

#[pymodule]
fn rust_core(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(calculate_total, module)?)?;
    module.add_function(wrap_pyfunction!(calculate_change, module)?)?;
    module.add_function(wrap_pyfunction!(validate_ean_upc, module)?)?;
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn vnd_totals_are_exact_and_checked() {
        assert_eq!(calculate_total_vnd(25_000, 2_500), Ok(22_500));
        assert!(calculate_total_vnd(10, 11).is_err());
        assert!(calculate_total_vnd(i64::MAX, -1).is_err());
    }

    #[test]
    fn cash_change_rejects_underpayment() {
        assert_eq!(calculate_change_vnd(19_000, 20_000), Ok(1_000));
        assert!(calculate_change_vnd(19_000, 18_000).is_err());
    }

    #[test]
    fn ean_checksum_is_checked() {
        assert!(valid_ean_upc("4006381333931"));
        assert!(!valid_ean_upc("4006381333932"));
        assert!(!valid_ean_upc("12ABC"));
    }
}
