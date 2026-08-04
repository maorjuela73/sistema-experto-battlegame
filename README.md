# Sistemas Basados en Reglas — Tutorial

Este repositorio contiene un ejemplo sencillo de un **sistema basado en reglas** (Rule-Based System, RBS) construido con la librería Python **clipspy**, un binding de CLIPS (C Language Integrated Production System).

El ejemplo es un pequeño juego de batalla por turnos: un héroe pelea contra monstruos, bebe pociones y gana o se retira según las reglas que definamos. No hay "código de lógica del juego" escrito a mano: toda la toma de decisiones ocurre en el **motor de inferencias** de CLIPS.

## 1. ¿Qué es un sistema basado en reglas?

Un sistema basado en reglas es un programa que representa el conocimiento de un dominio como un conjunto de reglas *si-entonces* y usa un **motor de inferencia** para deducir conclusiones a partir de unos hechos iniciales.

Como señala Cornelius T. Leondes en *Expert Systems, Six-Volume Set* (Academic Press, 2001):

> "An expert system is a computer program that represents and reasons with knowledge of some specialist subject with a view to solving problems or giving advice."
> — Leondes, C. T., *Expert Systems: The Technology of Knowledge Engineering and Decision Making* (Vol. 1), Academic Press, 2001.

Los sistemas basados en reglas son una de las arquitecturas centrales de los sistemas expertos descritos en esa obra. Su valor práctico está en que el conocimiento se **separa de la lógica de control**: añadir una regla nueva cambia el comportamiento del sistema sin reescribir código.

### Componentes típicos de un RBS

| Componente | Función | En el ejemplo |
|---|---|---|
| **Base de hechos** (Working Memory) | Datos actuales sobre el estado del mundo | `(hero (hp 100))`, `(monster (name goblin) (alive yes))` |
| **Base de conocimiento** | Reglas *si-entonces* que modelan el dominio | `attack-normal`, `drink-potion-when-wounded`, `victory`... |
| **Motor de inferencia** | Decide qué reglas aplicar y en qué orden | `env.run()` de clipspy |
| **Agenda** | Cola de reglas activadas pendientes de ejecutar | `env.activations()` |
| **Mecanismo de conflicto** | Estrategia (saliencia, recencia...) para elegir entre reglas | saliencia por defecto en CLIPS |

## 2. Anatomía de una regla

Una regla CLIPS tiene dos partes:

```
(defrule nombre-de-la-regla
    ; == LHS (Left Hand Side) = condiciones ==
    ?mon <- (monster (alive yes) (name ?name) (hp ?hp))
    (test (<= ?hp 0))
    =>
    ; == RHS (Right Hand Side) = acciones ==
    (modify ?mon (alive no))
    (assert (notice (text (str-cat ?name " ha sido derrotado!"))))
)
```

- El **LHS** define *cuándo* se dispara la regla: patrones sobre hechos y predicados `(test ...)`.
- El **RHS** define *qué* hacer: crear hechos (`assert`), modificarlos (`modify`), borrarlos (`retract`).
- Las variables (`?name`, `?hp`) se vinculan a valores del LHS y se reutilizan en el RHS.

El motor evalúa las reglas frente a los hechos continuamente hasta que no queda ninguna regla activable (alcanza la **quiescencia**).

## 3. Nuestro juego: de los hechos a las reglas

### 3.1 Los hechos iniciales

En `load_facts` plantamos el estado inicial con `assert_string`:

```python
env.assert_string("(hero (alive yes) (hp 100))")
env.assert_string("(weapon (type slayer) (equipped yes) (alive yes))")
env.assert_string("(monster (name goblin) (alive yes) (hp 30) (resistance none))")
```

Los `deftemplate` declaran la "forma" de cada tipo de hecho:

```
(deftemplate hero (slot alive) (slot hp))
(deftemplate monster (slot name) (slot alive) (slot hp) (slot resistance))
```

### 3.2 Reglas que deciden el combate

- **`attack-slayer-weapon`** — el arma slayer mata al vampiro de un golpe (2x daño).
- **`attack-normal`** — el héroe golpea a monstruos sin resistencia slayer (10 de daño).
- **`monster-attacks`** — cada monstruo vivo contraataca (5 de daño al héroe).
- **`drink-potion-when-wounded`** — si el héroe tiene HP ≤ 40 y quedan pociones, bebe una (+30 HP).
- **`monster-dies`** — un monstruo con HP ≤ 0 deja de estar vivo.
- **`victory`** — sin monstruos vivos y héroe con vida → gana la partida.
- **`stalemate-no-slayer`** — solo queda un enemigo inmune y no hay arma slayer → el héroe se retira.
- **`defeat`** — el héroe sin vida y sin victoria → fin del juego.

### 3.3 El bucle de turnos en Python

CLIPS decide *qué* ocurre; Python solo orquesta *cuándo* ocurre cada turno:

```python
while True:
    turn += 1
    env.assert_string("(turn)")   # comienza el turno
    env.run()                     # el motor dispara todas las reglas activas
    for msg in collect_notices(env):
        print("  [turn {:>2}] {}".format(turn, msg))
    retract_notices(env)
    if is_game_over(env):
        break
    # limpiar marcadores del turno (hit/turn) y seguir
```

## 4. Detalles importantes de clipspy (aprendidos en este ejemplo)

1. **`build()` acepta una sola forma por llamada.** El código usa `_split_forms()` para trocear el texto CLIPS en `deftemplate`/`defrule` individuales y construirlos uno a uno.
2. **`message` es una palabra reservada en CLIPS.** Por eso las notificaciones se llaman `notice`.
3. **Una regla que modifica un hecho que ella misma empareja se re-dispara en bucle infinito.** El clásico de CLIPS: `monster-attacks` modificaba al héroe y se volvía a disparar sin parar. Se resuelve con un hecho *guarda* `(hit (name ?name) (by monster))` que impide que el mismo monstruo ataque dos veces por turno.
4. **La retractación de hechos en clipspy** se hace con `fact.retract()`, no `env.retract()`.

## 5. Cómo ejecutar

```bash
# crear el entorno e instalar la dependencia
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# jugar
.venv/bin/python game.py
```

Salida de los dos escenarios: con el arma `slayer` el héroe gana; con la `sword` se retira al no poder vencer al vampiro inmune.

## 6. Referencias

- Leondes, C. T. (ed.), *Expert Systems, Six-Volume Set*, Academic Press, 2001.
- CLIPS — *C Language Integrated Production System*, <https://www.clipsrules.net/>
- clipspy — *Python bindings for CLIPS*, <https://clipspy.readthedocs.io/>
