import { zodResolver } from './resolver';
import { z } from 'zod';
import { useForm } from 'react-hook-form';
import { Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { changePassword, forgotPassword, resetPassword } from '../../api/endpoints';
import { Button } from '../../components/Button';
import { Field } from '../../components/Field';
import { useMutation } from '../../components/useMutation';
import { t } from '../../i18n/es';
import { useSession } from '../../app/SessionProvider';

const schema = z.object({
  email: z.string().email(t('validation.email')),
  password: z.string().min(1, t('validation.required'))
});

type Values = z.infer<typeof schema>;

export function LoginPage() {
  const { login } = useSession();
  const navigate = useNavigate();
  const location = useLocation();
  const reason = (location.state as { reason?: string } | null)?.reason;
  const { register, handleSubmit, formState: { errors } } = useForm<Values>({ resolver: zodResolver(schema) });

  const mutation = useMutation(async (values: Values) => {
    await login(values.email, values.password);
    navigate('/cotizaciones', { replace: true });
  });

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit((values) => void mutation.run(values))}>
        <h1>{t('auth.login.title')}</h1>
        <p>{t('auth.login.subtitle')}</p>
        {reason === 'session_expired' ? <div className="alert" role="alert">{t('auth.sessionExpired')}</div> : null}
        <Field labelKey="auth.login.email" type="email" autoComplete="username" error={errors.email?.message} {...register('email')} />
        <Field labelKey="auth.login.password" type="password" autoComplete="current-password" error={errors.password?.message} {...register('password')} />
        <Button type="submit" loading={mutation.pending}>{t('auth.login.submit')}</Button>
        <button type="button" className="link-button" onClick={() => navigate('/recuperar')}>{t('auth.login.forgot')}</button>
      </form>
    </div>
  );
}

const recoverSchema = z.object({ email: z.string().email(t('validation.email')) });
type RecoverValues = z.infer<typeof recoverSchema>;

const resetSchema = z.object({
  password: z.string().min(8, t('validation.password')),
  confirmPassword: z.string().min(1, t('validation.required'))
}).refine((values) => values.password === values.confirmPassword, {
  message: t('validation.match'),
  path: ['confirmPassword']
});
type ResetValues = z.infer<typeof resetSchema>;

export function RecoverPage() {
  const [params] = useSearchParams();
  const token = params.get('token');
  return token ? <ResetPassword token={token} /> : <RecoverRequest />;
}

const changeSchema = z.object({
  currentPassword: z.string().min(8, t('validation.password')),
  password: z.string().min(8, t('validation.password')),
  confirmPassword: z.string().min(1, t('validation.required'))
}).refine((values) => values.password === values.confirmPassword, {
  message: t('validation.match'),
  path: ['confirmPassword']
});
type ChangeValues = z.infer<typeof changeSchema>;

export function PasswordChangePage() {
  const { session, refresh } = useSession();
  const navigate = useNavigate();
  const { register, handleSubmit, formState: { errors } } = useForm<ChangeValues>({
    resolver: zodResolver(changeSchema)
  });
  const mutation = useMutation(async (values: ChangeValues) => {
    await changePassword(values.currentPassword, values.password);
    await refresh();
    navigate('/cotizaciones', { replace: true });
  });

  if (!session?.must_change_password) return <Navigate to="/cotizaciones" replace />;
  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit((values) => void mutation.run(values))}>
        <h1>{t('auth.changePassword.title')}</h1>
        <p>{t('auth.changePassword.subtitle')}</p>
        <Field labelKey="auth.changePassword.current" type="password" autoComplete="current-password" error={errors.currentPassword?.message} {...register('currentPassword')} />
        <Field labelKey="auth.changePassword.new" type="password" autoComplete="new-password" error={errors.password?.message} {...register('password')} />
        <Field labelKey="auth.changePassword.confirm" type="password" autoComplete="new-password" error={errors.confirmPassword?.message} {...register('confirmPassword')} />
        <Button type="submit" loading={mutation.pending}>{t('auth.changePassword.submit')}</Button>
      </form>
    </div>
  );
}

function RecoverRequest() {
  const navigate = useNavigate();
  const { register, handleSubmit, formState: { errors } } = useForm<RecoverValues>({ resolver: zodResolver(recoverSchema) });
  const mutation = useMutation(async (values: RecoverValues) => {
    await forgotPassword(values.email);
  });

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit((values) => void mutation.run(values))}>
        <h1>{t('auth.recover.title')}</h1>
        <p>{t('auth.recover.subtitle')}</p>
        <Field labelKey="auth.recover.email" type="email" error={errors.email?.message} {...register('email')} />
        <Button type="submit" loading={mutation.pending}>{t('auth.recover.submit')}</Button>
        <button type="button" className="link-button" onClick={() => navigate('/login')}>{t('common.back')}</button>
      </form>
    </div>
  );
}

function ResetPassword({ token }: { token: string }) {
  const navigate = useNavigate();
  const { register, handleSubmit, formState: { errors } } = useForm<ResetValues>({ resolver: zodResolver(resetSchema) });
  const mutation = useMutation(async (values: ResetValues) => {
    await resetPassword(token, values.password, values.confirmPassword);
    navigate('/login', { replace: true });
  });

  return (
    <div className="auth-page">
      <form className="auth-card" onSubmit={handleSubmit((values) => void mutation.run(values))}>
        <h1>{t('auth.recover.title')}</h1>
        <p>{t('auth.recover.newPassword')}</p>
        <Field labelKey="auth.recover.newPassword" type="password" error={errors.password?.message} {...register('password')} />
        <Field labelKey="auth.recover.confirmPassword" type="password" error={errors.confirmPassword?.message} {...register('confirmPassword')} />
        <Button type="submit" loading={mutation.pending}>{t('auth.recover.reset')}</Button>
        <button type="button" className="link-button" onClick={() => navigate('/login')}>{t('common.back')}</button>
      </form>
    </div>
  );
}
