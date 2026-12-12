---
titulo: "Plantillas y fuente de verdad: el BNG descrito en archivos"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 10 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Plantillas y fuente de verdad: el BNG descrito en archivos

*La configuración de un BNG cambia pocas veces al año, y justamente por eso nadie se acuerda de cómo se hizo la última vez. Este capítulo describe los pools, los perfiles, el CGNAT y la redundancia de los BNG de Fibra Ejemplo en archivos de datos, genera con plantillas el texto de cada marca y guarda todo en un repositorio donde cada cambio tiene autor, motivo y revisión.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html.

Noelia, la ingeniera de red dueña de la configuración de los BNG de Fibra Ejemplo, tiene que agregar un pool. Las Acacias entra en su segunda etapa: la urbanizadora suma manzanas nuevas junto al barrio, y planificación decidió darles su propio pool, separado del `100.64.12.0/22` de la primera. El cambio en sí es pequeño, unas pocas líneas. Lo difícil es todo lo demás: hay que escribirlo igual en `BNG-NORTE-1` y en `BNG-NORTE-2`, que están en espejo; hay que elegir un bloque que no pise a ningún otro; y la última vez que alguien tocó los pools fue hace once meses, a mano, por consola, y nadie anotó por qué el pool quedó con ese nombre.

Este capítulo empieza la parte 4 del curso: lo que cambia poco también se automatiza. La idea central es dejar de **escribir** configuración y empezar a **generarla**. Los datos (qué pools, qué perfiles, qué servidores) viven en archivos; unas plantillas, una por marca de BNG, los convierten en el texto que entiende cada equipo; y todo queda en un repositorio. Los capítulos siguientes llevan ese texto al equipo ([capítulo 11](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html)) y lo despliegan sin cortar a nadie ([capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html)).

> **Imagínalo así.** Piensa en la función de combinar correspondencia de un procesador de textos. Tienes una carta modelo con huecos («Estimada {nombre}, su plan {plan} cambia el {fecha}…») y una planilla con quinientas filas, una por cliente. Con un clic salen quinientas cartas, todas correctas y todas iguales en lo que deben ser iguales. Si te equivocaste en un nombre, no corriges la carta: corriges la fila y vuelves a combinar. Y si mañana el banco cambia el membrete, cambias el modelo una vez y las quinientas cartas salen con el membrete nuevo.

En la configuración del BNG, la planilla son los **datos**, la carta modelo es la **plantilla** (*template*) y cada carta es la configuración de un equipo.

## Qué entra en la configuración del BNG

El **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) es el equipo de la central que abre la sesión de cada casa, le pide permiso al servidor **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), le da una dirección y le aplica la política de su plan. Todo lo que hace por cada cliente lo decide RADIUS en el momento; pero para poder hacerlo, el equipo necesita tener armado de antemano un escenario. Ese escenario es su configuración, y tiene seis piezas. Cada una está explicada a fondo en el [curso BNG](https://aaramirez.github.io/bng/temario.html); aquí interesa qué datos tiene cada una y cada cuánto cambian.

En la tabla aparecen tres siglas que vuelven en todo el capítulo: la **S-VLAN** (*Service VLAN*, VLAN de servicio), la etiqueta que la **OLT** (*Optical Line Terminal*, terminal de línea óptica) pone a todo el tráfico de un barrio; el **CGNAT** (*Carrier-Grade NAT*, traducción de direcciones de nivel de operador), que comparte direcciones públicas entre muchos clientes; y el **CoA** (*Change of Authorization*, cambio de autorización), el mensaje que cambia una sesión abierta.

| Pieza | Datos que la describen | En `BNG-NORTE-1` | Cambia… |
|---|---|---|---|
| Interfaces | puerto, descripción, S-VLAN | `lag-1`, con las S-VLAN 2001 (barrio antiguo) y 2010 (todo Las Acacias) | al sumar un barrio |
| Pools | nombre, tipo, bloque | `ACACIAS-CGN` (`100.64.12.0/22`) y las IP fijas, `FIJAS-NORTE` (`198.51.100.0/25`) | al crecer un barrio |
| Perfiles de velocidad | nombre, bajada y subida en kbps, si es de portal | `PLAN-200`, `PLAN-500`, `PLAN-1000` y `SUSPENDIDO` | al lanzar un plan |
| CGNAT | bloque público, puertos por cliente | `203.0.113.0/26`, 2048 puertos por cliente | una o dos veces al año |
| Servidores RADIUS | direcciones, puertos, intervalo de avisos, quién puede mandar CoA | `radius-1` y `radius-2`, avisos cada 900 s | casi nunca |
| Redundancia | el gemelo, el rol, la prioridad | principal, con prioridad 200; su gemelo es `BNG-NORTE-2` | casi nunca |

La tabla tiene una consecuencia práctica que conviene subrayar: **los nombres de los perfiles son un contrato**. A los BNG de la marca X, la de la central Norte, el servidor RADIUS no les manda «500 Mbps» sino el nombre `PLAN-500` (el [capítulo 04](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html) muestra el atributo), y el BNG busca un perfil con ese nombre. Si un día la configuración de `BNG-NORTE-2` tiene `PLAN500` sin el guion, nadie lo nota hasta que Elena pasa al gemelo durante una falla y su sesión queda sin perfil. Por eso la lista de perfiles es uno de los datos que más se cuida, y el [capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html) la prueba antes de cada despliegue.

*Diagrama: **Del dato a la configuración de cada BNG.** Tres columnas de izquierda a derecha. En la primera, las fuentes: los archivos de datos del repositorio (lo común a todos los BNG y lo de cada equipo, que se mezcla encima) y, punteado, el inventario del OSS, del que se pueden importar las interfaces y sus VLAN. En el medio, el generador: valida los datos, elige la plantilla según la marca del equipo (`marca_x.j2` o `marca_y.j2`) y produce el texto. A la derecha, tres configuraciones generadas: `BNG-NORTE-1` y `BNG-NORTE-2`, de la marca X, casi idénticas porque están en espejo, y `BNG-SUR-1`, de la marca Y, con otra sintaxis. Debajo, el aviso: la configuración es un resultado, nadie la edita a mano.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-diagrama-1))

## La fuente de verdad: datos en archivos, configuración como resultado

Una **fuente de verdad** (*source of truth*) es el único lugar donde un dato es oficial. Si el pool de Las Acacias figura en tres lugares (la consola del BNG, una planilla de Noelia y un documento de diseño de hace dos años), en algún momento los tres van a decir cosas distintas, y nadie va a saber cuál vale. La regla de este capítulo es que cada dato de la configuración tiene **un solo lugar**, y que todo lo demás, empezando por la configuración que corre en el equipo, se deriva de ahí.

Para los BNG de Fibra Ejemplo, ese lugar es una carpeta de archivos **YAML** (*YAML Ain't Markup Language*, un formato de texto para datos que se lee casi como una lista escrita a mano): en el proyecto del curso, `config_bng/datos/`. Los datos se ordenan en dos **capas**, para no repetir nada. La primera, `comun.yaml`, tiene lo que comparten todos los BNG del operador:

```
# config_bng/datos/comun.yaml (un fragmento)
perfil:
  - nombre: PLAN-200
    bajada-kbps: 200000
    subida-kbps: 100000
  - nombre: PLAN-500
    bajada-kbps: 500000
    subida-kbps: 250000
  - nombre: SUSPENDIDO          # 1 Mbps y solo el portal de pago
    bajada-kbps: 1000
    subida-kbps: 1000
    portal: true
radius:
  interim: 900
  exigir-message-authenticator: true
  servidor:
    - {nombre: radius-1, direccion: 127.0.0.1, auth: 1812, acct: 1813, prioridad: 1}
    - {nombre: radius-2, direccion: 127.0.0.1, auth: 1822, acct: 1823, prioridad: 2}
  coa:
    cliente-permitido: [127.0.0.1]   # el servicio de órdenes, y nadie más
```

La segunda, un archivo por equipo, tiene lo propio de cada BNG:

```
# config_bng/datos/BNG-NORTE-1.yaml (un fragmento)
nombre: BNG-NORTE-1
marca: X
redundancia: {par: BNG-NORTE-2, rol: principal, prioridad: 200}
interfaz:
  - nombre: lag-1
    descripcion: hacia AGR-NORTE-1 (clientes)
    s-vlan: [2001, 2010]
pool:
  - {nombre: ACACIAS-CGN, tipo: cgnat, prefijo: 100.64.12.0/22, descripcion: Las Acacias}
  - {nombre: FIJAS-NORTE, tipo: fijas, prefijo: 198.51.100.0/25, descripcion: IP fijas}
cgnat:
  pool-publico: 203.0.113.0/26
```

El generador junta las dos capas: primero lo común y encima lo del equipo; un bloque se mezcla campo por campo, y una lista del equipo reemplaza entera a la común. `BNG-NORTE-2.yaml` es casi igual al de arriba: cambian el rol (respaldo), la prioridad (100, para que quede en espera) y el bloque público del CGNAT. Los pools son los mismos, porque un par en espejo tiene que poder atender los mismos barrios con las mismas direcciones. En el proyecto, todo apunta a `127.0.0.1` para que corra en tu computadora; en producción, esas direcciones serían las de la red de gestión.

### ¿Y el inventario?

En un operador más grande, parte de esos datos ya existe en otro sistema: el **OSS** (*Operations Support System*, sistema de soporte de operaciones) guarda el inventario de la red, con los barrios, sus VLAN y qué OLT cuelga de qué BNG. Llevar el inventario es tarea del [curso OSS](https://aaramirez.github.io/oss/temario.html). Lo que aquí importa es la regla del [capítulo 02](https://aaramirez.github.io/automatizacion-del-bng/02-el-recorrido-de-una-orden.html): cada dato tiene un solo dueño. Si las interfaces y sus VLAN ya viven en el OSS, el generador las **lee** de ahí (por su API o con una exportación diaria) en lugar de copiarlas a mano al YAML. Lo que el OSS no sabe, como los perfiles de velocidad o los parámetros de RADIUS, se queda en los archivos. Muchos operadores empiezan con todo en YAML y van moviendo datos al inventario a medida que el inventario se vuelve confiable.

## Plantillas con Jinja2: variables, bucles y una plantilla por marca

Con los datos en orden, falta la carta modelo. Para escribir plantillas de texto en Python, la biblioteca más usada es **Jinja2**, de código abierto, la misma que usan muchos sitios web para armar sus páginas y muchas herramientas de redes para armar configuraciones. Una plantilla de Jinja2 es el texto final con tres tipos de marcas:

- `{{ algo }}` es una **variable** (*variable*): se reemplaza por el dato. `{{ bng.nombre }}` se convierte en `BNG-NORTE-1`.
- `{% for … %}` y `{% if … %}` son **instrucciones** (*statements*): repiten un bloque por cada elemento de una lista o lo incluyen solo si se cumple una condición.
- `{{ dato | filtro }}` aplica un **filtro** (*filter*), una función que transforma el dato antes de escribirlo: unir una lista con comas (`join`), dar un valor por defecto (`default`), ordenar (`sort`) o uno propio, como el de la marca Y que se ve más abajo.

Este es un pedazo de `config_bng/plantillas/marca_x.j2`, la plantilla de `BNG-NORTE-1` y `BNG-NORTE-2`. Las marcas X, Y y Z son marcas ficticias de este curso, con una sintaxis inventada pero parecida a la de los equipos reales:

```
{%- for p in bng.pool %}
address-pool {{ p.nombre }}
  type {{ p.tipo }}
  prefix {{ p.prefijo }}
{%- if p.get("descripcion") %}
  description "{{ p.descripcion }}"
{%- endif %}
!
{%- endfor %}
{%- for p in bng.perfil %}
subscriber-profile {{ p.nombre }}
  rate-limit downstream {{ p["bajada-kbps"] }} upstream {{ p["subida-kbps"] }}
{%- if p.get("portal") %}
  http-redirect from-radius
  allow-only portal-pago dns
{%- endif %}
!
{%- endfor %}
```

Y esto es lo que produce para `BNG-NORTE-1` (un fragmento):

```
address-pool ACACIAS-CGN
  type cgnat
  prefix 100.64.12.0/22
  description "Las Acacias"
!
subscriber-profile PLAN-500
  rate-limit downstream 500000 upstream 250000
!
subscriber-profile SUSPENDIDO
  rate-limit downstream 1000 upstream 1000
  http-redirect from-radius
  allow-only portal-pago dns
!
```

Dos detalles de lectura. El guion de `{%-` le pide a Jinja2 que se coma el salto de línea de antes, para que las instrucciones no dejen renglones vacíos en el texto final. Y `p["bajada-kbps"]` se escribe entre corchetes porque el nombre tiene un guion, que Jinja2 confundiría con una resta.

### Una plantilla por marca

`BNG-SUR-1`, de la marca Y, atiende Los Pinos desde la central Sur. Su sintaxis es completamente distinta: una línea por objeto, con pares `clave=valor`, y las velocidades en megabits. Su plantilla, `marca_y.j2`, produce esto con los mismos perfiles:

```
qos-policy PLAN-200 down=200m up=100m
qos-policy PLAN-500 down=500m up=250m
qos-policy PLAN-1000 down=1000m up=500m
qos-policy SUSPENDIDO down=1m up=1m
acl SOLO-PORTAL permit=dns,portal-pago deny=any
```

En la marca Y, la sesión recibe sus velocidades desde RADIUS, como se vio en el capítulo 04; la plantilla del proyecto igual describe cada plan en su configuración, con los mismos datos, para que el equipo y RADIUS no digan cosas distintas. Lo importante es lo que **no** cambia entre marcas: los datos. `comun.yaml` dice una sola vez que `PLAN-500` es 500 000 kbps de bajada y 250 000 de subida, que es como lo pide el modelo de datos del curso, y cada plantilla lo traduce. La marca X lo escribe tal cual; la marca Y lo quiere en megas, y para eso la plantilla usa un filtro propio, `megas`, que divide entre mil y, si la cuenta no da exacta, deja los kilobits con una `k`. Es la misma idea de la capa de traducción de RADIUS del [capítulo 04](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html), aplicada a la configuración: el negocio habla de planes, y solo las plantillas conocen las marcas. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html) usa el mismo patrón para los perfiles de las OLT.

Un detalle de oficio evita dolores de cabeza: hacer que una variable que falta sea un **error** y no un hueco vacío. Jinja2 lo permite con `StrictUndefined`, y el proyecto lo usa: si alguien escribe `{{ p.prefjo }}`, mal escrito, la plantilla falla al generar en lugar de producir un pool sin bloque que el BNG rechace a las tres de la mañana.

### Práctica (en la terminal): Genera la configuración de dos marcas con Jinja2

Vas a combinar unos datos en YAML con una plantilla de la marca X y otra de la marca Y, con un programa de Python que trae todo adentro. No necesitas el proyecto del curso, solo Python 3.11 o más nuevo y dos bibliotecas públicas.

```
# Windows
python -m pip install jinja2 pyyaml
python plantilla_bng.py

# macOS y Linux
python3 -m pip install jinja2 pyyaml
python3 plantilla_bng.py
```

Antes de correr el segundo comando, guarda este programa como `plantilla_bng.py`:

```
import yaml
from jinja2 import Environment, StrictUndefined

DATOS = """
nombre: BNG-NORTE-1
pool:
  - {nombre: ACACIAS-CGN, tipo: cgnat, prefijo: 100.64.12.0/22}
perfil:
  - {nombre: PLAN-200, bajada-kbps: 200000, subida-kbps: 100000}
  - {nombre: PLAN-500, bajada-kbps: 500000, subida-kbps: 250000}
"""

MARCA_X = """\
# {{ bng.nombre }} - marca X - generado, no editar a mano
{% for p in bng.pool %}
address-pool {{ p.nombre }}
  type {{ p.tipo }}
  prefix {{ p.prefijo }}
{% endfor %}
{% for p in bng.perfil %}
subscriber-profile {{ p.nombre }}
  rate-limit downstream {{ p["bajada-kbps"] }} upstream {{ p["subida-kbps"] }}
{% endfor %}"""

MARCA_Y = """\
## {{ bng.nombre }} (marca Y) -- generado, no editar a mano
{% for p in bng.pool %}
ip-pool {{ p.nombre }} kind={{ p.tipo }} net={{ p.prefijo }}
{% endfor %}
{% for p in bng.perfil %}
qos-policy {{ p.nombre }} down={{ p["bajada-kbps"] | megas }} up={{ p["subida-kbps"] | megas }}
{% endfor %}"""

def megas(kbps):
    return f"{kbps // 1000}m" if kbps % 1000 == 0 else f"{kbps}k"

entorno = Environment(trim_blocks=True, lstrip_blocks=True, undefined=StrictUndefined)
entorno.filters["megas"] = megas
datos = yaml.safe_load(DATOS)
for plantilla in (MARCA_X, MARCA_Y):
    print(entorno.from_string(plantilla).render(bng=datos))
```

1. Corre el programa y compara las dos salidas: los mismos datos, dos sintaxis.
2. Agrega a `pool` una línea `- {nombre: ACACIAS-2-CGN, tipo: cgnat, prefijo: 100.64.16.0/22}` y vuelve a correrlo.
3. Cambia `bajada-kbps` de `PLAN-500` a 600500 y mira la línea de la marca Y.
4. Escribe mal una variable de la plantilla X (por ejemplo, `p.prefjo`) y corre otra vez.

**Qué observar:** el pool nuevo aparece en las dos marcas sin que hayas escrito una sola línea de configuración. Con 600 500 kbps, la marca X escribe el número tal cual y la marca Y, que no puede expresarlo en megas exactos, escribe `600500k`: la conversión vive en la plantilla, no en los datos. Con la variable mal escrita, el programa se detiene con un error `UndefinedError` en lugar de generar un pool sin bloque: eso es `StrictUndefined` trabajando a tu favor.

## Ansible: una herramienta que junta datos, plantillas y equipos

Lo que hace el programa de la práctica (leer datos, aplicar una plantilla, producir un archivo) es tan común que existen herramientas enteras para eso. La más conocida en redes es **Ansible**, de código abierto, que se describe como una herramienta de automatización «sin agente»: no hay que instalarle nada al equipo, porque Ansible se conecta a él desde afuera por **SSH** (*Secure Shell*, intérprete de comandos seguro) o por **NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red), que es el tema del capítulo siguiente. Aquí aparece como ejemplo público del mercado; hay otras con ideas parecidas, como SaltStack o Nornir, esta última una biblioteca de Python.

Ansible organiza el mismo trabajo con otros nombres:

- El **inventario** (*inventory*): la lista de equipos y sus grupos (`bng_norte`, `bng_sur`, `marca_x`).
- Las **variables por grupo y por equipo** (`group_vars/` y `host_vars/`): las mismas capas de datos de la sección anterior, en YAML.
- El **libro de jugadas** (*playbook*): una lista de tareas que se corre contra un grupo de equipos. Una de ellas usa el módulo `template`, que aplica una plantilla de Jinja2 y deja el resultado en un archivo.
- Los **módulos de red**, como `netconf_config`, que llevan ese resultado al equipo.

Un libro de jugadas mínimo para generar las configuraciones de los BNG de la marca X se ve así:

```
- name: Generar la configuración de los BNG de la marca X
  hosts: marca_x
  gather_facts: false
  tasks:
    - name: Aplicar la plantilla con los datos de cada equipo
      ansible.builtin.template:
        src: plantillas/marca_x.j2
        dest: "generado/{{ inventory_hostname }}.cfg"
      delegate_to: localhost
```

La ventaja de Ansible es que ya trae resuelto lo aburrido: el inventario, las conexiones a muchos equipos a la vez, los reintentos y un formato que muchos ingenieros de red ya conocen. El costo es que la lógica compleja (validar que dos pools no se pisen, comparar contra lo que corre en el equipo, decidir el orden de un despliegue) termina escrita en YAML, que no fue hecho para programar. En el proyecto del curso, el paquete `config_bng` hace lo mismo en Python puro, para que se vea cada paso por dentro; en un operador real, las dos opciones son razonables y muchas veces conviven.

## El repositorio: cada cambio con autor, motivo y revisión

Los datos y las plantillas viven en un **repositorio** (*repository*) de **Git**, el sistema de control de versiones que usa casi todo el software del mundo. Git guarda cada cambio como un **commit** (una confirmación con fecha, autor y mensaje) y permite ver exactamente qué cambió entre dos versiones. Para la configuración de los BNG, eso resuelve de un golpe las tres preguntas que nadie podía contestar el día del pool de hace once meses: **quién** cambió, **qué** cambió y **por qué**.

El camino de un cambio en Fibra Ejemplo es siempre el mismo:

1. Noelia crea una **rama** (*branch*), una copia de trabajo aparte, y cambia los datos: agrega el pool `ACACIAS-2-CGN` en `BNG-NORTE-1.yaml` y en `BNG-NORTE-2.yaml`.
2. Abre una **solicitud de cambio** (*pull request* o *merge request*): un pedido para que su rama se sume a la principal, con un texto que explica el motivo («segunda etapa de Las Acacias: manzanas nuevas con pool propio»).
3. La integración continua genera las configuraciones de **todos** los BNG con los datos nuevos y publica en la solicitud el **diff** (diferencia línea por línea) del texto generado, no solo el de los datos.
4. Otra persona revisa. Un archivo de dueños (`CODEOWNERS` en GitHub y GitLab) puede exigir que cualquier cambio en `config_bng/` lo apruebe alguien del equipo de red, y que un cambio en `radius` lo apruebe también Ramiro, el dueño del servidor RADIUS.
5. Con la aprobación, el cambio se suma a la rama principal. Ese momento **no** cambia ningún BNG todavía: el despliegue es un paso aparte, el del [capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html).

*Diagrama: **Un cambio de configuración, del archivo a la aprobación.** Cuatro participantes: Noelia, el repositorio, la integración continua y quien revisa; el tiempo corre hacia abajo. ① Noelia sube su rama con el pool nuevo en dos archivos de datos. ② Abre la solicitud de cambio con el motivo. ③ El repositorio avisa a la integración continua, que ④ genera las configuraciones de todos los BNG con los datos nuevos y ⑤ publica en la solicitud el diff del texto generado: 5 líneas nuevas en `BNG-NORTE-1`, las mismas 5 en `BNG-NORTE-2` y ninguna en `BNG-SUR-1`. ⑥ Quien revisa lee el diff generado y aprueba. ⑦ El cambio entra a la rama principal. Abajo, la nota: hasta aquí ningún BNG cambió.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-diagrama-2))

El paso 3 es el que más vale. Revisar solo el diff de los datos («se agregó un pool») es fácil de aprobar y difícil de entender; revisar el diff de la configuración generada («estas cinco líneas van a entrar en estos dos equipos, y en ningún otro») muestra el efecto real. Si un cambio de datos que parecía inocente produce cien líneas distintas en `BNG-SUR-1`, es que algo está mal, y se ve antes de tocar nada.

Pruébalo con el pool de la segunda etapa.

> **Laboratorio interactivo: Renderiza y mira el diff**
>
> Agrega en los datos el pool de la segunda etapa de Las Acacias: elige el bloque y el nombre, y aprieta «Agregar el pool nuevo». Mira la configuración resultante de `BNG-NORTE-1` y `BNG-NORTE-2` con las líneas que entran en verde y las que salen en rojo. Prueba también cambiar el intervalo de avisos de RADIUS y fíjate cuántas líneas cambian en cada equipo y por qué. Algunos bloques que puedes elegir tienen trampa.
>
> Es la plantilla de la marca X del proyecto del curso, con los datos de `config_bng/datos/`. En verde, lo que entra; tachado en rojo, lo que sale; el resto no se toca. `BNG-NORTE-1` anuncia al core el bloque `100.64.0.0/16`; `CENTRO-CGN` usa `100.64.20.0/24` y las IP fijas, `198.51.100.0/25`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-lab-1

### Práctica (en la terminal): Renderiza y compara con el proyecto del curso

Vas a usar el paquete `config_bng` del proyecto `politicas-bng-ejemplo` para generar la configuración de los BNG a partir de sus datos, cambiar un dato y ver la diferencia contra lo que tiene el BNG simulado. Necesitas el proyecto instalado como dice su `README.md`, con el entorno virtual activado, y el BNG simulado corriendo en otra terminal para el último comando.

```
# Terminal 1: el BNG simulado (queda corriendo)
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
# Terminal 2: generar, validar y comparar
python -m config_bng render --bng BNG-NORTE-1
python -m config_bng render --bng BNG-SUR-1
python -m config_bng validar
python -m config_bng diff --bng BNG-NORTE-1
```

1. Compara las configuraciones generadas de `BNG-NORTE-1` (marca X) y `BNG-SUR-1` (marca Y): busca el perfil `PLAN-500` en las dos.
2. Abre `config_bng/datos/BNG-NORTE-1.yaml` y agrega a la lista `pool` el de la segunda etapa: `- {nombre: ACACIAS-2-CGN, tipo: cgnat, prefijo: 100.64.16.0/22, descripcion: Las Acacias 2}`.
3. Vuelve a correr `validar` y, después, `diff`, que compara lo que generan los datos con la configuración que tiene el BNG simulado.
4. Abre `config_bng/plantillas/marca_y.j2` y busca dónde se usa el filtro `megas`.

**Qué observar:** el mismo perfil sale como `rate-limit downstream 500000 upstream 250000` en la marca X y como `down=500m up=250m` en la Y. Después del cambio, `validar` sigue diciendo «válido» y `diff` muestra solo las cinco líneas del pool nuevo, con el signo `+` delante: es exactamente lo que se aplicaría al equipo. Si en lugar de `100.64.16.0/22` escribes `100.64.14.0/23`, `validar` lo rechaza porque se pisa con `ACACIAS-CGN`. Antes de seguir, deja el archivo como estaba.

## Lo que no va en la plantilla: secretos y datos de cada cliente

Dos clases de datos no entran nunca en la plantilla ni en los archivos del repositorio, por razones distintas.

**Los secretos.** La configuración de un BNG lleva el secreto compartido con RADIUS, uno distinto por equipo (`secreto-norte-1`, `secreto-norte-2`, en el código de ejemplo), y quizá claves de acceso o certificados. Un repositorio se copia en la computadora de cada persona que trabaja en él, queda en el historial para siempre y suele terminar en más lugares de los que uno cree. Por eso el valor vive en una **bóveda de secretos** (*secrets vault*), un servicio que guarda claves cifradas y registra quién las lee; HashiCorp Vault y los servicios equivalentes de las nubes públicas son ejemplos del mercado. La plantilla no escribe el secreto sino una **referencia** a él: en la marca X, `key <boveda:radius/BNG-NORTE-1>`. El valor se busca en la bóveda en el último momento, al aplicar la configuración al equipo, y nunca aparece en el texto que se revisa. El proyecto agrega una defensa más: `validar` rechaza cualquier dato cuyo nombre parezca de un secreto (`secret`, `clave`, `password`). Cómo se rotan esos secretos es tema del [capítulo 14](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html).

**Los datos de cada cliente.** La configuración del BNG no tiene ni a Elena ni a Carmen. No tiene sus planes, ni sus direcciones fijas, ni su estado de cuenta: el pool `FIJAS-NORTE` dice de qué bloque salen las IP fijas, pero cuál es de quién lo manda RADIUS en cada sesión. Todo eso vive en la base de suscriptores y llega a la sesión por RADIUS y por CoA, como en toda la parte 3 del curso. Si alguna vez se ve la tentación de poner un cliente en la plantilla («a esta casa dale 1 Gbps fijo»), es la señal de que el dato va en el otro sistema. La frontera es la del [capítulo 01](https://aaramirez.github.io/automatizacion-del-bng/01-lo-que-cambia-y-lo-que-no.html): lo que cambia por cliente se decide en RADIUS; la plantilla describe el escenario donde ocurren todas las sesiones.

*Diagrama: **Dónde vive cada dato.** Cuatro columnas: la plantilla (cómo escribe cada marca), los datos del repositorio (qué pools, perfiles y servidores hay), la bóveda de secretos (los secretos compartidos con RADIUS) y la base de suscriptores (el plan, el estado y la IP fija de cada cliente). Cada fila es un dato de ejemplo con una marca en la columna que le corresponde: la sintaxis `rate-limit downstream` y la referencia `<boveda:radius/BNG-NORTE-1>` en la plantilla; «`PLAN-500` = 500 000/250 000 kbps» y el pool `100.64.12.0/22` en los datos; `secreto-norte-1` en la bóveda; «Elena tiene `PLAN-500`» en la base de suscriptores. Abajo, cada columna dice quién la cambia y cada cuánto.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-diagrama-3))

Ahora mira el otro lado del contrato: un solo dato, dos marcas.

> **Laboratorio interactivo: Una plantilla, dos marcas**
>
> Cambia la bajada y la subida del perfil `PLAN-500` en los datos y mira, lado a lado, la configuración que generan la plantilla de la marca X para `BNG-NORTE-1` y la de la marca Y para `BNG-SUR-1`. Las líneas que cambian se marcan. Fíjate en las unidades que pide cada marca, en lo que pasa con un valor que no da megas exactos y en lo que hace el modelo con uno que no acepta.
>
> Las plantillas son las del proyecto del curso: la marca X escribe los kbps tal cual; la marca Y usa el filtro `megas`, que divide entre mil y, si no da exacto, deja los kbps con una `k`. Antes de las dos, `validar` revisa los datos contra el modelo YANG, que acepta de 64 a 10 000 000 kbps. Las marcas son ficticias.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html#10-lab-2

> **Un caso real.** Un operador FTTH de la región tenía cuatro BNG y una costumbre: cuando había que cambiar algo, el ingeniero de turno copiaba la configuración del equipo que «estaba mejor» y la adaptaba a mano para los demás. Con los años, los cuatro equipos terminaron con diferencias que nadie podía explicar: un perfil con la subida distinta, un servidor RADIUS que solo uno conocía, un pool encadenado en dos y no en los otros. El día que uno falló y sus clientes pasaron al gemelo, parte de ellos quedó sin perfil. El operador pasó a describir los BNG en datos y plantillas, empezando por algo modesto: generar la configuración y compararla con la que corría, sin aplicar nada. La primera comparación encontró más de cuarenta diferencias; corregirlas llevó un mes, y desde entonces ninguna configuración se escribe a mano.

> **En la práctica.** Cuando alguien de otra área pregunta «¿qué velocidad tiene el plan de 500 en el BNG?», la respuesta ya no está en la consola de un equipo sino en un archivo que se puede leer en el navegador del repositorio, con la historia completa de cada cambio. Eso sirve para cosas muy concretas: finanzas puede confirmar que el perfil coincide con lo que se vende, atención puede ver desde cuándo un plan tiene cierta subida y auditoría puede revisar quién aprobó cada cambio. Para Noelia, el pool de la segunda etapa dejó de ser una tarde de consola: fue una solicitud con dos archivos cambiados, un diff generado de cinco líneas por equipo y una revisión de diez minutos.

La idea con la que cierra este capítulo es el giro de toda la parte 4: **la configuración no se escribe, se genera; se cambian los datos y la plantilla produce el texto de cada equipo.**

### Pruébate

- **¿Qué es la fuente de verdad de la configuración de un BNG y qué lugar ocupa la configuración que corre en el equipo?**
  Respuesta: Es el único lugar donde cada dato es oficial: aquí, los archivos de datos del repositorio (o el inventario, para lo que ya vive ahí). La configuración del equipo es un resultado que se deriva de esos datos, no un lugar donde se cambian cosas.
- **¿Por qué los nombres de los perfiles de velocidad son un contrato entre la configuración y RADIUS?**
  Respuesta: Porque a los BNG de la marca X RADIUS les manda el nombre, por ejemplo `PLAN-500`, y el BNG busca un perfil con ese nombre exacto. Si en algún BNG falta o está mal escrito, las sesiones que lleguen ahí quedan sin perfil.
- **En una plantilla de Jinja2, ¿qué diferencia hay entre `{{ … }}` y `{% … %}`?**
  Respuesta: `{{ … }}` escribe el valor de una variable (o de una expresión con filtros); `{% … %}` es una instrucción, como un bucle o una condición, que controla qué partes del texto se generan.
- **¿Por qué conviene que la conversión de kbps a megas esté en la plantilla de la marca Y y no en los datos?**
  Respuesta: Porque los datos son los mismos para todas las marcas y cada plantilla conoce las unidades de su equipo. Así un mismo dato sirve para la marca X, que pide kbps, y para la Y, que pide megas.
- **Al revisar un cambio, ¿por qué se mira el diff de la configuración generada y no solo el de los datos?**
  Respuesta: Porque muestra el efecto real: qué líneas van a entrar en qué equipos. Un cambio de datos que parece pequeño puede producir diferencias inesperadas en otro BNG, y eso solo se ve en el texto generado.
- **¿Qué escribe la plantilla donde va el secreto RADIUS de un BNG, y cuándo se busca el valor?**
  Respuesta: Una referencia a la bóveda, como `<boveda:radius/BNG-NORTE-1>`. El valor se busca en la bóveda en el momento de aplicar la configuración al equipo, y no aparece en el texto que se revisa.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué reglas de sangría y de comillas tiene YAML, y por qué el valor `no` puede convertirse en un falso sin que lo pidas?
   Pista: busca «YAML Norway problem».
2. ¿Qué es la inyección de plantillas del lado del servidor y por qué no se le debe dar a un usuario la posibilidad de escribir una plantilla de Jinja2?
   Pista: busca «server-side template injection Jinja2».
3. ¿Qué diferencia hay entre un enfoque «declarativo» y uno «imperativo» en la automatización de redes?
   Pista: busca «infraestructura como código declarativa imperativa».
4. ¿Qué es NetBox y cómo se usa como fuente de verdad de una red?
   Pista: busca «NetBox source of truth».
5. ¿Cómo calcula Git las diferencias entre dos versiones de un archivo, y qué es el algoritmo de Myers?
   Pista: busca «git diff Myers algorithm».

### Para saber más

- [Documentación de plantillas de Jinja2 (inglés)](https://jinja.palletsprojects.com/en/stable/templates/) · referencia
- [El módulo template de Ansible (inglés)](https://docs.ansible.com/ansible/latest/collections/ansible/builtin/template_module.html) · referencia
- [Automatización de red, capítulo 30 de Cómo funciona un telco](https://aaramirez.github.io/telco/30-automatizacion-de-red.html) · lectura
- [Plantillas de planes, capítulo del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/09-plantillas-de-planes.html) · lectura
- [Asignación de direcciones: pools, IP fija e IPv6, capítulo del curso BNG](https://aaramirez.github.io/bng/07-asignacion-de-ip.html) · lectura
