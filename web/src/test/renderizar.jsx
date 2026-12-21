import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";

/** Renderiza con un cliente de consultas nuevo (sin reintentos) y un router en memoria. */
export function renderizar(ui, { ruta = "/" } = {}) {
  const cliente = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  });
  return {
    usuario: userEvent.setup(),
    ...render(
      <QueryClientProvider client={cliente}>
        <MemoryRouter initialEntries={[ruta]}>{ui}</MemoryRouter>
      </QueryClientProvider>,
    ),
  };
}
