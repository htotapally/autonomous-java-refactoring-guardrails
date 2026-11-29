package com.example.demo.repository;

import com.example.demo.domain.OrderSummary;
import com.example.demo.repository.OrderRepository;
import java.util.List;
import org.springframework.stereotype.Repository;

@Repository
public interface OrderRepository {
    List<OrderSummary> getOrdersByRegion(String region);
}
