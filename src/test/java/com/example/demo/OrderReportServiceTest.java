package com.example.demo;

import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.junit.jupiter.MockitoExtension;
import org.assertj.core.api.Assert;
import org.springframework.dao.DataRetrievalFailureException;
import org.springframework.dao.QueryTimeoutException;
import static org.mockito.Mockito.when;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.*;

import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.retry.annotation.Retryable;
import org.springframework.retry.support.RetryTemplate;

@ExtendWith(MockitoExtension.class)
public class OrderReportServiceTest {

    @Mock
    private OrderReportRepository orderReportRepository;

    @InjectMocks
    private OrderReportService orderReportService;

    @Test
    public void testGetOrdersByRegion() {
        // Arrange
        String region = "North America";
        List<OrderSummary> expectedOrders = List.of(
                new OrderSummary(1L, "John Doe", 234.56),
                new OrderSummary(2L, "Jane Smith", 789.01)
        );

        when(orderReportRepository.getOrdersByRegion(region)).thenReturn(expectedOrders);

        // Act
        List<OrderSummary> actualOrders = orderReportService.getOrdersByRegion(region);

        // Assert
        assertEquals(expectedOrders, actualOrders);
    }

    @Test
    public void testGetOrdersByRegionWithTransientRetry() {
        // Arrange
        String region = "South";
        List<OrderSummary> expectedOrders = List.of(
                new OrderSummary(1L, "John Doe", 234.56),
                new OrderSummary(2L, "Jane Smith", 789.01)
        );

        when(orderReportRepository.getOrdersByRegion(region)).thenThrow(new QueryTimeoutException("Transient error"))
                                                           .thenReturn(expectedOrders);

        // Act and Assert
        assertThrows(QueryTimeoutException.class, () -> orderReportService.getOrdersByRegion(region));
    }

    @Test
    public void testGetOrdersByRegionThrowsOrderQueryException() {
        // Arrange
        String region = "North America";
        when(orderReportRepository.getOrdersByRegion(region)).thenThrow(new DataRetrievalFailureException("DB error"));

        // Act and Assert
        assertThrows(OrderQueryException.class, () -> orderReportService.getOrdersByRegion(region));
    }
}
