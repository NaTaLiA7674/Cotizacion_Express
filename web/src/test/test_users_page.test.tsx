import { render, screen } from '@testing-library/react';
import { ToastProvider } from '../components/ToastProvider';
import { UsersPage } from '../features/users/UsersPage';

describe('formulario de usuarios', () => {
  it('valida campos requeridos y la longitud mínima de contraseña en el navegador', () => {
    render(
      <ToastProvider>
        <UsersPage />
      </ToastProvider>
    );

    const form = screen.getByRole('button', { name: 'Crear' }).closest('form');
    expect(form).not.toBeNull();
    expect(screen.getByLabelText('Nombre')).toBeRequired();
    expect(screen.getByLabelText('Correo electrónico')).toBeRequired();
    expect(screen.getByLabelText('Contraseña')).toBeRequired();
    expect(screen.getByLabelText('Contraseña')).toHaveAttribute('minLength', '8');
  });
});
