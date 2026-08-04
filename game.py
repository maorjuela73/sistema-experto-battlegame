import clips


def _split_forms(source):
    forms = []
    depth = 0
    current = []
    for ch in source:
        if ch == "(":
            depth += 1
            current.append(ch)
        elif ch == ")":
            depth -= 1
            current.append(ch)
            if depth == 0:
                forms.append("".join(current))
                current = []
        else:
            current.append(ch)
    return [f.strip() for f in forms if f.strip()]


RULES = """
(deftemplate hero (slot alive) (slot hp))
(deftemplate potion (slot uses))
(deftemplate weapon (slot type) (slot equipped) (slot alive))
(deftemplate monster (slot name) (slot alive) (slot hp) (slot resistance))
(deftemplate notice (slot text))
(deftemplate gameover (slot won))
(deftemplate turn)
(deftemplate hit (slot name) (slot by))

(defrule hero-is-broken
    ?h <- (hero (alive yes) (hp ?hp))
    (test (<= ?hp 0))
    =>
    (modify ?h (alive no))
    (assert (notice (text "El heroe ha muerto.")))
)

(defrule drink-potion-when-wounded
    ?h <- (hero (alive yes) (hp ?hp))
    ?p <- (potion (uses ?n))
    (test (> ?n 0))
    (test (<= ?hp 40))
    =>
    (modify ?h (hp (+ ?hp 30)))
    (modify ?p (uses (- ?n 1)))
    (assert (notice (text "El heroe bebe una pocion (+30 HP).")))
)

(defrule attack-slayer-weapon
    (turn)
    ?mon <- (monster (alive yes) (name ?name) (resistance slayer) (hp ?hp))
    (weapon (type ?w) (equipped yes) (alive yes))
    (test (eq ?w slayer))
    (not (hit (name ?name) (by hero)))
    =>
    (assert (hit (name ?name) (by hero)))
    (assert (notice (text (str-cat "Ataque brutal con " ?name "! El arma especial hace 2x dano."))))
    (modify ?mon (hp (- ?hp 20)))
    (modify ?mon (alive no))
)

(defrule attack-normal
    (turn)
    ?mon <- (monster (alive yes) (name ?name) (resistance ?res) (hp ?hp))
    (weapon (type ?w) (equipped yes) (alive yes))
    (test (neq ?res slayer))
    (not (hit (name ?name) (by hero)))
    =>
    (assert (hit (name ?name) (by hero)))
    (assert (notice (text (str-cat "El heroe ataca a " ?name " con " ?w "."))))
    (modify ?mon (hp (- ?hp 10)))
)

(defrule monster-attacks
    (turn)
    ?mon <- (monster (alive yes) (name ?name))
    ?h <- (hero (alive yes) (hp ?hhp))
    (not (hit (name ?name) (by monster)))
    =>
    (assert (hit (name ?name) (by monster)))
    (modify ?h (hp (- ?hhp 5)))
    (assert (notice (text (str-cat ?name " te golpea (-5 HP)."))))
)

(defrule monster-dies
    ?mon <- (monster (alive yes) (hp ?hp) (name ?name))
    (test (<= ?hp 0))
    =>
    (modify ?mon (alive no))
    (assert (notice (text (str-cat ?name " ha sido derrotado!"))))
)

(defrule stalemate-no-slayer
    ?h <- (hero (alive yes))
    (monster (alive yes) (resistance slayer))
    (not (monster (alive yes) (resistance none)))
    (not (weapon (type slayer) (equipped yes)))
    =>
    (modify ?h (alive no))
    (assert (notice (text "Sin un arma slayer no puedes vencer al vampiro. El heroe se retira.")))
)

(defrule victory
    ?h <- (hero (alive yes))
    (not (monster (alive yes)))
    =>
    (assert (gameover (won yes)))
    (assert (notice (text "Victoria! El heroe ha ganado la batalla.")))
    (modify ?h (alive no))
)

(defrule defeat
    (hero (alive no))
    (not (notice))
    (not (gameover (won yes)))
    =>
    (assert (gameover (won no)))
    (assert (notice (text "Derrota. Fin del juego.")))
)
"""


def create_environment():
    env = clips.Environment()
    for form in _split_forms(RULES):
        env.build(form)
    return env


def load_facts(env, hero_hp=100, potions=3, weapon="slayer"):
    env.assert_string("(hero (alive yes) (hp {hp}))".format(hp=hero_hp))
    env.assert_string("(potion (uses {n}))".format(n=potions))
    env.assert_string("(weapon (type {w}) (equipped yes) (alive yes))".format(w=weapon))
    for m in ("goblin", "ogre", "dragon"):
        env.assert_string(
            "(monster (name {n}) (alive yes) (hp 30) (resistance none))".format(n=m)
        )
    env.assert_string("(monster (name vampire) (alive yes) (hp 50) (resistance slayer))")


def collect_notices(env):
    notices = []
    for f in env.facts():
        if f.template.name == "notice":
            notices.append(f["text"])
    return notices


def retract_notices(env):
    for f in [f for f in env.facts() if f.template.name == "notice"]:
        f.retract()


def is_game_over(env):
    return any(f.template.name == "gameover" for f in env.facts())


def run_game(weapon="slayer", hero_hp=100):
    env = create_environment()
    load_facts(env, weapon=weapon, hero_hp=hero_hp)

    print("=== BATTLE START ===")
    print("Hero: {} HP | Pociones: 3 | Arma: {}".format(hero_hp, weapon))
    turn = 0
    while True:
        turn += 1
        env.assert_string("(turn)")
        env.run()

        for msg in collect_notices(env):
            print("  [turn {:>2}] {}".format(turn, msg))
        retract_notices(env)

        if is_game_over(env):
            break

        for f in [f for f in env.facts() if f.template.name == "hit"]:
            f.retract()
        for f in [f for f in env.facts() if f.template.name == "turn"]:
            f.retract()

    print("=== BATTLE END ===")
    print()


if __name__ == "__main__":
    run_game(weapon="slayer", hero_hp=100)
    run_game(weapon="sword", hero_hp=60)
