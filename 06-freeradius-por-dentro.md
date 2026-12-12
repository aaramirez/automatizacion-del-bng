---
titulo: "FreeRADIUS por dentro: secciones, módulos y SQL"
curso: "Automatizar el BNG: RADIUS, políticas y configuración como código"
posicion: "Capítulo 06 de 16"
url: https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html
autor: "Alexander A. Ramírez M."
licencia: "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/deed.es)"
---

# FreeRADIUS por dentro: secciones, módulos y SQL

*El servidor del curso está escrito en Python para que se vea entero. En la operación real, muchos operadores ponen delante un servidor de código abierto y le enseñan a leer su base. Este capítulo abre FreeRADIUS como ejemplo: cómo recorre cada pedido, cómo lee las tablas de SQL y en qué punto conviene delegarle la decisión a tu propio servicio.*

> Versión en Markdown de la página, para leerla con un asistente de IA. Los laboratorios y diagramas interactivos están en https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html.

Miércoles, 11:00. Ramiro presenta el servidor RADIUS en Python que contesta a `BNG-NORTE-1` desde hace un mes. Funciona y se entiende. Noelia hace la pregunta incómoda: «¿Y por qué no usamos FreeRADIUS, como medio mundo?». Ramiro no se pone a la defensiva. Abre la documentación de FreeRADIUS al lado de su código y muestra que las cuatro etapas de su servidor se llaman igual que las secciones de FreeRADIUS. No es casualidad: las copió.

La pregunta de Noelia tiene una respuesta que no es «uno u otro». FreeRADIUS hace muy bien lo que todo servidor RADIUS repite (el protocolo, los diccionarios, las firmas, los clientes, las bases de datos) y deja un lugar exacto para que tú pongas lo que es propio de tu operador. Este capítulo lo recorre por dentro para que sepas dónde está ese lugar.

> **Imagínalo así.** Piensa en una oficina de trámites con ventanillas en fila. Cada persona que llega pasa primero por la puerta, donde un guardia mira si viene de una empresa con convenio. Después, en la primera ventanilla, buscan su expediente en el archivo y anotan qué control le corresponde. En la segunda, otra persona hace ese control: le pide la cédula o la firma. En la tercera, le sellan el papel con lo que le toca y anotan en el libro de salida. Cada ventanilla tiene empleados (uno busca en el archivo de papel, otro llama por teléfono a la oficina central) y cada empleado contesta con una palabra: «listo», «no lo encontré», «rechazado». El jefe de la oficina no hace los trámites: escribe el reglamento que dice en qué orden se pasa y qué se hace con cada respuesta.

En FreeRADIUS, el guardia es la lista de **clientes RADIUS**, las ventanillas son las **secciones** (*sections*), los empleados son los **módulos** (*modules*) y el reglamento es la configuración, escrita en un lenguaje propio llamado `unlang`.

## Por qué FreeRADIUS como ejemplo

**FreeRADIUS** es un servidor RADIUS de **código abierto** (*open source*), publicado con licencia GPL desde 1999. Su propio proyecto dice que es el más usado del mundo, y es fácil de creer: corre detrás de redes de universidades, de proveedores de Internet de todos los tamaños y de redes Wi-Fi de empresas. En este curso aparece como **ejemplo público del mercado** por tres razones prácticas:

- **Es público.** El código, los diccionarios de cientos de fabricantes y los archivos de configuración de ejemplo están en GitHub. Cualquier cosa que este capítulo afirme, la puedes comprobar leyendo un archivo.
- **Está bien documentado.** La documentación oficial de la versión estable, la **3.2**, explica cada sección y cada módulo, y los archivos de configuración traen comentarios largos que son documentación en sí mismos.
- **Es el modelo de los demás.** Muchos servidores comerciales y plataformas de gestión de proveedores de Internet usan los mismos conceptos (secciones, tablas de chequeo y de respuesta, grupos) y algunos son FreeRADIUS con una interfaz encima.

Hay una versión 4 en desarrollo, con cambios grandes en la configuración. Todo lo de este capítulo es de la 3.2, que es la que se instala hoy desde los paquetes de cualquier distribución de Linux.

El protocolo RADIUS en sí, y cómo montar un FreeRADIUS paso a paso, están en el curso [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html). Aquí interesa otra cosa: cómo encaja FreeRADIUS con la base de suscriptores del capítulo [El modelo de datos del suscriptor](https://aaramirez.github.io/automatizacion-del-bng/05-el-modelo-del-suscriptor.html) y con el código del operador.

## El recorrido de un pedido: authorize, authenticate, post-auth y accounting

La configuración de FreeRADIUS se organiza en **servidores virtuales** (*virtual servers*): archivos que dicen qué hacer con los pedidos que llegan por ciertos puertos. El de fábrica se llama `default` y vive en `raddb/sites-available/default`. Adentro tiene una sección por etapa del trabajo, y cada sección es una lista de módulos que se ejecutan en orden.

Un Access-Request recorre tres secciones:

1. **`authorize`** (autorizar) **busca y prepara.** A pesar del nombre, aquí no se decide nada todavía: los módulos buscan al usuario (en un archivo, en SQL, en un directorio), traen lo que se sabe de él y, sobre todo, anotan **cómo** hay que comprobar su identidad. Esa anotación es un atributo interno, `Auth-Type`, por ejemplo `PAP` o `CHAP`. En la configuración de fábrica esta sección corre, entre otros, `preprocess`, `chap`, `files`, `sql` y, al final, `pap`.
2. **`authenticate`** (autenticar) **comprueba.** Se ejecuta solo el bloque que corresponde al `Auth-Type` anotado: el módulo `pap` compara la clave recibida con la que trajo `sql`; el módulo `chap` calcula la respuesta al desafío. Si la prueba falla, el pedido termina en rechazo.
3. **`post-auth`** (después de autenticar) **sella.** Con la identidad comprobada, se hacen los últimos ajustes a la respuesta y se registra el resultado. Si el pedido va a terminar en rechazo, corre un bloque aparte, `Post-Auth-Type REJECT`, que en la configuración de fábrica guarda el intento fallido en SQL y filtra los atributos que no deben ir en un Access-Reject.

Los registros de contabilidad, que llegan por el otro puerto, pasan por **`preacct`** (preparar la contabilidad) y **`accounting`** (contabilidad), donde un módulo los escribe en un archivo, en SQL o en ambos. El capítulo [Contabilidad y registros](https://aaramirez.github.io/automatizacion-del-bng/09-contabilidad-y-registros.html) se ocupa de qué hacer con ellos.

*Diagrama: **Un Access-Request atraviesa FreeRADIUS.** Tres participantes: `BNG-NORTE-1`, FreeRADIUS y la base SQL; el tiempo corre hacia abajo. ① El BNG manda el Access-Request de Elena al puerto 1812. ② FreeRADIUS mira la lista de clientes: el pedido viene de un BNG conocido y la firma cuadra con su secreto. ③ En `authorize`, el módulo `sql` consulta la base y trae la clave esperada y los atributos del grupo `PLAN-200`; el módulo `pap` anota `Auth-Type = PAP`. ④ En `authenticate`, `pap` compara la clave fija de IPoE con la esperada: coincide. ⑤ En `post-auth`, se ajusta la respuesta y se registra el resultado. ⑥ El Access-Accept vuelve al BNG con la política y el pool. A la derecha, la sección en la que ocurre cada paso, y abajo, en gris, el camino del rechazo por `Post-Auth-Type REJECT`.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-diagrama-1))

### Los módulos contestan con una palabra

Cada módulo, al terminar, devuelve un **código de retorno** (*return code*), y la sección decide qué hacer según esa palabra. Los que más aparecen:

| Código | Qué quiere decir |
|---|---|
| `ok` | Hice mi trabajo |
| `updated` | Hice mi trabajo y agregué o cambié atributos |
| `noop` | No tenía nada que hacer con este pedido |
| `notfound` | Busqué y no encontré al usuario |
| `reject` | Este pedido debe rechazarse |
| `fail` | Algo falló: la base no responde, un error de configuración |

Por defecto, una sección sigue con el módulo siguiente mientras nadie diga `reject` o `fail`. Con `unlang` se puede cambiar: `if (notfound) { reject }` después de `sql` dice «si la base no conoce a este usuario, no sigas buscando».

### Las listas de atributos

Mientras el pedido recorre las secciones, FreeRADIUS mantiene varias **listas de atributos**, y conviene distinguirlas porque los módulos escriben en una u otra:

- **`request`**: lo que mandó el BNG.
- **`control`**: notas internas del servidor que nunca salen a la red, como `Auth-Type` o la clave esperada (`Cleartext-Password`).
- **`reply`**: lo que va a viajar en la respuesta.

Cuando el módulo `sql` lee la tabla de chequeo, pone la clave esperada en `control`; cuando lee la tabla de respuesta, pone la política y el pool en `reply`. Si alguna vez un atributo «no sale» en el Access-Accept, lo primero es mirar en qué lista quedó.

> **Laboratorio interactivo: Recorre las secciones**
>
> Elige un pedido: la sesión IPoE de Elena, un usuario PPPoE con la clave equivocada, una línea que no está en la base, la casa suspendida de Marcos o un pedido desde un equipo que no está en la lista de clientes. Avanza paso a paso y mira por qué sección y qué módulo pasa, qué palabra devuelve cada uno y qué agrega a las listas `control` y `reply`. Después activa la delegación a un servicio propio y repite.
>
> Los módulos y su orden son los de `sites-available/default` de FreeRADIUS 3.2, abreviados (se omiten mschap, eap, ldap y otros que no hacen nada con estos pedidos).
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-lab-1

### Práctica (en la terminal): Lee el servidor virtual de fábrica

El archivo `sites-available/default` de FreeRADIUS 3.2 es público. Vas a descargarlo y buscar sus secciones y en cuáles aparece el módulo `sql`. Solo lees un archivo de GitHub.

```
# Windows (PowerShell)
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | Select-String '^[a-z-]+ \{'
curl.exe -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | Select-String '^\s+-?sql$|^[a-z-]+ \{|Post-Auth-Type REJECT'

# macOS y Linux
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | grep -nE '^[a-z-]+ \{'
curl -s https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/sites-available/default | grep -nE '^\s+-?sql$|^[a-z-]+ \{|Post-Auth-Type REJECT'
```

1. En la primera salida, anota las secciones en el orden en que aparecen.
2. En la segunda, mira dentro de qué sección cae cada `-sql`.
3. Abre el archivo en el navegador y lee el comentario que acompaña a `-sql` en `authorize`.

**Qué observar:** además de cuatro bloques `listen`, aparecen `authorize`, `authenticate`, `preacct`, `accounting`, `session`, `post-auth`, `pre-proxy` y `post-proxy`. El módulo `sql` está en `authorize` (buscar al usuario), en `accounting` (guardar la contabilidad), en `post-auth` (registrar el resultado) y dentro de `Post-Auth-Type REJECT` (registrar el rechazo). El guion delante, `-sql`, marca el módulo como opcional: si no está habilitado, el servidor arranca igual y lo salta.

## Los clientes RADIUS: quién puede preguntar y con qué secreto

Antes de cualquier sección está la puerta. FreeRADIUS solo atiende pedidos de los **clientes** (*clients*) que conoce, y para RADIUS un cliente es el equipo que pregunta, no la casa: en Fibra Ejemplo, cada BNG. Un pedido que llega de una dirección que no está en la lista se descarta sin respuesta y queda una línea en el registro, del tipo «pedido de un cliente desconocido». No hay Access-Reject: el BNG desconocido no recibe nada.

Los clientes se declaran en `raddb/clients.conf`. Para los BNG de la central Norte quedaría así (las direcciones son de documentación y los secretos son los del proyecto del curso, solo de ejemplo):

```
client BNG-NORTE-1 {
    ipaddr    = 192.0.2.11
    secret    = secreto-norte-1      # de ejemplo: en producción, 32 caracteres al azar
    shortname = BNG-NORTE-1
    require_message_authenticator = yes
}

client BNG-NORTE-2 {
    ipaddr    = 192.0.2.12
    secret    = secreto-norte-2
    shortname = BNG-NORTE-2
    require_message_authenticator = yes
}
```

Tres detalles de ese bloque importan para el operador:

- **Un secreto por BNG.** El secreto firma cada paquete en los dos sentidos. Si todos los BNG compartieran uno, quien lo sacara de un equipo podría hacerse pasar por cualquiera. El propio archivo de FreeRADIUS recomienda no inventarlos a mano y trae un programa, `radsecret`, que genera uno al azar.
- **El cliente se reconoce por la dirección de origen.** FreeRADIUS elige el secreto según la dirección de la que vino el paquete, no según lo que el paquete dice ser. Por eso la red entre los BNG y el servidor tiene que impedir que alguien falsifique esa dirección (el capítulo [Seguridad](https://aaramirez.github.io/automatizacion-del-bng/14-seguridad.html) lo trata).
- **`require_message_authenticator`.** Exige que cada Access-Request traiga la firma `Message-Authenticator`. Es la defensa principal contra **Blast-RADIUS**, el ataque de 2024 que permite falsificar respuestas. El protocolo del ataque es tema del curso [RADIUS y AAA](https://aaramirez.github.io/radius-y-aaa/temario.html); aquí basta con saber que es una línea por cliente y que conviene que diga `yes`.

Con cientos de BNG, mantener `clients.conf` a mano se vuelve otra fuente de errores. Por eso el módulo `sql` puede leer los clientes de una tabla de la base, `nas`, al arrancar (opción `read_clients`). Así, dar de alta un BNG nuevo es una fila más, que puede escribir el mismo repositorio de configuración del capítulo [Plantillas y fuente de verdad](https://aaramirez.github.io/automatizacion-del-bng/10-plantillas-y-fuente-de-verdad.html).

## El módulo SQL: tablas de chequeo, de respuesta y de grupos

El módulo `sql` (en el código, `rlm_sql`) conecta FreeRADIUS con una base relacional: MySQL, PostgreSQL, SQLite y otras. Trae un esquema de ejemplo para cada una, en `raddb/mods-config/sql/main/<base>/schema.sql`, y un archivo `queries.conf` con las consultas que hace. Para autorizar usa cinco tablas:

| Tabla | Qué guarda | Una fila de ejemplo |
|---|---|---|
| `radcheck` | Lo que se **comprueba** de cada usuario | `OLT-NORTE-1 xpon 0/5/3:1` · `Cleartext-Password` · `:=` · `ipoe-acacias` |
| `radreply` | Lo que se **responde** a cada usuario | `jgomez@fibraejemplo` · `Framed-IP-Address` · `:=` · (su IP fija, si la tuviera) |
| `radusergroup` | A qué **grupos** pertenece cada usuario, con su prioridad | `OLT-NORTE-1 xpon 0/5/3:1` · `PLAN-200` · `1` |
| `radgroupcheck` | Lo que se comprueba para que un grupo se aplique | `PLAN-200-Y` · `NAS-Identifier` · `==` · `BNG-SUR-1` |
| `radgroupreply` | Lo que se responde a todos los del grupo | `PLAN-200` · `X-Perfil-Servicio` · `:=` · `PLAN-200` |

Es la misma idea del capítulo 5, con otros nombres: `radusergroup` es «el plan como grupo», `radgroupreply` es lo común escrito una vez y `radreply` son las excepciones de la ficha. Cada fila tiene un **operador** (*operator*) en la columna `op`, y el operador cambia el significado: en una tabla de chequeo, `==` compara con lo que vino en el pedido y `:=` pone un valor en la lista `control`; en una de respuesta, `:=` pone el atributo y reemplaza cualquier otro igual, `=` lo pone solo si todavía no está y `+=` agrega uno más. La documentación del módulo insiste en que la columna `op` nunca quede vacía: sin operador, el servidor no sabe qué hacer con la fila.

### El orden en que se leen

La documentación de `rlm_sql` describe el recorrido así, y entenderlo evita horas de confusión:

1. Busca al usuario en `radcheck` y compara sus filas con el pedido.
2. Si las filas coinciden, agrega las de `radreply` a la respuesta.
3. Lee de `radusergroup` sus grupos, ordenados por prioridad.
4. Para cada grupo, compara sus filas de `radgroupcheck` con el pedido. Si coinciden, agrega las de `radgroupreply`.
5. Pasa al grupo siguiente solo si el anterior **no** coincidió, o si en sus respuestas había un atributo `Fall-Through = Yes` (seguir de largo).

El punto 5 tiene una consecuencia muy útil para un operador con dos marcas de BNG. Puedes tener dos grupos por plan, `PLAN-200-X` y `PLAN-200-Y`, cada uno con un chequeo por `NAS-Identifier` y los atributos de su marca. Cuando pregunta `BNG-NORTE-1`, el primer grupo coincide y responde con `X-Perfil-Servicio`; cuando pregunta `BNG-SUR-1`, el primero no coincide, pasa al segundo y responde con las velocidades de la marca Y. Es la capa de traducción del capítulo [Diccionarios y atributos de fabricante (VSA)](https://aaramirez.github.io/automatizacion-del-bng/04-diccionarios-y-vsa.html), escrita en filas en lugar de código, y funciona mientras las marcas sean pocas. Para que FreeRADIUS conozca `X-Perfil-Servicio`, su diccionario tiene que incluir el de la marca X con una línea `$INCLUDE`.

*Diagrama: **Las cinco tablas y el orden en que se leen.** A la izquierda, el pedido de Elena con su `User-Name` y su `NAS-Identifier`. En el centro, las cinco tablas en el orden de lectura, numeradas: ① `radcheck`, de la que sale la clave esperada hacia la lista `control`; ② `radreply`, vacía para Elena; ③ `radusergroup`, que dice que Elena está en `PLAN-200-X` (prioridad 1) y en `PLAN-200-Y` (prioridad 2); ④ `radgroupcheck` del primer grupo, que compara el `NAS-Identifier` y coincide; ⑤ `radgroupreply`, de la que salen la política y el pool hacia la lista `reply`. El segundo grupo aparece apagado: como el primero coincidió y no tenía `Fall-Through`, no se lee. A la derecha, el Access-Accept resultante.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-diagrama-2))

Edita las tablas y mira qué responde el servidor.

> **Laboratorio interactivo: Edita la base**
>
> Las cinco tablas de FreeRADIUS con las filas de Elena. Cambia su grupo, activa una excepción en `radreply`, cambia el operador, activa `Fall-Through` en los grupos del plan o cambia el BNG que pregunta, y mira cómo cambia el Access-Accept, paso a paso, con la tabla de la que sale cada atributo.
>
> El recorrido es el que describe la documentación de rlm_sql: radcheck, radreply, grupos por prioridad, chequeo del grupo y Fall-Through. Simplificado: solo los operadores `:=`, `=`, `==` y `=~`.
>
> Se usa en la página: https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-lab-2

### Práctica (en la terminal): Haz las consultas del módulo SQL a mano

Vas a cargar el esquema oficial de FreeRADIUS para SQLite en una base en memoria, poner las filas de Elena, de Marcos y de un usuario PPPoE, y correr las mismas consultas que trae `queries.conf`, en el mismo orden que el módulo `sql`. Necesitas Python 3; no instalas nada ni te conectas a otro sitio que GitHub. Copia este programa en un archivo `radsql.py`:

```
import sqlite3, sys

db = sqlite3.connect(":memory:")
db.executescript(open("schema.sql", encoding="utf-8").read())

ELENA, MARCOS, JGOMEZ = "OLT-NORTE-1 xpon 0/5/3:1", "OLT-NORTE-1 xpon 0/5/0:27", "jgomez@fibraejemplo"
filas = {
    "radcheck": [(ELENA, "Cleartext-Password", ":=", "ipoe-acacias"),
                 (MARCOS, "Cleartext-Password", ":=", "ipoe-acacias"),
                 (JGOMEZ, "Cleartext-Password", ":=", "gomez-2024")],
    "radreply": [(JGOMEZ, "Acct-Interim-Interval", ":=", "300")],
    "radusergroup": [(ELENA, "PLAN-200-X", 1), (ELENA, "PLAN-200-Y", 2),
                     (MARCOS, "SUSPENDIDO-X", 1), (JGOMEZ, "PLAN-200-X", 1)],
    "radgroupcheck": [("PLAN-200-X", "NAS-Identifier", "=~", "^BNG-NORTE-"),
                      ("PLAN-200-Y", "NAS-Identifier", "==", "BNG-SUR-1"),
                      ("SUSPENDIDO-X", "NAS-Identifier", "=~", "^BNG-NORTE-")],
    "radgroupreply": [("PLAN-200-X", "X-Perfil-Servicio", ":=", "PLAN-200"),
                      ("PLAN-200-X", "Framed-Pool", ":=", "ACACIAS-CGN"),
                      ("PLAN-200-X", "Acct-Interim-Interval", "=", "900"),
                      ("PLAN-200-Y", "Y-Tasa-Bajada-Kbps", ":=", "200000"),
                      ("PLAN-200-Y", "Y-Tasa-Subida-Kbps", ":=", "100000"),
                      ("SUSPENDIDO-X", "X-Perfil-Servicio", ":=", "SUSPENDIDO"),
                      ("SUSPENDIDO-X", "X-Redireccion-Portal", ":=", "http://pagos.fibraejemplo.example/portal")],
}
for tabla, datos in filas.items():
    if tabla == "radusergroup":
        db.executemany("INSERT INTO radusergroup (username, groupname, priority) VALUES (?,?,?)", datos)
    else:
        col = "groupname" if tabla.startswith("radgroup") else "username"
        db.executemany(f"INSERT INTO {tabla} ({col}, attribute, op, value) VALUES (?,?,?,?)", datos)

def coincide(filas_chequeo, pedido, control):
    import re
    for _, _, atributo, valor, op in filas_chequeo:
        if op == ":=":
            control[atributo] = valor           # no compara: anota en control
        elif op == "==" and pedido.get(atributo) != valor:
            return False
        elif op == "=~" and not re.search(valor, pedido.get(atributo, "")):
            return False
    return True

def agregar(reply, filas_respuesta):
    for _, _, atributo, valor, op in filas_respuesta:
        if op == ":=" or (op == "=" and atributo not in reply):
            reply[atributo] = valor

def autorizar(usuario, clave, nas):
    pedido, control, reply = {"User-Name": usuario, "NAS-Identifier": nas}, {}, {}
    q = "SELECT id, username, attribute, value, op FROM radcheck WHERE username = ? ORDER BY id"
    chequeo = db.execute(q, (usuario,)).fetchall()
    print(f"\n{usuario} desde {nas}")
    print(f"  1. radcheck: {len(chequeo)} fila(s)")
    if chequeo and coincide(chequeo, pedido, control):
        q = "SELECT id, username, attribute, value, op FROM radreply WHERE username = ? ORDER BY id"
        agregar(reply, db.execute(q, (usuario,)).fetchall())
        print(f"  2. radreply: {reply or 'nada'}")
    grupos = [g for (g,) in db.execute(
        "SELECT groupname FROM radusergroup WHERE username = ? ORDER BY priority", (usuario,))]
    print(f"  3. radusergroup: {grupos}")
    for g in grupos:
        q = "SELECT id, groupname, attribute, value, op FROM radgroupcheck WHERE groupname = ? ORDER BY id"
        if coincide(db.execute(q, (g,)).fetchall(), pedido, control):
            q = "SELECT id, groupname, attribute, value, op FROM radgroupreply WHERE groupname = ? ORDER BY id"
            agregar(reply, db.execute(q, (g,)).fetchall())
            print(f"  4. {g}: coincide y aporta su respuesta")
            if reply.get("Fall-Through", "No") != "Yes":
                break
        else:
            print(f"  4. {g}: no coincide, sigue con el próximo grupo")
    if not control.get("Cleartext-Password"):
        print("  -> Access-Reject: no hay clave esperada (usuario desconocido)")
    elif control["Cleartext-Password"] != clave:
        print("  -> Access-Reject: la clave no coincide (lo diría el módulo pap)")
    else:
        reply.pop("Fall-Through", None)         # es una orden para el módulo: no viaja
        print("  -> Access-Accept:", reply)

autorizar(ELENA, "ipoe-acacias", "BNG-NORTE-1")
autorizar(ELENA, "ipoe-acacias", "BNG-SUR-1")
autorizar(MARCOS, "ipoe-acacias", "BNG-NORTE-1")
autorizar(JGOMEZ, "otra-clave", "BNG-NORTE-1")
autorizar("OLT-NORTE-1 xpon 0/5/3:63", "ipoe-acacias", "BNG-NORTE-1")
```

En la misma carpeta, descarga el esquema y corre el programa:

```
# Windows (PowerShell)
curl.exe -s -o schema.sql https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql
python radsql.py

# macOS y Linux
curl -s -o schema.sql https://raw.githubusercontent.com/FreeRADIUS/freeradius-server/v3.2.x/raddb/mods-config/sql/main/sqlite/schema.sql
python3 radsql.py
```

1. Mira las cinco salidas y, para cada una, en qué paso se decidió.
2. Agrega `("PLAN-200-X", "Fall-Through", "=", "Yes")` a `radgroupreply` y vuelve a correrlo: mira qué pasa con Elena desde `BNG-NORTE-1`.
3. Abre `schema.sql` y busca las tablas que el programa no usa.

**Qué observar:** desde `BNG-NORTE-1`, Elena recibe la política y el pool del grupo `PLAN-200-X`, y el segundo grupo ni se mira. Desde `BNG-SUR-1`, el primer grupo no coincide y responde el segundo, con las velocidades de la marca Y: la misma ficha, dos idiomas. Marcos recibe `SUSPENDIDO` y el portal. El usuario PPPoE con la clave equivocada llega hasta el final de `authorize` con sus atributos armados, y aun así se rechaza: quien decide es la comprobación de la clave, no las tablas. La línea desconocida no tiene clave esperada. Con `Fall-Through = Yes`, el servidor también lee `PLAN-200-Y`, pero su chequeo no coincide y no cambia nada. En `schema.sql` aparecen además `radacct` (contabilidad), `radpostauth` (registro de autenticaciones) y `nas` (los clientes). El programa simplifica el módulo: el real maneja más operadores y más casos.

## La lógica en la configuración o en tu código

Con las tablas se resuelve mucho, pero no todo. Tarde o temprano aparece una regla que no cabe en una fila: «si la cuenta está en mora pero tiene una promesa de pago vigente, no la suspendas», «si es un cliente nuevo y es su primera conexión, avísale al servicio de bienvenida». Hay tres lugares donde escribirla.

### En `unlang`, dentro de la configuración

`unlang` es el lenguaje de FreeRADIUS: tiene condiciones, bloques `update` para escribir atributos y llamadas a módulos. Sirve para reglas cortas y estables. Por ejemplo, usar la línea como usuario cuando el BNG no la puso en el `User-Name`:

```
authorize {
    preprocess
    if (&ADSL-Agent-Circuit-Id) {
        update request {
            &User-Name := "%{string:ADSL-Agent-Circuit-Id}"
        }
    }
    sql
    if (notfound) {
        reject
    }
    pap
}
```

El atributo de la línea viene como bytes (tipo `octets` en el diccionario), y `%{string:…}` lo convierte en texto. Funciona, es rápido y no depende de ningún otro sistema. El problema aparece cuando las reglas crecen: `unlang` no tiene pruebas automáticas cómodas, lo leen pocas personas en el equipo y cada cambio es un cambio de configuración del servidor.

### En un servicio propio, con el módulo REST

El módulo `rest` (`rlm_rest`) le hace un pedido **HTTP** (*Hypertext Transfer Protocol*, protocolo de transferencia de hipertexto) a un servicio que tú escribes, en el lenguaje que quieras, y convierte la respuesta en atributos. Se configura en `raddb/mods-available/rest`, con una dirección por sección:

```
rest {
    connect_uri = "http://127.0.0.1:8080"
    authorize {
        uri    = "${..connect_uri}/radius/autorizar?usuario=%{User-Name}&nas=%{NAS-Identifier}"
        method = 'get'
    }
}
```

El código de estado HTTP que devuelve tu servicio se traduce en el código de retorno del módulo. Según la tabla del propio archivo de configuración, en `authorize` un **404** se vuelve `notfound`, un **401** se vuelve `reject`, un **204** se vuelve `ok` sin atributos, un **200** con cuerpo se vuelve `ok` o `updated` con los atributos que traiga, y un **5xx** se vuelve `fail`. El cuerpo es un **JSON** (*JavaScript Object Notation*, notación de objetos de JavaScript) con los atributos:

```
{
  "reply:X-Perfil-Servicio": "PLAN-200",
  "reply:Framed-Pool": "ACACIAS-CGN",
  "control:Cleartext-Password": "ipoe-acacias"
}
```

Así, FreeRADIUS sigue haciendo lo que hace bien (el protocolo, las firmas, los clientes, los reintentos) y la decisión de negocio vive en un servicio con pruebas, despliegue y registros como cualquier otro programa del equipo. El costo es una llamada de red por cada pedido: si tu servicio tarda o se cae, el BNG lo siente. Por eso conviene que el servicio responda desde su propia copia de la base, nunca consultando al BSS en el momento.

### En Python, dentro del proceso, con el módulo de Python

El módulo de Python (`rlm_python3`, configurado en `raddb/mods-available/python3`) carga un archivo `.py` y llama a una función por sección: `authorize`, `authenticate`, `post_auth`, `accounting`. La función recibe los atributos del pedido y devuelve un código de retorno y, si quiere, atributos para `reply` y `control`:

```
import radiusd

def authorize(p):
    atributos = dict(p)
    if atributos.get("NAS-Identifier", "").startswith("BNG-NORTE-"):
        return (radiusd.RLM_MODULE_UPDATED,
                (("X-Perfil-Servicio", "PLAN-200"),),
                (("Cleartext-Password", "ipoe-acacias"),))
    return radiusd.RLM_MODULE_NOTFOUND
```

No hay llamada de red, pero el código corre dentro del servidor: un error o una espera larga lo afecta directamente, y cada cambio exige reiniciar FreeRADIUS. Es una buena opción para una traducción o una validación rápida; para la lógica de negocio que cambia seguido, el servicio aparte suele ser más sano.

*Diagrama: **Tres lugares para la regla.** Tres columnas con el mismo recorrido de arriba hacia abajo: el BNG, FreeRADIUS y la base. En la primera, la regla vive en `unlang`, dentro de la configuración del servidor. En la segunda, el módulo `rest` sale de FreeRADIUS hacia un servicio propio, que lee su propia copia de la base y contesta un JSON. En la tercera, el módulo de Python carga el código dentro del mismo proceso. Debajo de cada columna, tres medidas: rapidez, facilidad para probar y cuánto daño hace un error. `unlang` es el más rápido y el más difícil de probar; el servicio propio, el más fácil de probar y el que agrega una llamada de red; Python, en el medio.* ([ver el diagrama](https://aaramirez.github.io/automatizacion-del-bng/06-freeradius-por-dentro.html#06-diagrama-3))

En el proyecto del curso, el servidor de `radius_servidor/` hace las tres cosas en un solo programa, sin FreeRADIUS, para que se vea todo. Sus etapas se llaman como las secciones de este capítulo, y eso permite mirarlo funcionar con los mismos ojos.

### Práctica (en la terminal): Mira las secciones en el servidor del curso

Vas a levantar el servidor RADIUS del proyecto `politicas-bng-ejemplo` con el detalle activado y mandarle tres pedidos. Necesitas el proyecto instalado como dice su `README.md`, la base creada con `python -m radius_servidor init` y dos terminales en su carpeta, con el entorno activado. Todo corre en `127.0.0.1`. En la primera:

```
python -m radius_servidor --auth 1812 --acct 1813 --detalle
```

En la segunda:

```
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --secreto secreto-norte-1
python -m herramientas.radclient auth --usuario jgomez@fibraejemplo --clave otra-clave
python -m herramientas.radclient auth --linea "OLT-NORTE-1 xpon 0/5/3:1" --nas BNG-NORTE-2 --secreto secreto-norte-1
```

1. En la terminal del servidor, busca las líneas que empiezan con `[authorize]`, `[authenticate]` y `[post-auth]` del primer pedido.
2. Compáralas con las del segundo: ¿en qué etapa se decidió el rechazo?
3. Mira qué pasa con el tercero, que dice venir de `BNG-NORTE-2` pero viene firmado con el secreto de `BNG-NORTE-1`.

**Qué observar:** el pedido de Elena pasa por las tres etapas y termina en un Access-Accept con `X-Perfil-Servicio = "PLAN-200"`. El de `jgomez@fibraejemplo` encuentra al usuario en `authorize`, falla en `authenticate` por la clave y vuelve como Access-Reject con un `Reply-Message` que dice el motivo. El tercero ni siquiera entra a las etapas: la firma no cuadra con el secreto de `BNG-NORTE-2` y el servidor lo descarta en la puerta, sin responder, como FreeRADIUS con un cliente desconocido o un secreto equivocado. El `radclient` se queda esperando, repite los mismos bytes y al final se rinde.

## Respuestas por defecto, rechazos con motivo y registros

Tres decisiones de configuración separan un servidor que se opera bien de uno que confunde a todos.

**Qué pasa cuando no hay nada que decir.** En FreeRADIUS, un usuario que ningún módulo encuentra termina rechazado: sin clave esperada, `pap` no puede comprobar nada. Esa es la conducta segura. La peligrosa es la entrada `DEFAULT`, que el archivo `users` (el módulo `files`) y la tabla de grupos permiten: una respuesta para «cualquiera que no coincidió con nada». Un `DEFAULT` con un plan generoso convierte cada error de la base en Internet gratis; uno con el portal de activación, en cambio, puede ser justo lo que quieres para las casas recién instaladas. Lo importante es que sea una decisión escrita, no un resto de la configuración de fábrica.

**Por qué se rechazó.** El BNG no necesita saber por qué se rechazó un pedido, pero soporte sí. El atributo `Reply-Message` puede llevar un texto en el Access-Reject, y FreeRADIUS deja además el motivo interno en el registro (`Module-Failure-Message`, por ejemplo «la clave no coincide»). En la configuración de fábrica, `Post-Auth-Type REJECT` guarda cada rechazo en la tabla `radpostauth` con el usuario, la respuesta y la hora. Con eso, «el cliente dice que no conecta» se responde con una consulta: ¿hay rechazos de esa línea? ¿desde cuándo? ¿con qué motivo?

**Qué queda escrito.** Para buscar un problema, el modo de depuración, `radiusd -X` (en Debian y Ubuntu el programa se llama `freeradius`), muestra cada pedido pasando por cada sección y cada módulo con su código de retorno: es la herramienta que todo el que opera FreeRADIUS aprende primero. Pero no se deja encendido en producción, porque escribe demasiado y muestra claves. Para el día a día hacen falta registros más cortos: una línea por pedido con el BNG, la línea, el resultado, el motivo y el tiempo, que el módulo `linelog` puede escribir en el formato que quieras. El capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html) usa esos registros para seguir a un cliente de punta a punta.

> **Un caso real.** Un operador FTTH de la región heredó un servidor FreeRADIUS que había configurado un proveedor años antes. Al revisarlo, encontraron una entrada `DEFAULT` en el archivo `users` que respondía a cualquier usuario desconocido con un perfil de velocidad básica, puesta en su momento para «no dejar a nadie sin servicio» durante una migración. Cientos de líneas dadas de baja seguían navegando a esa velocidad, y en los registros no había ni un rechazo que lo delatara. La corrección fue reemplazar ese `DEFAULT` por un rechazo explícito con su motivo registrado, y agregar una alarma por cantidad de rechazos por hora: un número que de golpe sube o baja a cero dice que algo cambió.

## Servidores comerciales y en la nube: qué cambia y qué no

FreeRADIUS no es la única opción. Algunos ejemplos públicos del mercado:

- **Servidores RADIUS comerciales**, como Radiator, con soporte del fabricante y extensiones propias.
- **Plataformas de control de acceso de redes empresariales**, como Cisco ISE o Aruba ClearPass, pensadas sobre todo para Wi-Fi y redes de oficina.
- **Plataformas de gestión de suscriptores** de los grandes fabricantes de redes, que suman a RADIUS la base de clientes, las reglas de políticas y la conexión con el BSS.
- **RADIUS como servicio en la nube**, que se contrata por usuario y apunta sobre todo a redes Wi-Fi de empresas.
- **Interfaces web sobre FreeRADIUS**, como daloRADIUS u OpenWISP RADIUS, que agregan pantallas para cargar clientes y planes.

**Lo que cambia** entre unos y otros es la forma de configurarlos (archivos, pantallas o una API), cuántos pedidos por segundo aguantan, cómo se duplican, quién responde de madrugada y cuánto cuestan. **Lo que no cambia** es casi todo lo demás: el protocolo, los diccionarios y los atributos de cada marca de BNG, la separación entre buscar, comprobar y responder, la idea de grupos y excepciones, y la necesidad de una base propia que el servicio de órdenes mantenga al día. Por eso lo que aprendiste con FreeRADIUS se traslada casi entero a cualquier otro. La comparación de construir o comprar, con números, está en el capítulo [Operar y elegir](https://aaramirez.github.io/automatizacion-del-bng/16-operar-y-elegir.html).

> **En la práctica.** Cuando un cliente «no conecta» y el BNG muestra rechazos, el orden que más ahorra es el del recorrido. ¿El pedido llegó al servidor? Si no hay ni una línea en el registro, el BNG no está en la lista de clientes o su secreto no coincide. ¿Se encontró al usuario en `authorize`? Si no, la ficha no existe o la llave no es la que llega (una línea vieja, un usuario mal escrito). ¿Falló en `authenticate`? Entonces es la clave. ¿Pasó todo y el cliente igual no navega? Entonces el problema está en la respuesta: un perfil que no existe en ese BNG o un atributo de otra marca.

La idea que queda de este capítulo: **el servidor RADIUS es un enrutador de decisiones: lee la base, aplica reglas simples y delega lo complejo a un servicio propio.**

### Pruébate

- **¿Qué hace la sección `authorize` y por qué su nombre confunde?**
  Respuesta: Busca al usuario, trae sus datos y anota cómo hay que comprobar su identidad (`Auth-Type`). No decide si entra: eso pasa en `authenticate`, donde se comprueba la clave.
- **Llega un pedido de un BNG que no está en `clients.conf`. ¿Qué responde FreeRADIUS?**
  Respuesta: Nada: lo descarta sin respuesta y deja una línea en el registro. El BNG no recibe ni un Access-Reject.
- **¿En qué se diferencian `radcheck` y `radreply`?**
  Respuesta: `radcheck` guarda lo que se comprueba o se anota internamente para cada usuario (por ejemplo la clave esperada, que va a la lista `control`); `radreply` guarda lo que viaja en la respuesta.
- **Elena está en los grupos `PLAN-200-X` (prioridad 1) y `PLAN-200-Y` (prioridad 2). Pregunta `BNG-NORTE-1` y el primer grupo coincide. ¿Se lee el segundo?**
  Respuesta: No, salvo que el primer grupo tenga `Fall-Through = Yes` en su respuesta. El módulo pasa al grupo siguiente solo si el anterior no coincidió o si pidió seguir de largo.
- **Tu servicio, llamado por el módulo `rest` en `authorize`, contesta 404. ¿Qué código de retorno ve FreeRADIUS?**
  Respuesta: `notfound`. Un 401 sería `reject`, un 204 `ok` sin atributos, un 200 con cuerpo `ok` o `updated`, y un 5xx `fail`.
- **¿Por qué es peligrosa una entrada `DEFAULT` con un plan de velocidad?**
  Respuesta: Porque responde a cualquier usuario que no coincidió con nada: cada error de la base o cada baja que no llegó se convierte en Internet gratis, sin rechazos que lo delaten.

### Para investigar

*Estas preguntas no se responden en el capítulo: búscalas por tu cuenta.*

1. ¿Qué diferencia hay entre las licencias GPL y MIT, y qué obliga la GPL a quien modifica FreeRADIUS y lo distribuye?
   Pista: busca «GPL vs MIT obligaciones al distribuir».
2. ¿Qué es un grupo de conexiones (*connection pool*) a una base de datos y por qué el módulo SQL de FreeRADIUS abre varias conexiones al arrancar?
   Pista: busca «database connection pool».
3. ¿Qué es EAP y por qué casi todo el código de autenticación de FreeRADIUS existe por las redes Wi-Fi de empresas y no por los BNG?
   Pista: busca «EAP 802.1X FreeRADIUS».
4. ¿Qué es LDAP y por qué tantas instalaciones de FreeRADIUS leen los usuarios de un directorio en lugar de SQL?
   Pista: busca «LDAP directorio autenticación».
5. ¿Qué es una expresión regular y qué significan `^` y `=~` en una condición?
   Pista: busca «expresiones regulares ancla inicio».

### Para saber más

- [Documentación oficial de FreeRADIUS 3.2 (inglés)](https://www.freeradius.org/documentation/freeradius-server/3.2.12/) · referencia
- [Configurar un usuario en SQL, tutorial oficial de FreeRADIUS (inglés)](https://www.freeradius.org/documentation/freeradius-server/3.2.12/tutorials/sql_user.html) · tutorial
- [El lenguaje unlang, documentación oficial (inglés)](https://www.freeradius.org/documentation/freeradius-server/3.2.12/unlang/index.html) · referencia
- [El servidor virtual de fábrica, sites-available/default (inglés)](https://github.com/FreeRADIUS/freeradius-server/blob/v3.2.x/raddb/sites-available/default) · código
- [La documentación del módulo SQL, doc/modules/rlm_sql (inglés)](https://github.com/FreeRADIUS/freeradius-server/blob/v3.2.x/doc/modules/rlm_sql) · referencia
- [La configuración del módulo REST, mods-available/rest (inglés)](https://github.com/FreeRADIUS/freeradius-server/blob/v3.2.x/raddb/mods-available/rest) · código
