# Redes y supervivencia de las leyes dominicanas

Réplica, con leyes de la República Dominicana, del análisis de @TheLatentNode sobre leyes uruguayas.

```sh
git clone https://github.com/lexifina/dominican-republic-law     # historia completa: las fechas salen de los commits
./correr.sh ./dominican-republic-law
```

## Datos

[lexifina/dominican-republic-law](https://github.com/lexifina/dominican-republic-law), commit `d0650de`: 1.229 leyes,
4.052 decretos y 676 resoluciones (1932 a diciembre de 2026). Textos oficiales de dominio público; historia y tablas CC0.
A diferencia de IMPO, los textos están **como se promulgaron**: no hay historial de modificaciones por artículo. Aquí se
reconstruye leyendo lo que cada ley dice que modifica o deroga.

| Paso | Qué hace |
|---|---|
| `src/01_corpus.py` | Metadatos y textos desde el clon |
| `src/02_extraer.py`, `src/referencias.py` | Citas, modificaciones y derogaciones, con la frase que las prueba (`datos/eventos.csv`, columna `evidencia`) |
| `src/validar.py` | Exhaustividad contra la DGII y cobertura del corpus |
| `src/03_redes.py` | Grafos por período, centralidades, GEXF para Gephi |
| `src/04_supervivencia.py` | Kaplan-Meier y Cox |

## Qué tan fiable es

- **Extractor:** detecta 300 de las 309 marcas "(Modificado por la Ley X)" que la DGII puso en el Código Tributario y la Ley
  479-08 (97 %). Es una cifra optimista: las reglas se ajustaron mirando esos fallos, y 274 de las 309 marcas son de una sola ley, la 31-11 (en las demás: 32 de 35).
- **Cobertura del corpus:** de las leyes modificadoras que citan terceros, está el 82 % de las de 2011-2026 (31 de 38),
  pero solo entre 0 % y 17 % de las anteriores. **Por eso la supervivencia empieza en 2011.** Las redes de 1940-1962 y
  1978-1984 son parciales, y no hay casi nada de 1963-1977 y 1985-2010.
- Las modificaciones que faltan hacen que las leyes parezcan **más** duraderas de lo que son.

## Decisiones

- La fecha es el trailer `In-force`; la del commit se recorta a 1970 en las leyes antiguas.
- "Ley núm.17607, del 17 de julio de 2007" es la 176-07: se repara el guion perdido.
- "Transcurridos los plazos fijados en el Código Civil" es fórmula de vigencia, no cita. Sin este filtro, el Código Civil
  salía como la norma más citada.
- Derogar un párrafo cuenta como modificación parcial del artículo. Derogar "en cuanto sea contraria" no cuenta como derogación total.
- `leyes/2023/ley-659-2023` del corpus es en realidad la Ley 4-23; se corrige.
- Los textos consolidados (Código Tributario, Ley 479-08) son nodos, pero no se extraen citas de ellos.
- Las citas incluyen los "Vistos": miden invocación formal, no dependencia jurídica.
- Los errores estándar del modelo A se agrupan por ley modificadora: 110 finales vienen de un solo acto (Ley 97-25).

## Límites

El modelo A2 tiene 32 eventos para 4 covariables: es exploratorio. El efecto "más artículos tocados, menos recambio" puede ser
solo el peso de dos o tres grandes reformas. Las categorías "simbólica" y "fiscal" salen de palabras del título.

## Licencia

- **Código** (`src/`, `tests/`, `correr.sh`) y este README: [MIT](LICENSE).
- **Datos y resultados** (`datos/`, `salidas/`): [CC0 1.0](LICENSE-DATOS), dominio público.

Los textos legales de origen son documentos oficiales de dominio público, publicados por la Consultoría Jurídica del Poder
Ejecutivo; el corpus es de [lexifina/dominican-republic-law](https://github.com/lexifina/dominican-republic-law) (historia y
tablas CC0). Solo la Gaceta Oficial impresa es fehaciente.
