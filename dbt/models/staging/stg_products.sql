with t as (select * from {{ source('olist', 'category_translation') }})
select
    p.product_id,
    coalesce(t.product_category_name_english, p.product_category_name, 'unknown') as category,
    p.product_photos_qty  as photos,
    p.product_weight_g    as weight_g,
    p.product_length_cm * p.product_height_cm * p.product_width_cm as volume_cm3
from {{ source('olist', 'products') }} p
left join t on p.product_category_name = t.product_category_name
