package com.example.demo.repository;

import com.example.demo.domain.OrderSummary;
import com.example.demo.repository.JdbcOrderRepository;
import java.util.List;
import java.util.Map;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

@Repository
public class JdbcOrderRepository {

    private final NamedParameterJdbcTemplate jdbcTemplate;

    @Autowired
    public JdbcOrderRepository(NamedParameterJdbcTemplate jdbcTemplate) {
        this.jdbcTemplate = jdbcTemplate;
    }

    public List<OrderSummary> getOrdersByRegion(String region) {
        String sql = "SELECT id, customer_name, total_amount FROM orders WHERE region = :region";
        Map<String, Object> params = Map.of("region", region);
        return jdbcTemplate.query(sql, params, (rs, rowNum) -> new OrderSummary(
                rs.getLong("id"),
                rs.getString("customer_name"),
                rs.getDouble("total_amount")
        ));
    }
}
