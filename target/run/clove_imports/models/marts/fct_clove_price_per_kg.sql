
    

    create  table
      "clove"."main"."fct_clove_price_per_kg__dbt_tmp"
  
    
    as (
      with imports as (

    select * from "clove"."main"."int_clove_imports_joined"

)

select
    country_code || '-' || strftime(period_month, '%Y%m')   as country_month_id,
    country_code,
    country,
    period_month,
    extract(year  from period_month)::int                  as year,
    extract(month from period_month)::int                  as month,
    value_usd_thousand * 1000                              as value_usd,
    quantity_kg,
    round(value_usd_thousand * 1000 / quantity_kg, 2)      as price_usd_per_kg
from imports
where quantity_kg > 0              -- évite la division par zéro
  and value_usd_thousand > 0       -- un prix à 0 n'a pas de sens
    );
    
  