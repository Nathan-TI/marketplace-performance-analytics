with days as (
    {{ date_spine('2016-09-01', '2018-10-31') }}
)
select
    date_day,
    date_trunc('month', date_day)::date      as month,
    extract(year from date_day)::int          as year,
    extract(quarter from date_day)::int       as quarter,
    {{ month_label('date_day') }}               as month_label,
    dayname(date_day)                         as weekday,
    date_day between cast('{{ var("analysis_start") }}' as date) and cast('{{ var("analysis_end") }}' as date) as in_analysis_period
from days
