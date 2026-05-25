WITH PLAYLIST_VIDEO AS (
    SELECT
        playlist_id,
        video_id,
        position,
        added_at
    FROM {{ ref('stg_playlist_videos') }}
)

,PLAYLIST AS (
    SELECT
        playlist_id,
        channel_id,
        title AS playlist_title,
        description AS playlist_description,
        published_at AS playlist_published_at,
        ingested_at AS playlist_ingested_at
    FROM {{ ref('stg_playlist') }}
)

,VIDEO AS (
    SELECT
        video_id,
        title AS video_title,
        description AS video_description,
        published_at AS video_published_at,
        channel_id AS video_channel_id,
        channel_title AS video_channel_title,
        duration AS video_duration,
        view_count AS video_view_count,
        like_count AS video_like_count,
        comment_count AS video_comment_count,
        ingested_at AS video_ingested_at
    FROM {{ ref('stg_videos') }}
)

SELECT
    CONCAT(PV.playlist_id, '_', PV.video_id) AS playlist_video_id,
    PV.playlist_id,
    PV.video_id,
    PV.position,
    PV.added_at,
    IFNULL(P.playlist_title, 'Cod Zombies: No Playlist Found') AS playlist_title,
    P.playlist_description,
    P.playlist_published_at,
    P.playlist_ingested_at,
    V.video_title,
    V.video_description,
    V.video_published_at,
    V.video_channel_id,
    V.video_channel_title,
    V.video_duration,
    V.video_view_count,
    V.video_like_count,
    V.video_comment_count,
    V.video_ingested_at
FROM PLAYLIST_VIDEO AS PV
LEFT JOIN PLAYLIST AS P ON PV.playlist_id = P.playlist_id
LEFT JOIN VIDEO AS V ON PV.video_id = V.video_id
WHERE TRUE
