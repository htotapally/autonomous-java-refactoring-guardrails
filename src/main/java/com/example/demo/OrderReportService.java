package com.example.demo;


import org.springframework.retry.annotation.Retryable;
import org.springframework.retry.annotation.Backoff;
import org.springframework.dao.TransientDataAccessException;
import org.springframework.dao.DataAccessException;
import org.springframework.stereotype.Service;
import java.util.List;

@Service
public class OrderReportService {

    private final OrderReportRepository repository;

    public OrderReportService(OrderReportRepository repository) {
        this.repository = repository;
    }

    @Retryable(retryFor = TransientDataAccessException.class, maxAttempts = 3, backoff = @Backoff(delay = 200))
    public List<OrderSummary> getOrdersByRegion(String region) throws OrderQueryException {
        try {
            return repository.query(region);
        } catch (TransientDataAccessException e) {
            throw e; // Rethrow transient exceptions directly
        } catch (DataAccessException e) {
            throw new OrderQueryException("Failed to query orders for region: " + region, e);
        }
    }
}
