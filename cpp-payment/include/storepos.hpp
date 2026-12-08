#pragma once
#include <chrono>
#include <cstdint>
#include <string>
#include "payment_intent.hpp"

namespace storepos {

struct VndAmount {
    std::int64_t value;
    explicit VndAmount(std::int64_t amount);
    VndAmount subtract(const VndAmount& discount) const;
    VndAmount change_from(const VndAmount& tendered) const;
};

std::string vietqr_image_url(const std::string& bank_bin,
                             const std::string& account_number,
                             const std::string& account_name,
                             std::int64_t amount_vnd,
                             const std::string& reference);

} // namespace storepos
