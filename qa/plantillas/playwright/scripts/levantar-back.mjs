// Levanta el back en local para las pruebas, con el comando del .env (E2E_COMANDO_BACK, en la carpeta E2E_RUTA_BACK),
// SIN tocar el repositorio del back. Lo que escribe va a la pantalla y a .back-local/back.log: el informe toma de ahí
// las líneas de error para diagnosticar un fallo.
//
// Uso: npm run local:back   (o lo lanza Playwright solo, si no está levantado y el .env trae el comando)
// Cómo se arma el comando para cada stack: README.md, § «Qué levanta en local».

import { levantar } from './servidor-local.mjs';

levantar('back');
