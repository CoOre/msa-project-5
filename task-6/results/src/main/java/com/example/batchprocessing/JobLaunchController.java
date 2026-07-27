package com.example.batchprocessing;

import java.util.Map;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.batch.core.Job;
import org.springframework.batch.core.JobExecution;
import org.springframework.batch.core.JobParameters;
import org.springframework.batch.core.JobParametersBuilder;
import org.springframework.batch.core.launch.JobLauncher;
import org.springframework.batch.core.repository.JobExecutionAlreadyRunningException;
import org.springframework.batch.core.repository.JobInstanceAlreadyCompleteException;
import org.springframework.batch.core.repository.JobRestartException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import io.micrometer.tracing.Tracer;
import jakarta.servlet.http.HttpServletRequest;

/**
 * Task 6: запуск ETL-задания по HTTP-endpoint (а не при старте приложения).
 * Каждый вызов сопровождается логированием с трейсингом: traceId, spanId, URI.
 *
 * Примечание по развитию: запуск синхронный - длинная джоба держит HTTP-соединение.
 * Продовый вариант - асинхронный запуск: endpoint возвращает 202 Accepted + jobExecutionId,
 * а статус опрашивается отдельным GET /jobs/{id} (JobExplorer). Для POC синхронный вариант
 * нагляднее (виден статус COMPLETED в ответе и единый traceId на всю цепочку).
 */
@RestController
@RequestMapping("/jobs")
public class JobLaunchController {

	private static final Logger log = LoggerFactory.getLogger(JobLaunchController.class);

	private final JobLauncher jobLauncher;
	private final Job importProductJob;
	private final Tracer tracer;

	public JobLaunchController(JobLauncher jobLauncher, Job importProductJob, Tracer tracer) {
		this.jobLauncher = jobLauncher;
		this.importProductJob = importProductJob;
		this.tracer = tracer;
	}

	@PostMapping("/import")
	public ResponseEntity<Map<String, Object>> runImport(HttpServletRequest request) {
		var span = tracer.currentSpan();
		String traceId = span != null ? span.context().traceId() : "-";
		String spanId = span != null ? span.context().spanId() : "-";

		// Контекст запроса: traceId, spanId, URI (traceId/spanId также попадают в JSON-лог через MDC).
		log.info("Запрос на запуск ETL: uri={}, method={}, traceId={}, spanId={}",
				request.getRequestURI(), request.getMethod(), traceId, spanId);

		JobParameters params = new JobParametersBuilder()
				.addLong("run.id", System.currentTimeMillis())
				.toJobParameters();
		try {
			JobExecution execution = jobLauncher.run(importProductJob, params);
			log.info("ETL-задание запущено: jobExecutionId={}, status={}, traceId={}",
					execution.getId(), execution.getStatus(), traceId);
			return ResponseEntity.ok(Map.of(
					"jobExecutionId", execution.getId(),
					"status", execution.getStatus().toString(),
					"traceId", traceId,
					"spanId", spanId,
					"uri", request.getRequestURI()));
		} catch (JobExecutionAlreadyRunningException e) {
			log.warn("Задание уже выполняется, traceId={}", traceId);
			return ResponseEntity.status(HttpStatus.CONFLICT)
					.body(Map.of("error", "job already running", "traceId", traceId));
		} catch (JobInstanceAlreadyCompleteException | JobRestartException e) {
			log.warn("Нельзя перезапустить задание с этими параметрами: {}, traceId={}", e.getMessage(), traceId);
			return ResponseEntity.status(HttpStatus.CONFLICT)
					.body(Map.of("error", "job cannot be restarted", "detail", e.getMessage(), "traceId", traceId));
		} catch (Exception e) {
			log.error("Ошибка запуска задания, traceId={}", traceId, e);
			return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR)
					.body(Map.of("error", "job launch failed", "detail", String.valueOf(e.getMessage()), "traceId", traceId));
		}
	}
}
