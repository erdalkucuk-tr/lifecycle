# Multi-Language Support (i18n) - Implementation Guide

## Overview
Internationalization support for Turkish and English languages.

## Recommended Library
**next-intl** for Next.js frontend

## Implementation Steps

### 1. Install Dependencies
```bash
npm install next-intl
```

### 2. Create Translation Files
```
lifecycle-web/
├── messages/
│   ├── tr.json  # Turkish translations
│   └── en.json  # English translations
```

### 3. Example Translation Files

**messages/tr.json:**
```json
{
  "nav": {
    "dashboard": "Panel",
    "trading": "İşlemler",
    "settings": "Ayarlar"
  },
  "auth": {
    "login": "Giriş Yap",
    "register": "Kayıt Ol",
    "logout": "Çıkış Yap"
  },
  "trading": {
    "buy": "Al",
    "sell": "Sat",
    "balance": "Bakiye"
  }
}
```

**messages/en.json:**
```json
{
  "nav": {
    "dashboard": "Dashboard",
    "trading": "Trading",
    "settings": "Settings"
  },
  "auth": {
    "login": "Login",
    "register": "Register",
    "logout": "Logout"
  },
  "trading": {
    "buy": "Buy",
    "sell": "Sell",
    "balance": "Balance"
  }
}
```

### 4. Configure Next.js
```typescript
// next.config.js
const withNextIntl = require('next-intl/plugin')();

module.exports = withNextIntl({
  // your config
});
```

### 5. Language Switcher Component
```tsx
// components/LanguageSwitcher.tsx
export function LanguageSwitcher() {
  const router = useRouter();
  const [locale, setLocale] = useState('tr');

  const switchLanguage = (newLocale: string) => {
    setLocale(newLocale);
    router.push(router.pathname, router.asPath, { locale: newLocale });
  };

  return (
    <select value={locale} onChange={(e) => switchLanguage(e.target.value)}>
      <option value="tr">🇹🇷 Türkçe</option>
      <option value="en">🇬🇧 English</option>
    </select>
  );
}
```

### 6. Usage in Components
```tsx
import { useTranslations } from 'next-intl';

export default function TradingPanel() {
  const t = useTranslations('trading');
  
  return (
    <button>{t('buy')}</button>
  );
}
```

## Backend i18n
For email templates and API responses:

```python
# services/i18n_service.py
TRANSLATIONS = {
    "tr": {
        "email.welcome": "Hoş geldiniz!",
        "email.approved": "Hesabınız onaylandı"
    },
    "en": {
        "email.welcome": "Welcome!",
        "email.approved": "Your account has been approved"
    }
}

def translate(key: str, locale: str = "tr") -> str:
    return TRANSLATIONS.get(locale, {}).get(key, key)
```

## Status: ⚠️ READY FOR IMPLEMENTATION
Database already has `language` field in UserProfileTable.
Only need to add translation files and configure next-intl.
