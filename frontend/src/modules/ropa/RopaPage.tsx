import { Button, TextInput, Textarea, Title } from '@mantine/core';
import { useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { RopaActivity } from '@/api/types';
import { useApiMutation, useApiQuery } from '@/hooks/useApi';

type RopaPayload = {
  name: string;
  purpose: string;
  legal_basis: string;
  retention_period: string;
  data_categories: string[];
  recipients: string[];
};

export function RopaPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { data = [] } = useApiQuery<RopaActivity[]>(['ropa'], '/api/v1/ropa/activities');
  const [form, setForm] = useState({ name: '', purpose: '', legal_basis: '', retention_period: '5 سنوات' });
  const mutation = useApiMutation<RopaActivity, RopaPayload>(
    '/api/v1/ropa/activities',
    'post',
    {
    onSuccess: () => void qc.invalidateQueries({ queryKey: ['ropa'] }),
    },
  );
  return (
    <>
      <Title order={2}>{t('ropa.title')}</Title>
      <div className="grid two-column">
        <form className="card form" onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate({ ...form, data_categories: ['بيانات شخصية'], recipients: [] });
        }}>
          <Title order={3}>{t('ropa.newActivity')}</Title>
          <TextInput label={t('ropa.name')} value={form.name} onChange={(e) => setForm({ ...form, name: e.currentTarget.value })} />
          <Textarea label={t('ropa.purpose')} value={form.purpose} onChange={(e) => setForm({ ...form, purpose: e.currentTarget.value })} />
          <TextInput label={t('ropa.legalBasis')} value={form.legal_basis} onChange={(e) => setForm({ ...form, legal_basis: e.currentTarget.value })} />
          <TextInput label={t('ropa.retention')} value={form.retention_period} onChange={(e) => setForm({ ...form, retention_period: e.currentTarget.value })} />
          <Button type="submit" loading={mutation.isPending}>{t('ropa.save')}</Button>
        </form>
        <div className="table-scroll">
          <table className="table">
            <thead><tr><th>{t('ropa.name')}</th><th>{t('ropa.purpose')}</th><th>{t('ropa.legalBasis')}</th><th>{t('ropa.retention')}</th></tr></thead>
            <tbody>{data.map((row) => <tr key={row.id}><td>{row.name}</td><td>{row.purpose}</td><td>{row.legal_basis}</td><td>{row.retention_period}</td></tr>)}</tbody>
          </table>
        </div>
      </div>
    </>
  );
}
