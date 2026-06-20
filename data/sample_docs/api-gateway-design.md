# API Gateway Technical Design

## Overview

This document specifies the technical design for a centralized API gateway that serves as the single entry point for all client-facing API traffic. The gateway handles authentication, rate limiting, request routing, and observability for 15+ backend microservices.

## Architecture

The API gateway sits between external clients and internal microservices:

- Receives all inbound HTTP/HTTPS traffic on a single domain
- Terminates TLS and handles certificate rotation via Let's Encrypt
- Routes requests to appropriate backend services based on path prefix and headers
- Provides a unified authentication layer so individual services don't need to implement auth

The gateway runs as a cluster of stateless instances behind an AWS Application Load Balancer. Each instance handles up to 5,000 concurrent connections.

## Authentication and Authorization

All API requests must pass through the authentication layer:

### Token Validation

- JWT tokens issued by the identity service with RS256 signing
- Token validation happens at the gateway — backend services receive pre-validated user context
- Access tokens expire after 15 minutes; refresh tokens after 30 days
- Token revocation list cached in Redis with 60-second TTL
- Service-to-service calls use mTLS certificates instead of JWT

### API Keys

- Third-party integrations use API keys with scoped permissions
- Keys are hashed (SHA-256) and stored in PostgreSQL
- Rate limits are applied per API key, not per IP
- Key rotation support: old and new keys valid simultaneously for 48-hour grace period

### Authorization

- Role-based access control (RBAC) with five default roles: admin, editor, viewer, service, public
- Permission checks at the gateway level for coarse-grained access
- Fine-grained authorization delegated to individual services
- Authorization policies defined in OPA (Open Policy Agent) and cached at gateway

## Rate Limiting

Rate limiting protects backend services from abuse and ensures fair usage:

### Strategy

- Token bucket algorithm with per-user and per-endpoint buckets
- Default limits: 1,000 requests/minute for authenticated users, 100/minute for unauthenticated
- Burst allowance: up to 2x the per-minute rate for 10-second windows
- Premium tier users get 5x the default limits

### Implementation

- Rate limit state stored in Redis cluster with key expiration
- Distributed rate limiting using Redis Lua scripts for atomic increment-and-check
- Rate limit headers included in all responses: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`
- When rate limited, return 429 with `Retry-After` header
- Critical endpoints (login, payment) have separate, stricter rate limits

## Request Routing

The gateway routes requests based on configurable rules:

- Path-based routing: `/api/v1/users/*` → user-service, `/api/v1/orders/*` → order-service
- Header-based routing for A/B testing: `X-Feature-Group: beta` → beta service instances
- Weighted routing for gradual rollouts: 90% to stable, 10% to canary
- Circuit breaker pattern: after 5 consecutive failures, route to fallback or return cached response
- Request timeout: 30 seconds default, configurable per route
- Automatic retry for idempotent requests (GET, PUT) on 502/503 responses, maximum 2 retries

## Observability

Comprehensive monitoring and logging for all gateway traffic:

### Metrics

- Request count, latency (P50, P95, P99), and error rate per route
- Rate limit hit count per user and endpoint
- Backend service health and response times
- Active connection count and connection pool utilization
- Exported to Prometheus, visualized in Grafana dashboards

### Logging

- Structured JSON logs for every request: method, path, status, latency, user ID
- Request correlation ID generated at gateway and propagated via `X-Request-ID` header
- Sensitive data (tokens, passwords, PII) automatically redacted from logs
- Log retention: 30 days in Elasticsearch, 1 year in cold storage (S3)

### Alerting

- P95 latency exceeds 500ms for any route: warning alert
- Error rate exceeds 5% for any route: critical alert
- Rate limit exhaustion for more than 100 unique users in 5 minutes: investigation alert
- Backend service circuit breaker open: immediate page to on-call

## Deployment and Scaling

- Deployed as containers on ECS Fargate
- Auto-scaling based on CPU utilization (target: 60%) and active connection count
- Blue-green deployments with automatic rollback on error rate spike
- Configuration changes (routing rules, rate limits) applied via hot reload without restart
- Zero-downtime TLS certificate rotation
