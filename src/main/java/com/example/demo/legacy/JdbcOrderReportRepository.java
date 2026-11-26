package com.example.demo.legacy;

import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.util.List;

@Repository
public interface OrderReportRepository {

    List<OrderSummary> getOrdersByRegion(String region);
}

