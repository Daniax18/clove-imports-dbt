
  
  create view "clove"."main"."int_clove_imports_joined__dbt_tmp" as (
    with import_values as (

    select * from "clove"."main"."stg_trademap__clove_import_values"

),

import_qty as (

    select * from "clove"."main"."stg_trademap__clove_import_qty"

)

select
    v.country_code,
    v.country,
    v.period_month,
    v.value_usd_thousand,
    q.quantity_kg,
    q.quantity_unit
from import_values v
inner join import_qty q
    on  v.country_code = q.country_code
    and v.period_month = q.period_month
  );
