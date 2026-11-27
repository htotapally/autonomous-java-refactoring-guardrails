package com.example.demo;


import org.springframework.dao.TransientDataAccessException;
import org.junit.jupiter.api.extension.ExtendWith;
import org.springframework.dao.DataAccessException;
import static org.mockito.Mockito.when;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.dao.DataRetrievalFailureException;
import org.springframework.dao.QueryTimeoutException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.MockitoAnnotations;

import java.util.List;

@ExtendWith(MockitoExtension.class)
public class OrderReportServiceTest {

    @Mock
    private OrderReportRepository repository;

    @InjectMocks
    private OrderReportService orderReportService;

    @BeforeEach
    public void setUp() {
        }

    @Test
    public void testNormalDelegation() throws DataAccessException, TransientDataAccessException {
        when(repository.query("North")).thenReturn(List.of(new OrderSummary(1L, "Alice", 150.0)));

        List<OrderSummary> result = orderReportService.getOrdersByRegion("North");
        assertEquals(1, result.size());
        assertEquals(1L, result.get(0).id());
        assertEquals("Alice", result.get(0).customerName());
        assertEquals(150.0, result.get(0).totalAmount(), 0.0);
    }

    @Test
    public void testTransientQueryTimeoutException() {
        when(repository.query("South")).thenThrow(new QueryTimeoutException("timeout"));

        assertThrows(QueryTimeoutException.class, () -> orderReportService.getOrdersByRegion("South"));
    }

    @Test
    public void testNonTransientDataRetrievalFailureException() throws DataAccessException, TransientDataAccessException {
        when(repository.query("East")).thenThrow(new DataRetrievalFailureException("Failed to query orders") {
            @Override
            public String getMessage() {
                return "Failed to query orders";
            }
        });

        assertThrows(OrderQueryException.class, () -> orderReportService.getOrdersByRegion("East"));
    }
}
