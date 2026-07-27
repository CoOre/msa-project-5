# Скриншоты демонстрации k8s CronJob в Minikube (Задание 3)

Кластер Minikube с развёрнутыми манифестами из `k8s/`; job запущен вручную из CronJob (`kubectl create job manual-export --from=cronjob/shipments-export`), чтобы не ждать 20:00.

| Файл | Команда | Что на скриншоте |
| --- | --- | --- |
| `01_cluster.png` | `minikube status && kubectl get nodes` | Кластер Running (host/kubelet/apiserver), node `minikube` Ready, v1.35.1 |
| `02_images.png` | `minikube image ls` | В списке образов кластера - собранный `shipments-exporter:1.0` и `postgres:15-alpine` |
| `03_cronjob.png` | `kubectl -n logistics get cronjob` | CronJob `shipments-export`: SCHEDULE `0 20 * * *`, TIMEZONE `Europe/Moscow`, SUSPEND False |
| `04_job_pods.png` | `kubectl -n logistics get jobs,pods` | Job `manual-export` Complete 1/1 (4s), pod `Completed`, postgres Running |
| `05_logs.png` | `kubectl -n logistics logs job/manual-export` | Лог экспорта: "выгружено строк = 8, файл = /data/shipments_20260727.csv" + превью первых строк CSV |
