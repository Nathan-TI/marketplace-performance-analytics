select
    s.seller_id,
    s.state,
    {{ state_region('s.state') }} as region,
    s.city,
    g.lat,
    g.lng
from {{ ref('stg_sellers') }} s
left join {{ ref('stg_geolocation') }} g using (zip_prefix)
