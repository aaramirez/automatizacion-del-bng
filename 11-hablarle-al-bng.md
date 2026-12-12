---
titulo: "Hablarle al BNG: consola, NETCONF y YANG, y gNMI"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 11 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# Hablarle al BNG: consola, NETCONF y YANG, y gNMI

*La configuración ya se genera desde datos y plantillas; falta llevarla al equipo. Este capítulo recorre las tres puertas de un BNG: la consola manejada por un programa, que funciona hasta que cambia la versión; NETCONF con su modelo YANG, que valida antes de tocar y deshace solo lo que nadie confirma; y gNMI, que escribe por el mismo canal por el que mide.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html.

Son las 2:10 de un martes y Noelia tiene abierta la ventana de mantenimiento. El cambio de esta noche está aprobado desde el viernes: la segunda etapa de Las Acacias, con su pool nuevo, generada y revisada como en el [capítulo 10](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html). Empieza por `BNG-NORTE-2`, el gemelo en espera. Además del pool, el cambio ajusta la lista de acceso de la red de gestión, la que dice desde qué direcciones se puede entrar al equipo. Si esa lista queda mal, la conexión de Noelia con el BNG se corta en el mismo instante en que el cambio se aplica, y para arreglarlo habría que ir a la central Norte con un cable de consola.

No va a hacer falta. Noelia no pega comandos: manda una transacción que el equipo valida antes de aplicar y que, si ella no la confirma en dos minutos, se deshace sola. Este capítulo explica las formas de hablarle a un BNG, de la más frágil a la más segura, y por qué la red de seguridad de esa noche existe.

> **Imagínalo así.** Piensa en un cerrajero que cambia la cerradura de la puerta de un edificio de noche, con los vecinos adentro. El cerrajero prudente no tira la cerradura vieja: la deja colgada al lado, con un mecanismo de reloj. Instala la nueva y sale a probar su llave. Si en diez minutos no vuelve a apretar el botón de «la nueva funciona», el reloj vuelve a poner la cerradura vieja, y los vecinos pueden salir aunque el cerrajero se haya quedado afuera con una llave que no abre. Lo peor que puede pasar es perder diez minutos, nunca dejar el edificio cerrado.

## La consola por programa: funciona, pero se rompe con cada versión

La forma más antigua de configurar un **BNG** (*Broadband Network Gateway*, puerta de enlace de banda ancha) desde un programa es la misma que usa una persona: abrir la **consola** (*command-line interface*, la interfaz de comandos del equipo) por **SSH** (*Secure Shell*, intérprete de comandos seguro), escribir comandos y leer lo que el equipo contesta. Hay bibliotecas públicas de Python que lo hacen cómodo, como **Netmiko**, que sabe cómo es el indicador de comandos de cientos de modelos y cuándo esperar a que el equipo termine de responder.

Funciona, y en muchos operadores es la única puerta para ciertos cambios. Pero tiene tres problemas que crecen con la cantidad de equipos:

- **El texto está hecho para personas.** El equipo contesta con tablas alineadas con espacios y mensajes en prosa. El programa los lee con expresiones regulares, y cada versión nueva de software que mueve una columna o cambia una palabra rompe el programa en silencio. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/03-consola-y-screen-scraping.html) dedica un capítulo entero a ese oficio, que allí se llama *screen scraping*.
- **Cada línea se aplica al llegar.** Si el cambio tiene diez líneas y la séptima falla, las seis primeras ya están en el equipo. No hay «todo o nada»: el programa tiene que saber deshacer a mano lo que alcanzó a entrar.
- **No hay red de seguridad.** Si la quinta línea corta el acceso de gestión, las cinco siguientes nunca llegan, y nada vuelve atrás solo.

Algunos fabricantes agregan sobre la consola un modo de **configuración por lotes** (*batch*) o un `commit` propio, que alivia el segundo problema. Pero sigue siendo texto, propio de cada marca, sin un modelo que diga qué es válido antes de mandarlo.

## NETCONF: candidato, validar, confirmar y el commit que se deshace solo

**NETCONF** (*Network Configuration Protocol*, protocolo de configuración de red), definido en la **[RFC 6241](https://www.rfc-editor.org/rfc/rfc6241)**, cambia la consola por mensajes con estructura. El capítulo [«NETCONF, YANG y APIs» del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) lo explica completo con una OLT; aquí va el resumen, en tres ideas, y después lo que más importa para un BNG.

1. **Mensajes XML sobre SSH.** El programa abre SSH, pide el subsistema `netconf` (el puerto asignado es el 830, por la [RFC 6242](https://www.rfc-editor.org/rfc/rfc6242)) y desde ahí todo son **RPC** (*Remote Procedure Call*, llamada a procedimiento remoto) en **XML** (*Extensible Markup Language*, lenguaje de marcado extensible): el programa manda un `<rpc>` con una operación y el equipo contesta con un `<rpc-reply>` que trae `<ok/>`, los datos pedidos o un `<rpc-error>` que dice exactamente qué dato falló.
2. **Almacenes separados.** El equipo tiene `running`, la configuración que usa ahora, y, si lo anuncia, `candidate`, un **borrador** donde se escribe sin que nada cambie. Las operaciones son pocas: `get-config` para leer, `edit-config` para escribir en un almacén, `validate` para revisar el borrador, `commit` para pasarlo a `running` de una vez, `discard-changes` para tirarlo y `lock` para que nadie más escriba mientras tanto.
3. **Transacción.** Todo lo que está en el borrador entra junto en el `commit`, o no entra nada. Si el pool nuevo está bien pero la lista de acceso tiene un error, el `commit` falla y el pool tampoco llega a `running`.

### El commit confirmado

Lo que la consola no tiene, y lo que salvó la noche de Noelia, es el **commit confirmado** (*confirmed commit*), definido en la sección 8.4 de la [RFC 6241](https://www.rfc-editor.org/rfc/rfc6241). Funciona como el reloj del cerrajero:

1. El programa manda `<commit>` con dos parámetros: `<confirmed/>` y `<confirm-timeout>` con los segundos de plazo. Si no dice plazo, la norma fija 600 segundos, diez minutos.
2. El equipo aplica el borrador a `running` **de verdad**: el cambio está activo y se puede probar. Pero guarda la configuración anterior y arranca el reloj.
3. El programa verifica lo que le importa: que sigue pudiendo conectarse, que las sesiones no cayeron, que **RADIUS** (*Remote Authentication Dial-In User Service*, servicio de autenticación remota de usuarios), el servidor que autoriza cada sesión, contesta.
4. Si todo está bien, manda un segundo `<commit>`, esta vez normal, **antes de que venza el plazo**. Ese es el botón de «la nueva funciona»: el cambio queda firme.
5. Si el plazo vence sin confirmación, o si la sesión NETCONF se cierra por cualquier motivo antes de confirmar, el equipo **vuelve solo** a la configuración anterior.

Hay dos detalles finos. El primero es el parámetro `<persist>`: con él, la confirmación pendiente sobrevive al cierre de la sesión y se puede confirmar desde otra conexión, presentando el mismo identificador. Sin él, cortar la conexión deshace el cambio al instante. El segundo es `<cancel-commit>`, que deshace el cambio pendiente sin esperar al reloj, para cuando la verificación del paso 3 sale mal y no hace falta esperar.

*Diagrama: **Un cambio con commit confirmado en `BNG-NORTE-2`.** Dos participantes: el programa de despliegue, que usa la biblioteca ncclient, y `BNG-NORTE-2`; el tiempo corre hacia abajo. En el saludo (①), el BNG anuncia sus capacidades: `candidate`, `validate` y `confirmed-commit:1.1`. En el trabajo (② a ④), el programa bloquea el borrador, escribe el pool nuevo y la lista de acceso con `edit-config` y pide `validate`; cada paso vuelve con `<ok/>`. En la prueba (⑤ y ⑥), manda el commit confirmado con 120 segundos de plazo, el BNG aplica el cambio y arranca su reloj, y el programa verifica sesiones y RADIUS. En el cierre (⑦ y ⑧), confirma con un `commit` normal y libera el bloqueo. A la derecha, en naranja, el otro camino: si la conexión se corta entre ⑤ y ⑦, el BNG vuelve solo a la configuración anterior.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-diagrama-1))

Fíjate en lo que cambia para el diseño del programa de despliegue. La verificación del paso ⑥ ya no es opcional: es lo que decide si se confirma. Y el plazo tiene que ser lo bastante largo para verificar con calma, pero no tanto que, si algo sale mal, el equipo pase diez minutos con una configuración rota. Fibra Ejemplo usa 120 segundos para los BNG.

> **Laboratorio interactivo: Transacción con red de seguridad**
>
> Elige el cambio (subir el perfil `PLAN-500` o tocar la lista de acceso de gestión) y el plazo de confirmación, y recorre la transacción paso a paso: conectar, editar el borrador, commit confirmado. Después corta la conexión antes de confirmar y mira cómo el BNG vuelve solo a la configuración anterior. Prueba también con `persist` y con un commit normal, sin red de seguridad, y compara.
>
> El BNG es `BNG-NORTE-2`, simulado en la página. El reloj del BNG corre solo, diez veces más rápido que el real; también puedes adelantarlo.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-lab-1

### Práctica (en la terminal): Encuentra el commit confirmado en el modelo de NETCONF

El propio protocolo NETCONF tiene un modelo YANG publicado, `ietf-netconf`, donde están sus operaciones y sus parámetros. Vas a descargarlo del repositorio público de modelos y buscar el commit confirmado. Solo se lee un archivo público.

```
# Windows (PowerShell)
curl.exe -s -o ietf-netconf.yang https://raw.githubusercontent.com/YangModels/yang/main/standard/ietf/RFC/ietf-netconf@2011-06-01.yang
Select-String -Path ietf-netconf.yang -Pattern "feature confirmed-commit" -Context 0,8
Select-String -Path ietf-netconf.yang -Pattern "leaf confirm-timeout" -Context 0,12
Select-String -Path ietf-netconf.yang -Pattern "rpc cancel-commit" -Context 0,6

# macOS y Linux
curl -s -o ietf-netconf.yang https://raw.githubusercontent.com/YangModels/yang/main/standard/ietf/RFC/ietf-netconf@2011-06-01.yang
grep -A8 "feature confirmed-commit" ietf-netconf.yang
grep -A12 "leaf confirm-timeout" ietf-netconf.yang
grep -A6 "rpc cancel-commit" ietf-netconf.yang
```

1. En la primera salida, mira de qué otra capacidad depende `confirmed-commit` (la línea `if-feature`).
2. En la segunda, anota el tipo, las unidades, el rango y el valor por defecto de `confirm-timeout`.
3. En la tercera, lee para qué sirve `cancel-commit` y qué parámetro opcional lleva.

**Qué observar:** el commit confirmado depende de `candidate`: sin borrador no hay nada que aplicar a prueba. `confirm-timeout` es un `uint32` en segundos, con rango desde 1 y un valor por defecto de 600, los diez minutos de la norma. Es un buen primer contacto con YANG: el modelo dice, en un formato que una máquina puede leer, exactamente qué acepta el protocolo y con qué límites, que es lo que la próxima sección aplica a la configuración del BNG. Al terminar, puedes borrar el archivo descargado.

## YANG: el modelo que dice qué se puede configurar

Si NETCONF es la ventanilla, **YANG** (*Yet Another Next Generation*, «otra nueva generación más»), definido en la **[RFC 7950](https://www.rfc-editor.org/rfc/rfc7950)**, es el formulario. Es un lenguaje para describir el árbol de configuración de un equipo: qué contenedores hay, qué listas, qué hojas, de qué tipo es cada una y qué reglas cumplen. El [curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) explica sus piezas (`container`, `list`, `leaf`, `typedef`) con el modelo de una OLT; aquí se ve lo que aporta en un BNG.

Este es un pedazo del modelo YANG del proyecto del curso, `config_bng/yang/ejemplo-bng.yang`. Es un modelo propio y simplificado, ni de OpenConfig ni de un fabricante, pero escrito con las mismas reglas de la [RFC 7950](https://www.rfc-editor.org/rfc/rfc7950):

```
module ejemplo-bng {
  yang-version 1.1;
  namespace "urn:ejemplo:automatizacion-del-bng:bng";
  prefix ebng;

  typedef nombre-corto {
    type string {
      length "1..32";
      pattern "[A-Z0-9][A-Z0-9-]*";
    }
  }
  typedef kbps {
    type uint32 { range "64..10000000"; }
    units "kbit/s";
  }
  container bng {
    list perfil {
      key nombre;
      leaf nombre      { type nombre-corto; }
      leaf bajada-kbps { type kbps; mandatory true; }
      leaf subida-kbps { type kbps; mandatory true; }
      leaf portal      { type boolean; default false; }
    }
  }
}
```

Cada línea es una regla que el equipo hace cumplir: el nombre tiene entre 1 y 32 caracteres, solo mayúsculas, números y guiones (`length` y `pattern`, en un tipo propio, `typedef`, que el modelo reutiliza para pools y perfiles); la bajada y la subida están entre 64 kbps y 10 Gbps (`range`) y son obligatorias (`mandatory`); `portal` es verdadero o falso, y si falta vale falso (`default`). Los modelos de los fabricantes suelen agregar reglas que miran varias hojas a la vez con `must`, una condición escrita en **XPath** (*XML Path Language*, el lenguaje para señalar partes de un documento XML): por ejemplo, `must ". <= ../bajada-kbps"` en la subida. Un perfil de 50 Gbps, un nombre en minúsculas o un perfil sin subida no llegan nunca a `running`: el equipo contesta con un `<rpc-error>` que dice qué hoja falló y por qué.

### Validar antes de tocar el equipo

La parte más útil para el software es que el modelo es un **archivo público**. El fabricante lo publica (en su sitio o en el repositorio público `YangModels/yang`) y el programa de despliegue puede validar los datos **en su propia máquina**, sin conectarse a ningún BNG. Herramientas públicas como `pyang` (que lee modelos y dibuja su árbol) o `yangson` y `libyang` (que validan datos contra un modelo) hacen ese trabajo. En el proyecto del curso, `python -m config_bng arbol` dibuja el árbol del modelo y `python -m config_bng validar` revisa los datos contra él, y el BNG simulado aplica las mismas reglas en cada `edit-config`. En la tubería del [capítulo 12](https://aaramirez.github.io/automatizacion-del-bng/12-desplegar-sin-cortar.html), esa validación corre en cada solicitud de cambio, mucho antes de la ventana de mantenimiento.

*Diagrama: **El árbol del modelo y dónde se detiene un dato malo.** A la izquierda, la rama de perfiles del módulo `ejemplo-bng`, como la dibujan `pyang -f tree` o `python -m config_bng arbol`: el contenedor `bng`, la lista `perfil` con su llave `nombre` y las hojas `bajada-kbps`, `subida-kbps` y `portal`, cada una con su tipo. A la derecha, el camino de un perfil con la bajada en 50 000 000 kbps: la validación local con el mismo modelo lo detiene en la integración continua (primera barrera); si alguien lo mandara igual, el BNG lo rechaza en el `edit-config` con un `rpc-error` `invalid-value` y la ruta de la hoja (segunda barrera); `running` nunca lo ve. Abajo, en gris, la consola: el mismo valor puede pasar como texto y fallar recién al aplicarse, o recortarse sin aviso.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-diagrama-2))

Prueba las reglas del modelo con un perfil escrito por ti.

> **Laboratorio interactivo: Valida contra el modelo**
>
> Escribe un perfil de velocidad: nombre, bajada, subida y si es de portal. Mira cómo lo valida el modelo YANG del curso, en tu máquina y sin tocar el equipo: qué regla se cumple, cuál falla y qué error devolvería el BNG. Usa los ejemplos rápidos para provocar un valor fuera de rango, un nombre que no cumple el patrón, un dato que falta, texto donde va un número y, con la regla `must` que traen los modelos de fabricante, una subida mayor que la bajada.
>
> El modelo es el del proyecto del curso, `config_bng/yang/ejemplo-bng.yang` (la regla `must` es un agregado opcional del laboratorio). La validación corre en tu navegador, como la haría `python -m config_bng validar`, `yangson` o `libyang` en la integración continua: no se abre ninguna conexión al BNG.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-lab-2

## Modelos del fabricante y OpenConfig

Si todos los BNG hablaran el mismo YANG, el programa de despliegue no necesitaría una plantilla por marca. Ese es el sueño de **OpenConfig**, un grupo de operadores de red, en su mayoría grandes empresas de Internet y de nube, que publica modelos YANG comunes, **neutrales respecto del fabricante** (*vendor-neutral*), en un repositorio público. Y para buena parte del equipo, el sueño se cumplió: OpenConfig tiene modelos maduros y muy implementados para las interfaces, el enrutamiento hacia el core, la información del sistema y hasta los servidores **AAA** (*Authentication, Authorization and Accounting*, autenticación, autorización y contabilidad) del propio equipo, que es donde se configura RADIUS para entrar a la consola.

Pero lo propio de un BNG, lo que lo hace un BNG, casi nunca está ahí: los pools de suscriptores, los perfiles de servicio que nombra RADIUS, las colas por cliente, el CGNAT, la redundancia de sesiones. Cada fabricante lo modela a su manera, en sus propios módulos, y cambia esos módulos entre versiones. El Broadband Forum trabaja en modelos para el BNG desagregado (su arquitectura TR-459), pero en los equipos que se compran hoy, la regla práctica es esta:

| Parte de la configuración | Modelo habitual |
|---|---|
| Interfaces, VLAN, direcciones del equipo | OpenConfig o IETF |
| Enrutamiento hacia el core | OpenConfig |
| Usuarios y RADIUS para entrar al equipo | OpenConfig (con extensiones) |
| Pools, perfiles de servicio, colas por cliente | **del fabricante** |
| CGNAT y sus registros | **del fabricante** |
| Redundancia de sesiones entre gemelos | **del fabricante** |

La consecuencia para el software es la misma que en RADIUS y en las plantillas: **una capa de traducción**. Los datos del repositorio describen pools y perfiles una sola vez; un módulo por marca los convierte en el XML del modelo de ese fabricante (o, si el equipo solo tiene consola, en texto). El resto del sistema no sabe de marcas. Y cada versión nueva de software del BNG se prueba contra el modelo nuevo antes de llegar a producción, porque un módulo del fabricante que cambió de nombre una hoja rompe la traducción igual que una columna movida rompía la consola, con una diferencia: aquí el error es explícito.

## gNMI: leer y escribir por el mismo canal que la telemetría

La tercera puerta es **gNMI** (*gRPC Network Management Interface*, interfaz de gestión de red sobre gRPC), una especificación pública de OpenConfig. Usa **gRPC** (*gRPC Remote Procedure Calls*, un sistema de llamadas remotas creado por Google), que viaja sobre **HTTP/2** (*Hypertext Transfer Protocol 2*, la segunda versión del protocolo de la web) cifrado con **TLS** (*Transport Layer Security*, seguridad de la capa de transporte), y los mismos modelos YANG, escritos en **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript, el formato de llaves y comillas de casi todas las APIs web) en lugar de XML. La **IANA** (*Internet Assigned Numbers Authority*, autoridad de números asignados de Internet) le registró el puerto 9339. Tiene solo cuatro operaciones:

- **Capabilities**: qué modelos y qué codificaciones soporta el equipo.
- **Get**: leer una rama del árbol, por ejemplo `/interfaces/interface[name=eth1]/state`.
- **Set**: escribir. Un solo pedido puede llevar borrados (`delete`), reemplazos (`replace`) y actualizaciones (`update`), y la especificación exige que se apliquen como una **transacción**: todos o ninguno.
- **Subscribe**: pedir que el equipo mande datos solos, cada cierto tiempo (*sample*) o cada vez que cambian (*on change*). Es la **telemetría por suscripción** (*streaming telemetry*) con que los sistemas de monitoreo modernos leen contadores, y es tema del [curso NMS](https://aaramirez.github.io/nms/temario.html).

La ventaja de gNMI es esa última: **un solo canal** para configurar y para observar. El programa que aplica un cambio puede quedarse suscrito a los contadores de sesiones del BNG y ver, en segundos, si cayeron después del `Set`. La desventaja, para un BNG, es doble. Primero, gNMI no tiene almacén candidato: cada `Set` va directo a la configuración activa. Una extensión publicada en 2023 agrega un **commit confirmado** para gNMI, con la misma idea que el de NETCONF, pero todavía no está en todos los equipos. Segundo, el soporte de gNMI para lo propio del BNG (pools, perfiles) depende de que el fabricante haya publicado esos modelos, y muchas veces solo los publica para NETCONF.

*Diagrama: **Tres puertas hacia el mismo BNG.** Tres columnas: la consola por SSH, NETCONF con YANG y gNMI. Cada fila responde una pregunta: qué viaja (texto, XML con modelo, JSON con modelo sobre gRPC), si el equipo valida contra un modelo antes de aplicar, si hay transacción, si hay borrador, si hay vuelta atrás automática, si sirve para la telemetría y qué tan común es para lo propio del BNG. Las celdas verdes son ventajas y las naranjas, trabajo extra o riesgo. La consola está en casi todos los equipos pero no tiene nada de lo demás; NETCONF es la única con borrador y commit confirmado; gNMI es la mejor para observar y todavía la menos común para configurar pools y perfiles.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/11-hablarle-al-bng.html#11-diagrama-3))

En Fibra Ejemplo, la decisión fue simple: NETCONF con commit confirmado para configurar los BNG de la marca X, que lo soportan completo; consola con un programa cuidadoso para los de la marca Y, que solo tienen NETCONF para las interfaces; y gNMI solo para leer, en la verificación posterior al cambio.

## Python con ncclient y pygnmi

Las dos bibliotecas públicas de Python más usadas para estas puertas son **ncclient**, para NETCONF, y **pygnmi**, para gNMI. Este es el corazón del programa de despliegue de Noelia, con ncclient, contra un BNG de la marca X (el contenido de `CAMBIO` es el XML que produce la traducción a partir de los datos del repositorio):

```
from ncclient import manager

with manager.connect(host="10.10.2.12", port=830, username="despliegue",
                     password=secreto("netconf/BNG-NORTE-2"),
                     hostkey_verify=True) as bng:
    assert ":confirmed-commit:1.1" in " ".join(bng.server_capabilities)
    with bng.locked("candidate"):
        bng.discard_changes()
        bng.edit_config(target="candidate", config=CAMBIO)
        bng.validate(source="candidate")
        bng.commit(confirmed=True, timeout="120")
        if verificar(bng):          # sesiones, RADIUS, acceso de gestión
            bng.commit()            # confirma: el cambio queda firme
        else:
            bng.cancel_commit()     # vuelve atrás sin esperar el reloj
```

Tres decisiones de ese código merecen nombre. El bloqueo (`locked`) evita que otro programa, o una persona por consola, escriba en el borrador al mismo tiempo. El `discard_changes` al empezar tira cualquier borrador que haya dejado un intento anterior a medias. Y la verificación decide entre confirmar y cancelar; si el programa muere entre una cosa y la otra, la sesión se cierra y el BNG vuelve atrás solo.

Con pygnmi, leer y escribir se ve así (un esbozo: la ruta exacta depende de los modelos del equipo):

```
from pygnmi.client import gNMIclient

with gNMIclient(target=("10.10.2.12", 9339), username="lectura",
                password=secreto("gnmi/BNG-NORTE-2")) as bng:
    print(bng.capabilities())
    print(bng.get(path=["openconfig-interfaces:interfaces/interface[name=eth1]/state/counters"]))
    bng.set(update=[("openconfig-interfaces:interfaces/interface[name=eth1]/config",
                     {"description": "hacia AGR-NORTE-1"})])
```

### Práctica (en la terminal): Aplica un cambio con commit confirmado al BNG simulado y córtalo antes de confirmar

Vas a conectarte por NETCONF al BNG simulado del proyecto `politicas-bng-ejemplo`, cambiar la bajada de `PLAN-500` en el borrador, aplicarla con un commit confirmado de 30 segundos y salir sin confirmar. Necesitas el proyecto instalado como dice su `README.md`, con su entorno virtual activado. El último comando hace lo mismo con la herramienta del proyecto, para toda la configuración.

```
# Terminal 1: el BNG simulado (queda corriendo)
python -m bng_simulado --nombre BNG-NORTE-1 --marca X --secreto secreto-norte-1 --coa 3799 --netconf 8302
# Terminal 2: el programa de prueba, que guardas abajo, y la misma prueba con el proyecto
python confirmado.py
python -m config_bng aplicar --bng BNG-NORTE-1 --confirmar-en 30 --cortar
```

Antes de correrlo, guarda este programa como `confirmado.py` en la carpeta del proyecto. El usuario y la clave son los del BNG simulado, que están en `secretos.yaml`; si cambian, el `README.md` del proyecto manda.

```
import re
import time
from ncclient import manager

NS = "urn:ejemplo:automatizacion-del-bng:bng"
CAMBIO = (f'<config><bng xmlns="{NS}"><perfil><nombre>PLAN-500</nombre>'
          '<bajada-kbps>600000</bajada-kbps></perfil></bng></config>')
DATOS = dict(host="127.0.0.1", port=8302, username="noelia", password="noelia-netconf",
             hostkey_verify=False, look_for_keys=False, allow_agent=False)

def bajada(bng):
    xml = bng.get_config("running").data_xml
    return re.search(r"<nombre>PLAN-500</nombre><bajada-kbps>(\d+)", xml).group(1)

with manager.connect(**DATOS) as bng:
    print("Capacidades:", [c for c in bng.server_capabilities if "confirmed-commit" in c])
    print("ANTES, bajada de PLAN-500:", bajada(bng))
    bng.edit_config(target="candidate", config=CAMBIO)
    bng.commit(confirmed=True, timeout="30")
    print("CON EL COMMIT CONFIRMADO:", bajada(bng))
print("Sesión cerrada sin confirmar. Espero 5 segundos...")
time.sleep(5)
with manager.connect(**DATOS) as bng:
    print("DESPUÉS:", bajada(bng))
```

1. Corre el programa y compara las tres lecturas de la bajada de `PLAN-500` en `running`.
2. Agrega `bng.commit()` justo después de la segunda lectura, dentro del primer bloque, y vuelve a correrlo.
3. Cambia `600000` por `50000000` y mira qué contesta el BNG simulado en el `edit_config`.
4. Corre el comando del proyecto y lee lo que va diciendo paso a paso.

**Qué observar:** con el commit confirmado, `running` ya muestra 600 000 kbps: el cambio está activo de verdad. Al cerrarse la sesión sin confirmar, el BNG simulado vuelve a la configuración anterior, y la tercera lectura muestra otra vez 500 000. Con el `commit()` agregado, el cambio queda firme (vuelve a correr la versión original para dejarlo en 500 000, o reinicia el BNG simulado). Con 50 000 000, ncclient levanta un `RPCError` con el mensaje del BNG: «fuera de rango (el modelo dice 64..10000000)», y nada se aplicó. El comando del proyecto bloquea el borrador, edita, valida y hace el commit confirmado, y después corta la conexión de golpe, como un cable que se cae: el BNG simulado vuelve solo a la configuración anterior. Hay más ejemplos en `soluciones/cap11/`.

> **Un caso real.** Un operador FTTH de la región actualizaba de noche la lista de acceso de gestión de sus BNG con un programa que pegaba comandos por consola. Una madrugada, una línea de la lista nueva tenía una máscara equivocada: el primer BNG aplicó la línea y dejó de aceptar conexiones desde el servidor de automatización. El programa, que no esperaba perder la conexión, siguió con el segundo BNG y repitió el error. Los clientes no se enteraron, porque el plano de datos siguió funcionando, pero el operador pasó seis horas sin poder gestionar dos BNG hasta que un técnico llegó a cada central con un cable de consola. Desde entonces, todo cambio que toca el acceso de gestión se aplica con commit confirmado y un plazo de dos minutos, y el programa se detiene ante el primer equipo que no responde.

> **En la práctica.** Para quien opera, la diferencia entre puertas se nota en una pregunta muy concreta: «¿qué pasa si se corta a la mitad?». Con la consola, la respuesta es «depende de en qué línea se cortó», y hay que revisar el equipo a mano. Con NETCONF y commit confirmado, la respuesta es «o entró entero y alguien lo confirmó, o en dos minutos está como antes». Por eso, antes de elegir un BNG, el equipo de automatización pide al fabricante la lista de capacidades NETCONF que anuncia cada versión de software, y verifica en el laboratorio que el commit confirmado funcione de verdad, también cuando se corta la conexión.

Esa noche, Noelia confirmó el cambio en `BNG-NORTE-2` a los cuarenta segundos: la conexión siguió viva, la lista de acceso quedó bien y el pool nuevo apareció en la configuración. La idea con la que cierra este capítulo es la que hace posible todo lo que sigue: **con un protocolo transaccional, un cambio entra entero o no entra, y lo que no se confirma se deshace solo.**

### Pruébate

- **¿Por qué la consola manejada por un programa se rompe con cada versión de software del equipo?**
  Respuesta: Porque el programa lee texto pensado para personas con expresiones regulares; si la versión nueva mueve una columna o cambia la redacción de un mensaje, el programa deja de entender la respuesta, muchas veces sin dar error.
- **¿Qué diferencia hay entre los almacenes `running` y `candidate` de NETCONF?**
  Respuesta: `running` es la configuración que el equipo usa ahora; `candidate` es un borrador donde se escribe sin cambiar nada, y que pasa a `running` entero con un `commit`.
- **En un commit confirmado, ¿qué tres cosas hacen que el equipo vuelva solo a la configuración anterior?**
  Respuesta: Que venza el plazo sin una confirmación, que la sesión NETCONF se cierre antes de confirmar (si no se usó `persist`) o que el programa mande `cancel-commit`.
- **¿Qué plazo usa el commit confirmado si el programa no lo indica?**
  Respuesta: 600 segundos, diez minutos, según la [RFC 6241](https://www.rfc-editor.org/rfc/rfc6241).
- **¿Por qué un modelo YANG permite validar un cambio sin conectarse al BNG?**
  Respuesta: Porque el modelo es un archivo público con los tipos, rangos, patrones y condiciones de cada dato; una herramienta puede revisar los datos contra él en la computadora de quien despliega o en la integración continua.
- **¿Por qué los pools y los perfiles de un BNG casi nunca se configuran con modelos OpenConfig?**
  Respuesta: Porque OpenConfig cubre bien lo común a todos los equipos (interfaces, enrutamiento, sistema), pero lo propio del BNG, como pools de suscriptores, perfiles de servicio, CGNAT o redundancia de sesiones, cada fabricante lo modela en sus propios módulos.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué es XPath y cómo se escribe una condición `must` que compare dos hojas de un modelo YANG?
   Pista: busca «YANG must statement XPath examples».
2. ¿Qué es la arquitectura NMDA y qué almacenes nuevos, como `operational`, agrega la [RFC 8342](https://www.rfc-editor.org/rfc/rfc8342)?
   Pista: busca «NMDA [RFC 8342](https://www.rfc-editor.org/rfc/rfc8342) datastores».
3. ¿Qué es RESTCONF y en qué se diferencia de NETCONF para usar los mismos modelos YANG?
   Pista: busca «RESTCONF [RFC 8040](https://www.rfc-editor.org/rfc/rfc8040) vs NETCONF».
4. ¿Qué es Protocol Buffers y por qué gRPC lo usa para codificar sus mensajes?
   Pista: busca «Protocol Buffers gRPC serialización».
5. ¿Cómo funciona la verificación de la clave del equipo en SSH (`known_hosts`) y por qué no conviene desactivarla en producción?
   Pista: busca «SSH host key verification known_hosts».

### Para saber más

- [RFC 6241: Network Configuration Protocol (NETCONF), sección 8.4, commit confirmado (inglés)](https://www.rfc-editor.org/rfc/rfc6241#section-8.4) · norma
- [RFC 7950: The YANG 1.1 Data Modeling Language (inglés)](https://www.rfc-editor.org/rfc/rfc7950) · norma
- [Especificación de gNMI, de OpenConfig (inglés)](https://github.com/openconfig/reference/blob/master/rpc/gnmi/gnmi-specification.md) · norma
- [NETCONF, YANG y APIs, capítulo del curso Gestores de OLT](https://aaramirez.github.io/gestores-de-olt/05-netconf-yang-y-apis.html) · lectura
- [ncclient, cliente NETCONF para Python (inglés)](https://github.com/ncclient/ncclient) · herramienta
- [pygnmi, cliente gNMI para Python (inglés)](https://github.com/akarneliuk/pygnmi) · herramienta
