import { http, HttpResponse } from "msw";

import { respuestas } from "../test/manejadores";
import { servidor } from "../test/servidor";
import { ErrorApi } from "./client";
import { registrarSalida } from "./salidas";

test("convierte el error de la API en ErrorApi", async () => {
  servidor.use(
    http.post("/api/salidas", () =>
      HttpResponse.json(respuestas.error_stock_insuficiente, { status: 409 }),
    ),
  );
  const error = await registrarSalida({ producto_id: 1, cantidad: 16 }).catch((e) => e);
  expect(error).toBeInstanceOf(ErrorApi);
  expect(error.status).toBe(409);
  expect(error.codigo).toBe("STOCK_INSUFICIENTE");
  expect(error.detalle.stock_disponible).toBe(15);
  expect(error.message).toMatch(/supera el stock disponible \(15\)/);
});

test("expone los errores por campo", async () => {
  servidor.use(
    http.post("/api/salidas", () =>
      HttpResponse.json(respuestas.error_validacion_entrada, { status: 400 }),
    ),
  );
  const error = await registrarSalida({}).catch((e) => e);
  expect(error.campos.cantidad).toBe("Debe ser mayor que 0");
});

test("informa cuando no hay conexión", async () => {
  servidor.use(http.post("/api/salidas", () => HttpResponse.error()));
  const error = await registrarSalida({}).catch((e) => e);
  expect(error.codigo).toBe("SIN_CONEXION");
});

describe("VITE_API_URL", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  test.each(["https://kardex-api.onrender.com", "https://kardex-api.onrender.com/"])(
    "llama a la API externa sin duplicar la barra (%s)",
    async (base) => {
      vi.stubEnv("VITE_API_URL", base);
      vi.resetModules();
      let pedida;
      servidor.use(
        http.get("https://kardex-api.onrender.com/api/productos", ({ request }) => {
          pedida = request.url;
          return HttpResponse.json([]);
        }),
      );
      const { listarProductos } = await import("./productos");
      await listarProductos();
      expect(pedida).toBe("https://kardex-api.onrender.com/api/productos?pagina=1");
    },
  );
});
