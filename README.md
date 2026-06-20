# Project 3 - Docker and Kubernetes

## Architecture

Microservice-based application for IoT sensor monitoring:

- **Service 1 (IoT Collector):** receives sensor measurements, stores them in PostgreSQL DB1, and sends aggregated data to RabbitMQ.
- **Service 2 (Analytics):** consumes messages from RabbitMQ, stores analytics results in PostgreSQL DB2, and provides a GET API.
- **RabbitMQ:** message broker.
- **PostgreSQL x2:** separate database instances following the *Database per Service* pattern.

## Running with Docker Compose

```bash
docker compose up --build -d
python simulate.py
```

Available services:

- Service 1 Swagger UI: http://localhost:8081/docs
- Service 2 Swagger UI: http://localhost:8082/docs
- RabbitMQ Management UI: http://localhost:15672

## Kubernetes Deployment

```bash
minikube start --cpus=4 --memory=4096
minikube addons enable metrics-server

# Configure Docker environment to use Minikube's Docker daemon
eval $(minikube docker-env)

docker build -t service1:latest ./service1
docker build -t service2:latest ./service2

kubectl apply -f k8s/
```

## Kubernetes Features

### Horizontal Pod Autoscaling (HPA)

The application uses Kubernetes Horizontal Pod Autoscaler based on CPU utilization.

- Minimum replicas: 1
- Maximum replicas: 5
- Target CPU utilization: 50%

Example:

```bash
kubectl get hpa -n project3-docker-kubernetes
```

### Self-Healing

Kubernetes automatically recreates failed or deleted pods managed by Deployments.

Example:

```bash
kubectl delete pod <pod-name> -n project3-docker-kubernetes
```

The Deployment controller automatically creates a replacement pod.

## Useful Commands

View all resources:

```bash
kubectl get all -n project3-docker-kubernetes
```

View pod metrics:

```bash
kubectl top pods -n project3-docker-kubernetes
```

View HPA status:

```bash
kubectl get hpa -n project3-docker-kubernetes
```

Access Service 1:

```bash
minikube service service1-service -n project3-docker-kubernetes
```

Access Service 2:

```bash
minikube service service2-service -n project3-docker-kubernetes
```

## Project Components

- FastAPI
- PostgreSQL
- RabbitMQ
- Docker
- Docker Compose
- Kubernetes
- Minikube
- Horizontal Pod Autoscaler (HPA)