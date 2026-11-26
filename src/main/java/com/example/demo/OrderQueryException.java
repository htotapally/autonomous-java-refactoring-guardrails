package com.example.demo;

public class OrderQueryException extends RuntimeException {
    public OrderQueryException(String message, Throwable cause) {
        super(message, cause);
    }
}
