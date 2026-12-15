# 🔒 LICENSE SYSTEM - FUTURE ROADMAP

> **Status**: 📋 Planned (Not Started)  
> **Priority**: Future Phase  
> **Created**: 2026-02-08  
> **Last Updated**: 2026-02-08

---

## 📌 Overview

Kế hoạch triển khai hệ thống license để thương mại hóa sản phẩm AI Chatbot E-commerce.

**Mô hình hoạt động:**

1. Khách hàng mua license key
2. Thêm `LICENSE_KEY` vào `.env` của Docker container
3. Container tự động activate và validate license

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CUSTOMER INFRASTRUCTURE                      │
├─────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────┐     ┌─────────────────────┐               │
│  │  license-agent      │◄───►│  chatbot-app        │               │
│  │  (privileged)       │ Unix │  (unprivileged)     │               │
│  │  - Fingerprinting   │Socket│  - FastAPI Backend  │               │
│  │  - Token mgmt       │     │  - Vue Frontend     │               │
│  └─────────┬───────────┘     └─────────────────────┘               │
│            │ HTTPS                                                  │
└────────────┼────────────────────────────────────────────────────────┘
             ▼
┌────────────────────────────────────────────────────────────────────┐
│                      LICENSE SERVER (CLOUD)                         │
│  FastAPI + PostgreSQL + Redis                                       │
│  Endpoints: /v1/activate, /v1/refresh, /v1/revoke                  │
└────────────────────────────────────────────────────────────────────┘
```

---

## 📊 License Tiers

| Feature          | Trial   | Standard | Premium   | Enterprise |
| ---------------- | ------- | -------- | --------- | ---------- |
| Duration         | 14 days | 1 year   | 1 year    | Custom     |
| Products         | 100     | 1,000    | Unlimited | Unlimited  |
| Conversations/mo | 500     | 5,000    | Unlimited | Unlimited  |
| AI Providers     | 1       | 2        | All       | All        |
| Image Search     | ❌      | ❌       | ✅        | ✅         |
| White-label      | ❌      | ❌       | ❌        | ✅         |

---

## 📅 Implementation Timeline (Estimated)

| Phase     | Duration  | Description                      |
| --------- | --------- | -------------------------------- |
| **MVP**   | 4 weeks   | Core activation + basic features |
| Phase 1   | 1 week    | Design & Architecture            |
| Phase 2   | 2 weeks   | License Server                   |
| Phase 3   | 2 weeks   | License Agent                    |
| Phase 4   | 1 week    | App Integration                  |
| Phase 5   | 1 week    | Testing                          |
| Phase 6   | 1 week    | Documentation                    |
| Phase 7   | 1 week    | Deployment                       |
| **Total** | ~10 weeks | Full implementation              |

---

## 🔗 Related Documents

- [Full Implementation Plan](../brain/implementation_plan.md) - Chi tiết triển khai
- [Strategic Questions](../brain/strategic_questions.md) - Câu hỏi chiến lược
- [Task Breakdown](../brain/task.md) - Phân chia công việc

---

## 📝 Decision Points (To Be Confirmed)

- [ ] Token TTL: Access 1h / Refresh 30d
- [ ] Grace period: 24h khi cloud fail
- [ ] Fingerprint: CPU + MAC + Disk UUID
- [ ] Hosting: AWS / GCP / DigitalOcean
- [ ] Pricing structure

---

## 🚀 Prerequisites Before Starting

1. ✅ Current system stable & tested
2. ✅ User base established
3. ⏳ Business model finalized
4. ⏳ Legal docs (EULA, ToS) prepared
5. ⏳ Payment gateway integration ready

---

_This document will be activated when ready to commercialize the product._
