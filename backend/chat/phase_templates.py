# chat/phase_templates.py
# Template PHASE_1 (ordre strict) avec UI (texte / choix).
# Q1 est désormais une question à choix unique (sélection).
# Q1B est une précision demandée uniquement si l'utilisateur choisit "Autre".

PHASE_1_TEMPLATE = {
    "dynamic_phase_id": "PHASE_1",
    "dynamic_points": [
        {
            "point_id": "P1",
            "title": "Vision générale du marché",
            "status": "open",
            "completion": None,
            "questions": [
                {
                    "question_id": "Q1",
                    "text": "Quel est le secteur d’activité de votre projet ?",
                    "ui": {
                        "type": "choix_unique",
                        "options": [
                            {"id": "mode", "label": "Mode"},
                            {"id": "cosmetique", "label": "Cosmétique"},
                            {"id": "restauration", "label": "Restauration"},
                            {"id": "saas", "label": "SaaS"},
                            {"id": "services", "label": "Services"},
                            {"id": "bien_etre", "label": "Bien-être"},
                            {"id": "autre", "label": "Autre"},
                        ],
                        "aide": "Choisissez l’option la plus proche.",
                    },
                    "answer": None,
                    "confidence": None,
                    "relances_used": 0,
                    "resolution": "unresolved",
                    "last_eval": None,
                    "answer_meta": None,
                    "expect": {
                        "goal": "Identifier le secteur principal du projet via une sélection.",
                        "required": [
                            {
                                "id": "secteur",
                                "type": "one_of",
                                "options": [
                                    {"id": "mode", "hint": "Mode"},
                                    {"id": "cosmetique", "hint": "Cosmétique"},
                                    {"id": "restauration", "hint": "Restauration"},
                                    {"id": "saas", "hint": "SaaS"},
                                    {"id": "services", "hint": "Services"},
                                    {"id": "bien_etre", "hint": "Bien-être"},
                                    {"id": "autre", "hint": "Autre"},
                                ],
                            }
                        ],
                        "optional": [],
                        "max_relances": 0,  # Sélection : pas de relance utile, la précision est gérée par Q1B.
                        "min_confidence": 0.6,
                        "expected_length": "short",
                    },
                },
                {
                    "question_id": "Q1B",
                    "text": "Si vous avez choisi « Autre », précisez le secteur en un mot.",
                    "ui": {
                        "type": "texte",
                        "placeholder": "Ex : education, immobilier, finance…",
                        "aide": "Un seul mot.",
                    },
                    "answer": None,
                    "confidence": None,
                    "relances_used": 0,
                    "resolution": "unresolved",
                    "last_eval": None,
                    "answer_meta": None,
                    "expect": {
                        "goal": "Capturer le secteur exact quand l’utilisateur a choisi Autre.",
                        "required": [
                            {
                                "id": "autre_secteur_un_mot",
                                "type": "must",
                                "hint": "Un mot décrivant le secteur.",
                            }
                        ],
                        "optional": [],
                        "max_relances": 1,
                        "min_confidence": 0.6,
                        "expected_length": "short",
                    },
                },
                {
                    "question_id": "Q2",
                    "text": "À quel besoin général répond ce marché ?",
                    "ui": {
                        "type": "texte",
                        "placeholder": "Ex : gagner du temps, se vêtir, se restaurer, réduire un coût...",
                        "aide": "Formulez un besoin client général.",
                    },
                    "answer": None,
                    "confidence": None,
                    "relances_used": 0,
                    "resolution": "unresolved",
                    "last_eval": None,
                    "answer_meta": None,
                    "expect": {
                        "goal": "Identifier le besoin fondamental couvert par le marché.",
                        "required": [
                            {
                                "id": "core_need",
                                "type": "must",
                                "hint": "Formulation claire d’un besoin client (ex: se vêtir, gagner du temps, se restaurer, etc.)",
                            }
                        ],
                        "optional": [{"id": "problem_context", "hint": "Contexte ou frustration associée"}],
                        "max_relances": 1,
                        "min_confidence": 0.5,
                        "expected_length": "short",
                    },
                },
            ],
        },
        {
            "point_id": "P2",
            "title": "Portée et maturité",
            "status": "open",
            "completion": None,
            "questions": [
                {
                    "question_id": "Q3",
                    "text": "Votre marché est-il plutôt local, national ou international ?",
                    "ui": {
                        "type": "choix_unique",
                        "options": [
                            {"id": "local", "label": "Local"},
                            {"id": "national", "label": "National"},
                            {"id": "international", "label": "International"},
                        ],
                        "aide": "Choisissez l'option la plus proche.",
                    },
                    "answer": None,
                    "confidence": None,
                    "relances_used": 0,
                    "resolution": "unresolved",
                    "last_eval": None,
                    "answer_meta": None,
                    "expect": {
                        "goal": "Choisir une portée géographique.",
                        "required": [
                            {
                                "id": "geo_scope_choice",
                                "type": "one_of",
                                "options": [
                                    {"id": "local", "hint": "local"},
                                    {"id": "national", "hint": "national"},
                                    {"id": "international", "hint": "international"},
                                ],
                            }
                        ],
                        "optional": [{"id": "why_one_sentence", "hint": "Pourquoi (1 phrase max)"}],
                        "max_relances": 0,  # Sélection.
                        "min_confidence": 0.5,
                        "expected_length": "short",
                    },
                },
                {
                    "question_id": "Q4",
                    "text": "Diriez-vous que ce marché est : nouveau, en développement, mature ou en déclin ?",
                    "ui": {
                        "type": "choix_unique",
                        "options": [
                            {"id": "nouveau", "label": "Nouveau"},
                            {"id": "en_developpement", "label": "En développement"},
                            {"id": "mature", "label": "Mature"},
                            {"id": "en_declin", "label": "En déclin"},
                        ],
                        "aide": "Choisissez l'état qui correspond le mieux.",
                    },
                    "answer": None,
                    "confidence": None,
                    "relances_used": 0,
                    "resolution": "unresolved",
                    "last_eval": None,
                    "answer_meta": None,
                    "expect": {
                        "goal": "Identifier le niveau de maturité du marché.",
                        "required": [
                            {
                                "id": "market_maturity",
                                "type": "one_of",
                                "options": [
                                    {"id": "nouveau", "hint": "nouveau"},
                                    {"id": "en_developpement", "hint": "en développement"},
                                    {"id": "mature", "hint": "mature"},
                                    {"id": "en_declin", "hint": "en déclin"},
                                ],
                            }
                        ],
                        "optional": [{"id": "why_one_sentence", "hint": "Pourquoi (1 phrase max)"}],
                        "max_relances": 0,  # Sélection.
                        "min_confidence": 0.5,
                        "expected_length": "short",
                    },
                },
            ],
        },
    ],
}
