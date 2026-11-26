package com.example.demo;


import java.util.Map;
import java.util.List;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.sql.ResultSet;
import java.sql.SQLException;

@Repository
public class JdbcOrderReportRepository implements OrderReportRepository {

    private final NamedParameterJdbcTemplate jdbcTemplate;

    public JdbcOrderReportRepository(NamedParameterJdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    @Override
    public List<OrderSummary> getOrdersByRegion(String region) {
        String sql = "SELECT id, customer_name, total_amount FROM orders WHERE region = :region";
        return jdbcTemplate.query(sql, Map.of("region", region), new OrderSummaryRowMapper());
    }

    private static class OrderSummaryRowMapper implements RowMapper<OrderSummary> {
        @Override
        public OrderSummary mapRow(ResultSet rs, int rowNum) throws SQLException {
            return new OrderSummary(
                    rs.getLong("id"),
                    rs.getString("customer_name"),
                    rs.getDouble("total_amount")
            );
        }
    }
}
