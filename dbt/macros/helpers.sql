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
