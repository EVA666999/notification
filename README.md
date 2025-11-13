# Система уведомлений (Email → Telegram → SMS)

## Как протестировать

1. **Подготовка**
   ```bash
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py runserver
   ```
2. **Создаём пользователя и токены (JWT)**
   ```http
   POST /api/register/
   Content-Type: application/json

   {
     "email": "user@example.com",
     "password": "secret123",
     "phone": "79991234567",
     "telegram_user": "@yourusername"
   }
   ```
   Ответ содержит `access` и `refresh`. Запомните `access` – он нужен в заголовке:
   ```http
   Authorization: Bearer <access>
   ```
3. **Telegram:** пользователь должен сначала написать боту `@Loggertyqbot` команду `/start`.

4. **Отправка (fallback работает автоматически)**
   ```http
   POST /api/send/email/      # email → telegram → sms
   POST /api/send/telegram/   # telegram → sms → email
   POST /api/send/sms/        # sms → telegram → email
   ```
   Поля `title`, `message`, `email/number/telegram_user` можно не передавать – берутся из профиля.

5. **Проверка их очередности:** `NotificationAttempt` и ответ API покажут, какой канал сработал:
   ```json
   { "status": "sent", "channel": "telegram" }
   ```

## Настройка `env`
```env
TELEGRAM_BOT_TOKEN=...
EMAIL_HOST=...
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
SMSC_LOGIN=...
SMSC_PASSWORD=...
NOTIFICATIONS_DEFAULT_PHONE=79991234567
TELEGRAM_CHAT_ID=123456789
```

## API Summary
- `POST /api/register/` – создать пользователя, получить JWT
- `POST /api/token/` / `POST /api/token/refresh/` – стандартные JWT endpoints
- `POST /api/send/{email|telegram|sms}/` – отправка с fallback
- `GET /api/notifications/` – список уведомлений пользователя

## Стек и структура
```
notifications/
├── models.py          # Notification, NotificationAttempt, UserProfile
├── serializers.py     # регистрация + send
├── views.py           # JWT, send endpoints, fallback логика
├── urls.py            # маршруты /register, /token, /send/*
└── services/          # email/sms/telegram + manager (fallback)
```

- Email использует SMTP из `env`
- Telegram – Bot API (`sendMessage`)
- SMS – smsc.ru
- Fallback: email → telegram → sms; если один канал упал, автоматически пробуем следующий

Готово: зарегистрируйтесь, получите токен, отправьте уведомление – убедитесь, что письмо/сообщение приходит хотя бы по одному каналу.
