import 'dotenv/config';
import { defineConfig, devices } from '@playwright/test';
import { ATRIBUTO_ID } from './soporte/atributo';
import { presentacionDe, urlBase } from './soporte/ambiente';
import { ritmoDeLaCorrida } from './soporte/velocidad';
import { RUTA_SESION, authActiva } from './soporte/auth/config';

// TODO se configura por variables de entorno (.env, ver .env.example). Ningún valor de un cliente vive acá.

const url = urlBase();
const presentacion = presentacionDe(url);

// Navegador: chromium (el de Playwright) por defecto. msedge o chrome usan el ya instalado en la máquina.
const canal = (process.env.E2E_CANAL ?? 'chromium').trim().toLowerCase();
const channel = canal === 'chromium' ? undefined : canal;

// Siempre con el navegador a la vista, para ver lo que hace la máquina. Una corrida automática (CI) lo apaga con E2E_SIN_PANTALLA=1.
const visible = process.env.E2E_SIN_PANTALLA !== '1';

/** Un número entero de una variable de entorno; si no es un número válido, el valor por defecto. */
const numeroDe = (variable: string, porDefecto: number): number => {
  const valor = Number.parseInt(process.env[variable] ?? '', 10);
  return Number.isFinite(valor) && valor >= 0 ? valor : porDefecto;
};

const ritmo = ritmoDeLaCorrida();
const descripcionPantalla = !visible
  ? 'Sin pantalla'
  : `Visible, velocidad ${ritmo.velocidad} (${ritmo.entreAcciones} ms entre acciones${ritmo.porPaso ? `, ${(ritmo.porPaso / 1000).toString().replace('.', ',')} s por paso` : ''})`;

const tamanio = { width: 1440, height: 900 };

/** Servidores que el propio Playwright levanta (opcionales). Solo se agregan los que tienen comando. */
const servidores = [
  { nombre: 'back', prefijo: 'E2E_SERVIDOR_BACK' },
  { nombre: 'front', prefijo: 'E2E_SERVIDOR_FRONT' }
]
  .map(({ nombre, prefijo }) => ({
    name: nombre,
    command: (process.env[`${prefijo}_COMANDO`] ?? '').trim(),
    url: (process.env[`${prefijo}_SALUD`] ?? '').trim() || url,
    cwd: (process.env[`${prefijo}_CARPETA`] ?? '').trim() || undefined
  }))
  .filter((s) => s.command !== '')
  .map((s) => ({
    name: s.name,
    command: s.command,
    url: s.url,
    cwd: s.cwd,
    reuseExistingServer: true,
    timeout: numeroDe('E2E_SERVIDOR_ESPERA_S', 120) * 1000,
    stdout: 'ignore' as const,
    stderr: 'pipe' as const
  }));

// El login (proyecto «sesion») existe solo si E2E_AUTH no es ninguno. Ver soporte/auth/config.ts.
const conLogin = authActiva();

export default defineConfig({
  testDir: './tests',
  outputDir: './resultados/artefactos',

  // Una prueba a la vez: con pantalla visible y una base compartida, en paralelo no se entiende nada.
  fullyParallel: false,
  workers: 1,

  // Sin reintentos: un test inestable tiene que verse, no taparse.
  retries: 0,
  forbidOnly: Boolean(process.env.CI),

  // En velocidad lenta cada prueba dura más (pausas): se le da más margen para no cortarla.
  timeout: ritmo.velocidad === 'lenta' ? 180_000 : 60_000,
  expect: { timeout: 10_000 },

  reporter: [
    ['list'],
    // El informe para leer: castellano, paso a paso, capturas, video y errores, con diagnóstico por reglas.
    [
      './informe/reporter.ts',
      {
        carpeta: 'resultados/informes',
        abrir: process.env.E2E_ABRIR_INFORME !== '0',
        ambiente: { clave: presentacion.ambiente, nombre: presentacion.nombre, url },
        // Evidencia de una historia: la pide scripts/evidencia.mjs (npm run evidencia -- <id>).
        ...(/^\d+$/.test(process.env.E2E_EVIDENCIA_HISTORIA ?? '')
          ? { evidencia: { historia: process.env.E2E_EVIDENCIA_HISTORIA as string, carpeta: process.env.E2E_CARPETA_BORRADOR } }
          : {}),
        contexto: {
          Ambiente: presentacion.nombre,
          URL: url,
          Navegador: canal === 'chromium' ? 'Chromium (Playwright)' : canal,
          Pantalla: descripcionPantalla,
          Login: conLogin ? (process.env.E2E_AUTH ?? '') : 'Sin login',
          'Atributo de identificación': ATRIBUTO_ID
        }
      }
    ],
    // El reporte técnico de Playwright, por si hace falta ir más a fondo.
    ['html', { outputFolder: 'resultados/reporte-tecnico', open: 'never' }]
  ],

  use: {
    baseURL: url,
    // getByTestId('...') busca por este atributo. Lo fija DEC-003 (soporte/atributo.ts o E2E_ATRIBUTO_ID).
    testIdAttribute: ATRIBUTO_ID,
    channel,
    headless: !visible,
    launchOptions: { slowMo: ritmo.entreAcciones },
    ignoreHTTPSErrors: process.env.E2E_IGNORAR_HTTPS === '1',
    locale: (process.env.E2E_IDIOMA ?? 'es-AR').trim(),
    timezoneId: (process.env.E2E_ZONA_HORARIA ?? 'America/Argentina/Buenos_Aires').trim(),
    viewport: tamanio,
    // Captura al final de cada prueba (además de la de cada paso) y video de todas.
    screenshot: 'on',
    video: { mode: 'on', size: { width: 1280, height: 800 } },
    trace: 'retain-on-failure'
  },

  // Servidores que levanta Playwright si los pusiste en .env (E2E_SERVIDOR_BACK_COMANDO, E2E_SERVIDOR_FRONT_COMANDO).
  // Si ya están levantados, los reutiliza. Sin comando, no se levanta nada.
  webServer: servidores.length > 0 ? servidores : undefined,

  projects: [
    ...(conLogin
      ? [
          {
            name: 'sesion',
            testDir: './soporte/auth',
            testMatch: /sesion\.setup\.ts$/,
            // El login no se graba: ni video, ni capturas, ni traza.
            use: {
              ...devices['Desktop Chrome'],
              channel,
              viewport: tamanio,
              headless: false,
              video: 'off' as const,
              screenshot: 'off' as const,
              trace: 'off' as const
            }
          }
        ]
      : []),
    {
      name: 'aplicacion',
      use: {
        ...devices['Desktop Chrome'],
        channel,
        viewport: tamanio,
        ...(conLogin ? { storageState: RUTA_SESION } : {})
      },
      dependencies: conLogin ? ['sesion'] : []
    }
  ]
});
