package com.example.demo.service;

import com.example.demo.domain.OrderPersistenceException;
import com.example.demo.domain.OrderSummary;
import com.example.demo.repository.OrderRepository;
import com.example.demo.service.OrderService;
import java.util.List;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.TransientDataAccessException;
import org.springframework.retry.annotation.Retryable;
import org.springframework.stereotype.Service;

@Service
public class OrderService {

    private final OrderRepository orderRepository;

    public OrderService(OrderRepository orderRepository) {
        this.orderRepository = orderRepository;
    }

    @Retryable(retryFor = TransientDataAccessException.class)
    public List<OrderSummary> getOrdersByRegion(String region) {
        try {
            return orderRepository.getOrdersByRegion(region);
        } catch (TransientDataAccessException e) {
            throw e;
        } catch (DataAccessException e) {
            throw new OrderPersistenceException("Failed to retrieve orders by region", e);
        }
    }
}
