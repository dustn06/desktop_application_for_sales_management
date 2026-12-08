#include "storepos.hpp"
#include <cassert>
#include <chrono>
#include <stdexcept>

int main() {
    using namespace std::chrono;
    using namespace storepos;
    const VndAmount total = VndAmount(20'000).subtract(VndAmount(1'000));
    assert(total.value == 19'000);
    assert(total.change_from(VndAmount(20'000)).value == 1'000);

    bool underpayment_rejected = false;
    try { (void) total.change_from(VndAmount(18'000)); }
    catch (const std::invalid_argument&) { underpayment_rejected = true; }
    assert(underpayment_rejected);

    const auto now = system_clock::now();
    PaymentIntent intent("POS123ABC", 19'000, now + minutes(2));
    intent.confirm_after_verification(19'000, now);
    assert(intent.status(now) == IntentStatus::paid);

    bool mismatch_rejected = false;
    try { PaymentIntent bad("POS124ABC", 19'000, now + minutes(2));
          bad.confirm_after_verification(18'000, now); }
    catch (const std::invalid_argument&) { mismatch_rejected = true; }
    assert(mismatch_rejected);
    return 0;
}
