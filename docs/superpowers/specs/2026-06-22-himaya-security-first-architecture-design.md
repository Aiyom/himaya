# Himaya — Security-First Architecture Design

**Дата:** 2026-06-22
**Статус:** Approved
**Контекст:** Архитектурный дизайн для MVP Himaya с фокусом на безопасность с первого дня

---

## Принятые решения

| Решение | Выбор | Обоснование |
|---|---|---|
| Аутентификация (User) | Email + пароль + MFA сейчас, абстракция для Keycloak потом | Баланс скорости MVP и безопасности; auth-слой абстрагирован для будущего SSO |
| Multi-tenancy | PostgreSQL schema per tenant | Изоляция на уровне БД — ошибка в коде не приведёт к утечке данных между клиентами |
| Аутентификация (Agent) | API key + short-lived JWT (15 мин) | Компромисс: проще mTLS, безопаснее голого API key. mTLS — позже для enterprise |
| Архитектура | Модульный монолит | Скорость MVP + чистые границы модулей + путь к микросервисам |

---

## 1. Структура Backend (модульный монолит)

```
backend/
├── app/
│   ├── main.py                    # FastAPI app, подключение модулей
│   ├── core/
│   │   ├── config.py              # Pydantic Settings (из env, никаких хардкодов)
│   │   ├── security.py            # Argon2 хеширование, JWT создание/валидация
│   │   ├── database.py            # Async SQLAlchemy engine, schema routing по tenant
│   │   ├── middleware.py          # TenantMiddleware, RateLimitMiddleware, SecurityHeaders
│   │   ├── dependencies.py        # get_current_user, get_current_tenant, require_role
│   │   └── exceptions.py          # Единый формат ошибок (никогда не выдаём stack trace наружу)
│   ├── modules/
│   │   ├── auth/                  # Регистрация, логин, MFA, сессии, ротация токенов
│   │   │   ├── router.py
│   │   │   ├── service.py
│   │   │   ├── schemas.py         # Pydantic input/output (валидация на входе)
│   │   │   └── models.py          # SQLAlchemy: User, Session, MFADevice
│   │   ├── tenants/               # Создание tenant, управление схемами
│   │   ├── discovery/             # Data Discovery: результаты сканов, тепловая карта
│   │   ├── policy/                # Policy Generator: wizard, шаблоны, генерация
│   │   └── ropa/                  # ROPA: реестр, data flows, экспорт
│   └── agent_api/                 # Отдельный API для агентов (agent key + JWT)
│       ├── router.py
│       ├── auth.py                # Валидация agent JWT, отдельно от user JWT
│       └── schemas.py
├── alembic/                       # Миграции с поддержкой schema-per-tenant
├── tests/
└── pyproject.toml
```

### Принципы

- `core/security.py` — единый источник криптографии, не разбросан по модулям
- `agent_api/` — отдельный роутер с отдельной аутентификацией, не смешивается с user API
- Каждый модуль имеет `schemas.py` — вся валидация через Pydantic до попадания в бизнес-логику
- Tenant isolation через middleware — запрос не дойдёт до хендлера без проверенного tenant context

---

## 2. Безопасность (Security Layer)

### Аутентификация (User)

- Пароли: Argon2id (устойчив к GPU-атакам)
- JWT access token — 15 мин, refresh token — 7 дней, хранится в httpOnly secure cookie
- MFA: TOTP (Google Authenticator) — обязательный для admin-ролей, опциональный для остальных
- Логин: rate limit 5 попыток / 15 мин на IP+email, после — временная блокировка
- Password policy: минимум 12 символов, проверка по базе утечённых паролей (haveibeenpwned k-anonymity API, локальный кеш)

### Аутентификация (Agent)

- При регистрации агента генерируется 256-bit API key (показывается один раз)
- Agent обменивает API key на JWT (15 мин) через `POST /agent-api/v1/token`
- Все запросы агента — через этот JWT
- API key можно отозвать/ротировать из dashboard
- Agent привязан к tenant_id — может отправлять данные только в свою схему

### Multi-tenancy

- PostgreSQL schema per tenant: `tenant_{uuid_short}`
- Общая схема `public` — только таблицы `users`, `tenants`, `agent_keys`
- `TenantMiddleware` на каждый запрос: определяет tenant из JWT → устанавливает `search_path` на схему tenant
- Alembic миграции прогоняются по всем tenant-схемам
- Никаких cross-schema запросов из бизнес-логики

### Защита API

- CORS: строгий whitelist origins (не `*`)
- Security headers: `X-Content-Type-Options`, `X-Frame-Options`, `Strict-Transport-Security`, `Content-Security-Policy`
- Rate limiting: Redis-based, per-endpoint настройка (логин жёстче, чтение — мягче)
- Request size limit: 10MB default, настраиваемый per-endpoint
- Все ответы: `{"data": ..., "error": ..., "meta": ...}` — ошибки без stack traces, без имён внутренних классов
- Input sanitization: Pydantic strict mode + custom validators для строк

### Audit Log

- Каждое значимое действие записывается: кто, что, когда, какой tenant, IP
- Append-only таблица в схеме tenant
- Нужно для PDPL compliance самой платформы

---

## 3. Frontend

```
frontend/
├── src/
│   ├── app/
│   │   ├── App.tsx                # Router, providers, RTL setup
│   │   ├── routes.tsx             # Protected/public routes
│   │   └── providers/
│   │       ├── AuthProvider.tsx    # JWT state, refresh logic, logout on 401
│   │       ├── TenantProvider.tsx  # Tenant context после логина
│   │       └── I18nProvider.tsx    # Arabic-first, English fallback
│   ├── shared/
│   │   ├── api/
│   │   │   ├── client.ts          # Axios instance: baseURL, interceptors (auto-refresh, error handling)
│   │   │   └── types.ts           # ApiResponse<T> = {data, error, meta}
│   │   ├── hooks/
│   │   │   ├── useAuth.ts
│   │   │   └── useApi.ts          # React Query wrapper с типами
│   │   └── components/            # Button, Input, Modal, DataTable — всё RTL-ready
│   ├── modules/
│   │   ├── auth/                  # Login, Register, MFA setup, Password reset
│   │   ├── dashboard/             # Overview: статистика, последние сканы
│   │   ├── discovery/             # Тепловая карта PII, результаты сканов
│   │   ├── policy/                # Wizard генерации документов
│   │   └── ropa/                  # Visual editor, data flow
│   ├── i18n/
│   │   ├── ar.json                # Арабский — primary
│   │   └── en.json                # Английский — fallback
│   └── styles/
│       └── globals.css            # RTL base, CSS variables для темы
├── public/
├── vite.config.ts
├── tsconfig.json
└── package.json
```

### Безопасность фронтенда

- JWT access token — только в памяти (не localStorage, не sessionStorage). Refresh token — httpOnly secure cookie
- Axios interceptor: ловит 401 → пытается refresh → если не удалось → logout + redirect
- Все формы: client-side валидация (zod) + бэкенд перевалидирует
- CSP-совместимая разметка: никаких inline scripts, никаких `dangerouslySetInnerHTML`
- Зависимости: минимум библиотек, каждая проверяется (`npm audit`)

### Стек

- Vite + React 18 + TypeScript strict
- React Query (TanStack) — кеш, retry, refetch
- React Router v6 — protected routes
- i18next — интернационализация
- Компонентная библиотека: Mantine (лучшая RTL-поддержка из коробки)

### RTL

- `dir="rtl"` на `<html>`, CSS logical properties (`margin-inline-start` вместо `margin-left`)
- Все компоненты тестируются в RTL-режиме как primary

---

## 4. Agent (on-premise сканер)

```
agent/
├── src/
│   ├── main.py                    # Entrypoint: регистрация, цикл сканов
│   ├── config.py                  # Из env: API URL, agent key, scan targets
│   ├── auth/
│   │   └── client.py              # API key → JWT обмен, авто-refresh до истечения
│   ├── connectors/
│   │   ├── base.py                # BaseConnector: connect, scan_tables, sample_rows
│   │   ├── postgresql.py          # PostgreSQL connector
│   │   └── mysql.py               # MySQL connector
│   ├── detectors/
│   │   ├── base.py                # BaseDetector: detect(text) → list[PIIMatch]
│   │   ├── regex_detector.py      # Saudi ID, Iqama, +966 телефоны, IBAN SA
│   │   ├── ner_detector.py        # CAMeL Tools: арабские имена, адреса (локально в контейнере)
│   │   └── classifier.py          # NCA уровень 1-4 классификация
│   ├── scanner/
│   │   ├── engine.py              # Оркестрация: connector → sample → detect → classify
│   │   └── report.py              # Формирование метаданных (ТОЛЬКО метаданные, 0 реальных данных)
│   └── metadata_sync/
│       ├── sender.py              # Отправка метаданных в Himaya SaaS, retry, подпись payload
│       └── signing.py             # HMAC-SHA256 подпись каждого отчёта
├── tests/
├── Dockerfile                     # Минимальный image: python-slim, non-root user
└── pyproject.toml
```

### Принцип "данные не покидают клиента"

| Компонент | Где работает | Что видит |
|---|---|---|
| CAMeL NER + regex | В агенте у клиента | Реальные данные → выдаёт только метаданные |
| Jais LLM | Наш GPU-сервер в KSA | Только ответы из wizard'а, 0 клиентских данных |
| Dashboard | Наш сервер в KSA | Только метаданные от агента |

- Scanner читает строки из БД клиента, прогоняет через detectors
- В отчёт попадают ТОЛЬКО метаданные: `{table: "customers", column: "phone", pii_type: "phone_sa", count: 12400, nca_level: 3}`
- Никогда не отправляются реальные значения — ни в логи, ни в отчёт, ни в error messages
- Сэмплирование: agent читает N случайных строк из каждой колонки для анализа, результат — тип + количество, не данные

### Безопасность агента

- Docker: non-root user, read-only filesystem, no capabilities, network limited
- Agent key хранится в env variable, не в файле
- Все коммуникации с Himaya SaaS — HTTPS only
- HMAC-SHA256 подпись каждого отчёта — cloud проверяет, что отчёт не подменён по дороге
- Логирование: structured JSON, никаких PII-данных в логах
- Graceful degradation: если cloud недоступен — кеширует отчёты локально, отправляет при восстановлении

---

## 5. Инфраструктура и DevOps

```
infra/
├── docker/
│   ├── backend.Dockerfile         # Python 3.12-slim, non-root, multi-stage build
│   ├── frontend.Dockerfile        # Node build → nginx static, non-root
│   └── agent.Dockerfile           # Python 3.12-slim + CAMeL models baked in, non-root
├── docker-compose.yml             # Локальная разработка: backend, frontend, postgres, redis
├── docker-compose.prod.yml        # Продакшн: + nginx reverse proxy, SSL
├── nginx/
│   ├── nginx.conf                 # Rate limiting, security headers, SSL termination
│   └── ssl/                       # Сертификаты (не в git, монтируются)
└── scripts/
    ├── init-db.sh                 # Создание БД, расширения, public-схема
    ├── create-tenant.sh           # Создание новой tenant-схемы + миграции
    └── rotate-secrets.sh          # Ротация JWT secrets, agent keys
```

### Безопасность инфраструктуры

- Все Docker-образы: multi-stage build, non-root user, read-only filesystem где возможно
- Секреты: только через environment variables, никогда в docker-compose, никогда в git. `.env.example` с заглушками, `.env` в `.gitignore`
- PostgreSQL: отдельный DB-юзер для приложения с минимальными правами (не superuser), SSL-соединения
- Redis: пароль, bind только на internal network, не торчит наружу
- Nginx: SSL termination, HSTS, rate limiting на уровне reverse proxy (первая линия до FastAPI)
- Network isolation: backend и postgres в internal Docker network, наружу торчит только nginx

### Для разработки

- `docker-compose up` — поднимает всё одной командой
- Hot reload: backend (uvicorn --reload), frontend (vite dev server)
- Seed скрипт: тестовый tenant + тестовый юзер для разработки
