import { render, screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { StatusChart } from '../features/reports/StatusChart';

describe('gráfico de estados de reportes', () => {
  it('representa los conteos de forma accesible y escala las barras al máximo', () => {
    render(
      <StatusChart items={[
        { status: 'ACEPTADA', label: 'Aceptada', count: '4' },
        { status: 'EMITIDA', label: 'Emitida', count: '2' }
      ]} />
    );

    expect(screen.getByRole('progressbar', { name: 'Aceptada' })).toHaveAttribute('aria-valuenow', '4');
    expect(screen.getByRole('progressbar', { name: 'Aceptada' }).firstElementChild).toHaveStyle({ width: '100%' });
    expect(screen.getByRole('progressbar', { name: 'Emitida' }).firstElementChild).toHaveStyle({ width: '50%' });
  });

  it('trata conteos no numéricos como cero sin romper el gráfico', () => {
    render(<StatusChart items={[{ status: 'BORRADOR', label: 'Borrador', count: 'desconocido' }]} />);

    expect(screen.getByRole('progressbar', { name: 'Borrador' })).toHaveAttribute('aria-valuenow', '0');
    expect(screen.getByText('0')).toBeInTheDocument();
  });
});
