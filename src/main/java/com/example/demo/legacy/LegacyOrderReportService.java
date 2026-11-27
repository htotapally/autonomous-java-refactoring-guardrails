package com.example.demo.legacy;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.sql.Connection;
import java.sql.DriverManager;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

@Service
public class LegacyOrderReportService {

    @Value("${db.url:jdbc:postgresql://localhost:5432/orders}")
    private String dbUrl;

    @Value("${db.user:postgres}")
    private String dbUser;

    @Value("${db.password:secret}")
    private String dbPassword;

    public ResultSet executeRawQuery(String region) throws SQLException {
        Connection conn = DriverManager.getConnection(dbUrl, dbUser, dbPassword);
        PreparedStatement ps = conn.prepareStatement("SELECT id, customer_name, total_amount FROM orders WHERE region = ?");
        ps.setString(1, region);
        return ps.executeQuery();
    }

    public List<Map<String, Object>> getOrdersByRegion(String region) {
        List<Map<String, Object>> results = new ArrayList<>();
        try {
            ResultSet rs = executeRawQuery(region);
            while (rs.next()) {
                results.add(Map.of(
                    "id", rs.getLong("id"),
                    "customer_name", rs.getString("customer_name"),
                    "total_amount", rs.getDouble("total_amount")
                ));
            }
        } catch (SQLException e) {
            e.printStackTrace();
        }
        return results;
    }
}