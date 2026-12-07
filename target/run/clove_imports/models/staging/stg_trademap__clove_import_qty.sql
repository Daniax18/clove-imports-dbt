
  
  create view "clove"."main"."stg_trademap__clove_import_qty__dbt_tmp" as (
    with source as (

    select * from "clove"."main"."cloves_world_imports_qty_2016_2026"
    where reporterCd <> '000'            -- retire la ligne « Monde »

),

quantities as (

    unpivot (select reporterCd, reporterLabel, columns('^[0-9]{6}$') from source)
    on columns(* exclude (reporterCd, reporterLabel))
    into name period value quantity

),

units as (

    unpivot (select reporterCd, columns('^[0-9]{6}_unit$') from source)
    on columns(* exclude (reporterCd))
    into name period_unit value unit

)

select
    q.reporterCd                                   as country_code,
    q.reporterLabel                                as country,
    strptime(q.period, '%Y%m')::date               as period_month,
    cast(q.quantity as double)                     as quantity_kg,
    nullif(u.unit, '')                             as quantity_unit
from quantities q
left join units u
    on  q.reporterCd = u.reporterCd
    and q.period     = left(u.period_unit, 6)
  );
