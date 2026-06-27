import { ActionIcon, Badge, Button, Group, Modal, Stack, TagsInput, Text, TextInput, Textarea, Title, Tooltip } from '@mantine/core';
import { useQueryClient } from '@tanstack/react-query';
import { Download, Pencil, Trash2, X } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { RopaActivity } from '@/api/types';
import { api } from '@/api/client';
import { useApiMutation, useApiQuery } from '@/hooks/useApi';

type RopaPayload = {
  name: string;
  purpose: string;
  legal_basis: string;
  retention_period: string;
  data_categories: string[];
  recipients: string[];
};

const EMPTY_FORM = { name: '', purpose: '', legal_basis: '', retention_period: '5 سنوات', data_categories: [] as string[], recipients: [] as string[] };

export function RopaPage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { data = [] } = useApiQuery<RopaActivity[]>(['ropa'], '/api/v1/ropa/activities');
  const [form, setForm] = useState({ ...EMPTY_FORM });
  const [editing, setEditing] = useState<RopaActivity | null>(null);
  const [deleting, setDeleting] = useState<RopaActivity | null>(null);

  const createMutation = useApiMutation<RopaActivity, RopaPayload>(
    '/api/v1/ropa/activities',
    'post',
    { onSuccess: () => { qc.invalidateQueries({ queryKey: ['ropa'] }); setForm({ ...EMPTY_FORM }); } },
  );

  function startEdit(activity: RopaActivity) {
    setEditing(activity);
    setForm({
      name: activity.name,
      purpose: activity.purpose,
      legal_basis: activity.legal_basis,
      retention_period: activity.retention_period,
      data_categories: activity.data_categories,
      recipients: activity.recipients,
    });
  }

  function cancelEdit() {
    setEditing(null);
    setForm({ ...EMPTY_FORM });
  }

  async function saveEdit() {
    if (!editing) return;
    await api.put(`/api/v1/ropa/activities/${editing.id}`, form);
    qc.invalidateQueries({ queryKey: ['ropa'] });
    cancelEdit();
  }

  async function confirmDelete() {
    if (!deleting) return;
    await api.delete(`/api/v1/ropa/activities/${deleting.id}`);
    qc.invalidateQueries({ queryKey: ['ropa'] });
    setDeleting(null);
  }

  async function exportCsv() {
    const res = await api.get('/api/v1/ropa/activities/export', { responseType: 'blob' });
    const blob = new Blob([res.data as BlobPart], { type: 'text/csv;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'ropa_registry.csv';
    link.click();
    URL.revokeObjectURL(url);
  }

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (editing) { saveEdit(); } else { createMutation.mutate(form); }
  }

  return (
    <>
      <Group justify="space-between" mb="md">
        <Title order={2}>{t('ropa.title')}</Title>
        <Button leftSection={<Download size={16} />} variant="light" onClick={exportCsv} disabled={data.length === 0}>
          {t('ropa.exportCsv')}
        </Button>
      </Group>

      <div className="grid two-column">
        <form className="card form" onSubmit={handleSubmit}>
          <Group justify="space-between">
            <Title order={3}>{editing ? t('ropa.editActivity') : t('ropa.newActivity')}</Title>
            {editing && (
              <ActionIcon variant="subtle" onClick={cancelEdit}><X size={16} /></ActionIcon>
            )}
          </Group>
          <TextInput label={t('ropa.name')} value={form.name} onChange={(e) => setForm({ ...form, name: e.currentTarget.value })} required />
          <Textarea label={t('ropa.purpose')} value={form.purpose} onChange={(e) => setForm({ ...form, purpose: e.currentTarget.value })} required />
          <TextInput label={t('ropa.legalBasis')} value={form.legal_basis} onChange={(e) => setForm({ ...form, legal_basis: e.currentTarget.value })} required />
          <TagsInput
            label={t('ropa.dataCategories')}
            value={form.data_categories}
            onChange={(val) => setForm({ ...form, data_categories: val })}
            placeholder={t('ropa.addCategory')}
          />
          <TagsInput
            label={t('ropa.recipients')}
            value={form.recipients}
            onChange={(val) => setForm({ ...form, recipients: val })}
            placeholder={t('ropa.addRecipient')}
          />
          <TextInput label={t('ropa.retention')} value={form.retention_period} onChange={(e) => setForm({ ...form, retention_period: e.currentTarget.value })} />
          <Button type="submit" loading={createMutation.isPending}>
            {editing ? t('ropa.update') : t('ropa.save')}
          </Button>
        </form>

        <div className="table-scroll">
          <table className="table">
            <thead>
              <tr>
                <th>{t('ropa.name')}</th>
                <th>{t('ropa.purpose')}</th>
                <th>{t('ropa.legalBasis')}</th>
                <th>{t('ropa.dataCategories')}</th>
                <th>{t('ropa.retention')}</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {data.map((row) => (
                <tr key={row.id}>
                  <td>{row.name}</td>
                  <td>{row.purpose}</td>
                  <td>{row.legal_basis}</td>
                  <td>
                    <Group gap={4}>
                      {row.data_categories.map((cat) => (
                        <Badge key={cat} size="xs" variant="light">{cat}</Badge>
                      ))}
                    </Group>
                  </td>
                  <td>{row.retention_period}</td>
                  <td>
                    <Group gap={4} wrap="nowrap">
                      <Tooltip label={t('ropa.edit')}>
                        <ActionIcon size="sm" variant="subtle" onClick={() => startEdit(row)}>
                          <Pencil size={14} />
                        </ActionIcon>
                      </Tooltip>
                      <Tooltip label={t('ropa.delete')}>
                        <ActionIcon size="sm" variant="subtle" color="red" onClick={() => setDeleting(row)}>
                          <Trash2 size={14} />
                        </ActionIcon>
                      </Tooltip>
                    </Group>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <Modal opened={!!deleting} onClose={() => setDeleting(null)} title={t('ropa.confirmDelete')} centered>
        <Stack>
          <Text>{t('ropa.deleteWarning', { name: deleting?.name })}</Text>
          <Group justify="flex-end">
            <Button variant="default" onClick={() => setDeleting(null)}>{t('ropa.cancel')}</Button>
            <Button color="red" onClick={confirmDelete}>{t('ropa.delete')}</Button>
          </Group>
        </Stack>
      </Modal>
    </>
  );
}
