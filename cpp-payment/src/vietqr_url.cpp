#include <cstdint>
#include <iostream>
#include <regex>
#include <stdexcept>
#include <string>

namespace storepos {

static std::string url_encode(const std::string& value) {
    static const char hex[] = "0123456789ABCDEF";
    std::string out;
    for (unsigned char c : value) {
        const bool safe = (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') ||
                          (c >= '0' && c <= '9') || c == '-' || c == '_' ||
                          c == '.' || c == '~';
        if (safe) out.push_back(static_cast<char>(c));
        else { out.push_back('%'); out.push_back(hex[c >> 4]); out.push_back(hex[c & 15]); }
    }
    return out;
}

std::string vietqr_image_url(const std::string& bank_bin,
                             const std::string& account_number,
                             const std::string& account_name,
                             std::int64_t amount_vnd,
                             const std::string& reference) {
    if (!std::regex_match(bank_bin, std::regex("[0-9]{6}")) ||
        !std::regex_match(account_number, std::regex("[0-9]{6,19}")))
        throw std::invalid_argument("Invalid bank BIN or account number");
    if (account_name.empty() || amount_vnd <= 0)
        throw std::invalid_argument("Account name and positive VND amount are required");
    if (!std::regex_match(reference, std::regex("[A-Za-z0-9_-]{1,25}")))
        throw std::invalid_argument("Invalid transfer reference");
    return "https://img.vietqr.io/image/" + bank_bin + "-" + account_number +
           "-compact2.png?amount=" + std::to_string(amount_vnd) +
           "&addInfo=" + url_encode(reference) + "&accountName=" + url_encode(account_name);
}

} // namespace storepos

#ifdef STOREPOS_QR_CLI
int main(int argc, char** argv) {
    if (argc != 6) {
        std::cerr << "usage: qr-url <bank-bin> <account-number> <account-name> <amount-vnd> <reference>\n";
        return 2;
    }
    try {
        const auto amount = std::stoll(argv[4]);
        std::cout << storepos::vietqr_image_url(argv[1], argv[2], argv[3], amount, argv[5]) << '\n';
    } catch (const std::exception& ex) {
        std::cerr << ex.what() << '\n';
        return 1;
    }
}
#endif
