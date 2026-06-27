import { Button, CheckIcon, Menu } from '@mantine/core';
import { ChevronDown, Languages } from 'lucide-react';
import { useTranslation } from 'react-i18next';

const languages = [
  { code: 'ar', label: 'العربية' },
  { code: 'en', label: 'English' },
  { code: 'ru', label: 'Русский' },
] as const;

export function LanguageSwitcher({ inNavigation = false }: { inNavigation?: boolean }) {
  const { t, i18n } = useTranslation();
  const currentCode = i18n.resolvedLanguage?.split('-')[0] ?? 'ar';
  const currentLanguage = languages.find(({ code }) => code === currentCode) ?? languages[0];

  return (
    <Menu position="bottom-end" width={180} withinPortal>
      <Menu.Target>
        <Button
          className={inNavigation ? 'language-button-nav' : undefined}
          variant={inNavigation ? 'subtle' : 'default'}
          leftSection={<Languages size={17} />}
          rightSection={<ChevronDown size={15} />}
          aria-label={t('common.language')}
        >
          {currentLanguage.label}
        </Button>
      </Menu.Target>
      <Menu.Dropdown>
        <Menu.Label>{t('common.language')}</Menu.Label>
        {languages.map(({ code, label }) => (
          <Menu.Item
            key={code}
            onClick={() => void i18n.changeLanguage(code)}
            rightSection={code === currentCode ? <CheckIcon size={14} /> : null}
          >
            {label}
          </Menu.Item>
        ))}
      </Menu.Dropdown>
    </Menu>
  );
}
