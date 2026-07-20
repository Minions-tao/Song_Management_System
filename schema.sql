DROP DATABASE IF EXISTS music_system;
CREATE DATABASE music_system;

USE music_system;

-- 删除现有的触发器
DROP TRIGGER IF EXISTS UpdatePlaylistTimestamp;
DROP TRIGGER IF EXISTS UpdateArtistSongCount;
DROP TRIGGER IF EXISTS PreventArtistDelete;
DROP TRIGGER IF EXISTS PreventSongDelete;
DROP TRIGGER IF EXISTS CascadeDeleteArtistTrigger;
DROP TRIGGER IF EXISTS LogSongChanges;
DROP TRIGGER IF EXISTS LogSongChanges_Insert;
DROP TRIGGER IF EXISTS LogSongChanges_Update;
DROP TRIGGER IF EXISTS LogSongChanges_Delete;
DROP TRIGGER IF EXISTS LogArtistChanges;
DROP TRIGGER IF EXISTS LogArtistChanges_Insert;
DROP TRIGGER IF EXISTS LogArtistChanges_Update;
DROP TRIGGER IF EXISTS LogArtistChanges_Delete;
DROP TRIGGER IF EXISTS ValidateSongData;
DROP TRIGGER IF EXISTS ValidateArtistData;
DROP TRIGGER IF EXISTS UpdatePlayCount;

-- 删除现有的存储过程
DROP PROCEDURE IF EXISTS AddSongToPlaylist;
DROP PROCEDURE IF EXISTS GetArtistSongs;

-- 删除现有的视图
DROP VIEW IF EXISTS PopularSongs;
DROP VIEW IF EXISTS ArtistStats;
DROP VIEW IF EXISTS PlaylistDetailView;

-- 删除现有的表（注意顺序，先删除有外键约束的表）
DROP TABLE IF EXISTS PlaylistSong;
DROP TABLE IF EXISTS Playlist;
DROP TABLE IF EXISTS Song;
DROP TABLE IF EXISTS Artist;

-- 创建歌手表
CREATE TABLE Artist (
    artist_id VARCHAR(20) PRIMARY KEY,     -- 歌手ID
    artist_name VARCHAR(100) NOT NULL,     -- 歌手名称
    birth_date DATE,                       -- 出生日期
    nationality VARCHAR(50),               -- 国籍
    gender ENUM('男', '女', '组合') DEFAULT '男',  -- 性别
    debut_year INT,                        -- 出道年份
    description TEXT,                      -- 个人简介
    
    -- 完整性约束
    CONSTRAINT chk_artist_name_not_empty CHECK (TRIM(artist_name) != ''),
    CONSTRAINT chk_debut_year_valid CHECK (debut_year IS NULL OR (debut_year >= 1900 AND debut_year <= 2025)),
    CONSTRAINT chk_birth_date_valid CHECK (birth_date IS NULL OR birth_date <= '2025-12-31')
);

-- 创建歌曲表
CREATE TABLE Song (
    song_id VARCHAR(20) PRIMARY KEY,       -- 歌曲ID
    song_name VARCHAR(100) NOT NULL,       -- 歌曲名称
    artist_id VARCHAR(20) NOT NULL,        -- 歌手ID（外键）
    album VARCHAR(100),                    -- 专辑
    release_date DATE,                     -- 发行日期
    duration INT,                          -- 时长（秒）
    genre VARCHAR(50),                     -- 音乐类型
    play_count INT DEFAULT 0,              -- 个人播放次数
    favorite_count INT DEFAULT 0,          -- 平台总收藏量
    
    -- 外键约束 (改为级联删除以支持歌手删除时自动删除相关歌曲)
    FOREIGN KEY (artist_id) REFERENCES Artist(artist_id) ON DELETE CASCADE ON UPDATE CASCADE,
    
    -- 完整性约束
    CONSTRAINT chk_song_name_not_empty CHECK (TRIM(song_name) != ''),
    CONSTRAINT chk_duration_positive CHECK (duration IS NULL OR duration > 0),
    CONSTRAINT chk_release_date_valid CHECK (release_date IS NULL OR release_date <= '2025-12-31'),
    CONSTRAINT chk_play_count_non_negative CHECK (play_count >= 0),
    CONSTRAINT chk_favorite_count_non_negative CHECK (favorite_count >= 0)
);

-- 创建歌单表
CREATE TABLE Playlist (
    playlist_id VARCHAR(20) PRIMARY KEY,  -- 歌单ID
    playlist_name VARCHAR(100) NOT NULL UNIQUE,  -- 歌单名称（添加唯一约束）
    song_count INT DEFAULT 0,             -- 歌曲数量
    
    -- 完整性约束
    CONSTRAINT chk_playlist_name_not_empty CHECK (TRIM(playlist_name) != ''),
    CONSTRAINT chk_song_count_non_negative CHECK (song_count >= 0)
);

-- 创建歌单歌曲关联表
CREATE TABLE PlaylistSong (
    playlist_id VARCHAR(20),             -- 歌单ID
    song_id VARCHAR(20),                 -- 歌曲ID
    
    PRIMARY KEY (playlist_id, song_id),
    FOREIGN KEY (playlist_id) REFERENCES Playlist(playlist_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (song_id) REFERENCES Song(song_id) ON DELETE CASCADE ON UPDATE CASCADE
);

-- 创建索引（性能优化）
CREATE INDEX idx_song_name ON Song(song_name);
CREATE INDEX idx_artist_name ON Artist(artist_name);
CREATE INDEX idx_song_artist ON Song(artist_id);
CREATE INDEX idx_playlist_name ON Playlist(playlist_name);
CREATE INDEX idx_artist_debut ON Artist(debut_year);
CREATE INDEX idx_song_genre ON Song(genre);
CREATE INDEX idx_song_release_date ON Song(release_date);
CREATE INDEX idx_artist_nationality ON Artist(nationality);

-- 创建视图：热门歌曲视图（包含歌手信息）
CREATE VIEW PopularSongs AS
SELECT s.song_id, s.song_name, a.artist_name, s.album, s.genre, 
       s.play_count
FROM Song s
LEFT JOIN Artist a ON s.artist_id = a.artist_id
ORDER BY s.play_count DESC;

-- 创建视图：歌手歌曲统计视图
CREATE VIEW ArtistStats AS
SELECT a.artist_id, a.artist_name, 
       COUNT(s.song_id) as total_songs,
       AVG(s.duration) as avg_duration,
       MIN(s.release_date) as first_release,
       MAX(s.release_date) as latest_release,
       SUM(s.play_count) as total_plays
FROM Artist a
LEFT JOIN Song s ON a.artist_id = s.artist_id
GROUP BY a.artist_id, a.artist_name;

-- 创建歌单详情视图
CREATE VIEW PlaylistDetailView AS
SELECT 
    p.playlist_id,
    p.playlist_name,
    ps.song_id,
    s.song_name,
    a.artist_id,
    a.artist_name,
    s.album,
    s.genre,
    s.duration,
    s.play_count,
    s.favorite_count
FROM Playlist p
LEFT JOIN PlaylistSong ps ON p.playlist_id = ps.playlist_id
LEFT JOIN Song s ON ps.song_id = s.song_id
LEFT JOIN Artist a ON s.artist_id = a.artist_id
ORDER BY p.playlist_id;

-- 创建播放顺序表，记录每首歌曲的播放顺序
CREATE TABLE PlayOrder (
    play_order_id INT AUTO_INCREMENT PRIMARY KEY,  -- 播放记录ID
    song_id VARCHAR(20) NOT NULL,                   -- 当前播放的歌曲ID
    prev_song_id VARCHAR(20),                       -- 上一首播放的歌曲ID（可以为NULL，表示这是播放列表的开始）
    next_song_id VARCHAR(20),                       -- 下一首播放的歌曲ID（可以为NULL，表示这是播放列表的结束）
    playlist_id VARCHAR(20),                        -- 所属歌单ID（可选，如果是单独播放可以为NULL）
    play_session_id VARCHAR(50),                    -- 播放会话ID，用于区分不同的播放会话
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP, -- 记录创建时间
    
    -- 外键约束
    FOREIGN KEY (song_id) REFERENCES Song(song_id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (prev_song_id) REFERENCES Song(song_id) ON DELETE SET NULL ON UPDATE CASCADE,
    FOREIGN KEY (next_song_id) REFERENCES Song(song_id) ON DELETE SET NULL ON UPDATE CASCADE,
    FOREIGN KEY (playlist_id) REFERENCES Playlist(playlist_id) ON DELETE SET NULL ON UPDATE CASCADE,
    
    -- 完整性约束
    CONSTRAINT chk_play_session_not_empty CHECK (TRIM(play_session_id) != ''),
    
    -- 确保在同一个播放会话中，每首歌曲只能出现一次
    UNIQUE KEY unique_song_per_session (song_id, play_session_id)
);

-- 为播放顺序表创建索引以提高查询性能
CREATE INDEX idx_play_order_song ON PlayOrder(song_id);
CREATE INDEX idx_play_order_prev_song ON PlayOrder(prev_song_id);
CREATE INDEX idx_play_order_next_song ON PlayOrder(next_song_id);
CREATE INDEX idx_play_order_session ON PlayOrder(play_session_id);
CREATE INDEX idx_play_order_playlist ON PlayOrder(playlist_id);
CREATE INDEX idx_play_order_created_at ON PlayOrder(created_at);

-- 创建播放顺序视图，方便查看播放链表
CREATE VIEW PlayOrderView AS
SELECT 
    po.play_order_id,
    po.song_id,
    s.song_name,
    a.artist_name as current_artist,
    po.prev_song_id,
    prev_s.song_name as prev_song_name,
    prev_a.artist_name as prev_artist,
    po.next_song_id,
    next_s.song_name as next_song_name,
    next_a.artist_name as next_artist,
    po.playlist_id,
    p.playlist_name,
    po.play_session_id,
    po.created_at
FROM PlayOrder po
LEFT JOIN Song s ON po.song_id = s.song_id
LEFT JOIN Artist a ON s.artist_id = a.artist_id
LEFT JOIN Song prev_s ON po.prev_song_id = prev_s.song_id
LEFT JOIN Artist prev_a ON prev_s.artist_id = prev_a.artist_id
LEFT JOIN Song next_s ON po.next_song_id = next_s.song_id
LEFT JOIN Artist next_a ON next_s.artist_id = next_a.artist_id
LEFT JOIN Playlist p ON po.playlist_id = p.playlist_id
ORDER BY po.created_at DESC;


