package com.example.demo;

import java.util.List;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public interface OrderReportRepository {

    List<OrderSummary> getOrdersByRegion(String region);
}
