
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select country_month_id
from "clove"."main"."fct_clove_price_per_kg"
where country_month_id is null



  
  
      
    ) dbt_internal_test