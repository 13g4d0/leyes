# Redes y supervivencia de las leyes dominicanas

Réplica, con leyes de la República Dominicana, del análisis de @TheLatentNode sobre leyes uruguayas.

```sh
./bajar.sh fuentes      # ~1 GB; clona las seis fuentes en los commits usados aquí
./correr.sh fuentes     # ~2 min; necesita python3 y pdftotext (poppler-utils)
```

## Datos

2.321 leyes, 9.107 decretos, 6.883 resoluciones y 1.320 sentencias. Si una norma está en varias fuentes, manda la primera:

| Fuente | Qué aporta |
|---|---|
| [lexifina/dominican-republic-law](https://github.com/lexifina/dominican-republic-law) | 1.229 leyes, 4.052 decretos, 676 resoluciones |
| [LawCodex/do](https://github.com/LawCodex/do) | 1.075 leyes y 6.207 resoluciones de 1991-2023, de los tomos de la Gaceta Oficial |
| [ley-do/ley.do](https://github.com/ley-do/ley.do) | 10 leyes y 5.055 decretos de 2016-2026 |
| [Angelrmatoz/lexrd-app](https://github.com/Angelrmatoz/lexrd-app), [laamigra-max/Leyes-RD-Bot](https://github.com/laamigra-max/Leyes-RD-Bot) | 7 leyes sueltas en PDF (136-03, 183-02, 126-02, 50-88...) |
| [lexifina/dominican-republic-law-caselaw](https://github.com/lexifina/dominican-republic-law-caselaw) | 1.320 sentencias del TC y el TSE, solo como origen de citas |

A diferencia de IMPO, los textos están **como se promulgaron**: no hay historial de modificaciones por artículo. Aquí se
reconstruye leyendo lo que cada ley dice que modifica o deroga. Este repositorio publica tablas derivadas, no los textos.

| Paso | Qué hace |
|---|---|
| `src/01_corpus.py` | Une las fuentes: metadatos y textos |
| `src/separar.py` | Separa las normas que un archivo de LawCodex trae pegadas, y sus artículos |
| `src/02_extraer.py`, `src/referencias.py` | Citas, modificaciones y derogaciones, con la frase que las prueba (`datos/eventos.csv`, columna `evidencia`) |
| `src/validar.py` | Exhaustividad contra la DGII y cobertura del corpus |
| `src/03_redes.py` | Grafos por período, centralidades, GEXF para Gephi |
| `src/04_supervivencia.py` | Kaplan-Meier y Cox |

## Qué tan fiable es

- **Extractor:** detecta 319 de las 330 marcas "(Modificado por la Ley X)" que la DGII puso en el Código Tributario y la Ley
  479-08 (97 %). Es una cifra optimista: las reglas se ajustaron mirando esos fallos, y 274 marcas son de una sola ley, la 31-11
  (en las demás: 51 de 56).
- **Dos copias independientes:** en 438 leyes que están en lexifina y en LawCodex, el extractor saca 1.214 y 1.181 cambios; 1.151 son iguales.
- **Cobertura del corpus:** proporción de las leyes modificadoras citadas por terceros que está en el corpus:

  | 1940-62 | 1963-77 | 1978-84 | 1985-96 | 1997-2001 | 2002-03 | 2004-10 | 2011-26 |
  |---|---|---|---|---|---|---|---|
  | 17 % | 7 % | 21 % | 33 % | 100 % (13) | 0 % (de 4) | 88 % (de 33) | 88 % (de 50) |

  **Por eso la supervivencia empieza en 2004**: LawCodex no tiene los tomos de 2002 y 2003. `cox_1997.csv` y `cox_2011.csv`
  repiten los modelos con otras ventanas.
- Las modificaciones que faltan hacen que las leyes parezcan **más** duraderas de lo que son.

## Decisiones

- La fecha es el trailer `In-force`; la del commit se recorta a 1970 en las leyes antiguas.
- Más de 300 archivos de LawCodex contienen varias leyes seguidas; se cortan por encabezado, firma y fórmula del Congreso. La
  fecha de las leyes así recuperadas se lee del texto: en 190 de 197 comprobables difiere 30 días o menos de la de lexifina.
- "La referida Ley 137", sin año, toma el año que el mismo texto le da a ese número (137-11).
- No se publican los títulos de las resoluciones de LawCodex: muchas son contratos con particulares.
- "Ley núm.17607, del 17 de julio de 2007" es la 176-07: se repara el guion perdido.
- "Transcurridos los plazos fijados en el Código Civil" es fórmula de vigencia, no cita. Sin este filtro, el Código Civil
  salía como la norma más citada.
- Derogar un párrafo cuenta como modificación parcial del artículo. Derogar "en cuanto sea contraria" no cuenta como derogación total.
- `leyes/2023/ley-659-2023` del corpus es en realidad la Ley 4-23; se corrige.
- Los textos consolidados (Código Tributario, Ley 479-08) son nodos, pero no se extraen citas de ellos.
- Las citas incluyen los "Vistos": miden invocación formal, no dependencia jurídica.
- Los errores estándar del modelo A se agrupan por ley modificadora: 110 finales vienen de un solo acto (Ley 97-25).

## Límites

- En el modelo A2 (112 eventos), 37 son del Código Tributario. Sin él (A4), el efecto "fiscal" baja de 5,1 a 2,5 y con la ventana
  de 1997 deja de ser significativo.
- "Más artículos tocados, menos recambio" puede ser solo el peso de unas pocas grandes reformas.
- Las categorías "simbólica o particular" y "fiscal" salen de palabras del título.
- En los modelos B el efecto de "presupuesto" y "simbólica" no es constante en el tiempo (`p_prop_riesgos`): léase como promedio.
- Las sentencias son una muestra, no toda la jurisprudencia: la mayoría de las del TC son de 2020-2022.

## Licencia

- **Código** (`src/`, `tests/`, `bajar.sh`, `correr.sh`) y este README: [MIT](LICENSE).
- **Datos y resultados** (`datos/`, `salidas/`): [CC0 1.0](LICENSE-DATOS), dominio público.

Los textos legales de origen son documentos oficiales, publicados en la Gaceta Oficial y por la Consultoría Jurídica del Poder
Ejecutivo. Las compilaciones son de los proyectos enlazados arriba (lexifina: CC0; ley.do: MIT; lexrd-app: ver su LICENSE; LawCodex y Leyes-RD-Bot no declaran licencia).
Solo la Gaceta Oficial impresa es fehaciente.
