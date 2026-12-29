# Architecture Diagrams

## System Architecture
```mermaid
flowchart LR
    U[User] --> E[Edge WAF / Rate Limits] --> A[Flask API]
    A --> R[(Redis Queue)] --> W[Worker] --> P[(PostgreSQL + RLS)]
    A --> P
    A --> M[Prometheus] --> G[Grafana]
