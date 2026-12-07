
package com.sendix.backend.model;

public enum TransferStatus {
    WAITING_FOR_RECEIVER,
    WAITING_FOR_CONFIRMATION,
    TRANSFERRING,
    AVAILABLE,
    CANCELLED,
    EXPIRED
}
