package com.example.demo.report;

import org.springframework.dao.DataAccessException;
import org.springframework.retry.annotation.Retryable;
import org.springframework.stereotype.Service;

@Service
public class OrderReportService {

    private final OrderReportRepository orderReportRepository;

    public OrderReportService(OrderReportRepository orderReportRepository) {
        this.orderReportRepository = orderReportRepository;
    }

    @Retryable(value = {DataAccessException.class}, maxAttempts = 3)
    public List<OrderSummary> getOrdersByRegion(String region) {
        try {
            return orderReportRepository.getOrdersByRegion(region);
        } catch (DataAccessException e) {
            throw new OrderQueryException("Failed to fetch orders for region: " + region, e);
        }
    }

    // Other methods...
}
