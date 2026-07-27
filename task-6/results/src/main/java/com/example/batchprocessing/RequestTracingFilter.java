package com.example.batchprocessing;

import java.io.IOException;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import io.micrometer.tracing.Tracer;
import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

/**
 * Логирование каждого HTTP-запроса с данными трейсинга: traceId, spanId, URI.
 * LOWEST_PRECEDENCE - фильтр выполняется внутри цепочки, когда span уже создан
 * (Micrometer Tracing), поэтому traceId/spanId доступны.
 */
@Component
@Order(Ordered.LOWEST_PRECEDENCE)
public class RequestTracingFilter extends OncePerRequestFilter {

	private static final Logger log = LoggerFactory.getLogger(RequestTracingFilter.class);

	private final Tracer tracer;

	public RequestTracingFilter(Tracer tracer) {
		this.tracer = tracer;
	}

	@Override
	protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response, FilterChain chain)
			throws ServletException, IOException {
		var span = tracer.currentSpan();
		String traceId = span != null ? span.context().traceId() : "-";
		String spanId = span != null ? span.context().spanId() : "-";
		long start = System.nanoTime();
		try {
			log.info("--> {} {} traceId={} spanId={}", request.getMethod(), request.getRequestURI(), traceId, spanId);
			chain.doFilter(request, response);
		} finally {
			long ms = (System.nanoTime() - start) / 1_000_000;
			log.info("<-- {} {} status={} durationMs={} traceId={} spanId={}",
					request.getMethod(), request.getRequestURI(), response.getStatus(), ms, traceId, spanId);
		}
	}
}
