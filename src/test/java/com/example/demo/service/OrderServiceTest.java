package com.example.demo.service;

import com.example.demo.domain.OrderPersistenceException;
import com.example.demo.domain.OrderSummary;
import com.example.demo.repository.OrderRepository;
import com.example.demo.service.OrderService;
import com.example.demo.service.OrderServiceTest;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataRetrievalFailureException;
import org.springframework.dao.QueryTimeoutException;
import org.springframework.dao.TransientDataAccessException;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
public class OrderServiceTest {

    @Mock
    private OrderRepository orderRepository;

    @InjectMocks
    private OrderService orderService;

    @Test
    public void testGetOrdersByRegionSuccess() {
        String region = "North America";
        List<OrderSummary> expectedOrders = List.of(
            new OrderSummary(1L, "Alice", 19.99),
            new OrderSummary(2L, "Bob", 45.00)
        );

        when(orderRepository.getOrdersByRegion(region)).thenReturn(expectedOrders);

        List<OrderSummary> actualOrders = orderService.getOrdersByRegion(region);
        assertEquals(expectedOrders, actualOrders);
    }

    @Test
    public void testGetOrdersByRegionTransientDataAccessException() {
        String region = "North America";
        when(orderRepository.getOrdersByRegion(region)).thenThrow(new QueryTimeoutException("timeout"));

        assertThrows(TransientDataAccessException.class, () -> orderService.getOrdersByRegion(region));
    }

    @Test
    public void testGetOrdersByRegionDataAccessException() {
        String region = "North America";
        when(orderRepository.getOrdersByRegion(region)).thenThrow(new DataRetrievalFailureException("failure") {});

        OrderPersistenceException ex = assertThrows(OrderPersistenceException.class, () -> orderService.getOrdersByRegion(region));
        assertEquals("Failed to retrieve orders by region", ex.getMessage());
    }
}
