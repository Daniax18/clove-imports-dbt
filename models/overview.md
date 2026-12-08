{% docs __overview__ %}

# Clove Imports – dbt

Prix moyen mensuel du **girofle importé** (USD/kg) par pays, de janvier 2016 à mai 2026.

**Source :** ITC Trade Map, code SH 090710 (girofles non broyés), deux exports CSV téléchargés à la main.

**Pipeline :**
`seeds` → `stg_` (nettoyage, format long) → `int_` (jointure valeur × quantité) → `fct_` (prix au kg)

**Points d'attention :**
- Les quantités sont déclarées en kg (vérifié par un test sur l'unité).
- Certains mois ont des quantités très faibles (1 ou 2 kg) qui donnent des prix aberrants : le test `assert_price_per_kg_is_realistic` les signale par un avertissement.
- Les derniers mois peuvent être incomplets (certains pays déclarent en retard).

{% enddocs %}