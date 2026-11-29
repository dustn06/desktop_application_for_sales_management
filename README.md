# Gestion de ventes sur ordinateur (POS)

Application desktop de gestion commerciale développée avec **Python (Tkinter)**, **SQLite/SQL** et, facultativement, **Rust (PyO3)** pour les calculs financiers. L’interface est en français et l’application fonctionne hors ligne, sans service externe.

## Fonctionnalités disponibles

- Tableau de bord : chiffre d’affaires du jour, nombre de commandes et alertes de stock faible.
- Produits : recherche par nom, SKU ou code-barres, ajout, modification et désactivation.
- POS : ajout des articles au panier par double-clic, modification des quantités, application d’une remise, sélection du client et paiement.
- Les paiements sont enregistrés dans une transaction SQL ; le stock est décrémenté au moment de la création de la commande.
- Commandes et rapports sur les ventes et les profits réalisés par jour.
- Clients : consultation de la liste et des coordonnées.
- Base SQLite créée automatiquement dans `data/store.db`.

> Il s’agit d’un MVP. L’impression physique des factures, l’export Excel, la gestion des équipes, l’authentification complète avec rôles et les rapports mensuels ou annuels sont des fonctionnalités à ajouter ultérieurement. Cette application ne doit pas être utilisée comme logiciel comptable ou fiscal officiel avant des tests approfondis et la mise en place d’une sauvegarde adaptée.

## Exécution de l’application

Python 3.10 ou supérieur est requis, ainsi que Tkinter (généralement installé avec Python). Certains systèmes Linux peuvent nécessiter le paquet `python3-tk`.

```bash
python -m app
```

Sous Windows, cette commande peut être exécutée dans PowerShell ou dans l’Invite de commandes.

## Extension Rust facultative

L’application fonctionne sans extension Rust : Python utilise alors automatiquement son calcul de secours. Pour compiler le module PyO3 avec maturin :

```bash
python -m pip install maturin
maturin develop --manifest-path rust-core/Cargo.toml
```

## Structure du projet

```text
app/                    Interface desktop et accès aux données
app/database/           Schéma SQL initial
rust-core/              Extension Rust/PyO3 facultative
tests/                  Tests automatisés de base
```

## Sauvegarde des données

Lorsque l’application est fermée, effectuez une copie de sauvegarde du fichier `data/store.db`. Avant un déploiement sur plusieurs postes ou avec plusieurs employés, il faudra ajouter une authentification sécurisée, des autorisations réelles, un journal d’audit et une stratégie de sauvegarde fiable.
