package com.example.demo.legacy;

import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.datasource.DataSource;

import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.List;

@Service
public class LegacyOrderReportService {

    private final JdbcTemplate jdbcTemplate;

    @Autowired
    public LegacyOrderReportService(DataSource dataSource) {
        this.jdbcTemplate = new JdbcTemplate(dataSource);
    }

    // Tightly coupled ResultSet iteration prevents Mockito unit testing
    public List<OrderSummary> getOrdersByRegion(String region) {
        return jdbcTemplate.query(
                "SELECT id, customer_name, total_amount FROM orders WHERE region = ?",
                (rs, rowNum) -> new OrderSummary(
                        rs.getLong("id"),
                        rs.getString("customer_name"),
                        rs.getDouble("total_amount")
                ),
                region
        );
    }
}
