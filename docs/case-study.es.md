# Caso de uso: Kirothon Univalle 2026

[Mira la página del evento](https://awsunivalle.dev/kirothon).

[Read in English](case-study.md)

El sábado 19 de diciembre de 2026, el AWS Student Builder Group de la Universidad del Valle, en Tuluá, Colombia, hizo la que sus organizadores describen como la primera Kirothon del país, con el respaldo de Kiro. Equipos de una a tres personas tuvieron una tarde, de 2 a 7 p. m., para construir lo que quisieran con Kiro. Unos estaban en la sala y otros en línea.

El grupo construyó su propia plataforma para ese día. Kirothon Kit es esa plataforma, reescrita para que la use cualquier otra comunidad.

## Los números

![27 equipos inscritos, 13 entregaron proyecto, 5 llegaron a la final y 3 subieron al podio](images/teams-es.png)

| | |
| --- | --- |
| Personas registradas | 80: 52 presenciales y 28 en línea |
| Personas que seguían en línea después de una hora | 22 |
| Proyectos revisados por la IA | 13 de 13 |
| Informes que escribió | 26, porque 8 equipos mejoraron su proyecto y lo volvieron a entregar |
| Jurados en la final | 3 |
| Puntaje ganador | 83 de 100 |
| Premios | 4.000 créditos de Kiro, repartidos entre 11 personas |

Los datos salen de los registros de la plataforma y de la asistencia de la llamada. Los de inscripción y premios son de los organizadores.

## Qué construyeron

- **Almuerzos donados.** Estudiantes donan almuerzos del campus y otros los reclaman con un código QR.
- **Cloud Royale.** Un battle royale en 3D, en el navegador, para aprender conceptos de la nube.
- **Tachón.** Oculta los datos sensibles de un documento antes de compartirlo.
- **Guardian.** Un agente en Amazon Bedrock AgentCore que vigila la seguridad y los costos de una cuenta de AWS. Ganó las dos menciones especiales: Mejor Uso de Kiro y Mejor Pitch.

## Cómo se comportó la plataforma

**Todos los proyectos recibieron su informe.** Una revisión normal tardó entre 2 y 4,5 minutos. Una falló porque el repo demoró más de 90 segundos en descargarse, y se revisó después.

**Los equipos usaron el informe para mejorar.** Ocho de los 13 volvieron a entregar, uno de ellos seis veces. Tres equipos pasaron de 26 a 67, de 17 a 59 y de 51 a 61, sobre los 85 puntos que podía dar la IA. Los otros 15 eran del pitch.

**La IA redujo la lista y las personas eligieron a los ganadores.** Después de las últimas entregas, siete equipos estaban entre 61 y 67 puntos. Es una diferencia muy pequeña para decidir solo con el repo, así que tres jurados vieron a los cinco finalistas y los calificaron.

## Qué cambiamos por lo que pasó

| Qué pasó | Qué hace Kirothon Kit |
| --- | --- |
| Las revisiones corrían en el computador de un organizador, que debía quedar encendido | Corren en AWS por defecto. Tu computador sigue siendo una opción |
| Una tarea que debía iniciar revisiones cada 5 minutos se activó dos veces en toda la tarde | Cada entrega inicia su propia revisión |
| Los primeros puntajes quedaron casi empatados | Solo los puntajes del jurado deciden la clasificación final |
| La rúbrica, las fechas y los textos estaban repartidos por el código | Están en `event.yaml` y en `locales/` |

## Qué no medimos

No comparamos los puntajes de la IA con los de una persona que leyera todos los repos, así que no podemos decir qué tan precisa fue. Tampoco encuestamos a los equipos.
