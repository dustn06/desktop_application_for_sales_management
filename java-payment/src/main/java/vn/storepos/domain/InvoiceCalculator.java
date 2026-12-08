package vn.storepos.domain;

import java.math.BigInteger;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;

/** Immutable POS line and exact whole-VND invoice calculation.
 * This module deliberately uses BigInteger instead of floating-point values.
 */
public final class InvoiceCalculator {
    private InvoiceCalculator() {}

    public record CartLine(String sku, String name, long unitPriceVnd,
                           long quantity, long costPriceVnd) {
        public CartLine {
            Objects.requireNonNull(sku, "sku");
            Objects.requireNonNull(name, "name");
            if (unitPriceVnd < 0 || costPriceVnd < 0)
                throw new IllegalArgumentException("Prices must not be negative");
            if (quantity <= 0) throw new IllegalArgumentException("Quantity must be positive");
        }

        public BigInteger subtotal() {
            return BigInteger.valueOf(unitPriceVnd).multiply(BigInteger.valueOf(quantity));
        }

        public BigInteger profit() {
            return BigInteger.valueOf(unitPriceVnd - costPriceVnd)
                    .multiply(BigInteger.valueOf(quantity));
        }
    }

    public record Invoice(BigInteger subtotalVnd, BigInteger discountVnd,
                          BigInteger totalVnd, BigInteger grossProfitVnd,
                          List<CartLine> lines) {
        public Invoice {
            Objects.requireNonNull(subtotalVnd, "subtotalVnd");
            Objects.requireNonNull(discountVnd, "discountVnd");
            Objects.requireNonNull(totalVnd, "totalVnd");
            Objects.requireNonNull(grossProfitVnd, "grossProfitVnd");
            lines = Collections.unmodifiableList(new ArrayList<>(lines));
        }
    }

    public static Invoice calculate(List<CartLine> unmergedLines, long fixedDiscountVnd) {
        if (unmergedLines == null || unmergedLines.isEmpty())
            throw new IllegalArgumentException("Cart is empty");
        if (fixedDiscountVnd < 0)
            throw new IllegalArgumentException("Discount must not be negative");

        Map<String, CartLine> merged = new LinkedHashMap<>();
        for (CartLine line : unmergedLines) {
            CartLine prior = merged.get(line.sku());
            if (prior == null) {
                merged.put(line.sku(), line);
            } else {
                if (prior.unitPriceVnd() != line.unitPriceVnd()
                        || prior.costPriceVnd() != line.costPriceVnd())
                    throw new IllegalArgumentException("Conflicting data for SKU " + line.sku());
                merged.put(line.sku(), new CartLine(line.sku(), line.name(),
                        line.unitPriceVnd(), prior.quantity() + line.quantity(),
                        line.costPriceVnd()));
            }
        }

        List<CartLine> lines = new ArrayList<>(merged.values());
        BigInteger subtotal = BigInteger.ZERO;
        BigInteger profit = BigInteger.ZERO;
        for (CartLine line : lines) {
            subtotal = subtotal.add(line.subtotal());
            profit = profit.add(line.profit());
        }

        BigInteger discount = BigInteger.valueOf(fixedDiscountVnd);
        if (discount.compareTo(subtotal) > 0)
            throw new IllegalArgumentException("Discount exceeds subtotal");

        return new Invoice(subtotal, discount, subtotal.subtract(discount), profit, lines);
    }

    public static BigInteger calculateChange(BigInteger totalVnd, BigInteger tenderedVnd) {
        Objects.requireNonNull(totalVnd, "totalVnd");
        Objects.requireNonNull(tenderedVnd, "tenderedVnd");
        if (totalVnd.signum() < 0 || tenderedVnd.signum() < 0)
            throw new IllegalArgumentException("Amounts must not be negative");
        if (tenderedVnd.compareTo(totalVnd) < 0)
            throw new IllegalArgumentException("Tendered amount is insufficient");
        return tenderedVnd.subtract(totalVnd);
    }

    public static boolean validateEanOrUpc(String code) {
        if (code == null || code.isBlank()) return true;
        if (!code.matches("(?:[0-9]{8}|[0-9]{12}|[0-9]{13}|[0-9]{14})")) return false;

        int sum = 0;
        for (int index = 0; index < code.length() - 1; index++) {
            int digit = code.charAt(index) - '0';
            int positionFromRight = code.length() - 2 - index;
            sum += digit * (positionFromRight % 2 == 0 ? 3 : 1);
        }
        int check = (10 - (sum % 10)) % 10;
        return check == code.charAt(code.length() - 1) - '0';
    }
}
