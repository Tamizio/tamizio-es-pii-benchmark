"""Hand-written Spanish templates. Slots in {BRACES}; see generate.py for the slot list.

Labelled slots: PERSON, PERSON.first, PERSON2, PERSON2.first, AGENT, EMAIL, EMAIL2, DNI, NIE, ID (DNI or NIE),
IBAN, PHONE, PHONE2, ADDRESS, NSS, CARD, DOB.
Unlabelled slots (hard negatives / filler): ORDER, INVOICE, CIF, COMPANY, DATE, AMOUNT, CITY, TICKET, REF, TIME, AGE, LAST4.
"""

TEMPLATES = [
    # ---------------- soporte (customer support) ----------------
    ("soporte", "Hola, soy {PERSON} y os escribo porque el pedido {ORDER} todavía no ha llegado. Mi teléfono es {PHONE} por si el repartidor necesita llamarme. La dirección de entrega es {ADDRESS}."),
    ("soporte", "Buenas tardes. Quiero cambiar la cuenta de domiciliación de mi contrato a {IBAN}. El titular soy yo, {PERSON}, con DNI {DNI}. Gracias."),
    ("soporte", "Cliente: hola, me habéis cobrado dos veces la factura {INVOICE}\nAgente ({AGENT}): Lo siento mucho. ¿Me confirma el titular de la cuenta?\nCliente: {PERSON}, documento {ID}\nAgente ({AGENT}): Perfecto, ya veo el cargo duplicado de {AMOUNT}. Le devolvemos el importe en 3-5 días."),
    ("soporte", "Ticket {TICKET} – {PERSON} llama desde el {PHONE} porque no puede acceder a su cuenta. Email de registro: {EMAIL}. Se le reenvía el enlace de recuperación."),
    ("soporte", "Hola!! no me deja pagar con la tarjeta {CARD}, me sale error todo el rato. me podeis llamar al {PHONE}? soy {PERSON.first}"),
    ("soporte", "Buenos días, les escribe {PERSON}. Me mudé hace poco y la nueva dirección para las facturas es {ADDRESS}. El contrato está a mi nombre y mi NIE es {NIE}."),
    ("soporte", "Resumen de la llamada: la clienta {PERSON} ({EMAIL}) solicita la baja del servicio con fecha {DATE}. Se le ofrece descuento y lo rechaza. Confirmar por correo."),
    ("soporte", "Me llamo {PERSON} y quiero ejercer mi derecho de acceso. Adjunto copia del {ID}. Podéis contestarme a {EMAIL} o al {PHONE}."),
    ("soporte", "Agente: ¿me facilita un teléfono de contacto?\nCliente: sí, el {PHONE}, y si no contesto el fijo {PHONE2}\nAgente: anotado, {PERSON.first}. Le llamará un técnico mañana."),
    ("soporte", "el paquete {ORDER} lo dejaron en el portal y no está. vivo en {ADDRESS}, preguntad al vecino. {PERSON}"),

    # ---------------- rrhh (HR) ----------------
    ("rrhh", "Alta de nuevo empleado\nNombre: {PERSON}\nDNI: {DNI}\nNº Seguridad Social: {NSS}\nCuenta nómina: {IBAN}\nDomicilio: {ADDRESS}\nTeléfono: {PHONE}\nFecha de nacimiento: {DOB}"),
    ("rrhh", "Hola {PERSON.first}, te confirmamos la incorporación el {DATE}. Para preparar el contrato necesitamos tu número de afiliación a la Seguridad Social y el IBAN donde quieres cobrar. Un saludo, {AGENT}"),
    ("rrhh", "Hola {AGENT}, te paso lo que me pedisteis: afiliación {NSS}, cuenta {IBAN}. Mi dirección sigue siendo {ADDRESS}. Gracias, {PERSON}"),
    ("rrhh", "{PERSON} comunica baja por incapacidad temporal desde el {DATE}. Contacto durante la baja: {PHONE} / {EMAIL}. Responsable: {PERSON2}."),
    ("rrhh", "Evaluación anual – {PERSON} (empleado {REF}). Su responsable, {PERSON2}, destaca la mejora en las entregas del segundo semestre. Próxima revisión salarial en {DATE}."),
    ("rrhh", "Solicitud de anticipo de nómina por {AMOUNT}. Empleada: {PERSON}, NIE {NIE}. Ingresar en la cuenta {IBAN}."),
    ("rrhh", "Candidato: {PERSON}\nEmail: {EMAIL}\nMóvil: {PHONE}\nResidencia: {CITY}\nComentarios: buena entrevista técnica, pedir referencias a {PERSON2}."),
    ("rrhh", "Certificado de empresa. {COMPANY}, con CIF {CIF}, certifica que {PERSON}, con DNI {DNI} y nacido el {DOB}, ha prestado servicios en esta empresa hasta el {DATE}."),

    # ---------------- banca / seguros ----------------
    ("banca", "Estimado/a {PERSON}: le informamos de que el recibo {INVOICE} por importe de {AMOUNT} ha sido devuelto por la cuenta {IBAN}. Puede regularizarlo llamando al 900 100 200."),
    ("banca", "Parte de siniestro nº {REF}. Asegurado: {PERSON} ({ID}). Domicilio del riesgo: {ADDRESS}. Fecha del siniestro: {DATE}. Teléfono de contacto: {PHONE}."),
    ("banca", "Orden de transferencia: beneficiario {PERSON2}, IBAN {IBAN}, importe {AMOUNT}, concepto alquiler. Ordenante: {PERSON}."),
    ("banca", "Hemos detectado un cargo sospechoso en la tarjeta terminada en {LAST4}. Si no lo reconoce, llame al {PHONE}. No le pediremos nunca el número completo {CARD} por teléfono."),
    ("banca", "Solicitud de préstamo personal\nTitular: {PERSON}\nDocumento: {ID}\nFecha de nacimiento: {DOB}\nIngresos mensuales: {AMOUNT}\nCuenta de cargo: {IBAN}\nCorreo: {EMAIL}"),
    ("banca", "Buenas, soy {PERSON}. Os pido que me enviéis el certificado de titularidad de la cuenta {IBAN} a {EMAIL}. Mi DNI es el {DNI}."),
    ("banca", "Reclamación {TICKET}: el cliente {PERSON}, con domicilio en {ADDRESS}, reclama {AMOUNT} por comisiones de mantenimiento no informadas."),

    # ---------------- salud ----------------
    ("salud", "Cita confirmada para {PERSON} el {DATE} a las {TIME} en consultas externas. Si no puede acudir, avise al {PHONE}."),
    ("salud", "Paciente: {PERSON}. Fecha de nacimiento: {DOB}. NSS: {NSS}. Motivo de consulta: dolor lumbar de dos semanas de evolución. Se pauta reposo relativo y revisión en 15 días."),
    ("salud", "Informe de alta. {PERSON}, de {AGE} años, con domicilio en {ADDRESS}, ingresa por neumonía adquirida en la comunidad. Familiar de contacto: {PERSON2}, teléfono {PHONE}."),
    ("salud", "Hola, soy {PERSON.first}, la hija de {PERSON2}. Llamo para cambiar la cita de mi madre, su teléfono es {PHONE} pero mejor llamadme a mí al {PHONE2}."),
    ("salud", "Receta electrónica emitida a nombre de {PERSON} ({DNI}). Dispensar en cualquier farmacia de {CITY}."),
    ("salud", "Volante de derivación a traumatología. Paciente {PERSON}, NIE {NIE}, nacido el {DOB}. Contacto: {EMAIL}."),

    # ---------------- inmobiliaria / alquiler ----------------
    ("inmobiliaria", "CONTRATO DE ARRENDAMIENTO. De una parte, {PERSON}, mayor de edad, con DNI {DNI} y domicilio en {ADDRESS}, en calidad de arrendador. De otra parte, {PERSON2}, con NIE {NIE}, en calidad de arrendatario."),
    ("inmobiliaria", "La renta mensual de {AMOUNT} se abonará por transferencia a la cuenta {IBAN}, de la que es titular {PERSON}, dentro de los cinco primeros días de cada mes."),
    ("inmobiliaria", "Hola, me interesa el piso de {ADDRESS}. ¿Se puede visitar el sábado? Me llamo {PERSON}, mi número es {PHONE}."),
    ("inmobiliaria", "Inquilino: {PERSON} · Tel. {PHONE} · {EMAIL}\nInmueble: {ADDRESS}\nFianza depositada: {AMOUNT}\nObservaciones: entrega de llaves el {DATE}."),
    ("inmobiliaria", "buenas {AGENT}, te paso los datos del avalista: {PERSON2}, {ID}, vive en {ADDRESS}. cualquier cosa me dices. {PERSON.first}"),

    # ---------------- legal / administración ----------------
    ("legal", "AL JUZGADO DE PRIMERA INSTANCIA. {PERSON}, mayor de edad, con DNI {DNI} y domicilio a efectos de notificaciones en {ADDRESS}, ante el Juzgado comparece y DICE:"),
    ("legal", "Notificación del expediente {REF}. Interesado: {PERSON} ({ID}). Se le concede un plazo de diez días hábiles para presentar alegaciones."),
    ("legal", "Poder notarial otorgado por {PERSON}, con NIE {NIE}, a favor de {PERSON2}, con DNI {DNI}, para la venta del inmueble sito en {ADDRESS}."),
    ("legal", "Solicitud de empadronamiento. Solicitante: {PERSON}. Documento: {ID}. Nuevo domicilio: {ADDRESS}. Teléfono: {PHONE}. Correo: {EMAIL}."),
    ("legal", "Estimado {PERSON}: en relación con su solicitud de supresión de datos de fecha {DATE}, le confirmamos que hemos eliminado los datos asociados a {EMAIL} y al teléfono {PHONE}."),
    ("legal", "Multa de tráfico. Titular del vehículo: {PERSON}, {DNI}, {ADDRESS}. Importe: {AMOUNT}. Reducción del 50% si paga en 20 días."),

    # ---------------- formulario (form / CRM dumps) ----------------
    ("formulario", "nombre={PERSON}; dni={DNI}; tel={PHONE}; email={EMAIL}; cp_ciudad={CITY}"),
    ("formulario", "{PERSON};{ID};{PHONE};{EMAIL};{ADDRESS}"),
    ("formulario", "[CRM] Lead {REF} | {PERSON} | {COMPANY} | {PHONE} | {EMAIL} | Origen: feria Barcelona"),
    ("formulario", "Datos de facturación\n- Razón social: {COMPANY} ({CIF})\n- Persona de contacto: {PERSON}\n- Teléfono: {PHONE}\n- IBAN: {IBAN}"),
    ("formulario", "{{\"cliente\": \"{PERSON}\", \"documento\": \"{ID}\", \"telefono\": \"{PHONE}\", \"iban\": \"{IBAN}\"}}"),
    ("formulario", "Formulario de contacto web\nNombre y apellidos: {PERSON}\nCorreo electrónico: {EMAIL}\nMensaje: quiero información sobre el curso de octubre, podéis llamarme al {PHONE} por las tardes."),

    # ---------------- mensajería (chat, informal, no keywords) ----------------
    ("mensajeria", "oye te paso mi cuenta para lo de la cena: {IBAN}"),
    ("mensajeria", "{PERSON.first} me ha dado su número, apúntalo: {PHONE}"),
    ("mensajeria", "ya te mandé el {ID} por mail, mira en {EMAIL} a ver si te llegó"),
    ("mensajeria", "estoy en {ADDRESS}, el portal de al lado de la farmacia"),
    ("mensajeria", "mi madre se llama {PERSON2} y su móvil es {PHONE}, llámala tú que yo no puedo"),
    ("mensajeria", "para la reserva pon {PERSON} y el {PHONE}, son 4 personas a las {TIME}"),
    ("mensajeria", "me piden el dni para el viaje, es {DNI} no? lo tengo en el bolso pero no lo encuentro jaja"),
    ("mensajeria", "{PERSON.first}!! cuanto tiempo. ahora vivo en {CITY}, mi nuevo numero es {PHONE}"),

    # ---------------- ecommerce / entregas ----------------
    ("ecommerce", "Su pedido {ORDER} ha sido enviado. Destinatario: {PERSON}. Dirección: {ADDRESS}. El transportista le llamará al {PHONE} antes de la entrega."),
    ("ecommerce", "Devolución {REF} aceptada. Reembolsaremos {AMOUNT} en la tarjeta {CARD} en un plazo de 14 días. Gracias, {PERSON.first}."),
    ("ecommerce", "Factura {INVOICE}\nCliente: {PERSON}\nNIF: {ID}\nDirección: {ADDRESS}\nTotal: {AMOUNT}"),
    ("ecommerce", "Reseña de {PERSON.first} de {CITY}: llegó rápido y bien embalado, pero el cargador no funciona. Os dejo mi correo {EMAIL} para que me digáis algo."),
    ("ecommerce", "Incidencia de entrega: el repartidor indica que en {ADDRESS} no vive nadie con el nombre {PERSON}. Se intenta contactar en el {PHONE} sin éxito."),

    # ---------------- educación ----------------
    ("educacion", "Matrícula curso 2026-2027. Alumno: {PERSON}. Fecha de nacimiento: {DOB}. Tutor legal: {PERSON2}, DNI {DNI}, teléfono {PHONE}, correo {EMAIL}."),
    ("educacion", "Hola, soy {PERSON2}, la madre de {PERSON.first}. Mañana no podrá ir a clase porque tiene fiebre. Mi teléfono por si necesitáis algo: {PHONE}."),
    ("educacion", "Beca concedida a {PERSON} ({ID}). El importe de {AMOUNT} se ingresará en la cuenta {IBAN} antes del {DATE}."),

    ("ecommerce", "Hola, hice una compra con la tarjeta {CARD} y me han cobrado {AMOUNT} de más. El pedido es el {ORDER}. Soy {PERSON}, mi correo {EMAIL}."),
    ("mensajeria", "pásame lo de la tarjeta para reservar el hotel... vale, es la {CARD}, caduca en 09/28"),
    ("rrhh", "Recordad que {PERSON.first} aún no ha enviado su número de la Seguridad Social. Me dice por chat que es el {NSS}, comprobadlo antes de dar el alta."),

    # ---------------- negatives-heavy (few or no PII) ----------------
    ("soporte", "El pedido {ORDER} salió del almacén de {CITY} el {DATE}. La factura {INVOICE} por {AMOUNT} está disponible en su área de cliente."),
    ("banca", "Recordatorio: la cuota de {AMOUNT} se cargará el {DATE}. Referencia del contrato {REF}. Para cualquier duda, contacte con {COMPANY} (CIF {CIF})."),
    ("legal", "El expediente {REF} sigue en tramitación. La próxima audiencia es el {DATE} a las {TIME} en la sede de {CITY}."),
]
