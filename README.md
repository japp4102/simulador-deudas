# Simulador de deudas

[English](README.en.md)

Escribes tu presupuesto y tus deudas en un archivo JSON y el simulador responde:

- en qué mes queda cada deuda en cero;
- cuánto pagas en intereses;
- cuánto ingreso extra necesitas para terminar en un plazo.

Es Python sin dependencias. Los datos de ejemplo son inventados.

## Uso

```
python simulador.py ejemplos/hogar.json
```

```
Deuda inicial: $27.500.000  |  Estrategia: avalancha  |  Extra: $0 al mes
Todo en cero en el mes 19. Intereses pagados: $3.348.182
  mes   7  Tarjeta de crédito
  mes  14  Crédito de libre inversión
  mes  15  Préstamo de un familiar
  mes  19  Crédito educativo
```

El mismo hogar con cada estrategia y con más ingreso:

| Caso | Meses | Intereses |
|---|---:|---:|
| Avalancha: primero la tasa más alta | 19 | $3.348.182 |
| Bola de nieve: primero la deuda más pequeña | 19 | $3.999.652 |
| Avalancha con $500.000 más al mes | 14 | $2.478.345 |

Para terminar en 12 meses:

```
python simulador.py ejemplos/hogar.json --plazo 12
Para quedar en cero en 12 meses hacen falta $835.076 más al mes.
```

Con `--csv resultado.csv` guarda el saldo de cada deuda mes a mes.

## Cómo calcula

1. A cada saldo se le suma el interés del mes y se le resta la cuota.
2. Lo que sobra del presupuesto se abona a las deudas en el orden de la estrategia.
3. Si un mes no alcanza, lo que falta se vuelve un atraso con recargo (2 % mensual, configurable) y se paga primero.
4. El ingreso extra para un plazo se busca por bisección, con error de un peso.

Las primas, los impuestos y las matrículas van en `eventos`, con el mes y el valor. Las tasas se escriben como `tasa_ea` (efectiva anual) o `tasa_mensual`, en decimal: 28 % es `0.28`.

## Límites

No incluye seguros, cuotas de manejo ni cambios de tasa, y supone que el banco acepta abonos a capital. Sirve para comparar opciones y no reemplaza la asesoría financiera.

## Pruebas

```
python -m unittest discover -s tests
```

Una de ellas compara el resultado con la fórmula de anualidad.

Autor: John Alejandro Pérez Pérez. Licencia MIT.
