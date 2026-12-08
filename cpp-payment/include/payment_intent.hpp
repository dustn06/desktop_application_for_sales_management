#include <chrono>
#include <cstdint>
#include <stdexcept>
#include <string>

namespace storepos {

enum class IntentStatus { pending, paid, cancelled, expired };

/// A small, in-memory representation of a pending transfer request.
/// It does not communicate with a bank and must only be confirmed after trusted
/// bank/acquirer verification or merchant-side bank statement review.
class PaymentIntent {
public:
    PaymentIntent(std::string reference, std::int64_t amount_vnd,
                  std::chrono::system_clock::time_point expires_at)
        : reference_(std::move(reference)), amount_vnd_(amount_vnd), expires_at_(expires_at) {
        if (reference_.empty() || reference_.size() > 25 || amount_vnd_ <= 0)
            throw std::invalid_argument("Invalid payment reference or amount");
        for (const unsigned char c : reference_) {
            if (!((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
                  (c >= '0' && c <= '9') || c == '_' || c == '-'))
                throw std::invalid_argument("Invalid payment reference");
        }
    }

    const std::string& reference() const noexcept { return reference_; }
    std::int64_t amount_vnd() const noexcept { return amount_vnd_; }

    IntentStatus status(std::chrono::system_clock::time_point now =
                            std::chrono::system_clock::now()) {
        expire_if_needed(now);
        return status_;
    }

    void confirm_after_verification(std::int64_t received_vnd,
                                    std::chrono::system_clock::time_point now =
                                        std::chrono::system_clock::now()) {
        expire_if_needed(now);
        if (status_ != IntentStatus::pending)
            throw std::logic_error("Intent is not pending");
        if (received_vnd != amount_vnd_)
            throw std::invalid_argument("Received amount does not match intent");
        status_ = IntentStatus::paid;
    }

    void cancel(std::chrono::system_clock::time_point now =
                    std::chrono::system_clock::now()) {
        expire_if_needed(now);
        if (status_ != IntentStatus::pending)
            throw std::logic_error("Intent is not pending");
        status_ = IntentStatus::cancelled;
    }

private:
    void expire_if_needed(std::chrono::system_clock::time_point now) {
        if (status_ == IntentStatus::pending && now >= expires_at_)
            status_ = IntentStatus::expired;
    }

    std::string reference_;
    std::int64_t amount_vnd_;
    std::chrono::system_clock::time_point expires_at_;
    IntentStatus status_{IntentStatus::pending};
};

} // namespace storepos
