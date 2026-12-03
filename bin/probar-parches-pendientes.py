#!/usr/bin/env python3
"""Prueba de bin/parches-pendientes.py sobre capturas plantadas de apt, dnf, yum y zypper.
Se corre:  python -B bin/probar-parches-pendientes.py   -> OK o FALLA, con el detalle de cada caso.
No usa la red ni un servidor: el script solo lee archivos."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'parches-pendientes.py')
ESPERADOS = []
AHORA = int(time.time())
DIA = 86400
CABECERA = ('| Alias | Tipo | Ambiente | Destino | Expuesto a internet | Criticidad | Nivel maximo para la IA | '
            'Pruebas dinamicas | Ventana de cambios | Duenio (rol) |\n|---|---|---|---|---|---|---|---|---|---|\n')
UNO = ('| `web-prueba-1` | servidor | prueba | `lectura-web-prueba-1` | no | media | N0 | no | | operaciones |\n'
       '| `sin-nivel` | servidor | prueba | `lectura-sin-nivel` | no | baja | nada | no | | operaciones |\n'
       '| `app-prueba` | url | prueba | https://prueba.example.com | si | media | N0 | pasivo | | producto |\n')
TRES = UNO + ('| `web-prueba-2` | servidor | prueba | `lectura-web-prueba-2` | no | media | N1 | no | | operaciones |\n'
              '| `db-prueba-1` | servidor | prueba | `lectura-db-prueba-1` | no | alta | N0 | no | | operaciones |\n')


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:400]) if (detalle and not ok) else ''))


def escribir(ruta, texto, crudo=False):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(texto if crudo else texto.encode('utf-8'))
    return ruta


def iso(epoch):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(epoch))


def dia(epoch):
    return time.strftime('%Y-%m-%d', time.gmtime(epoch))


def captura(cuerpo='', alias='web-prueba-1', fuente='apt-list-upgradable', fecha=None, codigo=0, fin=True, cabecera=None,
            cache=None, stderr=''):
    """Una captura como la que deja la receta: cabecera (con la fecha de la cache), la salida del gestor, su stderr
    en una seccion propia y la marca de fin. cache=False o stderr=None la sacan."""
    if cabecera is None:
        f = iso(AHORA - 3600) if fecha is None else fecha
        cabecera = '# parches-pendientes alias=%s fuente=%s fecha=%s' % (alias, fuente, f)
        if cache is not False:
            cabecera += ' cache=%s' % (iso(AHORA - 7200) if cache is None else cache)
    return ((cabecera + '\n' if cabecera else '') + cuerpo + ('' if stderr is None else '# stderr\n' + stderr)
            + ('# fin codigo=%s\n' % codigo if fin else ''))


APT_NADA = 'Listing... Done\n'
APT_MIXTO = ('Listing... Done\n'
             'openssl/jammy-updates,jammy-security 3.0.2-0ubuntu1.15 amd64 [upgradable from: 3.0.2-0ubuntu1.14]\n'
             'vim/jammy-updates 2:8.2.3995-1ubuntu2.16 amd64 [upgradable from: 2:8.2.3995-1ubuntu2.15]\n'
             'libssl3/bookworm-security 3.0.11-1~deb12u2 amd64 [upgradable from: 3.0.11-1~deb12u1]\n')
APT_SIN_SEG = 'Listing... Done\nvim/jammy-updates 2:8.2.3995-1ubuntu2.16 amd64 [upgradable from: 2:8.2.3995-1ubuntu2.15]\n'
APT_OPENSSL = 'Listing... Done\nopenssl/jammy-security %s amd64 [upgradable from: 3.0.2-0ubuntu1.14]\n'


def dnf_con_fechas(dias_seg, dias_otro=2, aviso='FEDORA-2026-0a1b2c3d4e'):
    """dnf5 advisory list: con la fecha de emision de cada aviso."""
    return ('Updating and loading repositories:\nRepositories loaded.\n'
            'Name                   Type     Severity  Package                              Issued\n'
            '%s security Important openssl-libs-1:3.2.1-1.fc41.x86_64 %s 10:00:00\n'
            'FEDORA-2026-1a1b2c3d4e bugfix   None      vim-enhanced-2:9.1-1.fc41.x86_64     %s 10:00:00\n') % (
        aviso, dia(AHORA - 3600 - dias_seg * DIA), dia(AHORA - 3600 - dias_otro * DIA))


DNF_SIN_FECHAS = ('Last metadata expiration check: 0:10:00 ago on Mon 30 Nov 2026 10:00:00 AM UTC.\n'
                  'RHSA-2026:1234 Important/Sec. openssl-libs-1:3.0.7-25.el9_3.x86_64\n'
                  'RHSA-2026:1234 Important/Sec. openssl-1:3.0.7-25.el9_3.x86_64\n'
                  'RHBA-2026:2222 bugfix         vim-enhanced-2:8.2-20.el9.x86_64\n')
DNF_SOLO_BUGFIX = ('Last metadata expiration check: 0:10:00 ago on Mon 30 Nov 2026 10:00:00 AM UTC.\n'
                   'RHBA-2026:2222 bugfix         vim-enhanced-2:8.2-20.el9.x86_64\n'
                   'RHEA-2026:3333 enhancement    tzdata-2026a-1.el9.noarch\n')
YUM_MIRRORS = ('Loaded plugins: fastestmirror, security\nLoading mirror speeds from cached hostfile\n'
               ' * base: mirror.example.com\n * updates: mirror.example.com\n'
               'RHBA-2026:2222 bugfix         vim-enhanced-2:8.2-20.el7.x86_64\nupdateinfo list done\n')
CHECK_UPDATE = ('\nLast metadata expiration check: 0:10:00 ago on Mon 30 Nov 2026 10:00:00 AM UTC.\n\n'
                'openssl-libs.x86_64      1:3.0.7-25.el9_3      baseos\n'
                'vim-enhanced.x86_64      2:8.2-20.el9          appstream\n'
                'un-paquete-con-un-nombre-muy-largo-que-parte-la-linea.x86_64\n'
                '                         1.2-3.el7             updates\n'
                'Obsoleting Packages\n'
                'grub2-tools.x86_64       1:2.06-70.el9         baseos\n'
                '    grub2-tools.x86_64   1:2.06-61.el9         @baseos\n')


def zypper_lp(dias_seg, resumen='2 patches needed (1 security patch)'):
    return ('Loading repository data...\nReading installed packages...\n\n'
            'Repository  | Name               | Category    | Severity  | Interactive | Status     | Since      | Summary\n'
            '------------+--------------------+-------------+-----------+-------------+------------+------------+--------\n'
            'SLE-Updates | SUSE-SLE-2026-1234 | security    | important | ---         | needed     | %s | Security update for openssl\n'
            'SLE-Updates | SUSE-SLE-2026-2222 | recommended | moderate  | ---         | needed     | -          | Recommended update for vim\n'
            'SLE-Updates | SUSE-SLE-2026-0001 | security    | low       | ---         | applied    | -          | Old one\n'
            'SLE-Updates | SUSE-SLE-2026-0002 | security    | low       | ---         | not needed | -          | Not installed\n'
            '\nFound 2 applicable patches:\n%s\n') % (dia(AHORA - 3600 - dias_seg * DIA), resumen)


ZYPPER_LU = ('Loading repository data...\nReading installed packages...\n'
             'S | Repository  | Name | Current Version | Available Version | Arch\n'
             '--+-------------+------+-----------------+-------------------+-------\n'
             'v | SLE-Updates | vim  | 9.0.1           | 9.1.0             | x86_64\n')


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def main():
    print('== parches-pendientes')
    tmp = tempfile.mkdtemp(prefix='probar-parches-')
    repo, repo3 = os.path.join(tmp, 'repo'), os.path.join(tmp, 'repo3')
    escribir(os.path.join(repo, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA + UNO)
    escribir(os.path.join(repo3, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA + TRES)
    vacio = os.path.join(tmp, 'repo-vacio')
    escribir(os.path.join(vacio, 'cerebro-digital', 'modulo-a', 'operacion', 'inventario.md'), '# Inventario\n\n' + CABECERA +
             '| `<alias>` | servidor | prueba | `<alias-ssh>` | no | media | N0 | no | | `<rol>` |\n')

    def arch(nombre, texto, alias='web-prueba-1', crudo=False):
        """La captura se llama <alias>_<nombre>, como pide la receta."""
        return escribir(os.path.join(tmp, 'capturas', '%s_%s' % (alias, nombre)), texto, crudo)

    def p(*args):
        return correr('--raiz', repo, *args)

    # --- el camino feliz
    rc, out = p('--archivo', arch('apt-nada.txt', captura(APT_NADA)))
    caso('apt sin nada pendiente: OK (0), nombra el alias y dice lo que NO mira',
         rc == 0 and 'web-prueba-1' in out and ' -- OK' in out.splitlines()[0] and 'NO mira' in out, out)
    rc, out = p('--archivo', arch('apt-sin-seg.txt', captura(APT_SIN_SEG)))
    caso('apt con un pendiente que no es de seguridad: OK (0) y cuenta 1 pendiente, 0 de seguridad',
         rc == 0 and '1 pendiente' in out and '0 de seguridad' in out, out)
    rc, out = p('--archivo', arch('dnf-nuevo.txt', captura(dnf_con_fechas(5), fuente='dnf-updateinfo')))
    caso('dnf con uno de seguridad de hace 5 dias (umbral 14): OK (0), y lo dice', rc == 0 and '1 de seguridad' in out and '5 dia' in out, out)
    rc, out = p('--archivo', arch('dnf-bugfix.txt', captura(DNF_SOLO_BUGFIX, fuente='dnf-updateinfo')))
    caso('dnf con avisos que no son de seguridad, sin fechas: OK (0), la fecha solo hace falta para los de seguridad',
         rc == 0 and '2 pendiente' in out, out)
    rc, out = p('--archivo', arch('yum-mirrors.txt', captura(YUM_MIRRORS, fuente='yum-updateinfo')))
    caso('yum con las lineas de fastestmirror (" * base: ...") y "updateinfo list done": se ignoran, OK (0)', rc == 0 and '1 pendiente' in out, out)
    rc, out = p('--archivo', arch('check-nada.txt', captura('\nLast metadata expiration check: 0:01:00 ago.\n', fuente='dnf-check-update')))
    caso('check-update sin nada pendiente (sale 0): OK (0), cero pendientes es cero de seguridad', rc == 0, out)
    rc, out = p('--archivo', arch('zypper-nada.txt', captura('Loading repository data...\nReading installed packages...\nNo updates found.\n',
                                                               fuente='zypper-list-patches')))
    caso('zypper sin parches: OK (0)', rc == 0, out)
    rc, out = p('--archivo', arch('apt-warning.txt', captura(APT_NADA, stderr='WARNING: apt does not have a stable CLI interface. Use with caution in scripts.\n')))
    caso('el aviso de siempre de apt en stderr no es un error: OK (0)', rc == 0 and ' -- OK' in out.splitlines()[0], out)

    # --- cada HALLAZGO
    dnf_viejo = arch('dnf-viejo.txt', captura(dnf_con_fechas(20), fuente='dnf-updateinfo'))
    rc, out = p('--archivo', dnf_viejo)
    caso('dnf con uno de seguridad de hace 20 dias (umbral 14): HALLAZGO (1), nombra el aviso y los dias',
         rc == 1 and 'HALLAZGO' in out and 'FEDORA-2026-0a1b2c3d4e' in out and '20 dias' in out, out)
    rc, out = p('--archivo', dnf_viejo, '--dias-seguridad', '30')
    caso('el umbral va por argumento: con --dias-seguridad 30, uno de 20 dias es OK', rc == 0, out)
    rc, out = p('--archivo', arch('dnf-14.txt', captura(dnf_con_fechas(14), fuente='dnf-updateinfo')))
    caso('uno de seguridad de justo 14 dias (umbral 14): todavia OK, es "mas viejo que"', rc == 0, out)
    rc, out = p('--archivo', arch('dnf-15.txt', captura(dnf_con_fechas(15), fuente='dnf-updateinfo')))
    caso('uno de seguridad de 15 dias (umbral 14): HALLAZGO (1)', rc == 1, out)
    rc, out = p('--archivo', arch('dnf-bug-viejo.txt', captura(dnf_con_fechas(1, dias_otro=90), fuente='dnf-updateinfo')))
    caso('un bugfix de hace 90 dias no es HALLAZGO: el umbral es de los de seguridad', rc == 0, out)
    rc, out = p('--archivo', arch('epel.txt', captura(dnf_con_fechas(20, aviso='FEDORA-EPEL-2026-1a2b3c4d5e'), fuente='dnf-updateinfo')))
    caso('un aviso con guiones en el prefijo (FEDORA-EPEL-2026-...): se lee, HALLAZGO (1) y lo nombra',
         rc == 1 and 'FEDORA-EPEL-2026-1a2b3c4d5e' in out, out)
    rc, out = p('--archivo', arch('zypper-viejo.txt', captura(zypper_lp(60), fuente='zypper-list-patches')))
    caso('zypper con un parche de seguridad necesario de hace 60 dias: HALLAZGO (1); los aplicados y los no necesarios no cuentan',
         rc == 1 and 'SUSE-SLE-2026-1234' in out and '2 pendiente' in out and '1 de seguridad' in out, out)
    rc, out = p('--archivo', arch('zypper-nuevo.txt', captura(zypper_lp(3), fuente='zypper-list-patches')))
    caso('zypper con un parche de seguridad de hace 3 dias: OK (0)', rc == 0, out)

    # --- persistencia entre capturas: la salida para apt y dnf4, que no traen fecha
    hist = os.path.join(tmp, 'historia')
    escribir(os.path.join(hist, 'web-prueba-1_vieja.txt'), captura(APT_OPENSSL % '3.0.2-0ubuntu1.15', fecha=iso(AHORA - 3600 - 20 * DIA),
                                                                 cache=iso(AHORA - 20 * DIA - 3600)))
    escribir(os.path.join(hist, 'web-prueba-1_nueva.txt'), captura(APT_OPENSSL % '3.0.2-0ubuntu1.15'))
    rc, out = p('--carpeta', hist)
    caso('el mismo paquete y version de seguridad ya estaba pendiente en una captura de hace 20 dias: HALLAZGO (1), sin fecha de emision',
         rc == 1 and 'openssl' in out and 'captura de hace 20 dias' in out, out)
    otra = os.path.join(tmp, 'historia-otra-version')
    escribir(os.path.join(otra, 'web-prueba-1_vieja.txt'), captura(APT_OPENSSL % '3.0.2-0ubuntu1.13', fecha=iso(AHORA - 3600 - 20 * DIA),
                                                                 cache=iso(AHORA - 20 * DIA - 3600)))
    escribir(os.path.join(otra, 'web-prueba-1_nueva.txt'), captura(APT_OPENSSL % '3.0.2-0ubuntu1.15'))
    rc, out = p('--carpeta', otra)
    caso('en la captura vieja estaba otra version: no es el mismo pendiente, sigue SIN DATOS (2)', rc == 2, out)
    corta = os.path.join(tmp, 'historia-corta')
    escribir(os.path.join(corta, 'web-prueba-1_vieja.txt'), captura(APT_OPENSSL % '3.0.2-0ubuntu1.15', fecha=iso(AHORA - 3600 - 10 * DIA),
                                                                  cache=iso(AHORA - 10 * DIA - 3600)))
    escribir(os.path.join(corta, 'web-prueba-1_nueva.txt'), captura(APT_OPENSSL % '3.0.2-0ubuntu1.15'))
    rc, out = p('--carpeta', corta)
    caso('pendiente en una captura de hace 10 dias (umbral 14): todavia no alcanza, SIN DATOS (2)', rc == 2, out)
    dnf4 = os.path.join(tmp, 'historia-dnf4')
    escribir(os.path.join(dnf4, 'web-prueba-1_vieja.txt'), captura(DNF_SIN_FECHAS, fuente='dnf-updateinfo', fecha=iso(AHORA - 3600 - 16 * DIA),
                                                                 cache=iso(AHORA - 16 * DIA - 3600)))
    escribir(os.path.join(dnf4, 'web-prueba-1_nueva.txt'), captura(DNF_SIN_FECHAS, fuente='dnf-updateinfo'))
    rc, out = p('--carpeta', dnf4)
    caso('dnf4 sin fechas: el mismo aviso pendiente en una captura de hace 16 dias es HALLAZGO (1)', rc == 1 and 'RHSA-2026:1234' in out, out)

    # --- cada SIN DATOS
    rc, out = p('--archivo', arch('apt-mixto.txt', captura(APT_MIXTO)))
    caso('apt con 2 de seguridad: apt no trae fechas, no se puede comparar con el umbral: SIN DATOS (2), con las cuentas',
         rc == 2 and 'SIN DATOS' in out and '3 pendiente' in out and '2 de seguridad' in out and 'fecha' in out, out)
    rc, out = p('--archivo', arch('dnf-sin-fechas.txt', captura(DNF_SIN_FECHAS, fuente='dnf-updateinfo')))
    caso('dnf4 con uno de seguridad y sin fechas: SIN DATOS (2)', rc == 2 and 'RHSA-2026:1234' in out, out)
    rc, out = p('--archivo', arch('check-con.txt', captura(CHECK_UPDATE, fuente='dnf-check-update', codigo=100)))
    caso('check-update con pendientes (sale 100): no dice cuales son de seguridad, SIN DATOS (2); la linea partida cuenta una vez y '
         'los obsoletos no', rc == 2 and '3 pendiente' in out and 'seguridad' in out, out)
    rc, out = p('--archivo', arch('yum-check.txt', captura(CHECK_UPDATE, fuente='yum-check-update', codigo=100)))
    caso('yum check-update se lee igual que dnf', rc == 2 and '3 pendiente' in out, out)
    rc, out = p('--archivo', arch('zypper-lu.txt', captura(ZYPPER_LU, fuente='zypper-list-updates', codigo=100)))
    caso('zypper list-updates con pendientes: no dice cuales son de seguridad, SIN DATOS (2)', rc == 2 and '1 pendiente' in out, out)
    rc, out = p('--archivo', arch('zypper-resumen.txt', captura(zypper_lp(3, resumen='5 patches needed (3 security patches)'),
                                                                  fuente='zypper-list-patches')))
    caso('zypper cuyo resumen no coincide con la tabla (salida cortada): SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    viejo = arch('viejo.txt', captura(APT_NADA, fecha=iso(AHORA - 10 * DIA), cache=iso(AHORA - 10 * DIA - 3600)))
    rc, out = p('--archivo', viejo)
    caso('una captura de hace 10 dias: dato viejo, SIN DATOS (2) de ese servidor, nunca OK', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p('--archivo', viejo, '--dias-dato', '15')
    caso('el tope de antiguedad del dato va por argumento', rc == 0, out)
    rc, out = p('--archivo', arch('cuatro.txt', captura(APT_NADA, fecha=iso(AHORA - 4 * DIA), cache=iso(AHORA - 4 * DIA - 3600))))
    caso('el tope por defecto es de 3 dias: una captura de hace 4 es vieja, SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('cache-vieja.txt', captura(APT_NADA, cache=iso(AHORA - 5 * DIA))))
    caso('la cache del gestor es de hace 5 dias (tope 3): la lista no tiene lo ultimo, SIN DATOS (2)', rc == 2 and 'cache' in out, out)
    rc, out = p('--archivo', arch('cache-mala.txt', captura(APT_NADA, cache='ayer')))
    caso('una fecha de cache que no se entiende: SIN DATOS (2)', rc == 2 and 'cache' in out, out)
    rc, out = p('--archivo', arch('error-dnf.txt', captura(DNF_SOLO_BUGFIX, fuente='dnf-updateinfo',
                                                         stderr='Error: Failed to download metadata for repo \'baseos\'\n')))
    caso('el gestor avisa en stderr que no bajo los metadatos (aunque sale 0): SIN DATOS (2)', rc == 2 and 'Failed to download' in out, out)
    rc, out = p('--archivo', arch('error-apt.txt', captura(APT_NADA, stderr='W: Failed to fetch http://example.com/dists/jammy/InRelease\n')))
    caso('apt avisa en stderr que no pudo traer una lista: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p('--archivo', arch('futuro.txt', captura(APT_NADA, fecha=iso(AHORA + 5 * DIA))))
    caso('una captura con fecha en el futuro: SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('sin-fecha.txt', captura(APT_NADA, cabecera='# parches-pendientes alias=web-prueba-1 fuente=apt-list-upgradable')))
    caso('una captura sin fecha: SIN DATOS (2), no se sabe de cuando es', rc == 2 and 'fecha' in out, out)
    rc, out = p('--archivo', arch('fecha-mala.txt', captura(APT_NADA, fecha='ayer')))
    caso('una fecha que no se entiende: SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('sin-cabecera.txt', APT_NADA + '# fin codigo=0\n'))
    caso('la salida cruda del gestor, sin la cabecera: SIN DATOS (2), dice que falta la cabecera', rc == 2 and 'cabecera' in out, out)
    rc, out = p('--archivo', arch('sin-alias.txt', captura(APT_NADA, cabecera='# parches-pendientes fuente=apt-list-upgradable fecha=%s' % iso(AHORA))))
    caso('una cabecera sin alias: SIN DATOS (2)', rc == 2 and 'alias' in out, out)
    rc, out = p('--archivo', arch('fuente-rara.txt', captura(APT_NADA, fuente='pacman')))
    caso('una fuente que el script no lee: SIN DATOS (2), dice cuales lee', rc == 2 and 'apt-list-upgradable' in out, out)
    rc, out = p('--archivo', arch('cortada.txt', captura(APT_MIXTO, fin=False)))
    caso('una captura sin la marca de fin (cortada): SIN DATOS (2)', rc == 2 and 'fin' in out, out)
    rc, out = p('--archivo', arch('apt-error.txt', captura('E: Could not open lock file\n', codigo=100)))
    caso('el gestor termino con error: SIN DATOS (2), nunca cero pendientes', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p('--archivo', arch('apt-error-limpio.txt', captura(APT_NADA, codigo=1)))
    caso('el gestor salio con error aunque la salida parece limpia: SIN DATOS (2), manda el codigo', rc == 2 and 'codigo 1' in out, out)
    rc, out = p('--archivo', arch('check-error.txt', captura('Error: Failed to download metadata for repo\n', fuente='dnf-check-update', codigo=1)))
    caso('check-update que sale 1 (error): SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('apt-raro.txt', captura(APT_NADA + 'esto no es una linea de apt\n')))
    caso('una linea que no se entiende: SIN DATOS (2), no se adivina la cuenta', rc == 2 and 'no se entiende' in out, out)
    rc, out = p('--archivo', arch('vacio.txt', ''))
    caso('archivo vacio: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p('--archivo', arch('binario.bin', bytes(bytearray(range(256))) * 4, crudo=True))
    caso('archivo binario: SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', os.path.join(tmp, 'no-existe.txt'))
    caso('archivo ausente: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p()
    caso('sin --archivo ni --carpeta: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = p('--carpeta', os.path.join(tmp, 'carpeta-vacia-que-no-existe'))
    caso('una carpeta que no existe o sin capturas: SIN DATOS (2), cero servidores mirados no es OK', rc == 2, out)

    # --- AVISO: no cambia la salida, se lista
    rc, out = p('--archivo', arch('sin-cache.txt', captura(APT_NADA, cache=False)))
    caso('una cabecera sin cache=: AVISO (sale 0), no se sabe si la lista del gestor estaba al dia', rc == 0 and 'AVISO' in out and 'cache' in out, out)
    rc, out = p('--archivo', arch('sin-stderr.txt', captura(APT_NADA, stderr=None)))
    caso('una captura sin la seccion # stderr: AVISO (sale 0), no se vio si el gestor aviso errores', rc == 0 and 'AVISO' in out and 'stderr' in out, out)
    rc, out = p('--archivo', escribir(os.path.join(tmp, 'mal-nombre', 'otro-nombre.txt'), captura(APT_NADA)))
    caso('un archivo que no se llama como el alias de su cabecera: AVISO (sale 0)', rc == 0 and 'AVISO' in out and 'otro-nombre' in out, out)
    rc, out = p('--archivo', os.path.join(tmp, 'capturas', 'web-prueba-1_apt-nada.txt'), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('--json de una captura sana: estado OK', rc == 0 and d.get('estado') == 'OK', out[:300])
    rc, out = p('--archivo', os.path.join(tmp, 'capturas', 'web-prueba-1_sin-cache.txt'), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('--json con solo un AVISO: estado AVISO, sale 0', rc == 0 and d.get('estado') == 'AVISO', out[:300])

    # --- el inventario: todo servidor se nombra por su alias autorizado
    rc, out = p('--archivo', arch('otro.txt', captura(APT_NADA, alias='web-prueba-9'), alias='web-prueba-9'))
    caso('un alias que no figura en el inventario: SIN DATOS (2) de ese servidor, no se lo juzga', rc == 2 and 'inventario' in out, out)
    rc, out = p('--archivo', arch('mayus.txt', captura(APT_NADA, alias='Web-Prueba-1'), alias='Web-Prueba-1'))
    caso('el alias se compara exacto: Web-Prueba-1 no es web-prueba-1', rc == 2, out)
    rc, out = p('--archivo', arch('nada.txt', captura(APT_NADA, alias='sin-nivel'), alias='sin-nivel'))
    caso('un alias con nivel "nada": SIN DATOS (2)', rc == 2, out)
    rc, out = p('--archivo', arch('url.txt', captura(APT_NADA, alias='app-prueba'), alias='app-prueba'))
    caso('un alias que no es un servidor: SIN DATOS (2)', rc == 2 and 'servidor' in out, out)
    sana = os.path.join(tmp, 'capturas', 'web-prueba-1_apt-nada.txt')
    rc, out = correr('--raiz', os.path.join(tmp, 'sin-repo'), '--archivo', sana)
    caso('sin inventario: SIN DATOS (2), nada esta autorizado', rc == 2 and 'inventario' in out, out)
    rc, out = correr('--raiz', vacio, '--archivo', sana)
    caso('inventario con solo el molde: SIN DATOS (2)', rc == 2, out)
    inv_afuera = escribir(os.path.join(tmp, 'borrador', 'inventario.md'), '# Inventario\n\n' + CABECERA + UNO)
    rc, out = p('--inventario', inv_afuera, '--archivo', sana)
    caso('un inventario fuera de cerebro-digital/ no autoriza nada: SIN DATOS (2)', rc == 2 and 'cerebro-digital' in out, out)
    rc, out = correr('--raiz', repo3, '--archivo', sana)
    caso('sin --alias, cada servidor del inventario (nivel distinto de nada) sin captura es una linea SIN DATOS (2)',
         rc == 2 and 'web-prueba-2' in out and 'db-prueba-1' in out and 'sin captura' in out and 'sin-nivel' not in out, out)

    # --- varios servidores
    carpeta = os.path.join(tmp, 'varios')
    escribir(os.path.join(carpeta, 'web-prueba-1.txt'), captura(APT_NADA, alias='web-prueba-1'))
    escribir(os.path.join(carpeta, 'web-prueba-2.txt'), captura(dnf_con_fechas(30), alias='web-prueba-2', fuente='dnf-updateinfo'))
    escribir(os.path.join(carpeta, 'db-prueba-1.txt'), captura(APT_MIXTO, alias='db-prueba-1'))
    rc, out = correr('--raiz', repo3, '--carpeta', carpeta)
    caso('una carpeta con tres servidores: un HALLAZGO y un SIN DATOS a la vez sale 1, y cada servidor tiene su linea',
         rc == 1 and all(x in out for x in ('web-prueba-1', 'web-prueba-2', 'db-prueba-1')) and 'SIN DATOS' in out, out)
    rc, out = correr('--raiz', repo3, '--carpeta', carpeta, '--alias', 'web-prueba-1')
    caso('--alias mira uno solo (y no reclama los demas)', rc == 0 and 'web-prueba-2' not in out, out)
    rc, out = correr('--raiz', repo3, '--carpeta', carpeta, '--alias', 'web-prueba-9')
    caso('--alias sin captura en la carpeta: SIN DATOS (2)', rc == 2, out)
    dos = os.path.join(tmp, 'dos')
    escribir(os.path.join(dos, 'web-prueba-1_viejo.txt'), captura(dnf_con_fechas(30), fuente='dnf-updateinfo', fecha=iso(AHORA - 2 * DIA)))
    escribir(os.path.join(dos, 'web-prueba-1_nuevo.txt'), captura(APT_NADA, fecha=iso(AHORA - 3600)))
    rc, out = p('--carpeta', dos)
    caso('dos capturas del mismo alias: vale la mas nueva por su fecha, y lo dice', rc == 0 and 'mas nueva' in out, out)
    empate = os.path.join(tmp, 'empate')
    misma = iso(AHORA - 3600)
    escribir(os.path.join(empate, 'web-prueba-1_x.txt'), captura(dnf_con_fechas(30), fuente='dnf-updateinfo', fecha=misma))
    escribir(os.path.join(empate, 'web-prueba-1_y.txt'), captura(APT_NADA, fecha=misma))
    rc, out = p('--carpeta', empate)
    caso('dos capturas del mismo alias con la misma fecha: SIN DATOS (2), no gana ninguna', rc == 2, out)
    sin_f = os.path.join(tmp, 'una-sin-fecha')
    escribir(os.path.join(sin_f, 'web-prueba-1_vieja.txt'), captura(APT_NADA, fecha=iso(AHORA - 3600 - 2 * DIA)))
    escribir(os.path.join(sin_f, 'web-prueba-1_rota.txt'), captura(dnf_con_fechas(30), fuente='dnf-updateinfo', fecha='hoy'))
    rc, out = p('--carpeta', sin_f)
    caso('dos capturas del mismo alias y una sin fecha legible: SIN DATOS (2), no se sabe cual es la mas nueva; nunca se usa la otra',
         rc == 2 and 'mas nueva' in out, out)

    # --- robustez: lo que viene del servidor es dato
    rc, out = p('--archivo', arch('crlf.txt', captura(APT_MIXTO).replace('\n', '\r\n')))
    caso('captura con saltos de Windows: se lee igual', rc == 2 and '3 pendiente' in out, out)
    escape = chr(27) + '[2J' + chr(7)
    rc, out = p('--archivo', arch('escape.txt', captura(dnf_con_fechas(20).replace('FEDORA-2026-0a1b2c3d4e', 'FEDORA-2026-0a1b%s' % escape),
                                                       fuente='dnf-updateinfo')))
    caso('caracteres de control en un nombre que viene del servidor: no llegan a la salida', chr(27) not in out and chr(7) not in out, repr(out[:300]))

    # --- --json
    rc, out = correr('--raiz', repo3, '--carpeta', carpeta, '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    srv = dict((s.get('alias'), s) for s in d.get('servidores', []))
    caso('--json: estado, un registro por servidor con sus cuentas y su estado, los umbrales y lo que no mira',
         rc == 1 and d.get('estado') == 'HALLAZGO' and srv.get('web-prueba-2', {}).get('estado') == 'HALLAZGO'
         and srv.get('web-prueba-2', {}).get('seguridad') == 1 and srv.get('db-prueba-1', {}).get('estado') == 'SIN DATOS'
         and srv.get('web-prueba-1', {}).get('pendientes') == 0 and d.get('umbrales', {}).get('dias_seguridad') == 14
         and d.get('umbrales', {}).get('dias_dato') == 3 and d.get('no_mira') and all(ord(ch) < 128 for ch in out), out[:500])
    rc, out = p('--archivo', os.path.join(tmp, 'capturas', 'web-prueba-1_vacio.txt'), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('--json con una captura ilegible: estado SIN DATOS', rc == 2 and d.get('estado') == 'SIN DATOS', out[:300])

    # --- el script: solo lee, ASCII puro
    fuente = open(SCRIPT, 'rb').read() if os.path.isfile(SCRIPT) else b'\xff'
    caso('parches-pendientes.py es ASCII puro', all(b < 128 for b in fuente))
    texto = fuente.decode('ascii', errors='replace')
    caso('parches-pendientes.py no se conecta a nada ni corre comandos (sin socket, subprocess, urllib ni http)',
         os.path.isfile(SCRIPT) and not any(x in texto for x in ('import socket', 'subprocess', 'urllib', 'http.client', 'os.system')))
    caso('parches-pendientes.py declara POR QUE EXISTE, QUE HACE y QUE NO HACE',
         all(x in texto for x in ('POR QUE EXISTE', 'QUE HACE', 'QUE NO HACE')))
    caso('parches-pendientes.py documenta que dnf4 no trae la fecha en updateinfo list', 'dnf4' in texto and 'updateinfo info' in texto)

    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
