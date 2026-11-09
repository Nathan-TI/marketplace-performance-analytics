with days as (
    select unnest(generate_series(date '2016-09-01', date '2018-10-31', interval 1 day))::date as date_day
)
select
    date_day,
    date_trunc('month', date_day)::date      as month,
    extract(year from date_day)::int          as year,
    extract(quarter from date_day)::int       as quarter,
    strftime(date_day, '%b %Y')               as month_label,
    dayname(date_day)                         as weekday,
    date_day between cast('{{ var("analysis_start") }}' as date) and cast('{{ var("analysis_end") }}' as date) as in_analysis_period
from days
