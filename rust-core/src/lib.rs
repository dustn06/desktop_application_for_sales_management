use pyo3::prelude::*;

/// Calculate a non-negative sale total after a fixed-amount discount.
#[pyfunction]
fn calculate_total(subtotal: i64, discount: i64) -> PyResult<i64> {
    if subtotal < 0 || discount < 0 {
        return Err(pyo3::exceptions::PyValueError::new_err(
            "subtotal and discount must not be negative",
        ));
    }
    Ok(subtotal.saturating_sub(discount).max(0))
}

#[pymodule]
fn rust_core(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(calculate_total, module)?)?;
    Ok(())
}
