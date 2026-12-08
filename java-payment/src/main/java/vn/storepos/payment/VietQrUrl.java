package vn.storepos.payment;

import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.regex.Pattern;

/** Creates a VietQR image URL only; it does not initiate or verify a transfer. */
public final class VietQrUrl {
    private static final Pattern BIN = Pattern.compile("\\d{6}");
    private static final Pattern ACCOUNT = Pattern.compile("\\d{6,19}");
    private VietQrUrl() {}

    public static String build(String bankBin, String accountNumber, String accountName,
                               long amountVnd, String reference) {
        if (!BIN.matcher(bankBin).matches() || !ACCOUNT.matcher(accountNumber).matches())
            throw new IllegalArgumentException("Invalid bank BIN or account number");
        if (accountName == null || accountName.isBlank() || amountVnd <= 0)
            throw new IllegalArgumentException("Account name and positive VND amount are required");
        if (reference == null || !reference.matches("[A-Za-z0-9_-]{1,25}"))
            throw new IllegalArgumentException("Invalid transfer reference");
        String path = bankBin + "-" + accountNumber + "-compact2.png";
        return "https://img.vietqr.io/image/" + path + "?amount=" + amountVnd
            + "&addInfo=" + encode(reference) + "&accountName=" + encode(accountName);
    }

    private static String encode(String value) {
        return URLEncoder.encode(value, StandardCharsets.UTF_8);
    }
}
