#!/usr/bin/env python3
"""Prueba de bin/reglas-alerta.py sobre reglas de alerta plantadas (rules.yml de Prometheus, PrometheusRule y JSON).
Se corre:  python -B bin/probar-reglas-alerta.py   -> OK o FALLA, con el detalle de cada caso.
No usa la red ni toca el sistema de alertas: el script solo lee archivos."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _prueba  # noqa: E402  -- M-085: el primer caso lanza `python -I`; el resto corre en este proceso

AQUI = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(AQUI, 'reglas-alerta.py')
ESPERADOS = []

SANAS = '''# reglas de alerta del modulo
groups:
  - name: servidores
    rules:
      - alert: ServidorCaido
        expr: up{job="node"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "El servidor {{ $labels.instance }} no contesta # no es un comentario"
          runbook_url: https://wiki.example.com/runbooks/RB-001
      - alert: DiscoPorLlenarse
        expr: |
          (node_filesystem_avail_bytes{fstype!~"tmpfs|overlay"}
            / node_filesystem_size_bytes) < 0.10
        for: 15m
        labels:
          severity: warning
        annotations:
          runbook_url: "https://wiki.example.com/runbooks/RB-002"
      - alert: MemoriaBaja
        expr: node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes < 0.05
        for: 10m
        labels: {severity: warning, equipo: operaciones}
        annotations:
          runbook: 'RB-003'
      - record: instance:cpu:rate5m
        expr: rate(node_cpu_seconds_total[5m])
  - name: certificados-y-respaldos
    rules:
      - expr: (probe_ssl_earliest_cert_expiry - time()) / 86400 < 14
        alert: CertificadoPorVencer      # el orden de las claves no importa
        for: 1h
        labels:
          severity: warning
        annotations:
          runbook_url: https://wiki.example.com/runbooks/RB-004
      - alert: RespaldoFallido
        expr: >-
          time() - respaldo_ultimo_exito_timestamp_seconds
          > 93600
        for: 30m
        labels:
          severity: critical
        annotations:
          runbook_url: https://wiki.example.com/runbooks/RB-005
'''


def caso(nombre, ok, detalle=''):
    ESPERADOS.append((nombre, bool(ok), detalle))
    print('  %s %s%s' % ('ok  ' if ok else 'FALLA', nombre, ('  -- ' + str(detalle)[:400]) if (detalle and not ok) else ''))


def escribir(ruta, texto, crudo=False):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, 'wb') as h:
        h.write(texto if crudo else texto.encode('utf-8'))
    return ruta


def sin_regla(texto, nombre):
    """Saca de SANAS la regla <nombre> entera (desde su '- alert:' o '- expr:' hasta la siguiente)."""
    lineas = texto.split('\n')
    inicio = [i for i, l in enumerate(lineas) if l.strip() in ('- alert: %s' % nombre,) or l.strip().startswith('alert: %s' % nombre)][0]
    while not lineas[inicio].lstrip().startswith('- '):
        inicio -= 1
    fin = inicio + 1
    while fin < len(lineas) and not lineas[fin].lstrip().startswith('- ') and not lineas[fin].lstrip().startswith('- name'):
        fin += 1
    return '\n'.join(lineas[:inicio] + lineas[fin:])


def correr(*args):
    rc, o, e = _prueba.lanzar(SCRIPT, args, env=None)
    return rc, o + e


def main():
    print('== reglas-alerta')
    tmp = tempfile.mkdtemp(prefix='probar-alertas-')

    def arch(nombre, texto, crudo=False):
        return escribir(os.path.join(tmp, nombre), texto, crudo)

    # --- el camino feliz
    rc, out = correr('--archivo', arch('sanas.yml', SANAS))
    caso('reglas sanas: OK (0), cuenta 5 alertas (la de registro no cuenta) y dice lo que NO mira',
         rc == 0 and ' -- OK' in out.splitlines()[0] and '5 alerta' in out and 'NO mira' in out, out)
    caso('reglas sanas: la cobertura minima nombra las cinco (servidor caido, disco, memoria, certificado, respaldo)',
         all(x in out for x in ('servidor caido', 'disco', 'memoria', 'certificado', 'respaldo')), out)
    crd = ('apiVersion: monitoring.coreos.com/v1\nkind: PrometheusRule\nmetadata:\n  name: reglas\nspec:\n'
           + '\n'.join('  ' + l if l else l for l in SANAS.split('\n') if not l.startswith('#')))
    rc, out = correr('--archivo', arch('crd.yaml', '---\n' + crd))
    caso('un PrometheusRule de Kubernetes (spec.groups): se lee igual, OK (0)', rc == 0 and '5 alerta' in out, out)
    dos_docs = '---\n' + sin_regla(sin_regla(SANAS, 'CertificadoPorVencer'), 'RespaldoFallido') + '\n---\n' + SANAS.split('  - name: certificados-y-respaldos')[0].split('groups:')[0] + 'groups:\n  - name: certificados-y-respaldos' + SANAS.split('  - name: certificados-y-respaldos')[1]
    rc, out = correr('--archivo', arch('dos-docs.yml', dos_docs))
    caso('dos documentos YAML en un archivo (---): se suman', rc == 0 and '5 alerta' in out, out)
    lista = ('apiVersion: v1\nkind: List\nitems:\n- apiVersion: monitoring.coreos.com/v1\n  kind: PrometheusRule\n'
             '  metadata:\n    name: reglas\n  spec:\n'
             + '\n'.join('    ' + l if l else l for l in SANAS.split('\n') if not l.startswith('#')))
    rc, out = correr('--archivo', arch('lista.yaml', lista))
    caso('la salida de kubectl get prometheusrules -A -o yaml (items[].spec.groups): OK (0)', rc == 0 and '5 alerta' in out, out)
    simple_lista = {'apiVersion': 'v1', 'kind': 'List', 'items': [
        {'kind': 'PrometheusRule', 'spec': {'groups': [{'name': 'g', 'rules': [
            {'alert': 'ServidorCaido', 'expr': 'up == 0', 'for': '5m', 'labels': {'severity': 'critical'},
             'annotations': {'runbook_url': 'RB-1'}}]}]}},
        {'kind': 'PrometheusRule', 'spec': {'groups': [{'name': 'h', 'rules': [
            {'alert': 'Disco', 'expr': 'node_filesystem_avail_bytes < 1', 'for': '5m', 'labels': {'severity': 'warning'},
             'annotations': {'runbook_url': 'RB-2'}}]}]}}]}
    rc, out = correr('--archivo', arch('lista.json', json.dumps(simple_lista)))
    caso('lo mismo con -o json: suma las alertas de todos los items', '2 alerta' in out and 'SIN DATOS' not in out.splitlines()[0], out)
    multi = SANAS.replace('summary: "El servidor {{ $labels.instance }} no contesta # no es un comentario"',
                          'summary: "El servidor {{ $labels.instance }}\n            no contesta"')
    multi = multi.replace('expr: |\n', 'expr: |2-\n', 1).replace('expr: >-\n', 'expr: >-2\n', 1)
    rc, out = correr('--archivo', arch('multi.yml', multi))
    caso('un texto entre comillas en dos lineas y los indicadores |2- y >-2 (en cualquier orden): se leen, OK (0)',
         multi.count('|2-') == 1 and multi.count('>-2') == 1 and rc == 0 and '5 alerta' in out, out)
    rc, out = correr('--archivo', arch('crlf.yml', SANAS.replace('\n', '\r\n')))
    caso('reglas con saltos de Windows: se leen igual', rc == 0, out)
    watchdog = SANAS + '''      - alert: Watchdog
        expr: vector(1)
        labels:
          severity: none
        annotations:
          runbook_url: https://wiki.example.com/runbooks/RB-000
'''
    rc, out = correr('--archivo', arch('watchdog.yml', watchdog))
    caso('una alerta que dispara siempre a proposito (vector(1), el Watchdog) no necesita for', rc == 0 and 'AVISO' not in out, out)
    simple = {'groups': [{'name': 'g', 'rules': [
        {'alert': 'ServidorCaido', 'expr': 'up == 0', 'for': '5m', 'labels': {'severity': 'critical'}, 'annotations': {'runbook_url': 'RB-1'}},
        {'alert': 'Disco', 'expr': 'node_filesystem_avail_bytes < 1', 'for': '5m', 'labels': {'severity': 'warning'}, 'annotations': {'runbook_url': 'RB-2'}},
        {'alert': 'Memoria', 'expr': 'node_memory_MemAvailable_bytes < 1', 'for': '5m', 'labels': {'severity': 'warning'}, 'annotations': {'runbook_url': 'RB-3'}},
        {'alert': 'Cert', 'expr': 'probe_ssl_earliest_cert_expiry - time() < 1', 'for': '1h', 'labels': {'severity': 'warning'}, 'annotations': {'runbook_url': 'RB-4'}},
        {'alert': 'BackupFallido', 'expr': 'backup_last_success_timestamp < time() - 90000', 'for': '1h', 'labels': {'severity': 'critical'}, 'annotations': {'runbook_url': 'RB-5'}}]}]}
    rc, out = correr('--archivo', arch('simple.json', json.dumps(simple)))
    caso('el JSON simple (las mismas claves que rules.yml): OK (0)', rc == 0 and '5 alerta' in out, out)
    api = {'status': 'success', 'data': {'groups': [{'name': 'g', 'file': '/etc/prometheus/r.yml', 'rules': [
        {'type': 'alerting', 'name': r['alert'], 'query': r['expr'], 'duration': 300, 'labels': r['labels'], 'annotations': r['annotations'],
         'state': 'inactive', 'health': 'ok'} for r in simple['groups'][0]['rules']] + [
        {'type': 'recording', 'name': 'x:y', 'query': 'sum(up)', 'health': 'ok'}]}]}}
    rc, out = correr('--archivo', arch('api.json', json.dumps(api)))
    caso('la respuesta de la API de Prometheus (/api/v1/rules) guardada en un archivo: OK (0)', rc == 0 and '5 alerta' in out, out)
    api['data']['groups'][0]['rules'][0]['duration'] = 0
    rc, out = correr('--archivo', arch('api-sin-for.json', json.dumps(api)))
    caso('en la API, duration 0 es una alerta sin for: AVISO (sale 0)', rc == 0 and 'AVISO' in out and 'ServidorCaido' in out, out)
    carpeta = os.path.join(tmp, 'carpeta')
    escribir(os.path.join(carpeta, 'a.yml'), sin_regla(sin_regla(SANAS, 'CertificadoPorVencer'), 'RespaldoFallido'))
    escribir(os.path.join(carpeta, 'b.yaml'), 'groups:\n  - name: certificados-y-respaldos' + SANAS.split('  - name: certificados-y-respaldos')[1])
    escribir(os.path.join(carpeta, 'notas.txt'), 'esto no es una regla')
    rc, out = correr('--carpeta', carpeta)
    caso('una carpeta con las reglas partidas en dos archivos: la cobertura se suma, OK (0); un .txt no se lee', rc == 0 and '2 archivo' in out, out)

    # --- cada HALLAZGO
    rc, out = correr('--archivo', arch('sin-memoria.yml', sin_regla(SANAS, 'MemoriaBaja')))
    caso('falta la alerta de memoria: HALLAZGO (1) y nombra lo que falta', rc == 1 and 'HALLAZGO' in out and 'memoria' in out, out)
    rc, out = correr('--archivo', arch('sin-respaldo.yml', sin_regla(SANAS, 'RespaldoFallido')))
    caso('falta la alerta de respaldo fallido: HALLAZGO (1)', rc == 1 and 'respaldo' in out, out)
    rc, out = correr('--archivo', arch('sin-caido.yml', sin_regla(SANAS, 'ServidorCaido')))
    caso('falta la alerta de servidor caido: HALLAZGO (1)', rc == 1, out)
    por_nombre = sin_regla(SANAS, 'DiscoPorLlenarse') + '''      - alert: DiscoLleno
        expr: mi_metrica_de_uso_de_volumen > 0.9
        for: 10m
        labels:
          severity: warning
        annotations:
          runbook_url: RB-9
'''
    rc, out = correr('--archivo', arch('por-nombre.yml', por_nombre))
    caso('una alerta de disco con una metrica propia cubre solo por su nombre (DiscoLleno): no cuenta como OK, "verificar"',
         rc != 0 and 'solo por nombre' in out and 'DiscoLleno' in out, out)

    def regla(nombre, expr):
        return ('      - alert: %s\n        expr: %s\n        for: 10m\n        labels:\n          severity: warning\n'
                '        annotations:\n          runbook_url: RB-9\n') % (nombre, expr)
    impostoras = SANAS
    for n in ('DiscoPorLlenarse', 'MemoriaBaja', 'CertificadoPorVencer', 'RespaldoFallido'):
        impostoras = sin_regla(impostoras, n)
    impostoras = impostoras.rstrip('\n') + '\n' + (regla('NodeDiskIOSaturation', 'rate(node_disk_io_time_weighted_seconds_total[5m]) > 10')
                   + regla('KubeMemoryOvercommit', 'sum(kube_pod_container_resource_requests{resource="memory"}) > 1')
                   + regla('TLSHandshakeErrorsHigh', 'rate(tls_handshake_errors_total[5m]) > 1')
                   + regla('BackupServerDown', 'up{job="backup-server"} == 0'))
    rc, out = correr('--archivo', arch('impostoras.yml', impostoras), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    cob = d.get('cobertura', {})
    caso('NodeDiskIOSaturation, KubeMemoryOvercommit, TLSHandshakeErrorsHigh y BackupServerDown no cubren disco, memoria, '
         'certificado ni respaldo: ninguna de esas claves queda OK',
         rc != 0 and all(cob.get(k, {}).get('estado') not in (None, 'OK') for k in ('disco', 'memoria', 'certificado', 'respaldo'))
         and cob.get('servidor_caido', {}).get('estado') == 'OK', json.dumps(d.get('ilegibles')) + json.dumps(cob))
    caso('una clave cubierta solo por el nombre lo dice: "solo por nombre: verificar"',
         'solo por nombre' in cob.get('disco', {}).get('detalle', ''), out[:800])
    nombre_etiqueta = sin_regla(SANAS, 'RespaldoFallido').rstrip('\n') + '\n' + regla('TrabajoFallido', 'kube_job_status_failed{backup_tier="nocturno"} > 0')
    rc, out = correr('--archivo', arch('nombre-etiqueta.yml', nombre_etiqueta), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('un NOMBRE de etiqueta dentro de {..} (backup_tier) no es una metrica de respaldo: respaldo sigue HALLAZGO',
         rc == 1 and d.get('cobertura', {}).get('respaldo', {}).get('estado') == 'HALLAZGO', out[:600])
    etiqueta_up = sin_regla(SANAS, 'ServidorCaido') + regla('CargaAlta', 'node_load1{job="up"} > 10')
    rc, out = correr('--archivo', arch('up-en-etiqueta.yml', etiqueta_up), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('"up" dentro de {job="up"} no es la metrica up: servidor caido sigue HALLAZGO',
         rc == 1 and d.get('cobertura', {}).get('servidor_caido', {}).get('estado') == 'HALLAZGO', out[:600])
    rc, out = correr('--archivo', arch('sin-sev.yml', SANAS.replace('          severity: warning\n        annotations:\n          runbook_url: "https',
                                                                   '          otra: cosa\n        annotations:\n          runbook_url: "https')))
    caso('una alerta sin severidad: HALLAZGO (1), nombra la alerta', rc == 1 and 'DiscoPorLlenarse' in out and 'severidad' in out, out)
    rc, out = correr('--archivo', arch('sev-vacia.yml', SANAS.replace('labels: {severity: warning, equipo: operaciones}', 'labels: {severity: "", equipo: operaciones}')))
    caso('una severidad vacia: HALLAZGO (1)', rc == 1 and 'MemoriaBaja' in out, out)
    rc, out = correr('--archivo', arch('sin-labels.yml', SANAS.replace('        labels: {severity: warning, equipo: operaciones}\n', '')))
    caso('una alerta sin labels: HALLAZGO (1)', rc == 1 and 'MemoriaBaja' in out, out)
    rc, out = correr('--archivo', arch('sin-runbook.yml', SANAS.replace("          runbook: 'RB-003'", '          summary: memoria baja')))
    caso('una alerta sin runbook en annotations: HALLAZGO (1), nombra la alerta', rc == 1 and 'MemoriaBaja' in out and 'runbook' in out, out)
    rc, out = correr('--archivo', arch('runbook-vacio.yml', SANAS.replace("          runbook: 'RB-003'", "          runbook: ''")))
    caso('un runbook vacio: HALLAZGO (1)', rc == 1 and 'MemoriaBaja' in out, out)

    # --- cada AVISO: no cambia la salida, se lista
    rc, out = correr('--archivo', arch('sin-for.yml', SANAS.replace('        for: 15m\n', '')))
    caso('una alerta sin for: AVISO, sale 0 y nombra la alerta', rc == 0 and 'AVISO' in out and 'DiscoPorLlenarse' in out and 'for' in out, out)
    rc, out = correr('--archivo', arch('for-cero.yml', SANAS.replace('        for: 15m\n', '        for: 0s\n')))
    caso('una alerta con for: 0s es una sin for: AVISO', rc == 0 and 'AVISO' in out, out)
    rc, out = correr('--archivo', os.path.join(tmp, 'sin-for.yml'), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('--json con solo un AVISO: estado AVISO, sale 0', rc == 0 and d.get('estado') == 'AVISO', out[:300])

    # --- cada SIN DATOS
    ancla = SANAS.replace('        labels:\n          severity: critical\n', '        labels: &criticas\n          severity: critical\n', 1)
    rc, out = correr('--archivo', arch('ancla.yml', ancla))
    caso('(la prueba planta de verdad el ancla)', ancla != SANAS)
    caso('YAML con anclas (&): este lector minimo no las sigue, SIN DATOS (2), nunca un OK adivinado', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--archivo', arch('tab.yml', SANAS.replace('      - alert: MemoriaBaja', '\t- alert: MemoriaBaja')))
    caso('indentacion con tabulador: SIN DATOS (2), dice la linea', rc == 2 and 'linea' in out, out)
    rc, out = correr('--archivo', arch('mal.yml', SANAS.replace('        for: 10m', '          for: 10m')))
    caso('indentacion inesperada: SIN DATOS (2)', rc == 2, out)
    rc, out = correr('--archivo', arch('solo-registro.yml', 'groups:\n  - name: g\n    rules:\n      - record: a:b\n        expr: sum(up)\n'))
    caso('un archivo con solo reglas de registro: cero alertas no es OK, SIN DATOS (2)', rc == 2, out)
    rc, out = correr('--archivo', arch('otra-cosa.yml', 'scrape_configs:\n  - job_name: node\n'))
    caso('un YAML que no trae groups (p. ej. prometheus.yml): SIN DATOS (2)', rc == 2 and 'groups' in out, out)
    rc, out = correr('--archivo', arch('vacio.yml', ''))
    caso('un archivo vacio: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--archivo', arch('binario.yml', bytes(bytearray(range(256))) * 4, crudo=True))
    caso('un archivo binario: SIN DATOS (2)', rc == 2, out)
    rc, out = correr('--archivo', arch('roto.json', '{"groups": ['))
    caso('un JSON roto: SIN DATOS (2)', rc == 2, out)
    rc, out = correr('--archivo', os.path.join(tmp, 'no-existe.yml'))
    caso('un archivo que no existe: SIN DATOS (2)', rc == 2, out)
    rc, out = correr()
    caso('sin --archivo ni --carpeta: SIN DATOS (2)', rc == 2 and 'SIN DATOS' in out, out)
    rc, out = correr('--carpeta', os.path.join(tmp, 'no-existe'))
    caso('una carpeta sin reglas: SIN DATOS (2)', rc == 2, out)
    mitad = os.path.join(tmp, 'mitad')
    escribir(os.path.join(mitad, 'a.yml'), sin_regla(SANAS, 'MemoriaBaja'))
    escribir(os.path.join(mitad, 'b.yml'), 'groups:\n  - name: x\n    rules:\n      - alert: Algo\n        expr: &a up\n')
    rc, out = correr('--carpeta', mitad)
    caso('falta memoria pero un archivo no se pudo leer (quizas la tenia): la cobertura de memoria es SIN DATOS (2), no HALLAZGO',
         rc == 2 and 'memoria' in out and 'SIN DATOS' in out, out)
    escribir(os.path.join(mitad, 'a.yml'), SANAS.replace("          runbook: 'RB-003'", '          summary: x'))
    rc, out = correr('--carpeta', mitad)
    caso('una alerta sin runbook en un archivo legible y otro archivo ilegible: HALLAZGO (1), y el archivo dice SIN DATOS',
         rc == 1 and 'SIN DATOS' in out and 'b.yml' in out, out)

    # --- --json
    rc, out = correr('--archivo', os.path.join(tmp, 'sin-memoria.yml'), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    cob = d.get('cobertura', {})
    caso('--json: estado, cantidad de alertas, la cobertura por clave, los problemas por alerta y lo que no mira',
         rc == 1 and d.get('estado') == 'HALLAZGO' and d.get('alertas') == 4 and cob.get('memoria', {}).get('estado') == 'HALLAZGO'
         and cob.get('disco', {}).get('estado') == 'OK' and 'DiscoPorLlenarse' in cob.get('disco', {}).get('alertas', [])
         and isinstance(d.get('problemas'), list) and d.get('no_mira') and all(ord(ch) < 128 for ch in out), out[:600])
    rc, out = correr('--archivo', os.path.join(tmp, 'sin-runbook.yml'), '--json')
    try:
        d = json.loads(out)
    except ValueError:
        d = {}
    caso('--json: la alerta sin runbook figura en problemas con su estado', any(
        p.get('alerta') == 'MemoriaBaja' and p.get('estado') == 'HALLAZGO' for p in d.get('problemas', [])), out[:600])

    # --- lo que viene de afuera es dato
    escape = chr(27) + '[2J' + chr(7)
    rc, out = correr('--archivo', arch('escape.yml', SANAS.replace('alert: MemoriaBaja', 'alert: "Memoria%sBaja"' % escape).replace(
        "          runbook: 'RB-003'", '          summary: x')))
    caso('caracteres de control en el nombre de una alerta: no llegan a la salida', rc == 1 and chr(27) not in out and chr(7) not in out, repr(out[:300]))

    # --- el script: solo lee
    fuente = open(SCRIPT, 'rb').read() if os.path.isfile(SCRIPT) else b'\xff'
    caso('reglas-alerta.py es ASCII puro', all(b < 128 for b in fuente))
    texto = fuente.decode('ascii', errors='replace')
    caso('reglas-alerta.py no se conecta ni corre comandos (sin socket, subprocess, urllib ni http)',
         os.path.isfile(SCRIPT) and not any(x in texto for x in ('import socket', 'subprocess', 'urllib', 'http.client', 'os.system')))
    caso('reglas-alerta.py no usa PyYAML (biblioteca estandar)', os.path.isfile(SCRIPT) and 'import yaml' not in texto)
    caso('reglas-alerta.py declara POR QUE EXISTE, QUE HACE y QUE NO HACE', all(x in texto for x in ('POR QUE EXISTE', 'QUE HACE', 'QUE NO HACE')))

    shutil.rmtree(tmp, ignore_errors=True)
    fallas = [n for n, ok, _ in ESPERADOS if not ok]
    print()
    print('%s -- %d casos, %d fallas' % ('FALLA' if fallas else 'OK', len(ESPERADOS), len(fallas)))
    return 1 if fallas else 0


if __name__ == '__main__':
    sys.exit(main())
