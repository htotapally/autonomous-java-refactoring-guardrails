package com.example.demo.domain;

import com.example.demo.domain.OrderSummary;
import java.util.List;
import java.util.Map;

public record OrderSummary(long id, String customerName, double totalAmount) {
}
