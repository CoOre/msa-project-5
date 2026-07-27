# Задание 3. Distributed Scheduling с Kubernetes CronJob

Ежедневная выгрузка данных грузоперевозок в 20:00 для аналитиков. По заданию достаточно простого экспорта одной таблицы - реализован экспорт `shipments` в CSV.

Состав: `app/` - экспортёр на Python + Dockerfile, `k8s/` - манифесты (namespace, init БД, secret, postgres, CronJob, разовый Job для демо), `screenshots/` - демонстрация в Minikube.

Ключевые настройки CronJob (`k8s/04-export-cronjob.yaml`):

- `schedule: "0 20 * * *"`, `timeZone: "Europe/Moscow"`;
- `concurrencyPolicy: Forbid` - без наложения прогонов;
- `backoffLimit: 2`, `restartPolicy: OnFailure` - до 3 попыток;
- `activeDeadlineSeconds: 600`, `startingDeadlineSeconds: 300` - таймауты;
- resources requests/limits для контейнера.

Экспортёр читает таблицу из белого списка (защита от инъекции через имя таблицы), пишет CSV в `/data`, при ошибке завершается ненулевым exit-code (срабатывает backoffLimit). Пароль БД - только из окружения (Secret), без дефолта.

## Запуск в Minikube

```bash
minikube start --driver=docker --memory=3000 --cpus=2

# собрать образ внутри docker Minikube
eval $(minikube docker-env)
docker build -t shipments-exporter:1.0 task-3/results/app

kubectl apply -f task-3/results/k8s/00-namespace.yaml
kubectl apply -f task-3/results/k8s/01-postgres-init-configmap.yaml
kubectl apply -f task-3/results/k8s/02-db-secret.yaml
kubectl apply -f task-3/results/k8s/03-postgres.yaml
kubectl -n logistics rollout status deploy/postgres
kubectl apply -f task-3/results/k8s/04-export-cronjob.yaml

# демонстрация без ожидания 20:00
kubectl -n logistics create job manual-export --from=cronjob/shipments-export
kubectl -n logistics get jobs,pods
kubectl -n logistics logs job/manual-export
```

Остановка: `kubectl delete ns logistics && minikube stop`.

## Ограничения демо

- CSV пишется в emptyDir - том исчезает вместе с подом. Для реальной выгрузки - объектное хранилище (GCS/S3) или PVC (пример закомментирован в манифесте CronJob).
- Secret с паролем в открытом виде допустим только локально; в prod - External Secrets Operator / Sealed Secrets.
- Поле timeZone в CronJob требует k8s >= 1.25.
