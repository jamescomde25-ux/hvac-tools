# Protocolo de prueba de campo — HVAC Tools (actualizado 18-dic-2026 para `aaafc60`: 13 calculadoras y diagnóstico modular)

**Versión a probar:** `release/1.0-candidate` `614e914` (archivo `HVAC_Tools_v1.0_final.html`).
**Objetivo:** confirmar con técnicos reales, en restaurantes reales, que la aplicación se entiende, se usa sin ayuda en el celular y da resultados coherentes con las mediciones. Es el requisito 7 de la lista para la 1.0 (sección 10.3 de `AUDITORIA_CLAUDE.md`).
**Responsable:** James. **Duración sugerida:** 1 a 2 visitas por técnico.

## 1. Preparación
- **Participantes:** 3 técnicos, idealmente uno nuevo y uno experimentado, con su celular de trabajo (al menos uno Android y uno iPhone).
- **Instalación:** abrir `HVAC_Tools_v1.0_final.html` en el navegador del celular y guardarlo como acceso directo. Funciona sin internet.
- **Instrumentos:** anemómetro, cinta métrica, pinza amperimétrica y termómetro. Anote el modelo y la fecha de calibración de cada uno.
- **Aviso al técnico:** los resultados son de apoyo técnico. No se modifican poleas, RPM ni equipos solo con lo que diga la aplicación.

## 2. Tareas (sin ayuda; anotar el tiempo y las dudas)
| # | Tarea | Qué se verifica | Criterio de éxito |
|---|---|---|---|
| T1 | Medir el caudal de una campana o rejilla de extracción con 4 o 9 puntos (01 Caudal) | Entiende las dimensiones interiores, los puntos y el esquema | Lo completa en < 5 min; el caudal es razonable frente a la ficha o al diseño |
| T2 | Pasar el caudal a «12 Caudal requerido de campana» y medir la longitud de la campana | Transferencia y factor de referencia | Interpreta «Déficit/Excedente» correctamente con sus palabras |
| T3 | Hacer un levantamiento: PDV, 2 ítems de cálculo, 1 diagnóstico y guardar | Flujo de «Registro de campo» | El informe queda guardado y aparece en «Informes e historial» |
| T4 | Marcar una medición «Antes» y otra «Después» del mismo equipo | Comparativo | Lee bien la diferencia en CFM y en % |
| T5 | Imprimir o generar el PDF del informe **en el celular** | Impresión (S-2b, **verificar en iPhone**) | El PDF muestra solo el informe, no la app completa |
| T6 | Exportar el informe JSON y abrirlo en otro celular | Intercambio de datos | Se importa sin errores |
| T7 | Calcular kVA, kW y A de un motor con datos de placa (11) | Lectura de placa | Resultado coherente con la medición de la pinza |
| T8 | Comparar el consumo de un equipo actual y uno propuesto (10 Energía) | Comprensión del ahorro | Explica el ahorro mensual y la recuperación |
| T9 | Escribir a propósito «1.500» en un campo | Aviso de separador de miles | Entiende el aviso y corrige a «1500» |
| T10 | Diagnóstico modular de una cocina real: 1 sistema de extracción (campana con filtros, Ak de ficha) y 1 de inyección (rejilla o difusor de 4 vías), eligiendo **una** fuente de caudal por sistema | Una sola fuente por sistema, Ak, lecturas repetibles | El balance coincide con el criterio del técnico; entiende que las otras mediciones son solo verificación cruzada |
| T11 | Registrar la parte eléctrica trifásica de un extractor (V12/V23/V31 e I1/I2/I3 con pinza) | Tensiones entre líneas y avisos NEMA | Interpreta el % de desbalance y el aviso |
| T12 | Dimensionar en 03 un ducto con relación 2:1 y evaluar el ducto existente del local | Relación, modos de ancho/alto fijo, % de área existente | Lee bien la advertencia de área insuficiente |
| T13 | Predimensionar en 13 un local pequeño con 1 campana lineal de tabla en CFM/ft | Conversión CFM/ft → CFM/m, reposición, trayectos | Ingresa la tasa convertida correctamente (×3,28084) y reconoce que el resultado **no es un diseño certificado** |

## 3. Registro por tarea
Para cada técnico y tarea: tiempo · ¿necesitó ayuda? (sí/no, en qué) · resultado de la app · valor de referencia (ficha, diseño o segundo instrumento) · comentario textual del técnico.

## 4. Criterios para aprobar la publicación
- Al menos **11 de 13 tareas** completadas sin ayuda por cada técnico, con T10 y T13 entre las completadas.
- **Ningún resultado incoherente** que no se explique por la medición. Si aparece alguno, se reporta en el PR #1 con los datos de entrada y la captura de pantalla.
- **T5 verificada en un iPhone real.**
- Las dudas recurrentes (las mismas en 2 o más técnicos) se convierten en mejoras de texto para la 1.0 o la 1.1.

## 5. Cómo reportar
Un comentario en el PR #1 por técnico con la tabla de la sección 3. Las capturas de pantalla se adjuntan al comentario. Claude verifica cualquier resultado reportado como incoherente recalculándolo de forma independiente.

## 6. Después de la prueba
1. Revisión de las fórmulas y los valores iniciales por un ingeniero mecánico con matrícula, con este protocolo y `AUDITORIA_CLAUDE.md` como insumo.
2. Aprobación de James para publicar en `main`.
3. Claude verifica que `main:index.html` sea idéntico a la versión aprobada.
