SELECT 
    PLAYLIST_ID,
    TITLE,
    DESCRIPTION,
    PUBLISHED_AT,
    CHANNEL_ID,
    CHANNEL_TITLE,
    ITEM_COUNT,
    INGESTED_AT
FROM {{ source('youtube', 'playlists') }}
-- keep only the most recently ingested row per PLAYLIST_ID
QUALIFY ROW_NUMBER() OVER (PARTITION BY PLAYLIST_ID ORDER BY INGESTED_AT DESC) = 1
