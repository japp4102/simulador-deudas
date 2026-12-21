# Debt payoff simulator

[Español](README.md)

You describe a budget and a list of debts in a JSON file. The simulator tells you when each debt reaches zero, how much interest you pay, and how much extra income you need to finish by a given month. Python standard library only. The sample data is made up.

```
python simulador.py ejemplos/hogar.json
python simulador.py ejemplos/hogar.json --estrategia bola_de_nieve
python simulador.py ejemplos/hogar.json --plazo 12
```

| Case, same household | Months | Interest (COP) |
|---|---:|---:|
| Avalanche: highest rate first | 19 | 3,348,182 |
| Snowball: smallest balance first | 19 | 3,999,652 |
| Avalanche with 500,000 more per month | 14 | 2,478,345 |

When a month falls short, the gap becomes arrears with a surcharge (2% a month by default) and is paid before anything else. The extra income for a deadline is found by bisection. One of the tests checks the engine against the annuity formula.

Rates are decimals: 28% is `0.28`.

It leaves out insurance, account fees and rate changes. Use it to compare options; it is not financial advice.

Run the tests with `python -m unittest discover -s tests`.

Author: John Alejandro Pérez Pérez. MIT License.
