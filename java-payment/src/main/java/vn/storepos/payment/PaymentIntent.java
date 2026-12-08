package vn.storepos.payment;

import java.time.Instant;
import java.util.Objects;

/** A local, pending QR request. This class never contacts a bank or approves payment. */
public final class PaymentIntent {
    public enum Status { PENDING, PAID, CANCELLED, EXPIRED }

    private final String reference;
    private final long amountVnd;
    private final Instant expiresAt;
    private Status status = Status.PENDING;

    public PaymentIntent(String reference, long amountVnd, Instant expiresAt) {
        if (reference == null || !reference.matches("[A-Za-z0-9_-]{1,25}"))
            throw new IllegalArgumentException("Invalid payment reference");
        if (amountVnd <= 0) throw new IllegalArgumentException("Amount must be positive");
        this.reference = reference;
        this.amountVnd = amountVnd;
        this.expiresAt = Objects.requireNonNull(expiresAt, "expiresAt");
    }

    public String reference() { return reference; }
    public long amountVnd() { return amountVnd; }
    public Instant expiresAt() { return expiresAt; }
    public Status status() { refreshExpiry(); return status; }

    /** Call only after trusted bank/acquirer verification or merchant-side statement review. */
    public synchronized void confirmAfterVerification(long receivedAmountVnd, Instant now) {
        refreshExpiry(now);
        if (status != Status.PENDING) throw new IllegalStateException("Intent is not pending");
        if (receivedAmountVnd != amountVnd)
            throw new IllegalArgumentException("Received amount does not match intent");
        status = Status.PAID;
    }

    public synchronized void cancel() {
        refreshExpiry();
        if (status != Status.PENDING) throw new IllegalStateException("Intent is not pending");
        status = Status.CANCELLED;
    }

    private void refreshExpiry() { refreshExpiry(Instant.now()); }
    private void refreshExpiry(Instant now) {
        if (status == Status.PENDING && !now.isBefore(expiresAt)) status = Status.EXPIRED;
    }
}
