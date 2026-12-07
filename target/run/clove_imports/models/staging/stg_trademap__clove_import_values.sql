
  
  create view "clove"."main"."stg_trademap__clove_import_values__dbt_tmp" as (
    with source as (

    select
        reporterCd,
        reporterLabel,
        columns('USD Thousand')          -- uniquement les colonnes de mois
    from "clove"."main"."cloves_world_imports_values_2016_2026"
    where reporterCd <> '000'            -- retire la ligne « Monde »

),

unpivoted as (

    unpivot source
    on columns(* exclude (reporterCd, reporterLabel))
    into name period_label value value_usd_thousand

)

select
    reporterCd                                         as country_code,
    reporterLabel                                      as country,
    strptime(left(period_label, 6), '%Y%m')::date      as period_month,
    cast(value_usd_thousand as double)                 as value_usd_thousand
from unpivoted
  );
