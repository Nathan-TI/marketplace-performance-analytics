{% macro haversine_km(lat1, lng1, lat2, lng2) %}
    2 * 6371 * asin(sqrt(
        power(sin(radians({{ lat2 }} - {{ lat1 }}) / 2), 2)
        + cos(radians({{ lat1 }})) * cos(radians({{ lat2 }})) * power(sin(radians({{ lng2 }} - {{ lng1 }}) / 2), 2)
    ))
{% endmacro %}

{% macro state_region(state) %}
    case
        when {{ state }} in ('SP','RJ','MG','ES') then 'Southeast'
        when {{ state }} in ('PR','SC','RS') then 'South'
        when {{ state }} in ('DF','GO','MT','MS') then 'Centre-West'
        when {{ state }} in ('BA','PE','CE','MA','PB','RN','AL','SE','PI') then 'Northeast'
        when {{ state }} in ('AM','PA','AC','RO','RR','AP','TO') then 'North'
        else 'Unknown'
    end
{% endmacro %}

{#- Cross-database helpers: DuckDB (local/CI) and Snowflake use different syntax for these. -#}
{% macro diff(part, start, end) %}{{ return(adapter.dispatch('diff')(part, start, end)) }}{% endmacro %}
{% macro default__diff(part, start, end) %}date_diff('{{ part }}', {{ start }}, {{ end }}){% endmacro %}
{% macro snowflake__diff(part, start, end) %}datediff({{ part }}, {{ start }}, {{ end }}){% endmacro %}

{% macro date_spine(start_date, end_date) %}{{ return(adapter.dispatch('date_spine_days')(start_date, end_date)) }}{% endmacro %}
{% macro default__date_spine_days(start_date, end_date) %}
    select unnest(generate_series(date '{{ start_date }}', date '{{ end_date }}', interval 1 day))::date as date_day
{% endmacro %}
{% macro snowflake__date_spine_days(start_date, end_date) %}
    select date_day from (
        -- row_number() rather than seq4() alone: Snowflake sequences can contain gaps
        select dateadd(day, row_number() over (order by seq4()) - 1, '{{ start_date }}'::date) as date_day
        from table(generator(rowcount => 1000))
    ) where date_day <= '{{ end_date }}'::date
{% endmacro %}

{% macro month_label(col) %}{{ return(adapter.dispatch('month_label')(col)) }}{% endmacro %}
{% macro default__month_label(col) %}strftime({{ col }}, '%b %Y'){% endmacro %}
{% macro snowflake__month_label(col) %}to_char({{ col }}, 'MON YYYY'){% endmacro %}
