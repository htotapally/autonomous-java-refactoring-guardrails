package com.example.demo.legacy;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.sql.*;
import java.util.ArrayList;
import java.util.List;

@Service
public class LegacyOrderReportService {

    @Value("${app.db.url}")
    private String dbUrl;

    @Value("${app.db.user}")
    private String dbUser;

    @Value("${app.db.password}")
    private String dbPassword;

    public record OrderSummary(long id, String customerName, double totalAmount) {}

    public ResultSet executeRawQuery(String region) {
        try {
            Connection conn = DriverManager.getConnection(dbUrl, dbUser, dbPassword);
            PreparedStatement stmt = conn.prepareStatement(
                    "SELECT id, customer_name, total_amount FROM orders WHERE region = ?");
            stmt.setString(1, region);
            return stmt.executeQuery();
        } catch (Exception e) {
            System.out.println("Query failed: " + e.getMessage());
            return null;
        }
    }

    public List<OrderSummary> getOrdersByRegion(String region) {
        List<OrderSummary> results = new ArrayList<>();
        ResultSet rs = executeRawQuery(region);
        try {
            if (rs != null) {
                while (rs.next()) {
                    results.add(new OrderSummary(
                            rs.getLong("id"),
                            rs.getString("customer_name"),
                            rs.getDouble("total_amount")
                    ));
                }
            }
        } catch (SQLException e) {
            e.printStackTrace();
        }
        return results;
    }
}