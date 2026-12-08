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

/// Multiply a unit VND price by whole units with overflow checks.
pub fn calculate_line_total(unit_price: i64, quantity: i64) -> Result<i64, &'static str> {
    if unit_price < 0 || quantity <= 0 {
        return Err("unit price must be non-negative and quantity must be positive");
    }
    unit_price.checked_mul(quantity).ok_or("line total overflow")
}

/// Apply a percentage discount expressed in basis points (100 = 1%).
/// Rounds down to a whole VND, which avoids discounting more than the exact fraction.
pub fn discount_from_basis_points(subtotal: i64, basis_points: u32) -> Result<i64, &'static str> {
    if subtotal < 0 || basis_points > 10_000 {
        return Err("subtotal must be non-negative and discount must be at most 100 percent");
    }
    Ok(((subtotal as i128 * basis_points as i128) / 10_000) as i64)
}

/// Recommend stock for lead time plus safety days. Sales rate is milli-units/day.
pub fn reorder_quantity(stock: i64, sales_milli_per_day: i64,
                        lead_days: u32, safety_days: u32) -> Result<i64, &'static str> {
    if stock < 0 || sales_milli_per_day < 0 {
        return Err("stock and sales rate must not be negative");
    }
    let days = (lead_days as i128) + (safety_days as i128);
    let demand_milli = (sales_milli_per_day as i128)
        .checked_mul(days).ok_or("reorder demand overflow")?;
    let target_units = (demand_milli + 999) / 1000;
    let needed = target_units - stock as i128;
    if needed <= 0 {
        return Ok(0);
    }
    i64::try_from(needed).map_err(|_| "reorder quantity overflow")
}

/// Normalize a keyboard-wedge scanner value for exact SKU/barcode lookup.
pub fn normalize_scanner_code(raw: &str) -> Result<String, &'static str> {
    let code = raw.trim();
    if code.is_empty() || code.len() > 64 || !code.is_ascii() {
        return Err("scanner code must contain 1 to 64 ASCII characters");
    }
    if !code.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_') {
        return Err("scanner code contains unsupported characters");
    }
    Ok(code.to_ascii_uppercase())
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
fn line_total(unit_price: i64, quantity: i64) -> PyResult<i64> {
    calculate_line_total(unit_price, quantity).map_err(pyo3::exceptions::PyValueError::new_err)
}

#[pyfunction]
fn percentage_discount(subtotal: i64, basis_points: u32) -> PyResult<i64> {
    discount_from_basis_points(subtotal, basis_points)
        .map_err(pyo3::exceptions::PyValueError::new_err)
}

#[pyfunction]
fn suggested_reorder_quantity(stock: i64, sales_milli_per_day: i64,
                              lead_days: u32, safety_days: u32) -> PyResult<i64> {
    reorder_quantity(stock, sales_milli_per_day, lead_days, safety_days)
        .map_err(pyo3::exceptions::PyValueError::new_err)
}

#[pyfunction]
fn normalize_barcode(raw: &str) -> PyResult<String> {
    normalize_scanner_code(raw).map_err(pyo3::exceptions::PyValueError::new_err)
}

#[pyfunction]
fn validate_ean_upc(code: &str) -> bool {
    valid_ean_upc(code)
}

#[pymodule]
fn rust_core(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(calculate_total, module)?)?;
    module.add_function(wrap_pyfunction!(calculate_change, module)?)?;
    module.add_function(wrap_pyfunction!(line_total, module)?)?;
    module.add_function(wrap_pyfunction!(percentage_discount, module)?)?;
    module.add_function(wrap_pyfunction!(suggested_reorder_quantity, module)?)?;
    module.add_function(wrap_pyfunction!(normalize_barcode, module)?)?;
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
    fn line_and_percentage_math_use_whole_vnd() {
        assert_eq!(calculate_line_total(1_250, 4), Ok(5_000));
        assert!(calculate_line_total(i64::MAX, 2).is_err());
        assert_eq!(discount_from_basis_points(10_001, 1_000), Ok(1_000));
        assert!(discount_from_basis_points(100, 10_001).is_err());
    }

    #[test]
    fn reorder_recommendation_rounds_demand_up() {
        assert_eq!(reorder_quantity(2, 1_250, 4, 2), Ok(6));
        assert_eq!(reorder_quantity(10, 1_000, 2, 1), Ok(0));
        assert!(reorder_quantity(0, -1, 2, 1).is_err());
    }

    #[test]
    fn scanner_input_is_normalized_and_checked() {
        assert_eq!(normalize_scanner_code("  ab-123\n"), Ok("AB-123".to_string()));
        assert!(normalize_scanner_code("bad code").is_err());
        assert!(valid_ean_upc("4006381333931"));
        assert!(!valid_ean_upc("4006381333932"));
        assert!(!valid_ean_upc("12ABC"));
    }
}
