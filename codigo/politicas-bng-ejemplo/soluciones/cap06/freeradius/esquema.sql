-- Las tablas del módulo SQL de FreeRADIUS (simplificadas) con los datos de Elena.
-- radcheck: lo que se COMPRUEBA; radreply: lo que se RESPONDE; los grupos, lo común.

INSERT INTO radcheck (username, attribute, op, value)
VALUES ('OLT-NORTE-1 xpon 0/5/3:1', 'Cleartext-Password', ':=', 'ipoe-acacias');

INSERT INTO radusergroup (username, groupname, priority)
VALUES ('OLT-NORTE-1 xpon 0/5/3:1', 'PLAN-200', 1);

-- El grupo: lo que reciben todos los clientes de 200 Mbps de un BNG de la marca X.
INSERT INTO radgroupreply (groupname, attribute, op, value) VALUES
    ('PLAN-200', 'Framed-Pool', ':=', 'ACACIAS-CGN'),
    ('PLAN-200', 'Acct-Interim-Interval', ':=', '900'),
    ('PLAN-200', 'X-Perfil-Servicio', ':=', 'PLAN-200');   -- necesita el diccionario de la marca X

-- La excepción de Elena: su prefijo IPv6 (un dato del cliente, no del pool).
INSERT INTO radreply (username, attribute, op, value)
VALUES ('OLT-NORTE-1 xpon 0/5/3:1', 'Delegated-IPv6-Prefix', ':=', '2001:db8:1200:3100::/56');

-- El problema: si mañana BNG-SUR-1 (marca Y) atiende a Elena, X-Perfil-Servicio no le sirve.
-- Por eso la traducción por marca suele delegarse a un servicio propio (rest o python).
