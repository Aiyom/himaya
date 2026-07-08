import { useMantineColorScheme } from '@mantine/core';
import { Monitor, Moon, Sun } from 'lucide-react';
import { useTranslation } from 'react-i18next';

export function ThemeSwitcher() {
  const { t } = useTranslation();
  const { colorScheme, setColorScheme } = useMantineColorScheme();

  function cycle() {
    const next = colorScheme === 'light' ? 'dark' : colorScheme === 'dark' ? 'auto' : 'light';
    setColorScheme(next);
  }

  const Icon = colorScheme === 'dark' ? Moon : colorScheme === 'light' ? Sun : Monitor;
  const label = t(`theme.${colorScheme === 'auto' ? 'system' : colorScheme}`);

  return (
    <button type="button" onClick={cycle}>
      <Icon size={17} /> {label}
    </button>
  );
}
