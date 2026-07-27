package com.example.batchprocessing;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
public class BatchProcessingApplication {

	public static void main(String[] args) {
		// Не вызываем System.exit: приложение остаётся живым (web-сервер),
		// чтобы Prometheus мог скрейпить /actuator/prometheus, а логи стримились в ELK.
		SpringApplication.run(BatchProcessingApplication.class, args);
	}
}
