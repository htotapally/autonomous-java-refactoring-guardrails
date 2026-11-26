package com.example.demo.report;

import org.junit.jupiter.api.Test;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.MockitoAnnotations;
import org.springframework.dao.DataRetrievalFailureException;
import org.springframework.dao.QueryTimeoutException;
import org.springframework.retry.annotation.Backoff;
import org.springframework.retry.annotation.Retryable;
import org.springframework.stereotype.Service;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.*;

public class OrderReportServiceTest {

    @Mock
    private OrderReportRepository orderReportRepository;

    @InjectMocks
    private OrderReportService orderReportService;

    @BeforeEach
    public void setUp() {
        MockitoAnnotations.openMocks(this);
    }

    @Test
    public void testSaveOrderSummaryWithTransientDataAccessException() throws Exception {
        when(orderReportRepository.save(any(OrderSummary.class))).thenThrow(new DataRetrievalFailureException("error"));

        assertThrows(OrderQueryException.class, () -> orderReportService.saveOrderSummary(new OrderSummary()));
        verify(orderReportRepository).save(any(OrderSummary.class));
    }

    @Test
    public void testSaveOrderSummaryWithQueryTimeoutException() throws Exception {
        when(orderReportRepository.save(any(OrderSummary.class))).thenThrow(new QueryTimeoutException("timeout"));

        assertThrows(OrderQueryException.class, () -> orderReportService.saveOrderSummary(new OrderSummary()));
        verify(orderReportRepository).save(any(OrderSummary.class));
    }
}
