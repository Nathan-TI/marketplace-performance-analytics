-- ~1M raw points -> one centroid per zip prefix (filtered to Brazil's bounding box).
select
    lpad(cast(geolocation_zip_code_prefix as varchar), 5, '0') as zip_prefix,
    avg(geolocation_lat)        as lat,
    avg(geolocation_lng)        as lng,
    count(*)                    as points
from {{ source('olist', 'geolocation') }}
where geolocation_lat between -34 and 6 and geolocation_lng between -75 and -33
group by 1
