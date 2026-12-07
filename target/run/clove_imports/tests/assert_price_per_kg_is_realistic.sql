
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  

-- Le girofle s'échange en général entre 3 et 20 USD/kg.
-- Tout ce qui sort de [1 ; 50] est suspect (petite quantité, erreur de déclaration…).
select
    country,
    period_month,
    value_usd,
    quantity_kg,
    price_usd_per_kg
from "clove"."main"."fct_clove_price_per_kg"
where price_usd_per_kg < 1
   or price_usd_per_kg > 50
  
  
      
    ) dbt_internal_test