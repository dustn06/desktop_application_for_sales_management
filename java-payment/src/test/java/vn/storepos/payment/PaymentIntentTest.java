package vn.storepos.payment;

import java.time.Instant;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class PaymentIntentTest {
    @Test void matchingVerifiedAmountCompletesIntent() {
        PaymentIntent intent = new PaymentIntent("POS123ABC", 19000, Instant.now().plusSeconds(60));
        intent.confirmAfterVerification(19000, Instant.now());
        assertEquals(PaymentIntent.Status.PAID, intent.status());
    }

    @Test void mismatchedAmountDoesNotCompleteIntent() {
        PaymentIntent intent = new PaymentIntent("POS123ABC", 19000, Instant.now().plusSeconds(60));
        assertThrows(IllegalArgumentException.class,
            () -> intent.confirmAfterVerification(18000, Instant.now()));
        assertEquals(PaymentIntent.Status.PENDING, intent.status());
    }

    @Test void expiredIntentCannotBePaid() {
        PaymentIntent intent = new PaymentIntent("POS123ABC", 19000, Instant.EPOCH);
        assertThrows(IllegalStateException.class,
            () -> intent.confirmAfterVerification(19000, Instant.now()));
        assertEquals(PaymentIntent.Status.EXPIRED, intent.status());
    }
}
