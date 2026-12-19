# Revisión sistemática (protocolo PRISMA 2020)

**Versión del documento:** 0.1 (diciembre de 2026)
**Estado:** protocolo redactado; búsqueda no ejecutada

**Título provisional:** Cuantización del estado recurrente y estabilidad en horizontes largos de modelos de espacio de estados y redes recurrentes lineales: revisión sistemática.

**Autor:** Néstor Oswaldo Vásquez Castro · **Registro previsto:** OSF (antes de iniciar el cribado)

---

## 1. Preguntas de la revisión

- **RQ1.** ¿Qué trabajos cuantizan la **recurrencia o el estado** (no solo los pesos) de SSMs o RNN lineales, y con cuántos bits?
- **RQ2.** ¿Qué **horizonte** (número de pasos) evalúan, y qué garantías (ninguna, empírica, cota determinista, cota probabilística) reportan?
- **RQ3.** ¿Qué **modos de redondeo** usan, y alguno estudia zonas muertas, ciclos límite o redondeo estocástico en la recurrencia?
- **RQ4.** ¿Qué despliegues en **hardware embebido** (MCU, FPGA, ASIC, neuromórfico) existen, y reportan energía medida y operación continua?

Las brechas de la propuesta (sección 1.4) y la limitación 11 de [limitaciones conocidas](06-limitaciones-conocidas.md) se confirman o se ajustan con las respuestas a RQ1–RQ4.

## 2. Criterios de elegibilidad

| Criterio | Inclusión | Exclusión |
|---|---|---|
| Modelos | SSM (S4, S5, Mamba, Mamba-2, LRU y similares), RNN lineales, atención lineal con estado recurrente | Transformers sin estado recurrente; RNN no lineales (LSTM/GRU) salvo que analicen la recurrencia en punto fijo |
| Intervención | Cuantización, punto fijo, aritmética entera, redondeo estocástico o análisis de longitud de palabra que **afecte la recurrencia o el estado** | Cuantización solo de pesos de proyecciones sin evaluar el estado |
| Resultados | Exactitud, error numérico, horizonte, estabilidad, recursos o energía | Sin resultados cuantitativos |
| Tipo | Artículos de revista, conferencia y preprints con resultados | Tesis no publicadas, resúmenes de una página, presentaciones |
| Periodo e idioma | 2020–2027, inglés o español | — |

## 3. Fuentes y cadenas de búsqueda

Se buscará en título, resumen y palabras clave. **Antes de usar cada cadena, verificar su sintaxis en la ayuda de la base**: las de Scopus y Web of Science siguen su sintaxis documentada; las de IEEE Xplore, ACM y arXiv se dan como cadena booleana base y deben adaptarse a su buscador avanzado.

### 3.1 Scopus

```
TITLE-ABS-KEY (
  ( "state space model*" OR "state-space model*" OR "structured state space" OR "selective scan"
    OR mamba OR "linear recurren*" OR "linear RNN*" OR "recurrent state" )
  AND
  ( quantiz* OR "fixed-point" OR "fixed point" OR "finite word*" OR "integer-only"
    OR "low-bit" OR "low precision" OR "stochastic rounding" )
  AND
  ( stabil* OR "limit cycle*" OR drift OR horizon OR streaming OR "long sequence*"
    OR embedded OR fpga OR microcontroller OR edge OR neuromorphic )
)
AND PUBYEAR > 2019
AND ( LIMIT-TO ( SUBJAREA , "COMP" ) OR LIMIT-TO ( SUBJAREA , "ENGI" ) OR LIMIT-TO ( SUBJAREA , "MATH" ) )
```

El filtro de área evita los resultados de biología que trae la palabra *mamba*.

### 3.2 Web of Science

```
TS=( ("state space model*" OR "state-space model*" OR "structured state space" OR "selective scan"
      OR mamba OR "linear recurren*" OR "linear RNN*" OR "recurrent state")
     AND (quantiz* OR "fixed-point" OR "fixed point" OR "finite word*" OR "integer-only"
      OR "low-bit" OR "low precision" OR "stochastic rounding")
     AND (stabil* OR "limit cycle*" OR drift OR horizon OR streaming OR "long sequence*"
      OR embedded OR fpga OR microcontroller OR edge OR neuromorphic) )
```
Periodo: 2020–2027. Categorías: Computer Science, Engineering Electrical Electronic.

### 3.3 IEEE Xplore, ACM Digital Library y arXiv (cadena base)

```
("state space model" OR "selective scan" OR Mamba OR "linear recurrent" OR "linear RNN")
AND (quantization OR "fixed-point" OR "integer-only" OR "low-bit" OR "stochastic rounding")
AND (stability OR "limit cycle" OR horizon OR streaming OR embedded OR FPGA OR microcontroller)
```
En arXiv: categorías cs.LG, cs.AR, eess.SP, cs.NE.

### 3.4 Búsqueda complementaria

- **Bola de nieve** hacia atrás y hacia adelante (referencias y citas) de los trabajos incluidos.
- **Clásicos de filtros digitales** (ciclos límite, cuantización aleatoria): búsqueda dirigida, fuera del periodo 2020–2027, solo como marco teórico.

## 4. Verificación de sensibilidad (obligatoria)

La búsqueda debe recuperar estos trabajos ya conocidos. Si alguno no aparece, se revisa la cadena antes de continuar:

| Trabajo | Debe aparecer en |
|---|---|
| Quamba (Chiang et al., ICLR 2025) | Scopus / arXiv |
| Quamba2 (Chiang et al., ICML 2025) | Scopus / arXiv |
| Q-S5 (Abreu et al., 2024) | arXiv |
| Quantizing Small-Scale SSMs for Edge AI (Zhao et al., 2025) | arXiv |
| QS4D (Siegel et al., 2025) | arXiv |
| FastMamba (Wang et al., 2025) | arXiv |
| LightMamba (Wei et al., 2025) | arXiv |
| eMamba (Kim et al., ACM TECS 2025) | Scopus / WoS |
| FEMBA on the Edge (Tegon et al., 2026) | arXiv |
| When Dynamic Scaling Fails (Jiang, NeurIPS 2026 WS) | OpenReview / arXiv |
| Ternary Mamba (Ganesaraja et al., 2026) | arXiv |

## 5. Proceso de selección

1. **Exportar** los resultados de cada base (RIS o BibTeX) y registrar el número de registros por base y la fecha.
2. **Eliminar duplicados** con un gestor de referencias; registrar el número eliminado.
3. **Cribado 1 (título y resumen):** aplicar los criterios de la sección 2; ante la duda, incluir.
4. **Cribado 2 (texto completo):** decisión final con motivo de exclusión codificado (E1 modelo, E2 no afecta el estado, E3 sin resultados, E4 tipo de documento).
5. **Extracción** con [`revision/plantilla_extraccion.csv`](revision/plantilla_extraccion.csv).
6. **Diagrama de flujo PRISMA 2020** con los números de cada etapa.

Si hay un segundo revisor (director o compañero), se calcula el acuerdo (kappa de Cohen) sobre una muestra del 20 % del cribado 1.

## 6. Extracción y síntesis

Campos en [`revision/plantilla_extraccion.csv`](revision/plantilla_extraccion.csv). La síntesis es narrativa y tabular (no hay metaanálisis): una tabla por RQ y un mapa de evidencia de bits de estado frente a horizonte evaluado.

**Calidad y riesgo de sesgo** (lista de verificación propia, 0–1 por ítem): código disponible; horizonte reportado; error del estado reportado, no solo la exactitud de la tarea; hardware real medido; línea base en precisión completa; más de una semilla o ejecución.

## 7. Cronograma

| Semana | Actividad |
|---|---|
| 1 | Registro en OSF; prueba de cadenas y verificación de sensibilidad |
| 2–3 | Búsqueda final, exportación y eliminación de duplicados |
| 4–7 | Cribado 1 |
| 8–10 | Cribado 2 y extracción |
| 11–12 | Síntesis, diagrama PRISMA y redacción |

## 8. Dónde se guardan los productos

| Producto | Ruta |
|---|---|
| Exportaciones de cada base (RIS/BibTeX) con fecha | `docs/revision/busquedas/AAAA-MM-DD_<base>.ris` |
| Tabla de cribado | `docs/revision/cribado.csv` |
| Extracción | `docs/revision/plantilla_extraccion.csv` |
| Diagrama PRISMA | `docs/figuras/NN-prisma.png` |
