{{ config(severity = 'warn') }}

-- Le girofle s'échange en général entre 3 et 20 USD/kg.
-- Tout ce qui sort de [1 ; 50] est suspect (petite quantité, erreur de déclaration…).
select
    country,
    period_month,
    value_usd,
    quantity_kg,
    price_usd_per_kg
from {{ ref('fct_clove_price_per_kg') }}
where price_usd_per_kg < 1
   or price_usd_per_kg > 50