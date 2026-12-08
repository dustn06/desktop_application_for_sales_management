#include "storepos.hpp"
#include <stdexcept>

namespace storepos {

VndAmount::VndAmount(std::int64_t amount) : value(amount) {
    if (amount < 0) throw std::invalid_argument("VND amount must not be negative");
}

VndAmount VndAmount::subtract(const VndAmount& discount) const {
    if (discount.value > value) throw std::invalid_argument("Discount exceeds subtotal");
    return VndAmount(value - discount.value);
}

VndAmount VndAmount::change_from(const VndAmount& tendered) const {
    if (tendered.value < value) throw std::invalid_argument("Payment is insufficient");
    return VndAmount(tendered.value - value);
}

} // namespace storepos
