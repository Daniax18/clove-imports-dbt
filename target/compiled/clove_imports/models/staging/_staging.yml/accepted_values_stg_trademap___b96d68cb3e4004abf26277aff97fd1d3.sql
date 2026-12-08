
    
    

with all_values as (

    select
        quantity_unit as value_field,
        count(*) as n_records

    from "clove"."main"."stg_trademap__clove_import_qty"
    group by quantity_unit

)

select *
from all_values
where value_field not in (
    'Kilograms'
)


