package com.example.demo.legacy;


import com.example.demo.OrderReportService;
import java.util.Map;
import com.example.demo.OrderSummary;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class LegacyOrderReportService {

    private final OrderReportService orderReportService;

    @Autowired
    public LegacyOrderReportService(OrderReportService orderReportService) {
        this.orderReportService = orderReportService;
    }

    public List<Map<String, Object>> getOrdersByRegion(String region) {
        return orderReportService.getOrdersByRegion(region).stream()
            .map(order -> Map.<String, Object>of(
                "id", order.id(),
                "customerName", order.customerName(),
                "totalAmount", order.totalAmount()
            ))
            .toList();
    }
}
