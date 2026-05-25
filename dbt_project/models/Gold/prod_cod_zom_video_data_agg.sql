SELECT
playlist_title,
sum(video_view_count) AS total_views,
sum(video_like_count) AS total_likes,
sum(video_comment_count) AS total_comments,
count(video_id) AS total_videos,
max(video_published_at) AS latest_video_published_at,
min(cast(video_published_at AS DATE)) AS earliest_video_published_at
FROM {{ ref('int_playlist_video') }}
WHERE TRUE
AND (UPPER(video_title) LIKE '%ZOMBIE%' 
     OR UPPER(video_description) LIKE '%ZOMBIE%'
     OR UPPER(playlist_title) LIKE '%ZOMBIE%'
     OR UPPER(playlist_description) LIKE '%ZOMBIE%'
     OR UPPER(video_description) LIKE '%EGG%')
     OR UPPER(video_description) LIKE '%EE%'
GROUP BY playlist_title