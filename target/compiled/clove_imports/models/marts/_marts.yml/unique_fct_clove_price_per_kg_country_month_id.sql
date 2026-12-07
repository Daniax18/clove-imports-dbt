
    
    

select
    country_month_id as unique_field,
    count(*) as n_records

from "clove"."main"."fct_clove_price_per_kg"
where country_month_id is not null
group by country_month_id
having count(*) > 1


