# Anexo 2. Formulario

Este apartado reúne los desarrollos matemáticos trasladados desde el cuerpo de la memoria, con sus definiciones y procedimientos originales. Cada entrada conserva la numeración de la memoria y dispone de un anclaje para enlazarla desde su punto de aplicación. Los símbolos aislados del texto no se numeran como fórmulas.

<a id="formula-f1"></a>

## F.1. Retorno diario simple

Mide la variación proporcional del precio entre dos sesiones consecutivas.

```math
r_t = \frac{P_t}{P_{t - 1}} - 1
```

Pₜ es el precio de cierre ajustado en la sesión t y Pₜ₋₁ el de la sesión anterior. Un retorno positivo indica una subida y uno negativo una bajada.

<a id="formula-f2"></a>

## F.2. Estimación de volatilidad EWMA

Estima la volatilidad mediante una media exponencialmente ponderada de los retornos diarios al cuadrado, bajo el supuesto de media nula.

<a id="formula-f2-1"></a>

### F.2.1. Actualización recursiva de la varianza

```math
v_t = \lambda v_{t - 1} + (1 - \lambda)r_t^2
```

<a id="formula-f2-2"></a>

### F.2.2. Inicialización de la varianza

```math
v_{t_0} = r_{t_0}^2
```

<a id="formula-f2-3"></a>

### F.2.3. Obtención de la volatilidad diaria

```math
\sigma_t = \sqrt{v_t}
```

<a id="formula-f2-4"></a>

### F.2.4. Escalado de la volatilidad al horizonte H

```math
\sigma_{t,H} = \sigma_t\sqrt{H}
```

vₜ es la varianza estimada, rₜ el retorno diario y λ el factor de persistencia, comprendido entre cero y uno. La inicialización utiliza el primer retorno disponible al cuadrado; σₜ es la raíz de la varianza. El escalado por √H aproxima la volatilidad de H sesiones bajo ausencia de autocorrelación y varianza diaria constante durante ese horizonte.

<a id="formula-f3"></a>

## F.3. Retorno futuro simple

Mide la variación proporcional del precio desde el instante de referencia hasta el final de un horizonte futuro.

```math
R_{t,H} = \frac{P_{t + H}}{P_t} - 1
```

Pₜ es el precio inicial, Pₜ₊H el precio al cabo de H sesiones y Rₜ,H el retorno simple de ese intervalo.

<a id="formula-f4"></a>

## F.4. Normalización del retorno futuro

Expresa el retorno futuro en unidades de volatilidad estimada, lo que permite comparar movimientos de precios con diferentes niveles de riesgo.

<a id="formula-f4-1"></a>

### F.4.1. Retorno futuro en unidades de volatilidad

```math
y_{t,H} = \frac{R_{t,H}}{\sigma_{t,H}}
```

<a id="formula-f4-2"></a>

### F.4.2. Expresión normalizada en función de precios y volatilidad diaria

```math
y_{t,H} = \frac{\frac{P_{t + H}}{P_t} - 1}{\sigma_t\sqrt{H}}
```

yₜ,H es el retorno normalizado, Rₜ,H el retorno simple futuro y σₜ,H la volatilidad escalada a H sesiones. La volatilidad debe ser positiva y estar estimada con la información disponible en t.

<a id="formula-f5"></a>

## F.5. Hipótesis direccionales y bilaterales

Define los contrastes de ausencia de asociación predictiva frente a alternativas positivas, negativas o de cualquier signo.

<a id="formula-f5-1"></a>

### F.5.1. Hipótesis nula del contraste positivo

```math
H_{0,j}:IC_j \leq 0
```

<a id="formula-f5-2"></a>

### F.5.2. Alternativa de asociación positiva

```math
H_{1,j}:IC_j > 0
```

<a id="formula-f5-3"></a>

### F.5.3. Hipótesis nula del contraste negativo

```math
H_{0,j}:IC_j \geq 0
```

<a id="formula-f5-4"></a>

### F.5.4. Alternativa de asociación negativa

```math
H_{1,j}:IC_j < 0
```

<a id="formula-f5-5"></a>

### F.5.5. Hipótesis nula del contraste bilateral

```math
H_{0,j}:IC_j = 0
```

<a id="formula-f5-6"></a>

### F.5.6. Alternativa de asociación distinta de cero

```math
H_{1,j}:IC_j \neq 0
```

ICⱼ representa la asociación de Spearman de la característica j con la variable objetivo; H₀ es la hipótesis nula y H₁ la alternativa. La dirección del contraste debe fijarse antes de observar su resultado.

<a id="formula-f6"></a>

## F.6. Representación de las características predictivas

Representa una característica predictiva como una función de los datos disponibles en una ventana histórica.

```math
X_{j,t}^{(N)} = f_j(D_{t - N + 1},\ldots,D_t)
```

Xⱼ,ₜ⁽ᴺ⁾ es la característica j en t, fⱼ su función de cálculo, Dₜ los datos de la sesión y N la longitud de la ventana. La expresión utiliza exclusivamente información disponible hasta t.

<a id="formula-f7"></a>

## F.7. Winsorización y estandarización causal

Limita los valores extremos y transforma una característica a una escala estandarizada utilizando únicamente información histórica anterior.

<a id="formula-f7-1"></a>

### F.7.1. Winsorización mediante percentiles históricos

```math
X_{j,t}^W = {\min}\left( \max\left( X_{j,t},Q_{j,0.01,t - 1} \right),Q_{j,0.99,t - 1} \right)
```

<a id="formula-f7-2"></a>

### F.7.2. Estandarización mediante puntuación z

```math
Z_{j,t} = \frac{X_{j,t}^W - \mu_{j,t - 1}}{\sigma_{j,t - 1}}
```

Qⱼ,0.01,t−1 y Qⱼ,0.99,t−1 son los percentiles históricos que delimitan la winsorización. μⱼ,t−1 y σⱼ,t−1 son la media y la desviación típica históricas de referencia. La puntuación z requiere una desviación típica positiva; la observación actual no interviene en la estimación de estos parámetros.

<a id="formula-f8"></a>

## F.8. Estructura de la observación experimental

Define la unidad de observación que vincula una fecha, un predictor y su resultado futuro.

```math
\left( t,X_{j,t},Y_t^{(H)} \right)
```

t identifica el instante de decisión, Xⱼ,ₜ el valor de la característica j y Yₜ⁽ᴴ⁾ la variable objetivo correspondiente al horizonte H.

<a id="formula-f9"></a>

## F.9. Aproximación al tamaño muestral no solapado

Aproxima el número de intervalos de observación no solapados que caben en un periodo temporal.

```math
N_{\mathrm{efectivo}} \approx \frac{T}{H}
```

T es la longitud del periodo y H la del horizonte, expresadas en las mismas unidades. El cociente aproxima el número de observaciones disponibles, pero no garantiza su independencia estadística.

<a id="formula-f10"></a>

## F.10. Admisibilidad de las particiones CPCV

Define la viabilidad de una partición combinatoria purgada a partir de sus tamaños muestrales efectivos de entrenamiento y prueba.

```math
\textstyle \left( \frac{N}{k} \right) = \frac{N!}{k!(N - k)!}
```

N es el número de bloques cronológicos y k el número reservado para prueba. El coeficiente binomial cuenta sus combinaciones posibles. Una configuración es admisible cuando todas sus combinaciones cumplen los mínimos muestrales establecidos después de la purga y el embargo.

<a id="formula-f11"></a>

## F.11. Reconstrucción de trayectorias CPCV

Determina el número de trayectorias completas que pueden reconstruirse con las asignaciones de prueba de una validación CPCV.

<a id="formula-f11-1"></a>

### F.11.1. Número general de trayectorias CPCV

```math
\textstyle \varphi = \frac{k}{N}\left( \frac{N}{k} \right)
```

<a id="formula-f11-2"></a>

### F.11.2. Trayectorias con dos bloques de prueba

```math
\textstyle \varphi = N - 1
```

N es el número de bloques, k el de bloques de prueba y φ el número de trayectorias. Cada trayectoria contiene una evaluación de cada bloque, ordenada cronológicamente; para k = 2, el número de trayectorias se reduce a N − 1.

<a id="formula-f12"></a>

## F.12. Autocorrelación de la variable objetivo

Mide la asociación lineal entre una serie y sus propios valores separados por un retardo.

```math
\textstyle \rho_k = {\operatorname{Corr}}(Y_t,Y_{t - k})
```

Yₜ es la variable objetivo en t y k el retardo. ρₖ representa la correlación entre Yₜ y Yₜ₋ₖ; su signo indica la dirección de la dependencia serial.

<a id="formula-f13"></a>

## F.13. Regresión lineal univariante y capacidad explicativa

Describe la relación lineal entre un predictor y una variable objetivo, así como la proporción de variabilidad explicada por el ajuste.

<a id="formula-f13-1"></a>

### F.13.1. Modelo de regresión lineal simple

```math
\textstyle Y_t = \alpha + \beta X_t + \varepsilon_t
```

<a id="formula-f13-2"></a>

### F.13.2. Coeficiente de determinación y correlación de Pearson

```math
\textstyle R^2 = r_{XY}^2
```

α es el intercepto, β la pendiente y εₜ el residuo. En una regresión lineal simple con intercepto, R² coincide con el cuadrado de la correlación de Pearson rXY. El ajuste dentro de muestra no acredita por sí mismo capacidad predictiva fuera de muestra.

<a id="formula-f14"></a>

## F.14. Inferencia robusta Newey-West

Estima la incertidumbre de los coeficientes de regresión de forma robusta frente a heterocedasticidad y autocorrelación.

<a id="formula-f14-1"></a>

### F.14.1. Ponderaciones de Bartlett

```math
\textstyle w_k = 1 - \frac{k}{L + 1}
```

<a id="formula-f14-2"></a>

### F.14.2. Regla de selección del retardo máximo

```math
\textstyle L = \lfloor 4(n/100)^{2/9}\rfloor
```

<a id="formula-f14-3"></a>

### F.14.3. Estadístico t con error estándar HAC

```math
\textstyle t_{\mathrm{HAC}} = \frac{\hat{\beta}}{SE_{\mathrm{HAC}}(\hat{\beta})}
```

wₖ es el peso de Bartlett del retardo k, L el máximo retardo y n el tamaño muestral. La regla de L fija el truncamiento de las autocovarianzas. El estadístico tHAC divide el coeficiente estimado por su error estándar robusto; la corrección modifica la inferencia, no los coeficientes OLS.

<a id="formula-f15"></a>

## F.15. Contrastes sobre el coeficiente de regresión

Contrasta si el coeficiente de una regresión es nulo, positivo o negativo.

<a id="formula-f15-1"></a>

### F.15.1. Hipótesis nula de pendiente cero

```math
\textstyle H_0:\beta = 0
```

<a id="formula-f15-2"></a>

### F.15.2. Hipótesis nula del contraste de pendiente positiva

```math
\textstyle H_0:\beta \leq 0
```

<a id="formula-f15-3"></a>

### F.15.3. Alternativa de pendiente positiva

```math
\textstyle H_1:\beta > 0
```

<a id="formula-f15-4"></a>

### F.15.4. Hipótesis nula del contraste de pendiente negativa

```math
\textstyle H_0:\beta \geq 0
```

<a id="formula-f15-5"></a>

### F.15.5. Alternativa de pendiente negativa

```math
\textstyle H_1:\beta < 0
```

β es la pendiente poblacional. El contraste bilateral considera cualquier desviación de cero; los unilaterales especifican una dirección. La decisión depende del p-valor y del nivel de significación previamente fijado.

<a id="formula-f16"></a>

## F.16. Construcción causal de terciles y diferenciales

Divide las observaciones en tres grupos mediante cuantiles históricos y mide la diferencia de retorno entre los grupos extremos.

<a id="formula-f16-1"></a>

### F.16.1. Umbral histórico del primer tercil

```math
\textstyle q_{1,t} = Q_{1/3}(X_1,\ldots,X_{t - 1})
```

<a id="formula-f16-2"></a>

### F.16.2. Umbral histórico del segundo tercil

```math
\textstyle q_{2,t} = Q_{2/3}(X_1,\ldots,X_{t - 1})
```

<a id="formula-f16-3"></a>

### F.16.3. Asignación al tercil inferior

```math
\textstyle X_t \leq q_{1,t}
```

<a id="formula-f16-4"></a>

### F.16.4. Asignación al tercil intermedio

```math
\textstyle q_{1,t} < X_t \leq q_{2,t}
```

<a id="formula-f16-5"></a>

### F.16.5. Asignación al tercil superior

```math
\textstyle X_t > q_{2,t}
```

<a id="formula-f16-6"></a>

### F.16.6. Diferencial de retorno entre terciles extremos

```math
\textstyle \Delta_{31} = \bar{R}{T3} - \bar{R}{T1}
```

q₁,ₜ y q₂,ₜ son los cuantiles 1/3 y 2/3 estimados con datos anteriores a t. T1, T2 y T3 designan los terciles inferior, intermedio y superior. Δ₃₁ es la diferencia entre sus retornos medios extremos; no implica por sí sola significación estadística.

<a id="formula-f17"></a>

## F.17. Monotonía y coherencia direccional

Describe la dirección y regularidad de un perfil ordenado de tres valores mediante sus diferencias sucesivas.

<a id="formula-f17-1"></a>

### F.17.1. Diferencia entre los valores intermedio e inferior

```math
\textstyle d_{21} = v_2 - v_1
```

<a id="formula-f17-2"></a>

### F.17.2. Diferencia entre los valores superior e intermedio

```math
\textstyle d_{32} = v_3 - v_2
```

<a id="formula-f17-3"></a>

### F.17.3. Diferencia entre los extremos del perfil

```math
\textstyle d_{31} = v_3 - v_1
```

<a id="formula-f17-4"></a>

### F.17.4. Tolerancia numérica absoluta y relativa

```math
\textstyle \epsilon = ATOL + RTOL \cdot {\max}(\text{|}v_1\text{|},\text{|}v_2\text{|},\text{|}v_3\text{|})
```

<a id="formula-f17-5"></a>

### F.17.5. Índice de monotonía del perfil

```math
\textstyle M = \frac{v_3 - v_1}{\text{|}v_2 - v_1\text{|}+\text{|}v_3 - v_2\text{|}}
```

v₁, v₂ y v₃ son los valores del perfil; d₂₁, d₃₂ y d₃₁ sus diferencias. ATOL y RTOL fijan la tolerancia absoluta y relativa. Si el denominador es positivo, M pertenece a \[−1, 1\]; los extremos corresponden a perfiles monótonos decrecientes y crecientes. Un perfil constante no tiene un índice definido por este cociente.

<a id="formula-f18"></a>

## F.18. Inferencia HAC del IC de Spearman

Expresa el IC de Spearman como una media de productos de rangos estandarizados y permite estimar su incertidumbre con corrección HAC.

<a id="formula-f18-1"></a>

### F.18.1. Estandarización de los rangos del predictor

```math
\textstyle Z_{X,t} = \frac{R_{X,t} - \bar{R}X}{\sigma R_X}
```

<a id="formula-f18-2"></a>

### F.18.2. Estandarización de los rangos de la respuesta

```math
\textstyle Z_{Y,t} = \frac{R_{Y,t} - \bar{R}Y}{\sigma R_Y}
```

<a id="formula-f18-3"></a>

### F.18.3. IC como media de productos de rangos

```math
\textstyle IC_S = \frac{1}{n}\sum_{t = 1}^nZ_{X,t}Z_{Y,t}
```

<a id="formula-f18-4"></a>

### F.18.4. Producto de rangos estandarizados por observación

```math
\textstyle u_t = Z_{X,t}Z_{Y,t}
```

<a id="formula-f18-5"></a>

### F.18.5. Modelo de intercepto para la media del producto

```math
\textstyle u_t = \mu + \varepsilon_t
```

<a id="formula-f18-6"></a>

### F.18.6. Retardo máximo de la estimación HAC

```math
\textstyle L = {\max}(4,\lfloor 4(n/100)^{2/9}\rfloor)
```

<a id="formula-f18-7"></a>

### F.18.7. Estadístico t robusto del IC

```math
\textstyle t_{\mathrm{HAC}} = \frac{IC_S}{SE_{\mathrm{HAC}}(IC_S)}
```

<a id="formula-f18-8"></a>

### F.18.8. Hipótesis nula de asociación de Spearman

```math
\textstyle H_0:IC_S = 0
```

RX y RY son los rangos de las dos variables, ZX y ZY sus versiones estandarizadas y n el número de pares válidos. La media de uₜ coincide con el IC. El modelo de intercepto único permite aplicar Newey-West a esa media; L fija los retardos y SEHAC su error estándar. Las series constantes no tienen una correlación definida.

<a id="formula-f19"></a>

## F.19. Admisibilidad y estabilidad por subperiodos

Define la suficiencia muestral de los subperiodos y el criterio de mayoría direccional entre ellos.

<a id="formula-f19-1"></a>

### F.19.1. Tamaño muestral mínimo del subperiodo

```math
\textstyle n_{\min} = {\max}(n_{\min}^{obs},\lceil S_{\min}/H\rceil)
```

<a id="formula-f19-2"></a>

### F.19.2. Mayoría estricta de coincidencias de signo

```math
\textstyle m > K/2
```

nmin_obs es el mínimo de observaciones, Smin la duración mínima en sesiones y H el horizonte de muestreo. El máximo de ambos requisitos determina nmin. K es el número de subperiodos y m el número de coincidencias de signo; m \> K/2 representa una mayoría estricta.

<a id="formula-f20"></a>

## F.20. Consistencia temporal del efecto predictivo

Cuantifica la persistencia del signo del efecto y permite comparar la magnitud de pendientes estimadas con diferentes escalas.

<a id="formula-f20-1"></a>

### F.20.1. Número mínimo de coincidencias direccionales

```math
\textstyle m_{\min} = \lfloor K/2\rfloor + 1
```

<a id="formula-f20-2"></a>

### F.20.2. Pendiente de regresión estandarizada

```math
\textstyle \beta_j^{\text{*}} = \beta_j\frac{\sigma_{X,j}}{\sigma_{Y,j}}
```

K es el número de subperiodos y mmin el mínimo de coincidencias requerido por una mayoría estricta. βⱼ\* es la pendiente estandarizada del subperiodo j; βⱼ es la pendiente original y σX,j y σY,j las desviaciones típicas del predictor y de la respuesta.

<a id="formula-f21"></a>

## F.21. Configuración de sombras circulares

Define desplazamientos circulares que separan temporalmente una serie de su alineación original sin alterar el conjunto de sus valores.

<a id="formula-f21-1"></a>

### F.21.1. Distancia circular mínima del desplazamiento

```math
\textstyle d(k) = {\min}(k,n - k)
```

<a id="formula-f21-2"></a>

### F.21.2. Separación temporal mínima admisible

```math
\textstyle d_{\min} = \lceil 252/H\rceil
```

<a id="formula-f21-3"></a>

### F.21.3. Condición de admisibilidad del desplazamiento

```math
\textstyle d(k) \geq d_{\min}
```

<a id="formula-f21-4"></a>

### F.21.4. Número de réplicas sombra disponibles

```math
\textstyle B = {\min}(200,N_{\mathrm{adm}})
```

n es la longitud de la serie, k el desplazamiento y d(k) su distancia circular mínima. dmin es la separación exigida, expresada en observaciones; H convierte sesiones a observaciones. B limita el número de sombras al mínimo entre el máximo permitido y Nadm, el número de desplazamientos admisibles. Los valores 252 y 200 son parámetros de esta especificación, no constantes universales.

<a id="formula-f22"></a>

## F.22. Contraste empírico frente a sombras circulares

Compara la asociación observada con una referencia empírica formada mediante desplazamientos circulares del predictor.

<a id="formula-f22-1"></a>

### F.22.1. Construcción del predictor desplazado

```math
\textstyle X_t^{(k)} = X_{((t - k - 1){\ {\operatorname{mod}}\ n}) + 1}
```

<a id="formula-f22-2"></a>

### F.22.2. IC de una réplica sombra

```math
\textstyle IC_k = \rho_S(X^{(k)},Y)
```

<a id="formula-f22-3"></a>

### F.22.3. Estadístico absoluto de la sombra

```math
\textstyle T_k = \text{|}IC_k\text{|}
```

<a id="formula-f22-4"></a>

### F.22.4. Estadístico absoluto del predictor original

```math
\textstyle T_0 = \text{|}IC_0\text{|}
```

<a id="formula-f22-5"></a>

### F.22.5. Superación del percentil 95 de las sombras

```math
\textstyle T_0 > Q_{0.95}(T_1,\ldots,T_B)
```

<a id="formula-f22-6"></a>

### F.22.6. P-valor empírico con corrección de recuento

```math
\textstyle p_{\mathrm{emp}} = \frac{1 + \sum_{k = 1}^{B_v}\mathbf{1}(T_k \geq T_0)}{1 + B_v}
```

<a id="formula-f22-7"></a>

### F.22.7. Umbral de significación empírica

```math
\textstyle p_{\mathrm{emp}} \leq 0.05
```

X⁽ᵏ⁾ es la serie desplazada, ICₖ su correlación de Spearman y Tₖ su valor absoluto; T₀ corresponde al predictor original. Q₀.₉₅ es el percentil de referencia y Bv el número de sombras evaluables. La función indicadora cuenta excedencias y la corrección de una unidad evita p-valores empíricos nulos. El contraste por percentil y el p-valor empírico son criterios distintos.

<a id="formula-f23"></a>

## F.23. Clasificación de la evidencia predictiva individual

Define una clasificación conjunta basada en la inferencia HAC del IC y en su comparación con una referencia de sombras.

<a id="formula-f23-1"></a>

### F.23.1. Condición de significación del p-valor HAC

```math
\textstyle p_{\mathrm{HAC}} < 0.05
```

<a id="formula-f23-2"></a>

### F.23.2. Condición de magnitud del estadístico t HAC

```math
\textstyle \text{|}t_{\mathrm{HAC}}\text{|} \geq 2
```

<a id="formula-f23-3"></a>

### F.23.3. Condición de superación de la referencia empírica

```math
\textstyle \text{|}IC_0\text{|} > Q_{0.95}(\text{|}IC_1\text{|},\ldots,\text{|}IC_B\text{|})
```

El criterio inferencial combina pHAC \< 0,05 y \|tHAC\| ≥ 2; el empírico exige superar estrictamente el percentil 95 de los IC absolutos de las sombras. El cumplimiento de ambos define evidencia significativa; uno solo, discordante; ninguno, no significativa. La ausencia de alguno de los contrastes impide evaluar la clasificación conjunta.

<a id="formula-f24"></a>

## F.24. Cobertura de los experimentos disponibles

Mide el porcentaje de experimentos disponibles respecto del total previsto.

```math
\textstyle C = \frac{N_{\mathrm{disponibles}}}{N_{\mathrm{previstos}}} \cdot 100
```

Donde $N_{\mathit{\mathit{disponibles}}}$ y $N_{\mathit{\mathit{previstos}}}$ son sus respectivos recuentos, con Nprevistos positivo. C expresa disponibilidad documental y no acredita por sí mismo conformidad metodológica.

<a id="formula-f25"></a>

## F.25. Suficiencia temporal y déficit de observaciones

Cuantifica las observaciones que faltan para alcanzar un mínimo muestral establecido.

```math
\textstyle D_i = {\max}(0,n_{\min} - n_i)
```

Donde $n_{\mathit{\mathit{min}}}$ es el mínimo requerido, nᵢ el número de observaciones del experimento i y Dᵢ su déficit. El máximo con cero impide déficits negativos: un valor nulo indica que se alcanza el mínimo.

<a id="formula-f26"></a>

## F.26. Conformidad conjunta de las auditorías

Define la conformidad global como el cumplimiento simultáneo de varias dimensiones de auditoría.

<a id="formula-f26-1"></a>

### F.26.1. Conjunción de los criterios de conformidad

```math
\textstyle C_i^{\mathrm{global}} = C_i^{\mathrm{identidad}} \land C_i^{\mathrm{integridad}} \land C_i^{\mathrm{metodologia}} \land C_i^{\mathrm{alcance}}
```

Cada componente Cᵢ es un resultado booleano de identidad, integridad, metodología o alcance. El operador ∧ exige que todos sean verdaderos para que el resultado global sea conforme.

<a id="formula-f27"></a>

## F.27. Coeficiente de determinación univariante

Expresa en porcentaje la proporción de variabilidad de la respuesta explicada por una regresión.

<a id="formula-f27-1"></a>

### F.27.1. Porcentaje de variabilidad explicada

```math
V_{\mathrm{explicada}} = 100 \cdot R^2
```

R² es el coeficiente de determinación y Vexplicada su expresión porcentual. Esta medida describe el ajuste en la muestra sobre la que se calcula.

<a id="formula-f28"></a>

## F.28. Comparación de errores estándar OLS y HAC

Cuantifica cuánto cambia el error estándar al sustituir la estimación convencional por una robusta HAC.

<a id="formula-f28-1"></a>

### F.28.1. Cociente entre errores estándar HAC y OLS

```math
R_{\mathrm{SE}} = \frac{\mathrm{SE}\mathrm{HAC}}{\mathrm{SE}\mathrm{OLS}}
```

<a id="formula-f28-2"></a>

### F.28.2. Variación porcentual del error estándar

```math
\Delta_{\mathrm{SE}} = 100 \cdot \left( \frac{\mathrm{SE}\mathrm{HAC}}{\mathrm{SE}\mathrm{OLS}} - 1 \right)
```

SEOLS y SEHAC son los errores estándar comparados. RSE \> 1 indica un aumento de incertidumbre estimada; ΔSE expresa ese cambio en porcentaje. Ambos cocientes requieren SEOLS positivo.

<a id="formula-f29"></a>

## F.29. Contrastes del IC y del coeficiente beta

Define las hipótesis de ausencia de asociación monótona y de ausencia de efecto lineal.

<a id="formula-f29-1"></a>

### F.29.1. Hipótesis nula del IC

```math
H_{0,\mathrm{IC}}:\mathrm{IC} = 0
```

<a id="formula-f29-2"></a>

### F.29.2. Hipótesis nula del coeficiente beta

```math
H_{0,\beta}:\beta = 0
```

IC es la correlación de Spearman y β la pendiente de regresión. Sus hipótesis nulas se refieren a propiedades diferentes y sus contrastes no son intercambiables.

<a id="formula-f30"></a>

## F.30. Diferencial entre terciles extremos

Mide la diferencia entre los retornos medios de los terciles superior e inferior de un predictor.

<a id="formula-f30-1"></a>

### F.30.1. Diferencial medio entre los terciles superior e inferior

```math
\Delta_{31} = \bar{r}{T3} - \bar{r}{T1}
```

r̄T3 y r̄T1 son los retornos medios de ambos grupos. Un Δ₃₁ positivo indica mayor retorno medio en el tercil superior; uno negativo indica la relación inversa.

<a id="formula-f31"></a>

## F.31. Monotonicidad de los perfiles por terciles

Define una relación estrictamente ordenada entre los retornos medios de tres terciles.

<a id="formula-f31-1"></a>

### F.31.1. Perfil estrictamente creciente

```math
\bar{r}{T1} < \bar{r}{T2} < {\bar{r}}_{T3}
```

<a id="formula-f31-2"></a>

### F.31.2. Perfil estrictamente decreciente

```math
\bar{r}{T1} > \bar{r}{T2} > {\bar{r}}_{T3}
```

r̄T1, r̄T2 y r̄T3 son los retornos medios de los grupos ordenados por el predictor. Las desigualdades estrictas distinguen perfiles crecientes y decrecientes; las igualdades no satisfacen estos criterios estrictos.

<a id="formula-f32"></a>

## F.32. Coherencia direccional entre terciles y asociación

Evalúa si la dirección del diferencial por terciles concuerda con la asociación estadística y si el tercil favorable supera referencias de retorno.

<a id="formula-f32-1"></a>

### F.32.1. Retorno positivo del tercil favorable

```math
\bar{r}{T\mathrm{favorable}} > 0
```

<a id="formula-f32-2"></a>

### F.32.2. Superación del retorno medio global

```math
\bar{r}{T\mathrm{favorable}} > {\bar{r}}_{\mathrm{global}}
```

El tercil favorable es el extremo coherente con la dirección del efecto. Su retorno medio se compara con cero y con el retorno medio global. Estas condiciones describen rendimiento del grupo, no pruebas de significación.

<a id="formula-f33"></a>

## F.33. Comparación económica SMART y DUMMY

Define dos condiciones de rendimiento económico: rentabilidad positiva y superación de una estrategia de referencia.

<a id="formula-f33-1"></a>

### F.33.1. Condición de rentabilidad positiva de SMART

```math
R_{\mathrm{SMART}} > 0
```

<a id="formula-f33-2"></a>

### F.33.2. Condición de superación de DUMMY

```math
R_{\mathrm{SMART}} > R_{\mathrm{DUMMY}}
```

RSMART y RDUMMY son los retornos acumulados de ambas estrategias sobre un periodo comparable. La primera desigualdad evalúa la ganancia absoluta y la segunda su ventaja relativa.

<a id="formula-f34"></a>

## F.34. Transiciones de signo del efecto predictivo

Describe los cambios de dirección del efecto predictivo entre subperiodos consecutivos.

Una inversión estricta exige signos opuestos y distintos de cero. Una secuencia de K subperiodos permite K − 1 transiciones; el recuento conjunto suma las transiciones de todas las secuencias evaluables.

<a id="formula-f35"></a>

## F.35. Consolidación de réplicas sombra

Define el recuento conjunto de réplicas sombra disponibles para varios contrastes.

El total es la suma del número de sombras de cada experimento. Cuando todos tienen el mismo número de réplicas, equivale al producto de ambos recuentos; la disponibilidad no implica que todas sean evaluables.

<a id="formula-f36"></a>

## F.36. Superación de los percentiles de referencia

Mide la superación de un percentil de referencia mediante una condición, una diferencia y un cociente.

<a id="formula-f36-1"></a>

### F.36.1. Superación estricta del percentil 95

```math
\text{|}\mathrm{IC}\mathrm{real}\text{|} > P95
```

<a id="formula-f36-2"></a>

### F.36.2. Margen absoluto sobre el percentil 95

```math
M_{95} = \text{|}\mathrm{IC}\mathrm{real}\text{|}-P95
```

<a id="formula-f36-3"></a>

### F.36.3. Cociente respecto del percentil 95

```math
Q_{95} = \frac{\text{|}\mathrm{IC}\mathrm{real}\text{|}}{P95}
```

ICreal es la asociación del predictor original y P95 el percentil de los valores absolutos de las sombras. M95 \> 0 indica superación estricta; Q95 expresa la proporción respecto de la referencia y requiere P95 positivo.

<a id="formula-f37"></a>

## F.37. Familia de hipótesis y elegibilidad de contrastes

Define el conjunto de contrastes sobre el que se realiza un ajuste por multiplicidad.

<a id="formula-f37-1"></a>

### F.37.1. Hipótesis nula de cada contraste

```math
H_{0,i}:\mathrm{IC}_i = 0
```

<a id="formula-f37-2"></a>

### F.37.2. Alternativa bilateral de cada contraste

```math
H_{1,i}:\mathrm{IC}_i \neq 0
```

Cada hipótesis evalúa si ICᵢ es nulo frente a una alternativa bilateral. La familia debe delimitarse de forma coherente y sus p-valores deben ser evaluables y pertenecer al intervalo \[0, 1\].

<a id="formula-f38"></a>

## F.38. Corrección de Benjamini-Hochberg

Ajusta los p-valores de una familia de contrastes mediante Benjamini-Hochberg para controlar la tasa de falsos descubrimientos bajo sus condiciones de dependencia.

<a id="formula-f38-1"></a>

### F.38.1. Tasa esperada de falsos descubrimientos

```math
\mathrm{FDR} = E\left\lbrack \frac{V}{{\max}(R,1)} \right\rbrack
```

<a id="formula-f38-2"></a>

### F.38.2. Ordenación de los p-valores

```math
p_{(1)} \leq p_{(2)} \leq \cdots \leq p_{(m)}
```

<a id="formula-f38-3"></a>

### F.38.3. Umbral de Benjamini-Hochberg

```math
u_i^{\mathrm{BH}} = \frac{i}{m}q
```

<a id="formula-f38-4"></a>

### F.38.4. P-valor ajustado mediante Benjamini-Hochberg

```math
p_{(i)}^{\mathrm{BH}} = {\min}\left( 1,\min\limits_{j \geq i}{\text{\{}\frac{m}{j}p_{(j)}\text{\}}} \right)
```

<a id="formula-f38-5"></a>

### F.38.5. Criterio de rechazo al 10 %

```math
p_i^{\mathrm{BH}} < 0,10
```

<a id="formula-f38-6"></a>

### F.38.6. Criterio de rechazo al 5 %

```math
p_i^{\mathrm{BH}} < 0,05
```

V es el número de rechazos falsos, R el total de rechazos, m el número de contrastes y q el nivel de FDR. p₍ᵢ₎ designa el p-valor ordenado y uᵢ el umbral correspondiente. El mínimo acumulado garantiza p-valores ajustados monótonos y acotados por uno. Las desigualdades finales especifican decisiones estrictas para los niveles indicados.

<a id="formula-f39"></a>

## F.39. Corrección de Benjamini-Yekutieli

Introduce una corrección de multiplicidad que incorpora un factor armónico para admitir dependencia arbitraria entre los contrastes.

<a id="formula-f39-1"></a>

### F.39.1. Factor armónico de corrección

```math
c(m) = \sum\limits_{j = 1}^m\frac{1}{j}
```

<a id="formula-f39-2"></a>

### F.39.2. Umbral de Benjamini-Yekutieli

```math
u_i^{\mathrm{BY}} = \frac{i}{m \cdot c(m)}q
```

<a id="formula-f39-3"></a>

### F.39.3. P-valor ajustado mediante Benjamini-Yekutieli

```math
p_{(i)}^{\mathrm{BY}} = {\min}\left( 1,\min\limits_{j \geq i}{\text{\{}\frac{m \cdot c(m)}{j}p_{(j)}\text{\}}} \right)
```

m es el número de hipótesis, c(m) la suma armónica y q el nivel de FDR. p₍ⱼ₎ son los p-valores ordenados; el factor c(m) reduce los umbrales y aumenta los p-valores ajustados respecto de BH.

<a id="formula-f40"></a>

## F.40. Concordancia entre significación individual y ajustada

Mide la proporción de decisiones coincidentes entre dos clasificaciones de significación.

<a id="formula-f40-1"></a>

### F.40.1. Proporción de decisiones concordantes

```math
C = \frac{N_{\mathrm{concordancia}\ \mathrm{positiva}} + N_{\mathrm{concordancia}\ \mathrm{negativa}}}{N_{\mathrm{evaluable}}}
```

El numerador suma concordancias positivas y negativas; Nevaluable es el número de casos comparables. C pertenece a \[0, 1\] cuando el denominador es positivo; uno representa concordancia completa.

<a id="formula-f41"></a>

## F.41. Evidencia estadística conjunta

Define evidencia estadística conjunta mediante la intersección de una clasificación individual y una condición de significación ajustada.

<a id="formula-f41-1"></a>

### F.41.1. Intersección de significación individual y ajustada

```math
E_i^{\mathrm{estadistica}} = S_i^{\mathrm{individual}} \land \left( p_i^{\mathrm{BH}} < 0,10 \right)
```

Sᵢindividual indica si la clasificación individual es significativa y pᵢBH es el p-valor ajustado. El operador ∧ exige el cumplimiento simultáneo de ambos criterios al nivel indicado.

<a id="formula-f42"></a>

## F.42. Regla conjunta de elegibilidad

Define la elegibilidad de una característica como la conjunción de requisitos documentales, estadísticos, empíricos y temporales.

<a id="formula-f42-1"></a>

### F.42.1. Regla conjunta de elegibilidad

```math
E_i(q) = C_i \land S_i \land B_i(q) \land P_i \land T_i
```

<a id="formula-f42-2"></a>

### F.42.2. Condición de significación ajustada al 10 %

```math
B_i(0,10) = \text{𝟙}\left( p_i^{\mathrm{BH}} < 0,10 \right)
```

<a id="formula-f42-3"></a>

### F.42.3. Condición de superación de sombras

```math
P_i = \text{𝟙}\left( \text{|}\mathrm{IC}i\text{|} > P{95,i}^{\mathrm{sombras}} \right)
```

<a id="formula-f42-4"></a>

### F.42.4. Condición de estabilidad direccional

```math
T_i = \text{𝟙}\left( C_i^{\mathrm{signo}} > 50 \right)
```

Cᵢ es la conformidad, Sᵢ la clasificación individual, Bᵢ(q) la aceptación tras BH, Pᵢ la superación de sombras y Tᵢ la estabilidad de signo. La función indicadora vale uno si se cumple su condición. Cᵢsigno es el porcentaje de subperiodos concordantes con el signo global; superar el 50 % exige una mayoría estricta.

<a id="formula-f43"></a>

## F.43. Ordenación de las características elegibles

Ordena las características elegibles por la magnitud absoluta de su asociación de Spearman.

<a id="formula-f43-1"></a>

### F.43.1. Ordenación descendente por IC absoluto

```math
\text{|}\mathrm{IC}{(1)}\text{|} \geq \text{|}\mathrm{IC}{(2)}\text{|} \geq \cdots \geq \text{|}\mathrm{IC}_{(k)}\text{|}
```

IC₍ᵢ₎ es el coeficiente de la característica situada en la posición i y k el número de características elegibles. La ordenación por valor absoluto no distingue asociaciones positivas de negativas.

<a id="formula-f44"></a>

## F.44. Relación entre conjuntos de selección BH

Relaciona dos conjuntos de selección que difieren únicamente en el nivel exigido al ajuste BH.

<a id="formula-f44-1"></a>

### F.44.1. Conjunto elegible al 10 %

```math
\text{𝒮}_{10} = {\text{\{}i:E_i(0,10) = 1\text{\}}}
```

<a id="formula-f44-2"></a>

### F.44.2. Conjunto elegible al 5 %

```math
\text{𝒮}_{05} = {\text{\{}i:E_i(0,05) = 1\text{\}}}
```

<a id="formula-f44-3"></a>

### F.44.3. Inclusión del conjunto más restrictivo

```math
\text{𝒮}05 \subseteq \text{𝒮}10
```

𝒮10 y 𝒮05 contienen las características elegibles a los niveles indicados. Si los restantes criterios son iguales, el conjunto más restrictivo está incluido en el menos restrictivo.

<a id="formula-f45"></a>

## F.45. Tasa de conservación de características

Mide el porcentaje de características que se conserva al pasar de un criterio de selección a otro más restrictivo.

<a id="formula-f45-1"></a>

### F.45.1. Porcentaje de conservación de características

```math
T_{\mathrm{conservacion}} = \frac{\text{|}\text{𝒮}05\text{|}}{\text{|}\text{𝒮}10\text{|}} \cdot 100
```

Las barras denotan cardinalidad. El cociente compara el tamaño de 𝒮05 con el de 𝒮10 y requiere un conjunto de referencia no vacío.

<a id="formula-f46"></a>

## F.46. Intersección temporal de las series predictoras

Define el dominio temporal común de varias series como la intersección de sus fechas válidas.

<a id="formula-f46-1"></a>

### F.46.1. Intersección temporal de las series

```math
\text{𝒯}\mathrm{comun} = \bigcap{j = 1}^p\text{𝒯}_j
```

𝒯ⱼ es el conjunto de fechas de la serie j y p el número de series. 𝒯común contiene únicamente las fechas disponibles en todas ellas.

<a id="formula-f47"></a>

## F.47. Preprocesamiento causal de las series multivariantes

Winsoriza y estandariza cada serie con parámetros estimados exclusivamente a partir de sus observaciones anteriores.

<a id="formula-f47-1"></a>

### F.47.1. Preprocesamiento causal de las series multivariantes

```math
L_{j,t} = Q_{0,01}\left( x_{j,s}:s < t \right)
```

<a id="formula-f47-2"></a>

### F.47.2. Umbral superior de winsorización histórica

```math
U_{j,t} = Q_{0,99}\left( x_{j,s}:s < t \right)
```

<a id="formula-f47-3"></a>

### F.47.3. Valor winsorizado con umbrales causales

```math
x_{j,t}^W = {\min}\left( \max(x_{j,t},L_{j,t}),U_{j,t} \right)
```

<a id="formula-f47-4"></a>

### F.47.4. Media del histórico winsorizado

```math
\mu_{j,t} = \frac{1}{n_t}\sum\limits_{s < t}x_{j,s}^{W(t)}
```

<a id="formula-f47-5"></a>

### F.47.5. Desviación típica del histórico winsorizado

```math
\sigma_{j,t} = \sqrt{\frac{1}{n_t}\sum\limits_{s < t}\left( x_{j,s}^{W(t)} - \mu_{j,t} \right)^2}
```

<a id="formula-f47-6"></a>

### F.47.6. Puntuación z causal

```math
z_{j,t} = \frac{x_{j,t}^W - \mu_{j,t}}{\sigma_{j,t}}
```

Lⱼ,ₜ y Uⱼ,ₜ son los percentiles históricos; xⱼ,ₜW es el valor limitado a esos umbrales. nₜ cuenta las observaciones previas y xⱼ,ₛW(t) representa el histórico winsorizado con los umbrales vigentes en t. μⱼ,ₜ y σⱼ,ₜ determinan la puntuación z; una desviación típica nula impide la estandarización.

<a id="formula-f48"></a>

## F.48. Redundancia estadística intrafamiliar

Mide la dependencia monótona entre dos características mediante el valor absoluto de su correlación de Spearman.

<a id="formula-f48-1"></a>

### F.48.1. Correlación absoluta de Spearman entre características

```math
R_{ij} = \text{|}\rho_S(x_i,x_j)\text{|}
```

Rᵢⱼ pertenece a \[0, 1\]. Valores próximos a uno indican fuerte dependencia, positiva o negativa, y posible redundancia; los umbrales de clasificación son convenciones descriptivas.

<a id="formula-f49"></a>

## F.49. Contribución predictiva incremental

Mide el incremento de asociación predictiva de una representación respecto de otra sobre las mismas unidades de evaluación.

<a id="formula-f49-1"></a>

### F.49.1. Diferencia de IC por unidad de evaluación

```math
\Delta IC_k = IC_{AB,k} - IC_{\mathrm{ref},k}
```

<a id="formula-f49-2"></a>

### F.49.2. Incremento medio del IC

```math
\bar{\Delta IC} = \frac{1}{K}\sum\limits_{k = 1}^K\Delta IC_k
```

ICAB,k e ICref,k son los coeficientes comparados en la unidad k; K es el número de unidades evaluables. ΔIC positivo indica una asociación firmada mayor y su media resume el incremento entre unidades.

<a id="formula-f50"></a>

## F.50. Coherencia entre escenarios de selección

Define un conjunto depurado restrictivo mediante la intersección de una selección depurada principal y un conjunto restrictivo original.

<a id="formula-f50-1"></a>

### F.50.1. Intersección de los conjuntos depurados

```math
\text{𝒮}05^{\mathrm{depurada}} = \text{𝒮}10^{\mathrm{depurada}} \cap \text{𝒮}_{05}^{\mathrm{original}}
```

𝒮05depurada conserva únicamente los elementos presentes en ambos conjuntos de la intersección. Esta operación garantiza coherencia de pertenencia entre escenarios.

<a id="formula-f51"></a>

## F.51. Matriz de correlaciones y distancias

Transforma las correlaciones de Spearman entre características en una matriz de distancias que conserva su orientación.

<a id="formula-f51-1"></a>

### F.51.1. Correlación de Spearman entre características

```math
\rho_{ij} = {\operatorname{Corr}}\left( \operatorname{rank}(x_i),\operatorname{rank}(x_j) \right)
```

<a id="formula-f51-2"></a>

### F.51.2. Distancia derivada de la correlación firmada

```math
d_{ij} = \sqrt{\frac{1 - \rho_{ij}}{2}}
```

ρᵢⱼ es la correlación entre rangos y dᵢⱼ su distancia. La transformación asigna cero a la correlación +1, uno a −1 y aproximadamente 0,7071 a una correlación nula.

<a id="formula-f52"></a>

## F.52. Agrupación jerárquica y alturas de corte

Define la distancia de enlace promedio entre agrupaciones y la altura de corte asociada a una correlación de referencia.

<a id="formula-f52-1"></a>

### F.52.1. Distancia de enlace promedio entre grupos

```math
D(A,B) = \frac{1}{\text{|}A\text{|}\text{|}B\text{|}}\sum\limits_{i \in A}\sum\limits_{j \in B}d_{ij}
```

<a id="formula-f52-2"></a>

### F.52.2. Altura de corte asociada al umbral de correlación

```math
h(\rho_0) = \sqrt{\frac{1 - \rho_0}{2}}
```

A y B son conjuntos de características, \|A\| y \|B\| sus tamaños y dᵢⱼ las distancias entre sus elementos. D(A,B) promedia todas las distancias cruzadas; h transforma el umbral de correlación ρ₀ a la escala de distancias.

<a id="formula-f53"></a>

## F.53. Coeficiente de silueta de las agrupaciones

Evalúa la cohesión de una observación dentro de su agrupación en relación con su separación de otras agrupaciones.

```math
s(i) = \frac{b(i) - a(i)}{{\max}{a(i),b(i)}}
```

a(i) es su distancia media al propio grupo y b(i) la menor distancia media a otro grupo. La silueta se sitúa entre −1 y 1 cuando el cociente está definido; valores altos indican mayor separación relativa.

<a id="formula-f54"></a>

## F.54. Medoide de una agrupación

Identifica el elemento más central de una agrupación según la suma de distancias a sus integrantes.

```math
m_C = {\arg}\min\limits_{i \in C}\sum\limits_{j \in C}d_{ij}
```

C es la agrupación y dᵢⱼ la distancia entre elementos. El medoide mC es un elemento observado que minimiza dicha suma; puede haber empates.

<a id="formula-f55"></a>

## F.55. Estabilidad temporal de las agrupaciones

Mide la coincidencia entre dos agrupaciones mediante el índice de Jaccard.

```math
J(A,B) = \frac{\text{|}A \cap B\text{|}}{\text{|}A \cup B\text{|}}
```

A y B son conjuntos de integrantes. El cociente entre intersección y unión vale uno para conjuntos idénticos y cero para conjuntos disjuntos, siempre que la unión no esté vacía.

<a id="formula-f56"></a>

## F.56. Matriz de consenso entre agrupaciones

Mide la frecuencia con que dos características pertenecen a la misma agrupación a través de varias particiones.

```math
C_{ij}^{(f)} = \frac{1}{N_f}\sum\limits_{k = 1}^{N_f}\text{𝟙}\left( g_i^{(k)} = g_j^{(k)} \right)
```

Nf es el número de particiones de referencia, gᵢ⁽ᵏ⁾ la agrupación de i en la partición k y la función indicadora registra coincidencias. Cᵢⱼ⁽ᶠ⁾ pertenece a \[0, 1\]; valores altos indican agrupación conjunta persistente.

<a id="formula-f57"></a>

## F.57. Correlación orientada y cobertura entre agrupaciones

Ajusta el signo de las correlaciones a orientaciones predefinidas y cuantifica la proporción de relaciones cruzadas que supera un umbral de dependencia.

<a id="formula-f57-1"></a>

### F.57.1. Correlación ajustada por la orientación

```math
\rho_{ij}^{\mathrm{orientada}} = s_is_j\rho_{ij}
```

<a id="formula-f57-2"></a>

### F.57.2. Cobertura de relaciones intensas entre grupos

```math
C_{AB} = \frac{1}{\text{|}A\text{|}\text{|}B\text{|}}\sum\limits_{i \in A}\sum\limits_{j \in B}\text{𝟙}\left( \text{|}\rho_{ij}\text{|} \geq 0,55 \right)
```

sᵢ y sⱼ toman valores −1 o +1 y ρᵢⱼ es la correlación original. CAB promedia los indicadores de superación entre A y B; el valor 0,55 es el umbral de esta especificación. La cobertura por valor absoluto no distingue el signo de la relación.

<a id="formula-f58"></a>

## F.58. Reducción dimensional potencial

Mide la reducción potencial del número de predictores al representar cada agrupación mediante un único indicador.

```math
RD = 100\left( 1 - \frac{G}{p} \right)
```

p es el número inicial de características y G el de agrupaciones. RD expresa en porcentaje la reducción de dimensión respecto del universo inicial.

<a id="formula-f59"></a>

## F.59. Ponderaciones individuales y por familia

Define pesos iguales por integrante y expresa el peso agregado que corresponde a cada familia dentro de una agrupación.

<a id="formula-f59-1"></a>

### F.59.1. Peso uniforme de cada integrante

```math
w_{j,g} = \frac{1}{n_g}
```

<a id="formula-f59-2"></a>

### F.59.2. Peso agregado de una familia

```math
w_{f,g} = \sum\limits_{j \in f \cap g}w_{j,g} = \frac{n_{f,g}}{n_g}
```

nɡ es el número de integrantes del grupo y nf,g el de integrantes de la familia f. wⱼ,ɡ es el peso individual y wf,g su suma por familia. La equiponderación de integrantes no implica equiponderación de familias con tamaños distintos.

<a id="formula-f60"></a>

## F.60. Construcción y estandarización de indicadores compuestos

Construye un indicador compuesto como una media ponderada de características estandarizadas y orientadas.

```math
C_{g,t} = \sum\limits_{j \in g}w_{j,g}s_jz_{j,t} = \frac{1}{n_g}\sum\limits_{j \in g}s_jz_{j,t}
```

zⱼ,ₜ es la característica estandarizada, sⱼ su orientación y wⱼ,ɡ su peso. Con pesos individuales iguales, el indicador es la media de los nɡ integrantes orientados. Su escala depende de la dispersión y dependencia entre estos integrantes.

<a id="formula-f61"></a>

## F.61. Particiones y trayectorias de la validación CPCV

Determina el número de particiones combinatorias y de trayectorias completas de una validación CPCV.

<a id="formula-f61-1"></a>

### F.61.1. Número de combinaciones de bloques de prueba

```math
P = \left( \frac{N}{k} \right) = \frac{N!}{k!(N - k)!}
```

<a id="formula-f61-2"></a>

### F.61.2. Número de trayectorias completas

```math
\varphi(N,k) = \frac{k}{N}\left( \frac{N}{k} \right) = \left( \frac{N - 1}{k - 1} \right)
```

N es el número de bloques cronológicos y k el número de bloques de prueba. P cuenta las combinaciones y φ las trayectorias completas; ambas cantidades dependen únicamente de N y k en este diseño.

<a id="formula-f62"></a>

## F.62. Frecuencia de selección de características

Mide el porcentaje de particiones en las que una característica pertenece al conjunto seleccionado.

```math
F_j = \frac{100}{P}\sum\limits_{p = 1}^P\text{𝟙}(j \in S_p)
```

P es el número de particiones y Sₚ el conjunto seleccionado en p. La función indicadora vale uno cuando j pertenece a Sₚ; Fⱼ se expresa en porcentaje.

<a id="formula-f63"></a>

## F.63. Selección del mejor integrante individual

Identifica el integrante de una agrupación con mayor asociación absoluta con la respuesta en la muestra de entrenamiento.

```math
j_{g,p}^{\text{*}} = {\arg}\max\limits_{j \in g_p}{\text{|}IC_{j,p}^{\mathrm{entrenamiento}}\text{|}}
```

gₚ es el conjunto de integrantes de la agrupación en la partición p e ICⱼ,ₚentrenamiento su correlación con la respuesta. j\* designa el máximo; su selección debe resolverse sin utilizar la muestra de prueba.

<a id="formula-f64"></a>

## F.64. Contribución predictiva de los indicadores compuestos

Cuantifica la diferencia de asociación predictiva entre un indicador compuesto y su mejor integrante individual.

```math
\Delta IC_{g,p,b} = IC_{g,p,b}^{\mathrm{compuesto}} - IC_{j^{\text{*}},p,b}^{\mathrm{individual}}
```

g identifica el compuesto, p la partición, b el bloque y j\* el integrante seleccionado en entrenamiento. Un ΔIC positivo indica mayor IC firmado del compuesto sobre las mismas observaciones de evaluación.

<a id="formula-f65"></a>

## F.65. Función objetivo de Ridge

Define la regresión Ridge como la minimización del error cuadrático con una penalización L2 sobre las pendientes.

<a id="formula-f65-1"></a>

### F.65.1. Función objetivo de la regresión Ridge

```math
\min\limits_{\beta_0,{\mathbf{β}}}{\text{\{}\sum\limits_{i = 1}^n\left( y_i - \beta_0 - \sum\limits_{j = 1}^p\beta_jx_{ij} \right)^2 + \alpha\sum\limits_{j = 1}^p\beta_j^2\text{\}}}
```

<a id="formula-f65-2"></a>

### F.65.2. Rejilla logarítmica de regularización

```math
\alpha_k = 10^{-4 + 0.4k},\qquad k = 0,\ldots,20
```

n es el número de observaciones, p el de predictores, β₀ el intercepto y βⱼ las pendientes. α controla la intensidad de la penalización y el intercepto no se penaliza. La rejilla logarítmica mostrada define los candidatos de regularización de esta especificación.

<a id="formula-f66"></a>

## F.66. Selección temporal de la regularización Ridge

Selecciona la intensidad de regularización que maximiza la asociación predictiva media en validación temporal interna.

<a id="formula-f66-1"></a>

### F.66.1. Selección del parámetro por IC medio

```math
\alpha^{\text{*}} = \underset{\alpha \in A}{{\arg}\max}{\text{\{}\frac{1}{\text{|}V\text{|}}\sum\limits_{v \in V}IC_v(\alpha)\text{\}}}
```

<a id="formula-f66-2"></a>

### F.66.2. Predicción constante de referencia

```math
\hat{y}t^{\mathrm{ref}} = \frac{1}{n\mathrm{train}}\sum\limits_{i = 1}^{n_{\mathrm{train}}}y_i
```

A es el conjunto de candidatos y V el de ventanas evaluables comunes. ICᵥ(α) es el coeficiente firmado de cada candidato en cada ventana. La referencia constante es la media de la respuesta del entrenamiento y no utiliza valores futuros.

<a id="formula-f67"></a>

## F.67. Evaluación predictiva y referencia de entrenamiento Ridge

Mide el rendimiento predictivo respecto de una referencia de entrenamiento y compara dos representaciones de predictores.

<a id="formula-f67-1"></a>

### F.67.1. Coeficiente de determinación respecto de la referencia

```math
R_{\mathrm{ref}}^2 = 1 - \frac{\sum\limits_{t = 1}^n(y_t - \hat{y}t)^2}{\sum{t = 1}^n(y_t - {\hat{y}}_t^{\mathrm{ref}})^2}
```

<a id="formula-f67-2"></a>

### F.67.2. Diferencia de IC entre compuestos y características individuales

```math
\Delta IC = IC_{\mathrm{compuestos}} - IC_{\mathrm{individuales}}
```

ŷₜ es la predicción del modelo y ŷₜref la referencia. R²ref compara sus sumas de errores cuadrados: un valor positivo indica menor error del modelo, si el denominador es positivo. ΔIC compara la asociación firmada de las representaciones compuesta e individual.

<a id="formula-f68"></a>

## F.68. Importancia predictiva Clustered MDA

Mide la importancia de un predictor mediante la disminución de asociación predictiva causada por su perturbación.

<a id="formula-f68-1"></a>

### F.68.1. Pérdida de IC por perturbación del predictor

```math
MDA_{g,p,b}^{(r)} = IC_{p,b}^{\mathrm{base}} - IC_{g,p,b}^{(r)}
```

<a id="formula-f68-2"></a>

### F.68.2. Importancia media entre repeticiones

```math
\bar{MDA}{g,p,b} = \frac{1}{R{g,p,b}}\sum\limits_{r = 1}^{R_{g,p,b}}MDA_{g,p,b}^{(r)}
```

g identifica el predictor, p la partición, b el bloque y r la repetición. MDA es la diferencia entre el IC original y el perturbado; su media utiliza Rɡ,ₚ,ᵦ repeticiones evaluables. Valores positivos indican pérdida de capacidad al perturbar el predictor.

<a id="formula-f69"></a>

## F.69. Agregación y estabilidad de la importancia MDA

Agrega la importancia MDA de una composición mediante pesos iguales entre los bloques temporales en los que es evaluable.

<a id="formula-f69-1"></a>

### F.69.1. Importancia media entre bloques válidos

```math
\bar{MDA}g = \frac{1}{\text{|}B_g\text{|}}\sum{b \in B_g}{\bar{MDA}}_{g,b}
```

Bɡ es el conjunto de bloques válidos de la composición g y MDĀɡ,ᵦ su importancia media en cada bloque. Esta media evita que un bloque pese más por contener más apariciones de la misma composición.

<a id="formula-f70"></a>

## F.70. Desplazamientos circulares compatibles con CPCV

Define una variable sombra mediante una rotación circular de los valores de una serie dentro de su ámbito temporal admisible.

```math
x_i^{\mathrm{sombra}} = x_{(i + k){\ {\operatorname{mod}}\ n}}
```

n es la longitud de la serie, k el desplazamiento e i la posición con indexación desde cero. El módulo permite volver al inicio de la serie. La compatibilidad con CPCV requiere respetar la separación temporal y no transferir información entre entrenamiento y prueba.

<a id="formula-f71"></a>

## F.71. Contraste de importancia MDA frente a sombras

Establece una referencia empírica para la importancia MDA a partir del percentil de las importancias de variables sombra.

```math
P95_{\mathrm{sombra},s} = Q_{0,95}\left( {\text{\{}\bar{MDA}{l,s}^{\mathrm{sombra}}\text{\}}}{l = 1}^{84} \right)
```

s identifica el escenario, ℓ una sombra y Q₀,₉₅ el percentil 95 de sus importancias medias. El límite 84 especifica el número de sombras de la distribución representada; no es una propiedad general del contraste.

<a id="formula-f72"></a>

## F.72. Índice de Jaccard entre selecciones

Mide la coincidencia de dos selecciones mediante la proporción de elementos compartidos respecto de su unión.

```math
J(S_{10},S_{05}) = \frac{\text{|}S_{10} \cap S_{05}\text{|}}{\text{|}S_{10} \cup S_{05}\text{|}}
```

S10 y S05 son los conjuntos comparados. El índice vale uno si coinciden y cero si son disjuntos; requiere una unión no vacía.

<a id="formula-f73"></a>

## F.73. Reducción dimensional definitiva

Mide la reducción porcentual de características necesarias respecto de un universo inicial.

```math
RD = 100\left( 1 - \frac{p_{\mathrm{retenidas}}}{p_{\mathrm{originales}}} \right)
```

pretenidas cuenta las características individuales distintas conservadas y poriginales las del universo de referencia. Las características reutilizadas en varios indicadores se cuentan una sola vez.

<a id="formula-f74"></a>

## F.74. Reconstrucción del diseño CPCV definitivo

Define los recuentos del diseño CPCV a partir del número de bloques y de los bloques reservados para prueba.

El número de particiones es el coeficiente binomial de N sobre k. El número de trayectorias completas es k/N multiplicado por ese recuento, como se desarrolla en F.61.

<a id="formula-f75"></a>

## F.75. Combinación equiponderada de regresiones univariantes

Combina predicciones de regresiones univariantes mediante su media aritmética.

```math
\hat{y}{p,t}^{(0)} = \frac{1}{K}\sum{j = 1}^K{\hat{y}}_{p,j,t}
```

K es el número de regresiones, p la partición y ŷₚ,ⱼ,ₜ la predicción del integrante j en t. Cada modelo recibe peso 1/K y sus coeficientes se estiman por separado.

<a id="formula-f76"></a>

## F.76. Predicción de las regresiones univariantes

Expresa la predicción de una regresión lineal univariante como la suma de un intercepto y una contribución proporcional al predictor.

```math
\hat{y}{p,j,t} = \hat{\beta}{0,p,j} + \hat{\beta}{1,p,j}C{p,j,t}
```

Cₚ,ⱼ,ₜ es el indicador j en la partición p; β̂₀,ₚ,ⱼ y β̂₁,ₚ,ⱼ son el intercepto y la pendiente estimados en entrenamiento.

<a id="formula-f77"></a>

## F.77. Estimación multivariante por mínimos cuadrados

Define el ajuste lineal multivariante por mínimos cuadrados como la minimización conjunta de los residuos al cuadrado.

```math
\min\limits_{\beta_0,{\mathbf{β}}}\sum\limits_{i = 1}^n\left( y_i - \beta_0 - \sum\limits_{j = 1}^4\beta_jC_{j,i} \right)^2
```

n es el número de observaciones, β₀ el intercepto y βⱼ la contribución lineal de cada predictor Cⱼ. El límite cuatro corresponde al número de indicadores de la especificación mostrada.

<a id="formula-f78"></a>

## F.78. Regularización Ridge del modelo multivariante

Define un ajuste lineal multivariante con penalización cuadrática de sus pendientes.

```math
\min\limits_{\beta_0,{\mathbf{β}}}{\text{\{}\sum\limits_{i = 1}^n\left( y_i - \beta_0 - \sum\limits_{j = 1}^4\beta_jz_{j,i} \right)^2 + \alpha\sum\limits_{j = 1}^4\beta_j^2\text{\}}}
```

zⱼ,ᵢ es el predictor estandarizado y α la intensidad de la penalización. El intercepto queda excluido de la penalización y los cuatro predictores se estiman conjuntamente.

<a id="formula-f79"></a>

## F.79. Optimización interna de Ridge

Selecciona el parámetro Ridge de cada partición externa mediante la media del IC en sus ventanas internas comunes.

```math
\alpha_p^{\text{*}} = \underset{\alpha \in A}{{\arg}\max}{\text{\{}\frac{1}{\text{|}V_p\text{|}}\sum\limits_{v \in V_p}IC_{p,v}(\alpha)\text{\}}}
```

A es la rejilla de candidatos, Vₚ el conjunto de ventanas evaluables e ICₚ,ᵥ(α) su asociación firmada. αₚ\* es el candidato que maximiza el criterio de la partición p.

<a id="formula-f80"></a>

## F.80. Optimización de LightGBM entre ventanas y semillas

Promedia predicciones obtenidas con distintas semillas y selecciona la configuración que maximiza el IC medio de validación.

<a id="formula-f80-1"></a>

### F.80.1. Promedio de predicciones entre semillas

```math
\hat{y}{p,v,h,t} = \frac{1}{S}\sum{s = 1}^S{\hat{y}}_{p,v,h,s,t}
```

<a id="formula-f80-2"></a>

### F.80.2. Selección de la configuración por IC medio

```math
h_p^{\text{*}} = \underset{h \in H}{{\arg}\max}{\text{\{}\frac{1}{\text{|}V_p\text{|}}\sum\limits_{v \in V_p}IC_{p,v}(h)\text{\}}}
```

p identifica la partición, v la ventana, h la configuración, s la semilla y S el número de semillas. H es el conjunto de configuraciones candidatas y Vₚ el de ventanas comunes; la media entre semillas precede al cálculo del IC.

<a id="formula-f81"></a>

## F.81. Modelo aditivo generalizado

Representa la respuesta mediante una suma de funciones individuales de los predictores.

```math
\hat{y}t = \beta_0 + \sum{j = 1}^4f_j(C_{j,t})
```

β₀ es el intercepto y fⱼ la función suave del indicador Cⱼ. La estructura mostrada admite relaciones no lineales individuales y no incluye interacciones entre predictores.

<a id="formula-f82"></a>

## F.82. Centrado de funciones de dependencia parcial GAM

Expresa una función de dependencia parcial como una contribución relativa a un valor de referencia.

```math
f_{p,j}^c(x) = f_{p,j}(x) - f_{p,j}(x_j^{\mathrm{ref}})
```

fₚ,ⱼ es la función del indicador j en la partición p y xⱼref el punto de referencia. La resta fija en cero la contribución en ese punto sin alterar la forma de la función.

<a id="formula-f83"></a>

## F.83. Función de pérdida de Huber

Define una pérdida robusta que es cuadrática para residuos pequeños y lineal para residuos de gran magnitud.

```math
L_{\epsilon}(u) = {\text{\{}\begin{array}{ll}
{\frac{1}{2}u^2,} & {\text{|}u\text{|} \leq \epsilon} \\
{epsilon\text{|}u\text{|}-\frac{1}{2}\epsilon^2,} & {\text{|}u\text{|} > \epsilon}
\end{array}}
```

u es el residuo estandarizado y ε el umbral de transición. El tramo lineal reduce la influencia relativa de los valores extremos frente a la pérdida cuadrática.

<a id="formula-f84"></a>

## F.84. Optimización interna de Huber

Define la selección conjunta del umbral de robustez y de la regularización de una regresión Huber mediante validación interna.

ε controla la transición de la pérdida y α la penalización de los coeficientes. Los candidatos se comparan sobre ventanas temporales comunes mediante el criterio predictivo fijado previamente; la evaluación externa no interviene en la elección.

<a id="formula-f85"></a>

## F.85. Comparación estadística emparejada de modelos

Compara dos modelos mediante diferencias de rendimiento calculadas sobre las mismas unidades de evaluación.

<a id="formula-f85-1"></a>

### F.85.1. Diferencia de IC entre modelos por bloque

```math
d_b = IC_b^{\mathrm{candidato}} - IC_b^{\mathrm{referencia}}
```

<a id="formula-f85-2"></a>

### F.85.2. Diferencia media entre bloques

```math
\bar{d} = \frac{1}{B}\sum\limits_{b = 1}^Bd_b
```

<a id="formula-f85-3"></a>

### F.85.3. Hipótesis nula de igualdad de rendimiento

```math
H_0:\mu_d = 0
```

<a id="formula-f85-4"></a>

### F.85.4. Alternativa bilateral de diferencia de rendimiento

```math
H_1:\mu_d \neq 0
```

<a id="formula-f85-5"></a>

### F.85.5. Estadístico t emparejado

```math
t = \frac{\bar{d}}{s_d/\sqrt{B}}
```

<a id="formula-f85-6"></a>

### F.85.6. Intervalo de confianza de la diferencia media

```math
IC_{95\%}(\mu_d) = \bar{d} \pm t_{0.975,B - 1}\frac{s_d}{\sqrt{B}}
```

dᵦ es la diferencia de IC del bloque b, B el número de bloques y s_d su desviación típica muestral. El contraste t y su intervalo se refieren a la media μ_d de las diferencias y requieren los supuestos de inferencia del contraste emparejado.

<a id="formula-f86"></a>

## F.86. Contraste del IC global del modelo

Contrasta la ausencia de asociación monótona entre predicciones y resultados observados.

<a id="formula-f86-1"></a>

### F.86.1. Hipótesis nula de asociación global

```math
H_0:\rho_s = 0
```

<a id="formula-f86-2"></a>

### F.86.2. Alternativa bilateral de asociación global

```math
H_1:\rho_s \neq 0
```

ρₛ es la correlación poblacional de Spearman. La alternativa bilateral admite asociaciones de ambos signos; la inferencia debe considerar la dependencia temporal de los datos.

<a id="formula-f87"></a>

## F.87. Referencia de entrenamiento de las predicciones

Define una predicción constante de referencia igual a la media de la respuesta en entrenamiento.

```math
\hat{y}{p,t}^{\mathrm{ref}} = \bar{y}{p,\mathrm{train}} = \frac{1}{n_p}\sum\limits_{i \in T_p}y_i
```

Tₚ es el conjunto de entrenamiento de la partición p y nₚ su tamaño. Todas las observaciones de prueba de esa partición reciben la misma predicción de referencia.

<a id="formula-f88"></a>

## F.88. Centrado y consolidación de predicciones externas

Resta a cada predicción su referencia de entrenamiento y consolida las predicciones centradas correspondientes a una misma observación.

<a id="formula-f88-1"></a>

### F.88.1. Predicción centrada respecto del entrenamiento

```math
\hat{y}{p,t}^c = \hat{y}{p,t} - {\bar{y}}_{p,\mathrm{train}}
```

<a id="formula-f88-2"></a>

### F.88.2. Consolidación de predicciones centradas por observación

```math
\hat{y}t^c = \frac{1}{\text{|}P_t\text{|}}\sum{p \in P_t}{\hat{y}}_{p,t}^c
```

ŷₚ,ₜc es la predicción centrada y ȳₚ,train la media de entrenamiento. Pₜ contiene las particiones en las que t pertenece a prueba; su media produce una sola predicción centrada por observación.

<a id="formula-f89"></a>

## F.89. Criterio de capacidad predictiva frente a sombras

Define la superación de una referencia empírica de capacidad predictiva mediante el IC firmado.

<a id="formula-f89-1"></a>

### F.89.1. Superación del percentil de IC de las sombras

```math
IC_{\mathrm{candidato}} > Q_{0.95}\left( IC_1^{\mathrm{sombra}},\ldots,IC_{100}^{\mathrm{sombra}} \right)
```

<a id="formula-f89-2"></a>

### F.89.2. Margen de capacidad predictiva sobre las sombras

```math
M_{95} = IC_{\mathrm{candidato}} - Q_{0.95}\left( IC^{\mathrm{sombra}} \right)
```

ICcandidato es la asociación del modelo y Q₀,₉₅ el percentil de los IC de sus sombras. M95 \> 0 indica superación estricta. El número de réplicas indicado corresponde a esta especificación.

<a id="formula-f90"></a>

## F.90. Modelo lineal equivalente de la combinación univariante

Expresa una combinación ponderada de regresiones univariantes como un único modelo lineal aditivo equivalente.

<a id="formula-f90-1"></a>

### F.90.1. Combinación ponderada de regresiones univariantes

```math
\hat{y}{p,t} = \sum{j = 1}^Kw_j\left( \beta_{0,p,j} + \beta_{1,p,j}C_{p,j,t} \right)
```

<a id="formula-f90-2"></a>

### F.90.2. Representación lineal equivalente

```math
\hat{y}{p,t} = b_p + \sum{j = 1}^K\theta_{p,j}C_{p,j,t}
```

<a id="formula-f90-3"></a>

### F.90.3. Intercepto agregado de la combinación

```math
b_p = \sum\limits_{j = 1}^Kw_j\beta_{0,p,j}
```

<a id="formula-f90-4"></a>

### F.90.4. Pendiente efectiva de cada indicador

```math
\theta_{p,j} = w_j\beta_{1,p,j}
```

wⱼ es el peso del modelo j, β₀,ₚ,ⱼ su intercepto y β₁,ₚ,ⱼ su pendiente. bₚ suma los interceptos ponderados y θₚ,ⱼ es la pendiente efectiva; la transformación algebraica conserva las predicciones.

<a id="formula-f91"></a>

## F.91. Contribuciones SHAP y propiedad de aditividad

Descompone la predicción de un modelo lineal aditivo en un valor de referencia y contribuciones individuales SHAP bajo atribución intervencional.

<a id="formula-f91-1"></a>

### F.91.1. Contribución SHAP individual

```math
\phi_{p,j,t} = \theta_{p,j}\left( C_{p,j,t} - {\bar{C}}_{p,j,\mathrm{train}} \right)
```

<a id="formula-f91-2"></a>

### F.91.2. Valor base de la predicción

```math
\phi_{p,0} = b_p + \sum\limits_{j = 1}^K\theta_{p,j}{\bar{C}}_{p,j,\mathrm{train}}
```

<a id="formula-f91-3"></a>

### F.91.3. Reconstrucción aditiva de la predicción

```math
\hat{y}{p,t} = \phi{p,0} + \sum\limits_{j = 1}^K\phi_{p,j,t}
```

θₚ,ⱼ es el coeficiente efectivo y C̄ₚ,ⱼ,train la media del predictor en la distribución de referencia. φₚ,ⱼ,ₜ mide la contribución respecto de esa media; φₚ,₀ es el valor base. La suma del valor base y de las contribuciones reconstruye la predicción.

<a id="formula-f92"></a>

## F.92. Importancia SHAP global y relativa

Mide la importancia global de un predictor mediante la media de sus contribuciones SHAP absolutas y la expresa respecto de la importancia total.

<a id="formula-f92-1"></a>

### F.92.1. Contribución SHAP consolidada por observación

```math
\bar{\phi}{j,t} = \frac{1}{\text{|}P_t\text{|}}\sum{p \in P_t}\phi_{p,j,t}
```

<a id="formula-f92-2"></a>

### F.92.2. Importancia SHAP absoluta media

```math
I_j = \frac{1}{N}\sum\limits_{t = 1}^N\text{|}{\bar{\phi}}_{j,t}\text{|}
```

<a id="formula-f92-3"></a>

### F.92.3. Importancia SHAP relativa

```math
I_j^{\mathrm{rel}} = \frac{I_j}{\sum\limits_{k = 1}^KI_k}
```

Pₜ reúne las particiones de prueba de t y N el número de observaciones distintas. Primero se promedian las contribuciones de cada observación; Iⱼ promedia sus valores absolutos e Iⱼrel divide por la suma de importancias, cuando esta es positiva.

<a id="formula-f93"></a>

## F.93. Dispersión relativa de la importancia SHAP

Mide la dispersión de la importancia SHAP entre unidades de evaluación en relación con su nivel medio.

```math
CV_j = \frac{s(I_{p,j})}{{\bar{I}}_{p,j}}
```

Iₚ,ⱼ es la importancia del predictor j en p. El coeficiente de variación divide su desviación típica por su media y requiere una media positiva; valores elevados indican mayor variabilidad relativa.

<a id="formula-f94"></a>

## F.94. Concordancia de Kendall en la jerarquía SHAP

Mide la concordancia de varias ordenaciones de importancia mediante el coeficiente W de Kendall.

```math
W = \frac{12\sum\limits_{j = 1}^K(R_j - \bar{R})^2}{m^2(K^3 - K)}
```

m es el número de ordenaciones, K el de elementos y Rⱼ la suma de rangos del elemento j. La expresión corresponde al caso sin empates; W varía entre cero y uno, y uno indica concordancia completa. Los empates requieren la corrección correspondiente.

<a id="formula-f95"></a>

## F.95. Curvas de dependencia SHAP

Relaciona la pendiente de una curva de dependencia SHAP con el coeficiente efectivo de un modelo lineal aditivo.

```math
\frac{\partial\phi_{p,j}(x)}{\partial x} = \theta_{p,j}
```

φₚ,ⱼ(x) es la contribución del predictor j y θₚ,ⱼ su coeficiente efectivo. La derivada es constante: su signo determina la dirección de la contribución y su magnitud la sensibilidad por unidad del predictor.

<a id="formula-f96"></a>

## F.96. Dispersión y estabilidad funcional SHAP

Cuantifica la dispersión entre curvas SHAP y la normaliza por la magnitud de su curva media.

<a id="formula-f96-1"></a>

### F.96.1. Dispersión cuadrática entre curvas

```math
D_j = \sqrt{\frac{1}{mL}\sum\limits_{u = 1}^m\sum\limits_{\ell = 1}^L\left\lbrack \phi_{u,j}(x_{\ell}) - \bar{\phi}j(x\ell) \right\rbrack^2}
```

<a id="formula-f96-2"></a>

### F.96.2. Magnitud cuadrática de la curva media

```math
M_j = \sqrt{\frac{1}{L}\sum\limits_{\ell = 1}^L\bar{\phi}j(x\ell)^2}
```

<a id="formula-f96-3"></a>

### F.96.3. Dispersión funcional relativa

```math
D_j^{\mathrm{rel}} = \frac{D_j}{M_j}
```

m es el número de curvas, L el número de puntos de la malla y φ̄ⱼ la curva media. Dⱼ es la raíz de la desviación cuadrática media respecto de esa curva y Mⱼ la raíz de la media de sus valores al cuadrado. El cociente Dⱼ/Mⱼ requiere Mⱼ positivo; valores altos indican mayor dispersión relativa.

<a id="formula-f97"></a>

## F.97. Posición de inversión basada en percentiles

Transforma el percentil histórico de una predicción en una posición comprendida entre −1 y 1.

```math
w_t = {\text{\{}\begin{array}{ll}
{0,} & {t \leq 52} \\
{2P_t - 1,} & {t > 52}
\end{array}}
```

Pₜ es el percentil de la predicción respecto de predicciones anteriores, expresado entre cero y uno. wₜ es la posición: percentiles superiores a 0,5 producen exposición positiva. Las primeras 52 observaciones constituyen el periodo de calentamiento de esta regla.

<a id="formula-f98"></a>

## F.98. Estrategias de referencia DUMMY y TSMOM

Define una referencia de exposición larga constante y otra basada en el signo del retorno histórico.

<a id="formula-f98-1"></a>

### F.98.1. Exposición larga constante de referencia

```math
w_t^{BH} = 1
```

<a id="formula-f98-2"></a>

### F.98.2. Posición según momentum temporal

```math
w_t^{TSMOM} = {\operatorname{sign}}\left( \frac{P_{t - 1}^{adj}}{P_{t - 253}^{adj}} - 1 \right)
```

wₜBH = 1 representa una posición larga permanente. La posición TSMOM utiliza el signo del retorno calculado con precios ajustados anteriores a la decisión; los subíndices fijan una ventana de 252 sesiones.

<a id="formula-f99"></a>

## F.99. Rentabilidad, rotación, costes y capitalización

Relaciona la exposición, el retorno del activo, los cambios de posición y los costes con la rentabilidad neta acumulada.

<a id="formula-f99-1"></a>

### F.99.1. Rentabilidad bruta de la posición

```math
r_t^{bruta} = w_tr_t^{SPY}
```

<a id="formula-f99-2"></a>

### F.99.2. Rotación absoluta de la cartera

```math
\tau_t = \text{|}w_t - w_{t - 1}\text{|}
```

<a id="formula-f99-3"></a>

### F.99.3. Coste de transacción proporcional

```math
c_t = 0,0002\tau_t
```

<a id="formula-f99-4"></a>

### F.99.4. Rentabilidad neta del periodo

```math
r_t^{neta} = r_t^{bruta} - c_t
```

<a id="formula-f99-5"></a>

### F.99.5. Rentabilidad neta acumulada

```math
R_T^{neta} = \prod\limits_{t = 1}^T(1 + r_t^{neta}) - 1
```

wₜ es la posición, rₜSPY el retorno del activo y τₜ la rotación absoluta. cₜ es el coste, calculado aquí a dos puntos básicos por unidad de rotación. La rentabilidad neta descuenta ese coste y el producto de factores capitaliza los retornos de T periodos.

<a id="formula-f100"></a>

## F.100. Métricas anualizadas de rendimiento y riesgo

Expresa el rendimiento, la volatilidad y la rotación en una escala anual y cuantifica las pérdidas respecto del máximo patrimonial previo.

<a id="formula-f100-1"></a>

### F.100.1. Rentabilidad anualizada compuesta

```math
R_{anual} = (1 + R_T)^{52/T} - 1
```

<a id="formula-f100-2"></a>

### F.100.2. Volatilidad anualizada

```math
\sigma_{anual} = \sqrt{52},s(r_t)
```

<a id="formula-f100-3"></a>

### F.100.3. Ratio de Sharpe anualizado

```math
SR = \sqrt{52}\frac{\bar{r}}{s(r_t)}
```

<a id="formula-f100-4"></a>

### F.100.4. Caída relativa desde el máximo patrimonial

```math
DD_t = \frac{V_t}{\max\limits_{0 \leq u \leq t}V_u} - 1
```

<a id="formula-f100-5"></a>

### F.100.5. Máxima caída patrimonial

```math
MDD = \min\limits_tDD_t
```

<a id="formula-f100-6"></a>

### F.100.6. Rotación anualizada

```math
\tau_{anual} = \frac{52}{T}\sum\limits_{t = 1}^T\tau_t
```

T es el número de periodos, R_T el retorno acumulado, r̄ la media de retornos y s(rₜ) su desviación típica. El factor 52 fija la convención de anualización; el Sharpe mostrado supone tasa libre de riesgo nula. Vₜ es el patrimonio, DDₜ la caída relativa y MDD su mínimo, expresado con signo negativo.

<a id="formula-f101"></a>

## F.101. Coste de transacción de equilibrio

Define el coste por unidad de rotación que anula la rentabilidad acumulada de una estrategia.

```math
\sum\limits_{t = 1}^T{\ln}(1 + r_t^{bruta} - c^{\text{*}}\tau_t) = 0
```

rₜbruta es el retorno antes de costes, τₜ la rotación y c\* el coste de equilibrio. La ecuación exige factores de capitalización positivos para que sus logaritmos estén definidos; la existencia de una solución depende de la serie.

<a id="formula-f102"></a>

## F.102. Número efectivo de intentos experimentales

Estima el número efectivo de alternativas mediante la concentración de los autovalores de su matriz de correlaciones.

```math
N_{\mathrm{efectivo}} = \frac{\left( \sum\limits_{i = 1}^N\lambda_i \right)^2}{\sum\limits_{i = 1}^N\lambda_i^2}
```

λᵢ son los autovalores y N el número de alternativas. El cociente de participación reduce el recuento cuando la variabilidad se concentra en pocas dimensiones; no sustituye al número nominal de estrategias.

<a id="formula-f103"></a>

## F.103. Deflated Sharpe Ratio y ajuste por multiplicidad

Ajusta la evaluación de un Sharpe observado por la selección entre múltiples alternativas y por la no normalidad de los retornos.

<a id="formula-f103-1"></a>

### F.103.1. Probabilidad ajustada del Sharpe observado

```math
DSR = \Phi\left( \frac{(\hat{SR} - SR^{\text{*}})\sqrt{T - 1}}{\sqrt{1 - {\hat{\gamma}}_3\hat{SR} + \frac{{\hat{\gamma}}_4 - 1}{4}{\hat{SR}}^2}} \right)
```

<a id="formula-f103-2"></a>

### F.103.2. Umbral de Sharpe corregido por multiplicidad

```math
SR^{\text{*}} = \sigma_{SR}\left\lbrack (1 - \gamma)\Phi^{-1}\left( 1 - \frac{1}{N} \right) + \gamma\Phi^{-1}\left( 1 - \frac{1}{Ne} \right) \right\rbrack
```

SR̂ es el Sharpe observado en la escala temporal del cálculo, SR\* el umbral de referencia, T el tamaño muestral y γ̂₃ y γ̂₄ la asimetría y curtosis no excedente. Φ es la función de distribución normal. En el umbral de multiplicidad, σSR es la dispersión de los Sharpes, N el número de intentos, γ la constante de Euler-Mascheroni y e la base del logaritmo natural.

<a id="formula-f104"></a>

## F.104. Probabilidad de sobreajuste del backtest

Estima la frecuencia con que la alternativa elegida por su rendimiento en una muestra queda en la mitad inferior de la ordenación en la muestra complementaria.

<a id="formula-f104-2"></a>

### F.104.2. Rango relativo de la alternativa seleccionada

```math
\omega_c = \frac{r_c}{N + 1}
```

<a id="formula-f104-3"></a>

### F.104.3. Transformación logit del rango relativo

```math
\lambda_c = {\ln}\left( \frac{\omega_c}{1 - \omega_c} \right)
```

<a id="formula-f104-4"></a>

### F.104.4. Frecuencia de eventos de sobreajuste

```math
PBO = \frac{1}{C}\sum\limits_{c = 1}^C\mathbf{1}_{\lambda_c \leq 0}
```

r_c es el rango ascendente de la alternativa elegida entre N alternativas y ω_c su rango relativo. λ_c es su transformación logit; λ_c ≤ 0 identifica el evento definido de sobreajuste. C es el número de combinaciones y la función indicadora registra esos eventos.

<a id="formula-f105"></a>

## F.105. Composición matemática de los indicadores congelados

Define algebraicamente cuatro indicadores compuestos mediante características estandarizadas, orientaciones y ponderaciones fijas.

<a id="formula-f105-1"></a>

### F.105.1. Composición del indicador C01

```math
C_{01,t} = \frac{1}{2}z_{VIX_CHANGE_1,t} + \frac{1}{2}z_{VIX_ZSCORE_{20},t}
```

<a id="formula-f105-2"></a>

### F.105.2. Composición del indicador C02

```math
C_{02,t} = \frac{1}{2}z_{VIX_CHANGE_1,t} + \frac{1}{4}z_{VIX_ZSCORE_{20},t} + \frac{1}{4}z_{VIX_ZSCORE_5,t}
```

<a id="formula-f105-3"></a>

### F.105.3. Composición del indicador C03

```math
C_{03,t} = -\frac{1}{3}\left( z_{RET_1,t} + z_{RET_VIX_1,t} + z_{WIKI_VALUE_WMA_1,t} \right)
```

<a id="formula-f105-4"></a>

### F.105.4. Composición del indicador C04

```math
C_{04,t} = \frac{1}{2}z_{VIX_CHANGE_5,t} + \frac{1}{6}\left( z_{VIX_ZSCORE_{20},t} + z_{VIX_ZSCORE_5,t} + z_{VIX_ZSCORE_{60},t} \right)
```

zⱼ,ₜ es el valor estandarizado de la característica indicada por su subíndice. Los coeficientes especifican sus pesos y los signos su orientación. Estas expresiones definen las composiciones concretas C01–C04 y no una regla universal de ponderación.

<a id="formula-f106"></a>

## F.106. Cobertura temporal fuera de muestra de un indicador

Define el conjunto de intervalos válidos de un indicador como la intersección de los intervalos de sus integrantes.

```math
\text{𝒯}{C_j}^{OOS} = \bigcap{i \in A_j}\text{𝒯}_i^{OOS}
```

Aⱼ es el conjunto de características del indicador Cⱼ y 𝒯ᵢOOS el de intervalos válidos de la característica i fuera de muestra. Solo se conservan los intervalos comunes a todos sus integrantes.

<a id="formula-f107"></a>

## F.107. Cobertura común y relativa del modelo completo

Define la cobertura temporal común de un modelo y su proporción respecto del indicador con mayor disponibilidad.

<a id="formula-f107-1"></a>

### F.107.1. Intersección temporal de los indicadores del modelo

```math
\text{𝒯}{modelo}^{OOS} = \bigcap{j = 1}^4\text{𝒯}_{C_j}^{OOS}
```

<a id="formula-f107-2"></a>

### F.107.2. Cobertura relativa del modelo completo

```math
Cobertura_{relativa} = \frac{\text{|}\text{𝒯}{modelo}^{OOS}\text{|}}{\max\limits_j\text{|}\text{𝒯}{C_j}^{OOS}\text{|}}
```

𝒯modeloOOS es la intersección de los conjuntos de intervalos de sus indicadores. Las barras expresan cardinalidad; la cobertura relativa requiere un denominador positivo y compara intervalos definidos de forma equivalente.

<a id="formula-f108"></a>

## F.108. Reconstrucción de los indicadores congelados fuera de muestra

Construye un indicador mediante una combinación de características estandarizadas con pesos y orientaciones fijados previamente.

```math
C_{j,t} = \sum\limits_{i \in A_j}w_{j,i}s_{j,i}z_{i,t}
```

Aⱼ contiene sus integrantes, wⱼ,ᵢ es el peso, sⱼ,ᵢ la orientación y zᵢ,ₜ la característica estandarizada en t. Mantener fijos pesos y signos conserva la definición del indicador entre periodos.

<a id="formula-f109"></a>

## F.109. Ventana expansiva y frontera de entrenamiento anual

Define una muestra expansiva de entrenamiento mediante una frontera temporal que exige resultados completamente observados antes de predecir.

```math
\text{𝒯}_{\mathrm{j},\mathrm{a}} = {{i \in \text{ℋ}}j:{t_i^{fin} < d}{j,a}}
```

ℋⱼ es el histórico del indicador j, tᵢfin la fecha final del intervalo objetivo de i y dⱼ,ₐ la primera decisión de la ventana anual a. La desigualdad estricta excluye resultados cuyo intervalo aún no ha concluido.

<a id="formula-f110"></a>

## F.110. Estimación y predicción walk-forward

Define el ajuste por mínimos cuadrados y la predicción sucesiva utilizando únicamente la muestra histórica admisible de cada ventana.

<a id="formula-f110-1"></a>

### F.110.1. Estimación anual de los coeficientes

```math
(\hat{\alpha}{j,a},\hat{\beta}{j,a}) = \underset{\alpha,\beta}{{\arg}\min}\sum\limits_{i \in \text{𝒯}{j,a}}(y_i - \alpha - \beta C{j,i})^2
```

<a id="formula-f110-2"></a>

### F.110.2. Predicción de cada indicador

```math
\hat{y}{j,t} = \hat{\alpha}{j,a} + \hat{\beta}{j,a}C{j,t}
```

<a id="formula-f110-3"></a>

### F.110.3. Predicción combinada del modelo

```math
\hat{y}{modelo,t} = \frac{1}{4}\sum{j = 1}^4{\hat{y}}_{j,t}^{modelo}
```

𝒯ⱼ,ₐ es el entrenamiento del indicador j en la ventana a; α̂ⱼ,ₐ y β̂ⱼ,ₐ son sus coeficientes. Estos coeficientes generan las predicciones de la ventana. La predicción conjunta mostrada es la media de cuatro regresiones ajustadas sobre una muestra temporal común.

<a id="formula-f111"></a>

## F.111. Definición exploratoria de regímenes de mercado

Clasifica el régimen de mercado según la posición del precio respecto de una media móvil.

```math
R_t = {\text{\{}\begin{matrix}
{\text{Alcista},} & {{P_t^{adj} > S}MA_{200,t}} \\
{\text{Bajista},} & {{P_t^{adj} \leq S}MA_{200,t}}
\end{matrix}}
```

Pₜadj es el precio ajustado y SMA200,t su media móvil simple de 200 sesiones. El régimen es alcista si el precio la supera y bajista en caso contrario; la igualdad se asigna al régimen bajista.

<a id="formula-f112"></a>

## F.112. IC condicionado por régimen y efecto de composición

Resume la asociación condicionada por regímenes con distintos pesos y separa el efecto del cambio en su composición.

<a id="formula-f112-1"></a>

### F.112.1. IC ponderado por los regímenes fuera de muestra

```math
I{C_{pond}^{OOS} = {\sum\limits_{r \in R}w_r^{OOS}}}IC_r^{OOS}
```

<a id="formula-f112-2"></a>

### F.112.2. IC ajustado a la composición del descubrimiento

```math
I{C_{ajustado}^{OOS} = {\sum\limits_{r \in R}w_r^{DESC}}}IC_r^{OOS}
```

<a id="formula-f112-3"></a>

### F.112.3. Efecto del cambio de composición de regímenes

```math
\Delta I{C_{composición} = I}{C_{ajustado}^{OOS} - I}C_{pond}^{OOS}
```

R es el conjunto de regímenes, ICᵣOOS su asociación fuera de muestra y wᵣOOS y wᵣDESC sus frecuencias en evaluación y referencia. La diferencia entre ambas medias ponderadas aísla el efecto de sustituir los pesos manteniendo los IC condicionados. Una media de correlaciones condicionadas no equivale, en general, a la correlación global.

<a id="formula-f113"></a>

## F.113. Evolución y ratio patrimonial SMART frente a DUMMY

Describe la acumulación de patrimonio y compara el valor final de dos estrategias.

<a id="formula-f113-1"></a>

### F.113.1. Capitalización del patrimonio

```math
{V_t = V_0}{\prod\limits_{i = 1}^t{({1 + r_i^{neto}})}}
```

<a id="formula-f113-2"></a>

### F.113.2. Ratio patrimonial SMART frente a DUMMY

```math
R{P_{SMAR{T/D}UMMY} = \frac{V_T^{SMART}}{V_T^{DUMMY}}}
```

V₀ es el capital inicial y rᵢneto el retorno neto del periodo i. El ratio compara los patrimonios finales de SMART y DUMMY; con igual capital inicial y patrimonio de referencia positivo, un valor superior a uno indica ventaja de SMART.

<a id="formula-f114"></a>

## F.114. Degradación relativa de la capacidad predictiva

Mide la pérdida proporcional de precisión o rendimiento que sufre un modelo estadístico o de aprendizaje automático al pasar de un entorno de referencia a uno nuevo.

```math
Shrinkag{e_j = {1 - \frac{IC_j^{OOS}}{IC_j^{DESC}}}}
```

El numerador es el IC de Spearman del nuevo periodo y el denominador el del periodo de referencia, que debe ser distinto de cero. Con una referencia positiva, un shrinkage positivo indica reducción y uno negativo aumento; valores superiores a uno indican cambio a un IC negativo. Si la referencia es negativa, debe interpretarse conjuntamente el signo de ambos IC.

<a id="formula-f115"></a>

## F.115. Degradación del ratio de Sharpe

Mide la variación proporcional del rendimiento ajustado al riesgo respecto de un ratio de Sharpe de referencia.

```math
Shrinkag{e_{SR} = {1 - \frac{SR_{neto}^{OOS}}{SR_{neto}^{DESC}}}}
```

El numerador es el Sharpe neto del nuevo periodo y el denominador el Sharpe neto de referencia, que debe ser distinto de cero. Con referencia positiva, un valor positivo expresa reducción y uno negativo aumento; una referencia negativa exige interpretar los signos conjuntamente.

<a id="formula-f116"></a>

## F.116. Deflated Sharpe Ratio fuera de muestra

Evalúa el Sharpe de un periodo independiente frente a un umbral de multiplicidad fijado en un periodo de referencia.

```math
DS{R^{OOS} = \Phi}\left( \frac{{({{{\hat{SR}}^{OOS} - S}R^{\text{*}}{DESC}})}\sqrt{T{{OOS} - 1}}}{\sqrt{{1 - \hat{\gamma}}3^{OOS}{{\hat{SR}}^{OOS} + \frac{\hat{\gamma}{4^{OOS} - 1}}{4}}{({\hat{SR}}^{OOS})}^2}} \right)
```

El Sharpe observado, el tamaño muestral, la asimetría y la curtosis no excedente corresponden al periodo evaluado. El umbral de Sharpe conserva el ajuste por multiplicidad del periodo de referencia. Φ es la distribución normal acumulada. Los parámetros observados y el umbral deben utilizar una escala temporal coherente.
