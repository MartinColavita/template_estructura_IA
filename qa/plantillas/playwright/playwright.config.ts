import 'dotenv/config';
import path from 'node:path';
import { defineConfig, devices } from '@playwright/test';
import { ambienteActivo, presentacionDe } from './src/config/ambientes';
import { ritmoDeLaCorrida } from './src/config/velocidad';
import { RUTA_SESION, authActiva } from './src/auth/oidc.config';
import { ATRIBUTO_ID } from './src/soporte/atributo';

const ambiente = ambienteActivo();
const conLogin = authActiva();

// chromium usa el de Playwright (npx playwright install chromium); msedge y chrome usan el navegador ya instalado.
// En minúsculas: Playwright sólo reconoce el canal así (`MSEdge` en el .env fallaría al abrir el navegador).
const canal = (process.env.E2E_CANAL ?? 'chromium').trim().toLowerCase() || 'chromium';
const channel = canal === 'chromium' ? undefined : canal;

// Siempre con el navegador a la vista, para ver lo que hace la máquina.
// Solo una corrida automática (CI) lo apaga con E2E_SIN_PANTALLA=1.
const visible = process.env.E2E_SIN_PANTALLA !== '1';

/** Un número entero de una variable de entorno; si no es un número válido, el valor por defecto. */
const numeroDe = (variable: string, porDefecto: number): number => {
  const valor = Number.parseInt(process.env[variable] ?? '', 10);
  return Number.isFinite(valor) && valor >= 0 ? valor : porDefecto;
};

// Velocidad de la corrida a la vista (E2E_VELOCIDAD=rapida|lenta): pausa entre acciones y, en lenta,
// también una pausa al terminar cada paso (la aplica src/soporte/fixtures.ts con la misma función).
const ritmo = ritmoDeLaCorrida();
const lentitud = ritmo.entreAcciones;
const descripcionPantalla = !visible
  ? 'Sin pantalla'
  : `Visible, velocidad ${ritmo.velocidad} (${lentitud} ms entre acciones${ritmo.porPaso ? `, ${(ritmo.porPaso / 1000).toString().replace('.', ',')} s por paso` : ''})`;

// Análisis con IA de los fallos. E2E_IA elige el motor: claude (default), gemini o no.
// Corre SOLO en local, donde los datos son los de prueba del back. En otro ambiente la pantalla
// podría tener datos reales de personas: ahí queda apagado salvo E2E_IA_FUERA_DE_LOCAL=1, a propósito.
const pedidoIa = (process.env.E2E_IA ?? '').trim().toLowerCase();
const motorElegido: 'claude' | 'gemini' | 'no' = pedidoIa === 'gemini' ? 'gemini' : pedidoIa === 'no' ? 'no' : 'claude';
// "Local" de verdad: front y back de esta máquina, con datos de prueba (ver presentacionDe).
const presentacion = presentacionDe(ambiente);
const iaPermitida = presentacion.esLocalDePrueba || process.env.E2E_IA_FUERA_DE_LOCAL === '1';
const motorIa = iaPermitida ? motorElegido : 'no';
// Sin E2E_IA_MODELO: Claude usa haiku (rápido); Gemini, su modelo por defecto.
const modeloIa = process.env.E2E_IA_MODELO?.trim() || undefined;
// El resumen general de arriba del informe usa la misma IA; E2E_IA_RESUMEN=0 lo deja sin IA (por reglas).
const resumenConIa = process.env.E2E_IA_RESUMEN !== '0';
const etiquetaIa =
  motorIa === 'no'
    ? iaPermitida
      ? 'Apagado (E2E_IA=no)'
      : `Apagado fuera de local (ambiente ${presentacion.clave})`
    : `${motorIa === 'gemini' ? `Gemini (${modeloIa ?? 'modelo por defecto'})` : `Claude (${modeloIa ?? 'haiku'})`}: ${
        resumenConIa ? 'resumen de la corrida y diagnóstico si algo falla' : 'diagnóstico si algo falla (resumen sin IA)'
      }`;

const tamanio = { width: 1440, height: 900 };

// Los servidores de local (back y front): se levantan sólo si el .env trae su comando (E2E_COMANDO_BACK / E2E_COMANDO_FRONT).
const segundos = (variable: string, porDefecto: number): number => numeroDe(variable, porDefecto) * 1000;
const hayBack = Boolean(process.env.E2E_COMANDO_BACK?.trim());
const hayFront = Boolean(process.env.E2E_COMANDO_FRONT?.trim());
const servidores =
  ambiente.clave === 'local' && !process.env.E2E_BASE_URL
    ? [
        ...(hayBack
          ? [
              {
                name: 'back',
                command: 'node scripts/levantar-back.mjs',
                ...(ambiente.urlSaludBack ? { url: ambiente.urlSaludBack } : { port: ambiente.puertoBack }),
                reuseExistingServer: true,
                timeout: segundos('E2E_ESPERA_BACK_S', 300),
                stdout: 'ignore' as const,
                stderr: 'pipe' as const
              }
            ]
          : []),
        ...(hayFront
          ? [
              {
                name: 'front',
                command: 'node scripts/levantar-front.mjs',
                url: ambiente.urlFront,
                reuseExistingServer: true,
                timeout: segundos('E2E_ESPERA_FRONT_S', 120),
                stdout: 'ignore' as const,
                stderr: 'pipe' as const
              }
            ]
          : [])
      ]
    : [];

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
    // El informe para leer: castellano, paso a paso, capturas, video y errores.
    [
      './src/informe/informe-reporter.ts',
      {
        carpeta: 'resultados/informes',
        abrir: process.env.E2E_ABRIR_INFORME !== '0',
        // Nombre de la aplicación y una frase de contexto para la IA (opcionales).
        proyecto: process.env.E2E_NOMBRE_APP?.trim() || undefined,
        descripcionApp: process.env.E2E_DESCRIPCION_APP?.trim() || undefined,
        // Si algo falla, la IA elegida analiza la causa probable (una sola llamada, respuesta corta).
        ia: {
          motor: motorIa,
          modelo: modeloIa,
          // Gemini con su modelo por defecto tarda más (unos 60 s contra 15 de Claude haiku).
          timeoutMs: numeroDe('E2E_IA_TIMEOUT', motorIa === 'gemini' ? 150 : 90) * 1000
        },
        resumenIa: resumenConIa,
        logBack: path.resolve(__dirname, '.back-local', 'back.log'),
        // Evidencia de una Tarea: la pide scripts/evidencia.mjs (npm run evidencia -- <tarea>).
        ...(/^\d{1,7}$/.test(process.env.E2E_EVIDENCIA_TAREA ?? '')
          ? { evidencia: { tarea: process.env.E2E_EVIDENCIA_TAREA, carpeta: process.env.E2E_CARPETA_EVIDENCIAS?.trim() || 'evidencias' } }
          : {}),
        ambiente: { clave: presentacion.clave, nombre: presentacion.nombre, url: ambiente.urlFront },
        contexto: {
          Ambiente: presentacion.nombre,
          'URL del front': ambiente.urlFront,
          Navegador: canal === 'msedge' ? 'Microsoft Edge' : canal === 'chrome' ? 'Google Chrome' : 'Chromium',
          Pantalla: descripcionPantalla,
          Login: conLogin ? (process.env.E2E_AUTH ?? '') : 'Sin login',
          'Diagnóstico con IA': etiquetaIa
        }
      }
    ],
    // El reporte técnico de Playwright, por si hace falta ir más a fondo.
    ['html', { outputFolder: 'resultados/reporte-tecnico', open: 'never' }]
  ],

  use: {
    baseURL: ambiente.urlFront,
    // getByTestId('...') busca por el atributo de identificación que pone el front (DEC-003; ver src/soporte/atributo.ts).
    testIdAttribute: ATRIBUTO_ID,
    channel,
    headless: !visible,
    launchOptions: { slowMo: lentitud },
    ignoreHTTPSErrors: process.env.E2E_IGNORAR_HTTPS === '1',
    locale: process.env.E2E_IDIOMA?.trim() || 'es-AR',
    timezoneId: process.env.E2E_ZONA_HORARIA?.trim() || 'America/Argentina/Buenos_Aires',
    viewport: tamanio,
    // Captura al final de cada test (además de la de cada paso) y video de todos.
    screenshot: 'on',
    video: { mode: 'on', size: { width: 1280, height: 800 } },
    trace: 'retain-on-failure'
  },

  // En local, Playwright levanta el back y el front si el .env trae sus comandos y no están arriba (y los baja al terminar).
  // Si ya los tenés levantados (npm run local:back / local:front), los reutiliza.
  webServer: servidores.length > 0 ? servidores : undefined,

  projects: [
    // Login (a futuro). Solo existe si E2E_AUTH no es `ninguno`.
    ...(conLogin
      ? [
          {
            name: 'login-oidc',
            testDir: './src/auth',
            testMatch: /oidc\.setup\.ts$/,
            // El login no se graba: ni video, ni capturas, ni traza (la pantalla del proveedor de identidad
            // no tiene que quedar en el informe ni llegarle a la IA).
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
      name: 'e2e',
      use: {
        ...devices['Desktop Chrome'],
        channel,
        viewport: tamanio,
        ...(conLogin ? { storageState: RUTA_SESION } : {})
      },
      dependencies: conLogin ? ['login-oidc'] : []
    }
  ]
});
