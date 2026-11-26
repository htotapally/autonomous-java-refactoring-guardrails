package com.example.demo.report;


import org.springframework.dao.DataAccessException;
import org.springframework.dao.TransientDataAccessException;
import org.junit.jupiter.api.extension.ExtendWith;
import static org.mockito.Mockito.when;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.MockitoAnnotations;
import org.springframework.test.context.ContextConfiguration;
import org.springframework.test.context.junit.jupiter.SpringExtension;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@ExtendWith(SpringExtension.class)
@ContextConfiguration(classes = {OrderReportService.class, JdbcOrderReportRepository.class})
public class OrderReportServiceTest {

    @InjectMocks
    private OrderReportService orderReportService;

    @Mock
    private OrderReportRepository orderReportRepository;

    @BeforeEach
    public void setUp() {
        MockitoAnnotations.openMocks(this);
    }

    @Test
    public void testSaveOrderSummarySuccess() throws Exception {
        OrderSummary orderSummary = new OrderSummary();
        orderSummary.setId(1L);
        orderSummary.setCustomerName("John Doe");
        orderSummary.setTotalAmount(100.0);

        when(orderReportRepository.save(any(OrderSummary.class))).thenReturn(null);

        orderReportService.saveOrderSummary(orderSummary);

        verify(orderReportRepository, times(1)).save(orderSummary);
    }

    @Test
    public void testSaveOrderSummaryTransientRetry() throws Exception {
        OrderSummary orderSummary = new OrderSummary();
        orderSummary.setId(1L);
        orderSummary.setCustomerName("John Doe");
        orderSummary.setTotalAmount(100.0);

        when(orderReportRepository.save(any(OrderSummary.class))).thenThrow(new TransientDataAccessException("Transient error"));

        assertThrows(OrderQueryException.class, () -> {
            orderReportService.saveOrderSummary(orderSummary);
        });

        verify(orderReportRepository, times(3)).save(orderSummary);
    }

    @Test
    public void testSaveOrderSummaryNonTransientRetry() throws Exception {
        OrderSummary orderSummary = new OrderSummary();
        orderSummary.setId(1L);
        orderSummary.setCustomerName("John Doe");
        orderSummary.setTotalAmount(100.0);

        when(orderReportRepository.save(any(OrderSummary.class))).thenThrow(new DataAccessException("Non-transient error"));

        assertThrows(DataAccessException.class, () -> {
            orderReportService.saveOrderSummary(orderSummary);
        });

        verify(orderReportRepository, times(3)).save(orderSummary);
    }
}
