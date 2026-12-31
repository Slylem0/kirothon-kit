<img src="docs/images/hero.gif" alt="Página de inicio de un evento llamado Kirothon Demo. El fantasma de Kiro pasa junto al título gigante y comprime sus letras" width="100%">

# Kirothon Kit

**Todo lo que tu comunidad necesita para hacer una hackathon con Kiro, en tu propia cuenta de AWS.** Página, inscripciones, entregas, una IA que lee cada repo, panel del jurado y resultados publicados. Editas un archivo y ejecutas un comando.

[Read in English](README.md) | [Prueba la demo](#try) | [Lee el caso de uso](docs/case-study.es.md) | [Mira el evento original](https://awsunivalle.dev/kirothon) | [Versiones](https://github.com/Slylem0/kirothon-kit/releases)

<a id="ran"></a>
<h2><img src="docs/images/titles/ran-es.png" alt="Ya se usó de verdad" height="36"></h2>

Kirothon Kit nace de la plataforma de la **[Kirothon Univalle 2026](https://awsunivalle.dev/kirothon)**, en Tuluá, Colombia. En una tarde se inscribieron 27 equipos y 13 entregaron un proyecto recién construido. La IA revisó los 13, y 8 equipos usaron su informe para mejorar y volver a entregar.

<a href="docs/case-study.es.md"><img src="docs/images/teams-es.png" alt="27 equipos inscritos, 13 entregaron proyecto, 5 llegaron a la final y 3 subieron al podio" width="100%"></a>

Un equipo pasó de 26 a 67 puntos, de los 85 que califica la IA, entre su primera y su última entrega. [El caso de uso](docs/case-study.es.md) tiene los números, los proyectos, lo que falló y lo que cambiamos por eso.

<a id="get"></a>
<h2><img src="docs/images/titles/get-es.png" alt="Qué incluye" height="36"></h2>

- **Una página con carácter.** Horario, rúbrica y premios, en los idiomas que quieras. Trae inglés y español, y modo oscuro.
- **Inscripción sin cuentas.** Cada equipo recibe un código y con él entrega un repo público de GitHub.
- **Una IA que revisa.** Sugiere un puntaje por criterio y dice qué archivos lo sustentan. Nunca ejecuta el código.
- **Un jurado con la última palabra.** La IA elige a los finalistas, las personas los califican, y solo los puntajes del jurado deciden a los ganadores.
- **Un panel en vivo.** Muestra cuánto falta, cuántos equipos van en cada paso y qué necesita atención. El equipo organizador entra con un botón que le llega por correo.
- **Retroalimentación para cada equipo.** Un correo les dice qué hicieron bien y qué mejorar.

<img src="docs/images/home-es.png" alt="Horario, descripción y rúbrica de un evento. El momento actual es el más ancho, y cada criterio es tan ancho como su peso" width="100%">

| El jurado califica con el informe de la IA al lado | Las clasificaciones |
| --- | --- |
| ![La pantalla donde califica el jurado en modo oscuro, junto al informe de la IA sobre el proyecto](docs/images/judge-es.png) | ![Clasificación final y clasificación de la IA](docs/images/ranking-es.png) |
| **El evento, en vivo** | **Cómo entra el equipo** |
| ![Resumen en modo oscuro: cuenta regresiva, equipos en cada paso y lo que necesita atención](docs/images/overview-es.png) | ![Página de ingreso con los tres pasos para entrar](docs/images/sign-in-es.png) |

<a id="try"></a>
<h2><img src="docs/images/titles/try-es.png" alt="Pruébalo ya" height="36"></h2>

Necesitas [Python 3.11+](https://www.python.org/downloads/) y [Node.js 22.23.4+](https://nodejs.org). En Windows, usa [WSL](https://learn.microsoft.com/windows/wsl/install).

```bash
git clone https://github.com/Slylem0/kirothon-kit.git
cd kirothon-kit
./kirothon demo
```

Abre http://127.0.0.1:4321/es/. Tiene nueve equipos inventados, y puedes entrar al panel como admin, jurado o staff. No usa AWS ni cuesta nada.

<a id="make"></a>
<h2><img src="docs/images/titles/make-es.png" alt="Hazlo tuyo" height="36"></h2>

1. **Saca tu copia.** Pulsa **Use this template** en GitHub y clona tu nuevo repo.
2. **Edita [`event.yaml`](event.yaml).** Ahí están el nombre, las fechas, la rúbrica, los premios, los colores, la mascota y los idiomas, con comentarios.
3. **Revísalo** con `./kirothon check` y míralo con `./kirothon demo`.
4. **Súbelo.** Instala [Terraform 1.9+](https://developer.hashicorp.com/terraform/install), [inicia sesión en AWS](docs/deploy.md#before-you-start) y ejecuta:

   ```bash
   ./kirothon deploy
   ./kirothon invite tu@example.com admin
   ```

Terraform muestra lo que va a crear y espera tu aprobación. [La guía de despliegue](docs/deploy.md) explica cómo usar tu dominio, activar el correo y actualizar. Cuando se acerque la fecha, sigue [la guía del día del evento](docs/event-day.md). Las guías están en inglés.

### O pídeselo a Kiro

El repo trae instrucciones para Kiro y otros agentes. Ábrelo y escribe algo así:

> Prepara esto para nuestra hackathon. Es el 12 de junio en Bogotá, en español, con equipos de hasta 5. Pregúntame lo que te falte.

El agente edita `event.yaml`, traduce los textos y revisa el resultado. Debe preguntarte antes de subir algo a AWS.

<a id="ai"></a>
<h2><img src="docs/images/titles/ai-es.png" alt="Elige dónde corre la IA" height="36"></h2>

Lo decides con dos líneas de `event.yaml`.

| Dónde | Te sirve para | Quién te cobra |
| --- | --- | --- |
| **AWS, con Bedrock** (por defecto) | No tener que cuidar nada durante el evento | AWS, unos 10 centavos de dólar por revisión |
| **AWS, con la API de tu proveedor** | Usar la cuenta de Anthropic que ya tienes, o cualquier servicio compatible con el formato de OpenAI | Tu proveedor |
| **Tu computador, con Kiro CLI** | Usar los créditos de tu plan de Kiro | Tu plan de Kiro |
| **Tu computador, con un modelo local** | Que el código no salga de tu máquina, si puede correr un modelo grande | Nadie |

Con las dos últimas, las entregas esperan en una cola hasta que ejecutes `./kirothon evaluate --watch`. [Compara las opciones y configura la tuya](docs/evaluator.md#choose-where-it-runs).

<a id="how-it-works"></a>
<h2><img src="docs/images/titles/how-es.png" alt="Cómo funciona" height="36"></h2>

```mermaid
flowchart LR
  people([Equipos y staff]) --> cdn[CloudFront]
  cdn --> web[(S3: página)]
  cdn --> api[API Gateway + Lambda]
  staff[Cognito: cuentas del staff] -. valida la sesión .-> api
  api <--> db[(DynamoDB)]
  api -- inicia una revisión --> build[Evaluador: CodeBuild o tu computador]
  build -- lee el repo --> github[GitHub]
  build -- pide puntajes --> ai[Bedrock o el proveedor que elijas]
  build -- guarda el informe --> db
  api -- retroalimentación --> ses[SES]
```

No hay servidores que mantener y casi todo se paga por uso. Mira los [costos](docs/costs.md).

| Comando | Qué hace |
| --- | --- |
| `./kirothon check` | Busca errores en `event.yaml` |
| `./kirothon demo` | Corre todo en tu computador, sin AWS |
| `./kirothon review REPO` | Prueba la IA con un repo. Con `--no-ai` ves solo los datos, gratis |
| `./kirothon deploy` | Crea o actualiza todo en AWS |
| `./kirothon invite CORREO ROL` | Crea una cuenta de staff: `admin`, `jury` o `staff` |
| `./kirothon password CORREO` | Crea una contraseña temporal para quien perdió la suya |
| `./kirothon evaluate` | Revisa en tu computador los equipos que esperan |
| `./kirothon key` | Guarda en AWS, cifrada, la clave API de tu proveedor de IA |
| `./kirothon destroy` | Borra todo de AWS |

Más detalle, en inglés: [arquitectura](docs/architecture.md), [evaluador](docs/evaluator.md), [personalizar y traducir](docs/customize.md), [privacidad](docs/privacy.md).

<a id="status"></a>
<h2><img src="docs/images/titles/status-es.png" alt="Estado" height="36"></h2>

Las pruebas automáticas cubren la API, el evaluador (con un modelo simulado) y la página en un navegador real.

El 31 de diciembre de 2026 también ensayamos dos eventos enteros en una cuenta real de AWS: despliegue, inscripciones, entregas, evaluaciones con IA en Bedrock, notas del jurado y resultados publicados. Esos ensayos y un tercero también mostraron que:

- **Aguanta tráfico**: 3.657 peticiones en 40 segundos, 400 de ellas inscripciones, sin ningún error.
- **El gasto de IA tiene un tope**: con un límite de 4 evaluaciones, el quinto equipo pudo entregar y su evaluación esperó a un admin.
- **El equipo organizador entra con el botón** del correo de invitación.
- **Los correos de retroalimentación llegan**, si verificas tu propio dominio. Con solo una dirección de la universidad verificada, Gmail los rechazó, así que `deploy` ahora te avisa.

Falta probar: **evaluaciones reales con la API de Anthropic o Kiro CLI**, y el modelo que viene por defecto, porque usamos Sonnet 4.6. Haz tu propio ensayo antes de depender de ella y [cuéntanos lo que encuentres](https://github.com/Slylem0/kirothon-kit/issues).

<a id="contribute"></a>
<h2><img src="docs/images/titles/contribute-es.png" alt="Contribuye" height="36"></h2>

Traducir es la forma más fácil de empezar: copia `locales/en.json` y tradúcelo. [CONTRIBUTING.md](CONTRIBUTING.md) explica cómo correr las pruebas. Para problemas de seguridad, mira [SECURITY.md](SECURITY.md).

<a id="who"></a>
<h2><img src="docs/images/titles/who-es.png" alt="Quiénes lo hicieron" height="36"></h2>

Creado por [Pablo Nicolás Marín](https://github.com/Slylem0), con la ayuda de [Juan Manuel Hoyos](https://github.com/juanhcode).

<a id="license"></a>
<h2><img src="docs/images/titles/license-es.png" alt="Licencia" height="36"></h2>

El código tiene [licencia MIT](LICENSE). El fantasma de Kiro no: Kirothon Kit lo usa con permiso del equipo de Kiro, así que [pídeles permiso](web/public/kiro.LICENSE.txt) antes de usarlo en tu evento, o pon `mascot: ""`. Es un proyecto de la comunidad, no un producto oficial de Amazon Web Services ni de Kiro.
