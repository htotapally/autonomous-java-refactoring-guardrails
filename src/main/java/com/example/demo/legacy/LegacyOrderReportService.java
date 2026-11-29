package com.example.demo.legacy;

import com.example.demo.domain.OrderSummary;
import com.example.demo.legacy.LegacyOrderReportService;
import com.example.demo.service.OrderService;
import java.util.List;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

@Service
public class LegacyOrderReportService {

    private final OrderService orderService;

    @Autowired
    public LegacyOrderReportService(OrderService orderService) {
        this.orderService = orderService;
    }

    public List<OrderSummary> getOrdersByRegion(String region) {
        return orderService.getOrdersByRegion(region);
    }
}
