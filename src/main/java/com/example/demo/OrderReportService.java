package com.example.demo;

import java.util.List;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.TransientDataAccessException;
import org.springframework.stereotype.Service;

@Service
public class OrderReportService {

    private final OrderReportRepository orderReportRepository;

    @Autowired
    public OrderReportService(OrderReportRepository orderReportRepository) {
        this.orderReportRepository = orderReportRepository;
    }

    public List<OrderSummary> getOrdersByRegion(String region) {
        try {
            return orderReportRepository.getOrdersByRegion(region);
        } catch (TransientDataAccessException e) {
            throw e; // Rethrow transient exceptions to allow retries
        } catch (DataAccessException e) {
            throw new OrderQueryException("Failed to query orders for region: " + region, e); // Wrap non-transient exceptions
        }
    }
}
