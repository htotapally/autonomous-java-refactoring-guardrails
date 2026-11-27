package com.example.demo;

import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Repository
public class JdbcOrderReportRepository implements OrderReportRepository {

    private final NamedParameterJdbcTemplate namedParameterJdbcTemplate;

    public JdbcOrderReportRepository(NamedParameterJdbcTemplate namedParameterJdbcTemplate) {
        this.namedParameterJdbcTemplate = namedParameterJdbcTemplate;
    }

    @Transactional(readOnly = true)
    @Override
    public List<OrderSummary> query(String region) {
        return namedParameterJdbcTemplate.query(
            "SELECT id, customer_name, total_amount FROM orders WHERE region = :region",
            new MapSqlParameterSource("region", region),
            (rs, rowNum) -> new OrderSummary(
                rs.getLong("id"),
                rs.getString("customer_name"),
                rs.getDouble("total_amount")
            )
        );
    }
}
