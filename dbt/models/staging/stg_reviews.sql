-- Some orders have more than one review: keep the most recent answer per order.
with ranked as (
    select
        review_id,
        order_id,
        review_score,
        review_comment_message is not null and trim(review_comment_message) <> '' as has_comment,
        cast(review_creation_date as timestamp)     as review_created_at,
        cast(review_answer_timestamp as timestamp)  as review_answered_at,
        row_number() over (partition by order_id order by review_answer_timestamp desc, review_id) as rn
    from {{ source('olist', 'order_reviews') }}
)
select review_id, order_id, review_score, has_comment, review_created_at, review_answered_at
from ranked
where rn = 1
