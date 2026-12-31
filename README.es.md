# Kirothon Kit

Organiza una hackathon en tu propia cuenta de AWS: página web, inscripción de equipos, entrega de proyectos, revisor con IA, panel de jurado y publicación de resultados. Editas un archivo y ejecutas un comando.

[Read in English](README.md)

![Portada de un evento. Cinco escalones muestran el cronograma y una luz marca el momento que sigue](docs/images/home.png)

## Qué incluye

- **Página del evento** con cronograma, rúbrica y premios, en los idiomas que quieras. Ya trae español e inglés.
- **Inscripción sin cuentas.** Cada equipo recibe un código y con él entrega un repo público de GitHub.
- **Revisor con IA** en Amazon Bedrock. Lee cada repo y sugiere una nota por criterio, con los archivos que la respaldan. Nunca ejecuta el código.
- **Panel de jurado.** El ranking de la IA elige a los finalistas, las personas los califican y las notas del jurado deciden quién gana. Un admin puede cambiar a un finalista.
- **Correos de retroalimentación** que le dicen a cada equipo qué hizo bien y qué mejorar.

| Reporte de la IA y notas del jurado | Rankings |
| --- | --- |
| ![Reporte de un equipo con notas y razones](docs/images/judge.png) | ![Ranking final y ranking de la IA](docs/images/ranking.png) |

## Pruébala en tu computador

Necesitas [Python 3.11+](https://www.python.org/downloads/) y [Node.js 22.23.4+](https://nodejs.org). En Windows usa [WSL](https://learn.microsoft.com/es-es/windows/wsl/install).

```bash
git clone https://github.com/Slylem0/kirothon-kit.git
cd kirothon-kit
./kirothon demo
```

Abre http://127.0.0.1:4321/es/. Tiene nueve equipos inventados, y puedes entrar al panel como admin, jurado o staff. No usa AWS y no cuesta nada.

## Organiza tu evento

1. **Crea tu copia.** Oprime **Use this template** en GitHub y clona tu repo nuevo.
2. **Edita [`event.yaml`](event.yaml).** Ahí están el nombre, las fechas, la rúbrica, los premios, los colores y los idiomas, con comentarios. Para que la página principal salga en español, pon `default_language: es`.
3. **Revísalo** con `./kirothon check` y míralo con `./kirothon demo`.
4. **Despliégalo.** Instala [Terraform 1.9+](https://developer.hashicorp.com/terraform/install), [inicia sesión en AWS](docs/deploy.md#before-you-start) y ejecuta:

   ```bash
   ./kirothon deploy
   ./kirothon invite tu@example.com admin
   ```

Terraform muestra lo que va a crear y espera tu aprobación. Las guías detalladas están en inglés: [despliegue](docs/deploy.md), [día del evento](docs/event-day.md), [costos](docs/costs.md), [personalizar y traducir](docs/customize.md) y [privacidad](docs/privacy.md).

### Pídeselo a un agente

El repo trae instrucciones para Kiro, Claude Code, Codex y otros agentes. Ábrelo y escribe algo así:

> Configura esto para nuestra hackathon. Es el 12 de junio en Cali, en español, con equipos de hasta 5. Pregúntame lo que necesites.

El agente edita `event.yaml`, traduce los textos y revisa el resultado. Debe pedirte permiso antes de desplegar.

## Estado

Kirothon Kit es nueva. Hay pruebas automáticas de la API, del revisor (con un modelo simulado) y de la web en un navegador real, y el código de Terraform pasa la validación. **Todavía no se ha desplegado en una cuenta real de AWS.** Haz un ensayo completo antes de depender de ella y [cuéntanos qué encuentras](https://github.com/Slylem0/kirothon-kit/issues).

[Licencia MIT](LICENSE). Kirothon Kit es un proyecto independiente, sin afiliación con Amazon Web Services ni con Kiro.
