
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select price_usd_per_kg
from "clove"."main"."fct_clove_price_per_kg"
where price_usd_per_kg is null



  
  
      
    ) dbt_internal_test