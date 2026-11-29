package com.example.demo.domain;

import com.example.demo.domain.OrderPersistenceException;

public class OrderPersistenceException extends RuntimeException {
    public OrderPersistenceException(String message) {
        super(message);
    }

    public OrderPersistenceException(String message, Throwable cause) {
        super(message, cause);
    }
}
