package com.example.demo.legacy;

import com.example.demo.OrderReportService;
import com.example.demo.OrderSummary;
import org.springframework.stereotype.Service;

import java.util.List;

@Service
public class LegacyOrderReportService {

    private final OrderReportService orderReportService;

    public LegacyOrderReportService(OrderReportService orderReportService) {
        this.orderReportService = orderReportService;
    }

    public List<OrderSummary> getOrdersByRegion(String region) {
        return orderReportService.getOrdersByRegion(region);
    }
}
