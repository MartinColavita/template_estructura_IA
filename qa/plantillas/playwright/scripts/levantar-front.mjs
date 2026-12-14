// Levanta el front en local para las pruebas, con el comando del .env (E2E_COMANDO_FRONT, en la carpeta E2E_RUTA_FRONT),
// apuntando al back local, SIN tocar el repositorio del front: la URL del back va por variable de entorno, no por archivo
// (E2E_API_URL, en la variable que diga E2E_FRONT_VARIABLE_API; por defecto API_URL).
//
// Uso: npm run local:front   (o lo lanza Playwright solo, si no está levantado y el .env trae el comando)
// Requiere las dependencias del front instaladas una vez (npm install, corepack pnpm install, etc.).

import { levantar } from './servidor-local.mjs';

levantar('front');
