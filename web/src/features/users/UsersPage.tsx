import { useEffect, useState } from 'react';
import { createUser, deactivateUser, listUsers, resetUserPassword, usesMockRoutes } from '../../api/endpoints';
import type { Role, User } from '../../api/types';
import { Button } from '../../components/Button';
import { DataTable, type Column } from '../../components/DataTable';
import { Field } from '../../components/Field';
import { PageHeader } from '../../components/PageHeader';
import { StatusBadge } from '../../components/StatusBadge';
import { useMutation } from '../../components/useMutation';
import { useNotify } from '../../components/ToastProvider';
import { t, type TranslationKey } from '../../i18n/es';

export function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<Role>('SELLER');
  const [token, setToken] = useState('');
  const notify = useNotify();

  useEffect(() => {
    void listUsers().then((page) => setUsers(page.items)).catch(() => setUsers([]));
  }, []);

  const create = useMutation(async () => {
    const created = await createUser(name, email, password, role);
    setUsers((current) => [created, ...current]);
    setName('');
    setEmail('');
    setPassword('');
    notify.success(t('users.saved'));
  });

  const reset = useMutation(async (id: string) => {
    const result = await resetUserPassword(id);
    setToken(result);
    notify.success(t('users.tokenCreated'));
  });

  const deactivate = useMutation(async (user: User) => {
    const updated = await deactivateUser(user);
    setUsers((current) => current.map((item) => item.id === updated.id ? updated : item));
    notify.success(t('users.deactivated'));
  });

  const columns: Column<User>[] = [
    { key: 'name', headerKey: 'users.name', cell: (user) => user.name },
    { key: 'email', headerKey: 'users.email', cell: (user) => user.email },
    { key: 'role', headerKey: 'users.role', cell: (user) => t(`roles.${user.role}` as TranslationKey) },
    { key: 'status', headerKey: 'users.status', cell: (user) => <StatusBadge status={user.status} /> },
    {
      key: 'actions',
      headerKey: 'common.actions',
      cell: (user) => (
        <div className="actions-cell">
          <Button variant="secondary" className="btn-sm" onClick={() => void reset.run(user.id)} loading={reset.pending}>{t('users.resetToken')}</Button>
          <Button variant="danger" className="btn-sm" onClick={() => void deactivate.run(user)} loading={deactivate.pending}>{t('common.delete')}</Button>
        </div>
      )
    }
  ];

  return (
    <>
      <PageHeader titleKey="users.title" subtitleKey="users.subtitle" />
      {token ? <div className="alert alert-info" role="status">{t('users.tokenCreated')}: {token}</div> : null}
      <section className="card management-form">
        <h2>{t('users.new')}</h2>
        <form className="row" onSubmit={(event) => { event.preventDefault(); void create.run(); }}>
          <Field labelKey="users.name" value={name} onChange={(event) => setName(event.target.value)} required />
          <Field labelKey="users.email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          <Field labelKey="users.password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} minLength={8} required />
          <label className="field">
            <span className="field-label">{t('users.role')}</span>
            <select value={role} onChange={(event) => setRole(event.target.value as Role)}>
              {(usesMockRoutes ? (['ADMIN', 'SELLER', 'VIEWER', 'PLATFORM_ADMIN'] as const) : (['ADMIN', 'SELLER'] as const)).map((value) => <option key={value} value={value}>{t(`roles.${value}` as TranslationKey)}</option>)}
            </select>
          </label>
          <Button type="submit" loading={create.pending}>{t('common.create')}</Button>
        </form>
      </section>
      <section className="card management-table">
        <DataTable columns={columns} rows={users} rowKey={(user) => user.id} />
      </section>
    </>
  );
}
