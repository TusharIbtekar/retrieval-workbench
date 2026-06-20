# Notification Service Specification

## Overview

This document defines the requirements for a centralized notification service that handles all outbound communication across the platform. The service supports email, push notifications, SMS, and in-app messages through a unified API.

## Architecture

The notification service operates as an event-driven microservice:

- Receives notification requests via REST API or message queue (RabbitMQ)
- Renders templates with dynamic content
- Routes to the appropriate delivery channel
- Tracks delivery status and handles retries
- Stores notification history for audit and user preferences

The service must process at least 50,000 notifications per minute during peak load (e.g., marketing campaigns or incident alerts).

## Delivery Channels

### Email

- Primary provider: SendGrid with Mailgun as fallback
- Support for HTML and plain text templates
- Inline CSS processing for email client compatibility
- Attachment support up to 10MB per email
- DKIM and SPF authentication for all outbound emails
- Unsubscribe header compliance (RFC 8058)
- Bounce and complaint handling with automatic suppression list

### Push Notifications

- iOS: Apple Push Notification Service (APNs) via HTTP/2
- Android: Firebase Cloud Messaging (FCM)
- Web: Web Push Protocol with VAPID authentication
- Rich push support: images, action buttons, deep links
- Silent push for background data sync
- Badge count management synced with in-app notification state

### SMS

- Provider: Twilio with configurable sender IDs per country
- Support for long messages with automatic concatenation
- Two-way SMS for reply-based workflows (e.g., "Reply YES to confirm")
- Opt-out handling: automatic processing of STOP messages
- Delivery receipts with status tracking
- Cost tracking per message for budget monitoring

### In-App Notifications

- Real-time delivery via WebSocket connection
- Notification center with read/unread state
- Notification grouping (e.g., "3 people liked your post")
- Persistent storage with pagination for notification history
- Mark all as read, delete individual or bulk notifications

## Template System

All notifications use a template engine for consistent messaging:

- Templates stored in PostgreSQL with version history
- Handlebars-compatible syntax: `{{user.name}}`, `{{#if premium}}...{{/if}}`
- Locale support: templates can have multiple language variants
- Preview and test-send functionality in the admin dashboard
- Template variables validated at send time — missing required variables return an error
- Shared partials for common elements (header, footer, unsubscribe link)

### Template Categories

Templates are organized by category for management and compliance:

- **Transactional**: order confirmations, password resets, account alerts
- **Marketing**: newsletters, promotions, product announcements
- **System**: maintenance notices, security alerts, policy updates
- **Social**: friend requests, comments, mentions, activity digests

Transactional notifications ignore user preferences (always delivered). Marketing notifications respect opt-in/opt-out preferences and comply with CAN-SPAM and GDPR requirements.

## Scheduling and Batching

Not all notifications should be sent immediately:

- **Immediate**: transactional and security notifications
- **Scheduled**: send at a specific time (e.g., marketing campaigns at 10am user's local time)
- **Digest**: batch multiple notifications into a single daily or weekly summary
- **Smart timing**: ML model predicts optimal send time per user based on historical open rates
- **Throttling**: limit to N notifications per user per hour per category to prevent notification fatigue

Scheduled notifications can be cancelled before delivery. The scheduling system uses a distributed cron implementation backed by Redis sorted sets.

## User Preferences

Users control their notification experience:

- Per-channel opt-in/opt-out: email, push, SMS independently
- Per-category preferences: marketing, social, system
- Quiet hours: no notifications between user-defined times (except security alerts)
- Frequency controls: immediate, daily digest, weekly digest, or off
- Preference changes take effect within 60 seconds
- Preferences stored in Redis for fast lookup with PostgreSQL as source of truth

## Tracking and Analytics

Comprehensive tracking for all notifications:

- **Email**: open rate, click rate, bounce rate, unsubscribe rate
- **Push**: delivery rate, open rate, dismiss rate
- **SMS**: delivery rate, reply rate, opt-out rate
- **In-app**: view rate, click-through rate, dismissal rate

All events tracked via webhook callbacks from providers and client-side event reporting. Analytics aggregated hourly and available via API and admin dashboard.

## Reliability

- At-least-once delivery guarantee for all channels
- Idempotency keys prevent duplicate sends
- Dead letter queue for permanently failed notifications (reviewed weekly)
- Automatic provider failover: if primary fails, route to secondary within 30 seconds
- Notification delivery SLA: 99.9% of immediate notifications delivered within 60 seconds
