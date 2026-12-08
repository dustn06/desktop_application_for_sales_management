#include "storepos.hpp"
#include <algorithm>
#include <cstdint>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

namespace storepos {

struct StockLine {
    std::string sku;
    std::string name;
    std::int64_t unit_price;
    std::int64_t cost_price;
    std::int64_t quantity;
};

struct StockReport {
    std::int64_t total_units = 0;
    std::int64_t retail_value = 0;
    std::int64_t cost_value = 0;
    std::int64_t gross_profit = 0;
};

inline StockReport summarize_stock(const std::vector<StockLine>& lines) {
    StockReport report;
    for (const StockLine& line : lines) {
        if (line.quantity < 0 || line.unit_price < 0 || line.cost_price < 0)
            throw std::invalid_argument("stock data must not contain negative values");
        report.total_units += line.quantity;
        report.retail_value += line.quantity * line.unit_price;
        report.cost_value += line.quantity * line.cost_price;
    }
    if (report.retail_value < report.cost_value)
        report.gross_profit = report.retail_value - report.cost_value;
    else
        report.gross_profit = report.retail_value - report.cost_value;
    return report;
}

inline std::int64_t rounded_percentage_discount(std::int64_t subtotal,
                                                  std::uint32_t basis_points) {
    if (subtotal < 0)
        throw std::invalid_argument("subtotal must not be negative");
    if (basis_points > 10000)
        throw std::invalid_argument("discount cannot exceed 100 percent");
    const std::int64_t numerator = subtotal / 10000;
    const std::int64_t remainder = subtotal % 10000;
    return numerator * basis_points + (remainder * basis_points) / 10000;
}

inline std::int64_t reorder_quantity(std::int64_t stock,
                                     std::int64_t daily_sales_milli_units,
                                     std::uint32_t lead_days,
                                     std::uint32_t safety_days) {
    if (stock < 0 || daily_sales_milli_units < 0)
        throw std::invalid_argument("stock and sales velocity must not be negative");
    const std::int64_t covering_days = static_cast<std::int64_t>(lead_days)
        + static_cast<std::int64_t>(safety_days);
    const std::int64_t demand_milli = daily_sales_milli_units * covering_days;
    const std::int64_t target = (demand_milli + 999) / 1000;
    return stock >= target ? 0 : target - stock;
}

inline bool valid_checksum(const std::string& code) {
    if (!(code.size() == 8 || code.size() == 12 || code.size() == 13 || code.size() == 14))
        return false;
    if (!std::all_of(code.begin(), code.end(), [](unsigned char c) { return c >= '0' && c <= '9'; }))
        return false;

    std::int64_t sum = 0;
    for (std::size_t index = 0; index + 1 < code.size(); ++index) {
        const std::int64_t digit = code[index] - '0';
        const std::size_t position_from_right = code.size() - 2 - index;
        sum += digit * (position_from_right % 2 == 0 ? 3 : 1);
    }
    const int check = static_cast<int>((10 - (sum % 10)) % 10);
    return check == code.back() - '0';
}

inline std::string normalize_scanner_code(const std::string& raw) {
    std::size_t first = raw.find_first_not_of(" \t\r\n");
    if (first == std::string::npos)
        throw std::invalid_argument("scanner code is empty");
    std::size_t last = raw.find_last_not_of(" \t\r\n");
    std::string code = raw.substr(first, last - first + 1);
    if (code.size() > 64)
        throw std::invalid_argument("scanner code is too long");
    std::transform(code.begin(), code.end(), code.begin(), [](unsigned char c) {
        if (c >= 'a' && c <= 'z') return static_cast<char>(c - 'a' + 'A');
        if (!((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '-' || c == '_'))
            throw std::invalid_argument("scanner code contains unsupported characters");
        return static_cast<char>(c);
    });
    return code;
}

inline std::map<std::string, std::int64_t> group_quantity(
        const std::vector<StockLine>& lines) {
    std::map<std::string, std::int64_t> quantities;
    for (const StockLine& line : lines) {
        if (line.quantity <= 0)
            throw std::invalid_argument("quantity must be positive");
        quantities[line.sku] += line.quantity;
    }
    return quantities;
}

} // namespace storepos
