# Enviador de CVs 📨

Aplicación local que abre una interfaz en tu navegador para enviar tu CV a muchas
empresas desde tu correo (Gmail, Outlook, Yahoo o iCloud). Incluye pausas
automáticas entre envíos y rotación de asuntos/cuerpos para reducir el riesgo de
que los correos se marquen como spam.

- **No hay que instalar librerías** (solo usa Python estándar).
- **No se sube nada a internet** salvo los correos que tú decides enviar.
- **La contraseña nunca se guarda** en disco.

---

## 1. Inicio rápido (para cualquiera, sin instalar nada)

### Opción A — Descargar el programa ya compilado (recomendado)

1. Entra en la pestaña **Releases** de este repositorio.
2. Descarga el archivo que corresponda a tu sistema:
   - **Windows** → `EnviadorDeCVs.exe`
   - **macOS** → `EnviadorDeCVs`
   - **Linux** → `EnviadorDeCVs`
3. Crea una carpeta vacía y mete ahí el archivo descargado.
4. Coloca en esa misma carpeta:
   - tu CV renombrado como `cv.pdf`
   - tu lista de correos en un archivo `mails.txt` (un correo por línea)
5. Haz doble clic en el ejecutable.

Se abrirá tu navegador con la aplicación. Rellena las 4 pestañas y pulsa **Enviar**.

> **Aviso importante la primera vez que lo abres:**
>
> - **Windows** muestra "Windows protegió tu PC": pulsa **Más información → Ejecutar de todas formas**.
> - **macOS** muestra "no se puede abrir porque proviene de un desarrollador no identificado": haz **clic derecho sobre el archivo → Abrir → Abrir**.
> - **Linux**: si no se ejecuta al doble clic, dale permiso de ejecución una vez:
>   `chmod +x EnviadorDeCVs` y vuelve a abrirlo.
>
> Esto es normal: el programa no está firmado por una empresa (firmar cuesta dinero cada año).
> Puedes ver el código fuente completo en este mismo repositorio: no hay nada oculto.
> Si no te fías del binario, usa la **Opción B**.

### Opción B — Ejecutar desde el código fuente (necesitas Python 3.9+)

1. Descarga el repositorio como ZIP y descomprímelo.
2. Coloca tu `cv.pdf` y tu `mails.txt` en la carpeta.
3. Ejecuta:
   - **macOS**: clic derecho en `iniciar.command` → Abrir. Si te dice que no tiene permisos, abre Terminal en la carpeta y ejecuta una vez `chmod +x iniciar.command`.
   - **Windows**: doble clic en `iniciar.bat`.
   - **Linux**: `chmod +x iniciar.sh && ./iniciar.sh`.
   - O directamente en la terminal: `python3 enviar_cv.py`.

---

## 2. Qué necesitas en la carpeta

Junto al ejecutable (o al `enviar_cv.py` si usas la Opción B) debe haber:

| Archivo | ¿Obligatorio? | Qué es |
|---|---|---|
| `cv.pdf` | Recomendado | Tu CV. Se adjunta a todos los correos |
| `mails.txt` | Sí | Lista de correos a los que enviar (uno por línea) |

La aplicación crea sola, cuando la usas:

| Archivo | Qué contiene |
|---|---|
| `envios_log.txt` | Registro de cada envío (fecha, correo, resultado) |
| `sesion.json` | Datos de la sesión para no tener que reescribirlos |

---

## 3. Lo que necesitas para enviar

| Requisito | Detalle |
|---|---|
| Un ordenador | macOS, Windows o Linux |
| Python 3.9 o superior | Solo si usas la Opción B. En macOS ya viene (`python3`). En Windows se descarga gratis desde [python.org](https://www.python.org/downloads/) |
| Una cuenta de correo | Gmail, Outlook/Hotmail/Microsoft 365, Yahoo o iCloud |
| Verificación en dos pasos activada | Obligatoria en el proveedor para generar la contraseña de aplicación |
| Una **contraseña de aplicación** | Se genera en la web del proveedor (ver sección 6) |
| Tu CV en PDF | Opcional pero recomendable. Colócalo como `cv.pdf` en la carpeta |

---

## 4. La interfaz, pestaña por pestaña

### Pestaña 1 — Cuenta

Aquí se configura desde qué correo se envían los mensajes.

- **Proveedor**: elige Gmail, Outlook/Hotmail/Microsoft 365, Yahoo o Apple iCloud.
  Debajo aparecerá la nota y el enlace exacto para generar la contraseña de
  aplicación.
- **Correo remitente**: tu dirección completa (p. ej. `tucorreo@gmail.com`).
- **Contraseña de aplicación**: la clave de 16 caracteres que genera tu
  proveedor. **No** es tu contraseña normal del correo.
- **Espera mínima / máxima (segundos)**: tiempo aleatorio entre un correo y el
  siguiente. Por defecto 120–300 segundos (2–5 minutos). No se recomienda bajar
  de 60 segundos.
- **Probar credenciales**: comprueba que el correo y la contraseña funcionan
  antes de empezar. Aparecerá "OK" en verde o el motivo del error en rojo.

### Pestaña 2 — Destinatarios

Aquí se ve y edita la lista de correos. Equivale a `mails.txt`.

- **Un correo por línea**: `rrhh@empresa.com`.
- **Comentarios**: todo lo que va detrás de `#` se ignora. También las líneas que
  empiezan por `#`.
- **Duplicados**: se ignoran automáticamente (sin distinguir mayúsculas).
- **Guardar mails.txt**: guarda lo que hay escrito en la caja en el archivo
  `mails.txt`.
- **Recargar mails.txt**: recarga el archivo si lo has editado por fuera.
- **Contador**: muestra cuántos correos válidos hay.

### Pestaña 3 — Mensaje

- **Asuntos**: uno por línea. Puedes poner varios; el programa los va rotando
  entre envíos. Ejemplo:
  ```
  Consulta de prácticas en empresa
  Solicitud de información sobre prácticas ASIR
  Candidatura para prácticas en administración de sistemas y ciberseguridad
  ```
- **Cuerpos**: puedes tener varias versiones del texto del correo.
  - A la izquierda ves la lista (`Cuerpo 1`, `Cuerpo 2`…).
  - Haz clic en uno para editarlo a la derecha.
  - **+ Nuevo** añade un cuerpo vacío.
  - **X Eliminar** borra el cuerpo seleccionado (siempre queda al menos uno).
- **¿Por qué variaciones?** Porque enviar 50 correos idénticos a 50 desconocidos
  es la señal número uno de spam. Rotando asuntos y cuerpos los correos son
  diferentes entre sí.
- **Rotación**: al enviar, el primer destinatario usa el asunto 1 y el cuerpo 1,
  el segundo usa el asunto 2 y el cuerpo 2, y así sucesivamente. Al llegar al
  último, vuelve a empezar.

### Pestaña 4 — Envío

- **CV adjunto (opcional)**:
  - Si eliges un archivo con el botón, se adjuntará ese PDF.
  - Si no eliges ninguno, se usará `cv.pdf` de la carpeta del programa si existe.
  - El destinatario siempre verá el archivo como `cv.pdf`, aunque tú lo hayas
    elegido con otro nombre.
- **Omitir correos ya enviados en esta sesión**: si está marcado (por defecto),
  los correos que ya recibieron tu mensaje se saltan. Útil si añades más
  destinatarios a `mails.txt` y vuelves a pulsar Enviar.
- **Enviar**: empieza el envío. Se conecta al servidor SMTP y envía uno a uno.
- **Detener**: interrumpe el envío actual de forma segura. El log dirá hasta
  dónde llegó.
- **Barra de progreso**: verde, avanza según los correos enviados.
- **Registro**: historial en vivo de la sesión (conexión, OK, errores, esperas).
  También se guarda en `envios_log.txt`.
- **Borrar sesión**: vacía la lista de "ya enviados" y borra `sesion.json`. Hazlo
  si quieres empezar de cero con los mismos destinatarios.

---

## 5. Qué ocurre al pulsar "Enviar"

1. El programa comprueba que el correo, la contraseña, los destinatarios, los
   asuntos y los cuerpos son válidos.
2. Se conecta al servidor SMTP del proveedor.
3. Envía el primer correo.
4. Espera un tiempo aleatorio entre la espera mínima y máxima.
5. Envía el siguiente, y así hasta terminar.
6. Por cada envío actualiza `sesion.json` y `envios_log.txt`.
7. Al terminar, el log muestra `FIN: X enviados, Y errores`.

Si un correo falla, se reintenta hasta 2 veces (con una pequeña espera). Si el
error es de autenticación, se detiene todo para que no sigas enviando con una
contraseña incorrecta.

---

## 6. Cómo conseguir la contraseña de aplicación

Es una clave de 16 caracteres que se genera en tu proveedor y sirve solo para
programas como este. **No es tu contraseña normal** y no se parece a ella.

### Gmail
1. Activa la verificación en dos pasos en tu cuenta de Google.
2. Entra en <https://myaccount.google.com/apppasswords>.
3. Crea una contraseña para "Correo" y cópiala (16 letras, sin espacios).

### Outlook / Hotmail / Microsoft 365
1. Activa la verificación en dos pasos.
2. Entra en <https://account.microsoft.com/security>.
3. Genera una contraseña de aplicación.
   - Si tu cuenta es personal (`@outlook.com`, `@hotmail.com`, `@live.com`,
     `@msn.com`) el programa usa `smtp-mail.outlook.com`.
   - Si es de empresa/Microsoft 365 usa `smtp.office365.com`.

### Yahoo Mail
1. Activa la verificación en dos pasos.
2. Entra en <https://login.yahoo.com/account/security>.
3. Genera una contraseña de aplicación.

### Apple iCloud
1. Activa la verificación en dos pasos en tu Apple ID.
2. Entra en <https://appleid.apple.com>.
3. En "Seguridad" → "Contraseñas específicas de app" genera una.
4. Te dará un formato `xxxx-xxxx-xxxx-xxxx`. Puedes pegarlo con o sin guiones;
   el programa lo limpia.

> Si tu proveedor no aparece o tu empresa tiene un SMTP propio, avísame y se
> añade.

---

## 7. Límites de envío y buenas prácticas

| Proveedor | Límite aproximado (cuenta personal) |
|---|---|
| Gmail | 500 correos/día |
| Apple iCloud | 1.000 correos/día |
| Outlook personal | 300 correos/día |
| Yahoo | ~500 correos/día |

Además de los límites:

- **Respeta las pausas** (2–5 minutos por defecto). No las bajes si no estás
  seguro.
- **Personaliza** los asuntos y los cuerpos. Cuantas más variantes, mejor.
- **Envía solo candidaturas reales**. No compres listas de correos ni envíes a
  empresas que no tienen relación con tu perfil: además de ser spam, puede
  incumplir el RGPD/LSSI.
- **No compartas** tu contraseña de aplicación ni la subas nunca a GitHub.

---

## 8. Preguntas frecuentes y problemas comunes

**No se abre el navegador automáticamente.**
Copia la URL que muestra la terminal (`http://127.0.0.1:8765/`) y pégala en
Safari, Chrome o Firefox.

**Dice que el puerto está ocupado.**
El programa prueba automáticamente los puertos 8765–8789. Si aun así falla,
cierra otra ventana del programa que tengas abierta.

**"Fallo de autenticación".**
Revisa que:
- Hayas activado la verificación en dos pasos.
- Estés usando la **contraseña de aplicación** (16 caracteres), no tu contraseña
  normal.
- El proveedor seleccionado sea el correcto.
- El correo esté bien escrito.

**"La contraseña debe tener 16 caracteres".**
Borra los espacios. En iCloud también puedes borrar los guiones.

**No quiero que se guarde nada de mi sesión.**
Pulsa "Borrar sesión" al terminar o borra `sesion.json` de la carpeta.

**¿Se guarda mi contraseña?**
No. Solo vive en memoria mientras el programa está abierto. Nunca se escribe en
disco ni se envía a ningún sitio que no sea el servidor SMTP de tu proveedor.

**¿Puedo usar el programa desde el móvil u otro ordenador?**
No. La interfaz solo escucha en `127.0.0.1` (tu propio ordenador). Es una medida
de seguridad: nadie más en tu red puede acceder.

**He cerrado la terminal a mitad del envío.**
Se detiene el envío. Al volver a abrir el programa se recuperan los datos de la
sesión y los correos ya enviados; puedes continuar donde lo dejaste.

**¿Cuánto tarda?**
Con la espera por defecto (2–5 minutos), unos 38 correos tardan unas 2 horas y
media. Puedes dejarlo corriendo y hacer otras cosas.

**macOS no me deja abrir `iniciar.command`.**
Haz clic derecho sobre el archivo → Abrir → Abrir. Si sigue sin dejarte, abre
Terminal en la carpeta y ejecuta:
```bash
chmod +x iniciar.command
./iniciar.command
```

**Windows no reconoce `python`.**
Instala Python desde <https://www.python.org/downloads/> y marca "Add Python to
PATH" durante la instalación. O usa `iniciar.bat`, que prueba varias formas de
arrancar Python automáticamente.

---

## 9. Archivos de la carpeta

| Archivo | Se crea solo | Contiene datos personales |
|---|---|---|
| `enviar_cv.py` | No | No |
| `iniciar.command` / `iniciar.bat` / `iniciar.sh` | No | No |
| `mails.txt` | No | Sí (lista de correos) |
| `cv.pdf` | No | Sí (tu CV) |
| `envios_log.txt` | Sí | Sí (destinatarios y resultados) |
| `sesion.json` | Sí | Sí (remitente, asuntos, cuerpos, enviados) |
| `README.md` | No | No |
| `.gitignore` | No | No |
| `.github/workflows/build.yml` | No | No |

El archivo `.gitignore` ya excluye `cv.pdf`, `envios_log.txt` y `sesion.json`
para que no se suban a GitHub por accidente.

---

Hecho con cariño para ayudar a encontrar prácticas. Cualquier duda, abre un
*issue* o pregúntame.